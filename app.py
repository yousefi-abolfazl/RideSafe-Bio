"""RideSafe-Bio — Bilingual Streamlit dashboard (English / Persian RTL).

Presentation layer only: all computation lives in src/ modules (project
convention section 4). All user-facing strings live in src/i18n.py.
State: st.session_state. Import-safe: pure helpers stay importable for unit
tests while render_dashboard() runs under Streamlit.
"""

from __future__ import annotations

import gzip
import io
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from src.config import (
    ACCELERATION_COLUMNS,
    FILTER_DEFAULTS,
    GRAVITY_MS2_HIGH_G,
    GRAVITY_MS2_LOW_G,
    JERK_LIMITS,
    RB_BADGE_COLORS,
    TIME_COLUMN,
)
from src.datasets import DATASET_BUILDERS
from src.i18n import (
    LANGUAGE_LABELS,
    SUPPORTED_LANGUAGES,
    format_friendly_error,
    get_rtl_css,
    t,
    translate_extremity,
    translate_metadata_status,
    translate_restraint,
)
from src.iso17929_engine import (
    RiskAssessment,
    calculate_jerk_rate,
    classify_risk_level,
    compute_cumulative_dose,
    compute_restraint_durations,
    detect_impulses,
    evaluate_3d_combined_inequality,
    evaluate_all_axes_jerk_compliance,
    extract_restraint_requirements,
)
from src.preprocessing import (
    apply_butterworth_lowpass,
    standardize_signal_frame,
)

CANONICAL = {"time": TIME_COLUMN, "ax": "ax", "ay": "ay", "az": "az"}

TAB_TITLES = (
    t("tab_overview", "en"),
    t("tab_overall", "en"),
    t("tab_signal", "en"),
    t("tab_passport", "en"),
)

AXIS_GUIDE_PATH = Path(__file__).resolve().parent / "assets" / "axis_guide.png"
AXIS_GUIDE_TITLE = t("axis_guide_title", "en")  # "🧭 Axis guide"
AXIS_GUIDE_FALLBACK_LINES = tuple(
    t(f"axis_guide_fallback_{i}", "en") for i in range(1, 6)
)
AXIS_GUIDE_CAPTION = t("axis_guide_caption", "en")

FIELD_DATA_DIR = Path(__file__).resolve().parent / "data" / "field"
FIELD_DATASETS: dict[str, tuple[str, str]] = {
    "Alpine R1": ("alpine_r1.txt.gz", "Alpine Coaster — Run 1 (Tochal)"),
    "Alpine R2": ("alpine_r2.txt.gz", "Alpine Coaster — Run 2 (Tochal)"),
    "Alpine R3": ("alpine_r3.txt.gz", "Alpine Coaster — Run 3 (Tochal)"),
    "Lightning R1": ("lightning_r1.txt.gz", "Lightning Ride — Run 1 (Tochal)"),
    "Lightning R2": ("lightning_r2.txt.gz", "Lightning Ride — Run 2 (Tochal)"),
}


def load_field_dataset(name: str) -> pd.DataFrame:
    """Load one of the built-in compressed Tochal field IMU logs."""
    filename, _ = FIELD_DATASETS[name]
    path = FIELD_DATA_DIR / filename
    with gzip.open(path, "rb") as gz:
        raw_bytes = gz.read()
    return load_uploaded_file(io.BytesIO(raw_bytes), filename)

_CLOCK_PREFIX_RE = re.compile(r"^\d{1,2}:[0-5]\d:[0-5]\d(?:\.\d{1,3})?(?:\s+\d+)?$")


def load_axis_guide_image() -> Path | None:
    """Return assets/axis_guide.png when present; None when missing."""
    return AXIS_GUIDE_PATH if AXIS_GUIDE_PATH.is_file() else None


def build_axis_guide_fallback_markdown(lang: str = "en") -> str:
    """Text-only direction summary when the guide image is unavailable."""
    lines = [t(f"axis_guide_fallback_{i}", lang) for i in range(1, 6)]
    return "\n".join(f"- {line}" for line in lines)


# --- pure helpers (unit-tested in tests/test_app.py) -----------------------------


def detect_delimiter(sample: str) -> str:
    """Pick the delimiter that yields the most consistent column count."""
    candidates = [
        (",", str.split),
        (";", str.split),
        ("\t", str.split),
        (r"\s+", lambda line, _: re.split(r"\s+", line)),
    ]
    best, best_score = ",", 0
    for delim, splitter in candidates:
        counts = [
            len(splitter(line.strip(), delim))
            for line in sample.strip().splitlines()[:10]
            if line.strip()
        ]
        if not counts or min(counts) < 2:
            continue
        consistent = len(set(counts)) == 1
        score = int(consistent) * 1000 + max(counts)
        if score > best_score:
            best, best_score = delim, score
    return best


def _looks_like_data_row(tokens: list[str]) -> bool:
    """Return True if row 0 looks like numeric/clock logger data (no header)."""
    if len(tokens) < 2:
        return False
    first = tokens[0].strip()
    first_is_time_or_num = bool(_CLOCK_PREFIX_RE.match(first))
    if not first_is_time_or_num:
        try:
            float(first)
            first_is_time_or_num = True
        except ValueError:
            first_is_time_or_num = False
    if not first_is_time_or_num:
        return False
    numeric_rest = 0
    for tok in tokens[1:min(len(tokens), 5)]:
        try:
            float(tok.strip())
            numeric_rest += 1
        except ValueError:
            return False
    return numeric_rest >= 1


def _headerless_column_names(n_cols: int) -> list[str]:
    base = ["col_0 (time)", "col_1 (ax)", "col_2 (ay)", "col_3 (az)"]
    if n_cols <= len(base):
        return base[:n_cols]
    return base + [f"col_{i}" for i in range(len(base), n_cols)]


def suggest_default_mapping(columns: list[str]) -> dict[str, str]:
    """Guess canonical axis mapping from common or auto-named logger columns."""
    str_cols = [str(c) for c in columns]
    lowered = [c.lower() for c in str_cols]
    return {
        "time": next(
            (c for c, l in zip(str_cols, lowered)
             if l in ("time", "t", "col_0 (time)", "timestamp", "0")),
            "(none)",
        ),
        "ax": next(
            (c for c, l in zip(str_cols, lowered)
             if l in ("ax", "acc_x", "x", "col_1 (ax)", "1")),
            "(none)",
        ),
        "ay": next(
            (c for c, l in zip(str_cols, lowered)
             if l in ("ay", "acc_y", "y", "col_2 (ay)", "2")),
            "(none)",
        ),
        "az": next(
            (c for c, l in zip(str_cols, lowered)
             if l in ("az", "acc_z", "z", "col_3 (az)", "3")),
            "(none)",
        ),
    }


def build_column_mapping(user_mapping: dict[str, str]) -> dict[str, str]:
    """Validate and filter UI selection {canonical: source}."""
    none_sentinels = {"", "(none)", t("col_none", "en"), t("col_none", "fa")}
    mapping = {c: s for c, s in user_mapping.items() if s not in none_sentinels}
    missing = [c for c in ("time", "ax", "ay", "az") if c not in mapping]
    if missing:
        raise ValueError(f"Column mapping incomplete: {missing} not assigned")
    return mapping


def build_risk_badge_html(
    level: str, extremity: str, color: str, lang: str = "en"
) -> str:
    """HTML for the big RB badge (client-approved palette; red reserved for FAIL)."""
    ext_label = translate_extremity(extremity, lang)
    subtitle = t("badge_extremity", lang, extremity=ext_label)
    return (
        f'<div style="display:inline-flex;align-items:center;gap:14px;'
        f'padding:10px 22px;border-radius:12px;background:{color}1a;'
        f'border:2px solid {color};margin:4px 0;">'
        f'<span style="font-size:34px;font-weight:800;color:{color};direction:ltr;">'
        f'{level}</span>'
        f'<span style="font-size:15px;font-weight:600;'
        f'letter-spacing:0.5px;color:{color};">'
        f'{subtitle}</span></div>'
    )


def build_compliance_banner_html(compliant: bool, lang: str = "en") -> str:
    """HTML for the overall PASS/FAIL banner (red reserved for FAIL)."""
    if compliant:
        return (
            '<div style="padding:14px 24px;border-radius:12px;'
            'background:#2e7d321a;border:2px solid #2e7d32;'
            'font-size:21px;font-weight:800;color:#2e7d32;margin:4px 0;">'
            f'{t("compliance_pass_html", lang)}</div>'
        )
    return (
        '<div style="padding:14px 24px;border-radius:12px;'
        'background:#b71c1c1a;border:2px solid #b71c1c;'
        'font-size:21px;font-weight:800;color:#b71c1c;margin:4px 0;">'
        f'{t("compliance_fail_html", lang)}</div>'
    )


def build_per_axis_table(
    levels: dict[str, str | None], lang: str = "en"
) -> pd.DataFrame:
    """Per-axis classification rows with badge colors for conditional styling."""
    axis_col = t("table_col_axis", lang)
    level_col = t("table_col_level", lang)
    not_eval = t("not_evaluated", lang)
    rows = []
    for axis, level in levels.items():
        rows.append(
            {
                axis_col: axis,
                level_col: level if level else not_eval,
                "color": RB_BADGE_COLORS.get(level, "#9e9e9e"),
            }
        )
    return pd.DataFrame(rows)


def _localize_restraints(restraints: list[dict], lang: str) -> list[dict]:
    localized = []
    for r in restraints:
        item = dict(r)
        item["requirement"] = translate_restraint(r["requirement"], lang)
        localized.append(item)
    return localized


def build_report(results: dict, lang: str = "en") -> dict:
    """Structured JSON assessment report (technical passport source of truth)."""
    from datetime import datetime, timezone

    assessment: RiskAssessment = results["assessment"]
    jerk_verdict: dict = results["jerk_verdict"]
    dose: dict = results["dose"]
    combined: dict = results["combined"]
    filtered: pd.DataFrame = results["filtered"]
    meta: dict = results["metadata"]

    per_axis_jerk = jerk_verdict.get("per_axis")
    per_axis_max_jerk = (
        {a: v["max_jerk_g_per_s"] for a, v in per_axis_jerk.items()}
        if per_axis_jerk
        else {jerk_verdict.get("axis", "az"): jerk_verdict["max_jerk_g_per_s"]}
    )

    return {
        "report_type": "ridesafe_bio_assessment",
        "language": lang,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "standard": "ISO/CD 17929:2026 (ISO 17842-1 prevails)",
        "signal": {
            "fs_hz": float(results["fs"]),
            "n_samples": int(len(filtered)),
            "duration_s": float(
                filtered[TIME_COLUMN].iloc[-1] - filtered[TIME_COLUMN].iloc[0]
            ),
            "unit": "g",
            "time_base": "mcu_counter",
            "time_base_label": t("time_base_fixed", lang),
            "segments_found": int(meta.get("segments_found", 1)),
            "resampled_uniform": bool(meta.get("resampled", False)),
            "inversions": meta.get("axis_inversions", {}),
            "unit_conversions": meta.get("unit_conversions", {}),
            "mapped_columns": meta.get("mapped_columns", {}),
        },
        "verdicts": {
            "jerk_b5": {
                "compliant": jerk_verdict["compliant"],
                "device_class": jerk_verdict["device_class"],
                "active_limit_g_per_s": jerk_verdict["active_limit_g_per_s"],
                "worst_axis": jerk_verdict.get("worst_axis", jerk_verdict.get("axis", "az")),
                "max_jerk_g_per_s": jerk_verdict["max_jerk_g_per_s"],
                "per_axis_max_g_per_s": per_axis_max_jerk,
                "violations": jerk_verdict["violation_intervals"],
            },
            "dose_b15": {
                "dose_compliant": dose["dose_compliant"],
                "recovery_compliant": dose["recovery_compliant"],
                "total_dose_g_s": dose["total_dose_g_s"],
                "tolerance_g_s": dose["tolerance_g_s"],
                "impulse_count": dose["impulse_count"],
                "recovery_violations": dose["recovery_violations"],
            },
            "combined_b6": {
                "compliant": combined["compliant"],
                "max_ratio_3d": combined["max_ratio_3d"],
                "triaxial_violations": combined["triaxial_violations"],
                "excluded_transients": combined["excluded_transients"],
                "pairwise_results": combined["pairwise_results"],
            },
        },
        "risk": {
            "acceleration_rb": assessment.acceleration_rb,
            "overall_rb": assessment.overall_rb,
            "extremity": assessment.extremity,
            "extremity_label": translate_extremity(assessment.extremity, lang),
            "per_axis_levels": assessment.per_axis_levels,
            "metadata_status": translate_metadata_status(assessment.metadata_status, lang),
            "test_required": assessment.test_required,
            "clause": assessment.clause,
        },
        "restraints": _localize_restraints(assessment.restraints, lang),
    }


def build_text_report(
    results: dict, source_name: str | None = None, lang: str = "en"
) -> str:
    """One-page printable inspection summary in the selected language."""
    report = build_report(results, lang=lang)
    risk = report["risk"]
    verdicts = report["verdicts"]
    sig = report["signal"]
    src_label = source_name or t("source_uploaded_default", lang)

    overall_pass = all(
        (
            verdicts["jerk_b5"]["compliant"],
            verdicts["dose_b15"]["dose_compliant"],
            verdicts["dose_b15"]["recovery_compliant"],
            verdicts["combined_b6"]["compliant"],
        )
    )
    per_j = verdicts["jerk_b5"]["per_axis_max_g_per_s"]
    line = "-" * 66
    lines = [
        "=" * 66,
        t("report_title", lang),
        f"{t('report_standard', lang)} : {report['standard']}",
        f"{t('report_source', lang)}   : {src_label}",
        f"{t('report_generated', lang)}: {report['generated_at']}",
        f"{t('report_time_base', lang)}: {sig['time_base_label']}",
        f"{t('report_segment', lang)}  : {sig['n_samples']} samples @ {sig['fs_hz']:.1f} Hz ({sig['duration_s']:.1f} s)",
        line,
        f"{t('report_verdict', lang)} : "
        f"{t('report_verdict_pass', lang) if overall_pass else t('report_verdict_fail', lang)}",
        f"{t('report_risk_level', lang)} : {risk['overall_rb']} ({risk['extremity_label']})",
        f"  acceleration_rb = {risk['acceleration_rb']} | test_required = {risk['test_required']}",
        f"  {risk['metadata_status']}",
        line,
        t("report_criteria", lang),
        t(
            "report_jerk_line",
            lang,
            status="PASS" if verdicts["jerk_b5"]["compliant"] else "FAIL",
            axis=verdicts["jerk_b5"]["worst_axis"],
            max_j=verdicts["jerk_b5"]["max_jerk_g_per_s"],
            jx=per_j.get("ax", 0.0),
            jy=per_j.get("ay", 0.0),
            jz=per_j.get("az", 0.0),
            limit=verdicts["jerk_b5"]["active_limit_g_per_s"],
            dclass=verdicts["jerk_b5"]["device_class"],
        ),
        t(
            "report_dose_line",
            lang,
            status="PASS"
            if (verdicts["dose_b15"]["dose_compliant"] and verdicts["dose_b15"]["recovery_compliant"])
            else "FAIL",
            dose=verdicts["dose_b15"]["total_dose_g_s"],
            tol=verdicts["dose_b15"]["tolerance_g_s"],
            rec_status="PASS" if verdicts["dose_b15"]["recovery_compliant"] else "FAIL",
            count=verdicts["dose_b15"]["impulse_count"],
        ),
        t(
            "report_3d_line",
            lang,
            status="PASS" if verdicts["combined_b6"]["compliant"] else "FAIL",
            max_r3d=verdicts["combined_b6"]["max_ratio_3d"],
            viols=len(verdicts["combined_b6"]["triaxial_violations"]),
            excl=len(verdicts["combined_b6"]["excluded_transients"]),
        ),
        line,
        t("report_restraints_header", lang),
    ]
    lines += [
        f"  [{'x' if r['met'] else ' '}] {r['requirement']} ({r['condition']}, {r['clause']})"
        for r in report["restraints"]
    ]
    lines += [line, t("report_trace_header", lang)]
    lines += [
        f"  Jerk §B.5 ({v.get('axis', 'az')}): {v['start_s']:.2f}-{v['end_s']:.2f} s"
        f" peak {v['peak_jerk_g_per_s']:.2f} g/s"
        for v in verdicts["jerk_b5"]["violations"]
    ]
    lines += [
        f"  3D §B.6  : {v['start_s']:.2f}-{v['end_s']:.2f} s"
        f" peak R_3D {v['peak_ratio']:.2f}"
        for v in verdicts["combined_b6"]["triaxial_violations"]
    ]
    lines += [
        f"  Dose §B.15: impulses {v['between_ids']} min {v['min_g']:.2f} g > {v['threshold_g']:.1f} g"
        for v in verdicts["dose_b15"]["recovery_violations"]
    ]
    if not (
        verdicts["jerk_b5"]["violations"]
        or verdicts["combined_b6"]["triaxial_violations"]
        or verdicts["dose_b15"]["recovery_violations"]
    ):
        lines.append(t("report_none", lang))
    lines += [line, t("report_footer", lang)]
    return "\n".join(lines)


def report_file_stem() -> str:
    """Timestamped file stem: ridesafe_report_YYYYMMDD_HHMM."""
    from datetime import datetime

    return f"ridesafe_report_{datetime.now().strftime('%Y%m%d_%H%M')}"


def _violation_peak_points(
    filtered: pd.DataFrame, intervals: list[dict]
) -> tuple[list[float], list[float], list[str]]:
    """Peak |a| sample per violation interval -> (times, values, hover texts)."""
    times = filtered[TIME_COLUMN].to_numpy(dtype=float)
    peak_times: list[float] = []
    peak_values: list[float] = []
    hover_texts: list[str] = []
    for interval in intervals:
        mask = (times >= interval["start_s"]) & (times <= interval["end_s"])
        if not mask.any():
            continue
        clause = interval.get("clause", "ISO 17929")
        owning_axis = interval.get("axis")
        candidate_axes = (
            (owning_axis,) if owning_axis in ACCELERATION_COLUMNS else ACCELERATION_COLUMNS
        )
        best_time = best_value = best_axis = None
        for axis in candidate_axes:
            axis_values = filtered[axis].to_numpy(dtype=float)[mask]
            axis_times = times[mask]
            idx = int(np.argmax(np.abs(axis_values)))
            if best_value is None or abs(axis_values[idx]) > abs(best_value):
                best_time = float(axis_times[idx])
                best_value = float(axis_values[idx])
                best_axis = axis
        peak_times.append(best_time)
        peak_values.append(best_value)
        hover_texts.append(
            f"{clause} ({best_axis})<br>t = {best_time:.3f} s<br>|a| = {abs(best_value):.2f} g"
        )
    return peak_times, peak_values, hover_texts


def plot_time_series(
    filtered: pd.DataFrame,
    jerk_verdict: dict,
    combined: dict,
    lang: str = "en",
) -> "go.Figure":
    """Interactive 3-axis time series with violation peak markers (§B.5 / §B.6)."""
    import plotly.graph_objects as go

    fig = go.Figure()
    colors = {"ax": "#1f77b4", "ay": "#2ca02c", "az": "#9467bd"}
    for axis in ACCELERATION_COLUMNS:
        fig.add_trace(
            go.Scattergl(
                x=filtered[TIME_COLUMN],
                y=filtered[axis],
                mode="lines",
                name=axis,
                line=dict(color=colors[axis], width=1),
            )
        )

    intervals = (
        list(jerk_verdict["violation_intervals"])
        + list(combined["triaxial_violations"])
    )
    peak_times, peak_values, hover_texts = _violation_peak_points(
        filtered, intervals
    )
    viol_name = t("ts_violations_trace", lang)
    fig.add_trace(
        go.Scatter(
            x=peak_times,
            y=peak_values,
            mode="markers",
            name=viol_name,
            marker=dict(
                color="#d62728",
                size=9,
                symbol="circle",
                line=dict(color="white", width=1.5),
            ),
            text=hover_texts,
            hovertemplate=f"%{{text}}<extra>{viol_name}</extra>",
        )
    )

    fig.update_xaxes(rangeslider=dict(visible=False))
    fig.update_layout(
        xaxis_title=t("ts_xaxis", lang),
        yaxis_title=t("ts_yaxis", lang),
        height=420,
        margin=dict(l=40, r=20, t=30, b=30),
        legend_orientation="h",
    )
    return fig


def plot_3d_ellipsoid(
    filtered: pd.DataFrame,
    combined: dict,
    max_points: int = 8000,
    lang: str = "en",
) -> "go.Figure":
    """3D scatter of the acceleration vector vs the §B.6 ellipsoid surface.

    Sizes the reference ellipsoid mesh using the active adm limits at the
    instant of peak R_3D (from evaluate_3d_combined_inequality).
    """
    import plotly.graph_objects as go

    ratios = combined["sample_ratios"]
    ratio_full = ratios["ratio_3d"].to_numpy(dtype=float)
    stride = max(int(np.ceil(len(filtered) / max_points)), 1)
    ax = filtered["ax"].to_numpy()[::stride]
    ay = filtered["ay"].to_numpy()[::stride]
    az = filtered["az"].to_numpy()[::stride]
    ratio = ratio_full[::stride]

    inside = ratio <= 1.0
    fig = go.Figure()
    fig.add_trace(
        go.Scatter3d(
            x=ax[inside],
            y=ay[inside],
            z=az[inside],
            mode="markers",
            name=t("ellipsoid_inside", lang),
            marker=dict(size=2.5, color="rgba(44,160,44,0.55)", colorbar=None),
        )
    )
    fig.add_trace(
        go.Scatter3d(
            x=ax[~inside],
            y=ay[~inside],
            z=az[~inside],
            mode="markers",
            name=t("ellipsoid_outside", lang),
            marker=dict(size=3.5, color="rgba(214,39,40,0.85)", symbol="x"),
        )
    )

    adm_x = combined.get("adm_x", combined.get("_adm_x"))
    adm_y = combined.get("adm_y", combined.get("_adm_y"))
    adm_z = combined.get("adm_z", combined.get("_adm_z"))
    ref_idx = int(np.argmax(ratio_full)) if ratio_full.size else 0
    scale_x = float(adm_x[ref_idx])
    scale_y = float(adm_y[ref_idx])
    scale_z = float(adm_z[ref_idx])

    u = np.linspace(0, 2 * np.pi, 36)
    v = np.linspace(0, np.pi, 18)
    xs = scale_x * np.outer(np.cos(u), np.sin(v))
    ys = scale_y * np.outer(np.sin(u), np.sin(v))
    zs = scale_z * np.outer(np.ones_like(u), np.cos(v))
    fig.add_trace(
        go.Mesh3d(
            x=xs.ravel(),
            y=ys.ravel(),
            z=zs.ravel(),
            opacity=0.25,
            color="#1f77b4",
            name=t("ellipsoid_envelope", lang),
            hoverinfo="name",
        )
    )
    fig.update_layout(
        scene=dict(
            xaxis_title="ax (g)",
            yaxis_title="ay (g)",
            zaxis_title="az (g)",
        ),
        height=500,
        margin=dict(l=0, r=0, t=20, b=0),
        legend_orientation="h",
    )
    return fig


def load_uploaded_file(buffer: io.BytesIO, name: str) -> pd.DataFrame:
    """Read an uploaded CSV/TXT with delimiter and headerless-file detection."""
    raw = buffer.read()
    if not raw or not raw.strip():
        raise ValueError("Uploaded file is empty.")
    text = raw.decode("utf-8", errors="replace")
    non_empty = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not non_empty:
        raise ValueError("Uploaded file is empty.")

    delim = detect_delimiter("\n".join(non_empty[:10]))
    first_tokens = (
        re.split(r"\s+", non_empty[0])
        if delim == r"\s+"
        else non_empty[0].split(delim)
    )
    headerless = _looks_like_data_row(first_tokens)

    kwargs: dict = {"sep": delim, "engine": "python"} if delim != "," else {}
    if headerless:
        kwargs["header"] = None
    frame = pd.read_csv(io.StringIO(text), **kwargs)
    if frame.empty:
        raise ValueError("Uploaded file contains no data rows.")
    if headerless:
        frame.columns = _headerless_column_names(len(frame.columns))
        frame.attrs["headerless_detected"] = True
    else:
        frame.columns = [str(c).strip() for c in frame.columns]
        frame.attrs["headerless_detected"] = False
    return frame


def run_evaluation_pipeline(
    raw_frame: pd.DataFrame,
    column_mapping: dict[str, str],
    sampling_rate: float | None,
    unit_conversions: dict | None,
    axis_inversions: dict[str, bool],
    device_class: str,
    resample_uniform: bool = True,
    speed_mps: float | None = None,
) -> dict:
    """Standardize (MCU counter) -> gap-split/resample -> filter -> 3-axis jerk -> dose -> 3D -> RB."""
    standardized, metadata = standardize_signal_frame(
        raw_frame,
        column_mapping,
        sampling_rate=sampling_rate,
        unit_conversions=unit_conversions,
        axis_inversions=axis_inversions,
        resample_uniform=resample_uniform,
    )
    fs = metadata["sampling_rate"]
    filtered = apply_butterworth_lowpass(standardized, CANONICAL, fs, FILTER_DEFAULTS)

    jerk = calculate_jerk_rate(filtered, fs)
    jerk_verdict = evaluate_all_axes_jerk_compliance(jerk, device_class=device_class)

    impulses = detect_impulses(filtered, axis="az")
    dose = compute_cumulative_dose(impulses, recovery_signal=filtered)
    combined = evaluate_3d_combined_inequality(filtered)

    peaks: dict[str, float] = {}
    for axis in ACCELERATION_COLUMNS:
        part = filtered[[TIME_COLUMN, axis]]
        found = detect_impulses(part, axis=axis)
        positive = max((i.peak_g for i in found if i.sign > 0), default=0.0)
        negative = max((i.peak_g for i in found if i.sign < 0), default=0.0)
        peaks[axis] = max(positive, negative)
        if axis in ("ax", "az"):
            peaks[f"+{axis}"] = positive
            peaks[f"-{axis}"] = negative

    device_meta = (
        {"speed_mps": float(speed_mps)}
        if speed_mps is not None and float(speed_mps) > 0.0
        else None
    )
    assessment = classify_risk_level(peaks, device_meta=device_meta)
    assessment.restraints = extract_restraint_requirements(
        peaks, durations=compute_restraint_durations(filtered)
    )
    return {
        "fs": fs,
        "metadata": metadata,
        "filtered": filtered,
        "jerk_verdict": jerk_verdict,
        "impulses": impulses,
        "dose": dose,
        "combined": combined,
        "assessment": assessment,
        "peaks": peaks,
    }


def _detect_possible_ms2(frame: pd.DataFrame, mapping: dict[str, str]) -> tuple[bool, float, float]:
    """Check if raw mapped acceleration looks like m/s² (~9.8) instead of g (~1.0)."""
    try:
        ax = pd.to_numeric(frame[mapping["ax"]], errors="coerce").to_numpy(dtype=float)
        ay = pd.to_numeric(frame[mapping["ay"]], errors="coerce").to_numpy(dtype=float)
        az = pd.to_numeric(frame[mapping["az"]], errors="coerce").to_numpy(dtype=float)
        valid = np.isfinite(ax) & np.isfinite(ay) & np.isfinite(az)
        if not valid.any():
            return False, 0.0, 0.0
        med_az = float(np.median(np.abs(az[valid])))
        norm = float(np.median(np.sqrt(ax[valid] ** 2 + ay[valid] ** 2 + az[valid] ** 2)))
        suspect = (
            GRAVITY_MS2_LOW_G <= med_az <= GRAVITY_MS2_HIGH_G
            or GRAVITY_MS2_LOW_G <= norm <= GRAVITY_MS2_HIGH_G
        )
        return suspect, med_az, norm
    except Exception:  # noqa: BLE001
        return False, 0.0, 0.0


# --- streamlit script -------------------------------------------------------------


def render_dashboard() -> None:
    """Streamlit script body: language switch, sidebar controls, and 4 tabs."""
    st.set_page_config(page_title="RideSafe-Bio", page_icon="🎡", layout="wide")

    if "lang" not in st.session_state:
        st.session_state["lang"] = "en"

    with st.sidebar:
        lang = st.radio(
            t("sidebar_language", st.session_state["lang"]),
            options=list(SUPPORTED_LANGUAGES),
            format_func=lambda code: LANGUAGE_LABELS[code],
            horizontal=True,
            key="lang",
        )

        st.divider()
        st.header(t("sidebar_data_source", lang))
        source_mode = st.radio(
            t("sidebar_input", lang),
            options=("synthetic", "field", "upload"),
            format_func=lambda m: t(f"source_{m}", lang),
        )

        raw_frame: pd.DataFrame | None = None
        active_source_name: str = t("source_uploaded_default", lang)

        if source_mode == "synthetic":
            dataset_name = st.selectbox(
                t("edge_case_dataset", lang), sorted(DATASET_BUILDERS), index=0
            )
            if st.button(t("btn_generate_load", lang), type="primary"):
                DATASET_BUILDERS[dataset_name]("data")
                st.session_state["loaded_path"] = f"data/{dataset_name}"
                st.session_state["loaded_dataset_name"] = dataset_name
                st.session_state["loaded_mode"] = "synthetic"
                st.session_state["invert_az"] = False
            if st.session_state.get("loaded_mode") == "synthetic" and "loaded_path" in st.session_state:
                raw_frame = pd.read_csv(st.session_state["loaded_path"])
                active_source_name = st.session_state.get(
                    "loaded_dataset_name", st.session_state["loaded_path"]
                )
                st.caption(t("loaded_caption", lang, name=active_source_name))
        elif source_mode == "field":
            field_options = list(FIELD_DATASETS.keys())
            field_name = st.selectbox(
                t("field_dataset_label", lang),
                field_options,
                index=field_options.index("Lightning R1"),
                format_func=lambda k: FIELD_DATASETS[k][1],
            )
            if st.button(t("btn_load_field", lang), type="primary"):
                st.session_state["loaded_field_name"] = field_name
                st.session_state["loaded_mode"] = "field"
                st.session_state["invert_az"] = True
            if st.session_state.get("loaded_mode") == "field" and "loaded_field_name" in st.session_state:
                chosen = st.session_state["loaded_field_name"]
                raw_frame = load_field_dataset(chosen)
                active_source_name = chosen
                st.caption(
                    t("loaded_rows_caption", lang, name=chosen, rows=len(raw_frame))
                )
        else:
            upload = st.file_uploader(t("uploader_label", lang), type=("csv", "txt"))
            if upload is not None:
                try:
                    raw_frame = load_uploaded_file(upload, upload.name)
                    active_source_name = upload.name
                    st.caption(
                        t("loaded_rows_caption", lang, name=upload.name, rows=len(raw_frame))
                    )
                except Exception as exc:  # noqa: BLE001 — surface friendly error
                    st.error(t("parse_error_prefix", lang, msg=format_friendly_error(exc, lang)))

        st.divider()
        st.header(t("sidebar_signal_settings", lang))
        device_class = st.selectbox(
            t("device_class_label", lang),
            options=tuple(JERK_LIMITS),
            index=1,
            format_func=lambda c: t(f"device_class_{c}", lang),
            help=t("device_class_help", lang),
        )
        speed_input = st.number_input(
            t("speed_label", lang),
            min_value=0.0,
            max_value=150.0,
            value=0.0,
            step=1.0,
            help=t("speed_help", lang),
        )

        with st.expander(t("expander_calibration", lang), expanded=False):
            input_unit = st.radio(
                t("input_unit_label", lang),
                options=("g", "ms2"),
                index=0,
                format_func=lambda u: t(f"unit_{u}", lang),
            )
            invert = {
                "ax": st.checkbox(t("invert_ax", lang), key="invert_ax"),
                "ay": st.checkbox(t("invert_ay", lang), key="invert_ay"),
                "az": st.checkbox(t("invert_az", lang), key="invert_az"),
            }
            fs_mode = st.radio(
                t("sampling_rate_label", lang),
                options=("auto", "manual"),
                format_func=lambda m: t(f"fs_{m}", lang),
            )
            fs_manual = st.number_input(
                t("fs_manual_input", lang),
                min_value=11.0,
                value=100.0,
                step=10.0,
                disabled=fs_mode != "manual",
            )

    if lang == "fa":
        # Inject Persian RTL typography, responsive sidebar, and heading alignment CSS
        st.markdown(get_rtl_css(), unsafe_allow_html=True)

    st.title(t("app_title", lang))
    st.caption(t("app_subtitle", lang))

    if "axis_guide_seen" not in st.session_state:
        st.session_state["axis_guide_seen"] = True
        guide_open = True
    else:
        guide_open = False
    with st.expander(t("axis_guide_title", lang), expanded=guide_open):
        guide_image = load_axis_guide_image()
        if guide_image is not None:
            st.image(str(guide_image), width="stretch")
        else:
            st.markdown(build_axis_guide_fallback_markdown(lang))
        st.caption(t("axis_guide_caption", lang))

    if raw_frame is None:
        st.info(t("load_prompt", lang))
        return

    tab_titles_i18n = (
        t("tab_overview", lang),
        t("tab_overall", lang),
        t("tab_signal", lang),
        t("tab_passport", lang),
    )
    tab_overview, tab_overall, tab_signal, tab_passport = st.tabs(tab_titles_i18n)

    with tab_overview:
        if raw_frame.attrs.get("headerless_detected"):
            st.info(t("headerless_notice", lang, rows=len(raw_frame)))

        st.subheader(t("col_mapping_header", lang))
        st.caption(t("col_mapping_caption", lang))
        none_label = t("col_none", lang)
        col_list = [none_label] + [str(c) for c in raw_frame.columns]
        default_map = suggest_default_mapping(list(raw_frame.columns))
        map_cols = st.columns(4)
        mapping_selection = {}
        for map_col, canonical in zip(map_cols, ("time", "ax", "ay", "az")):
            with map_col:
                suggested = default_map[canonical]
                default_val = none_label if suggested == "(none)" else suggested
                idx = col_list.index(default_val) if default_val in col_list else 0
                mapping_selection[canonical] = st.selectbox(
                    canonical, col_list, index=idx
                )

        try:
            column_mapping = build_column_mapping(mapping_selection)
            if input_unit == "g":
                suspect_ms2, med_az, norm_val = _detect_possible_ms2(raw_frame, column_mapping)
                if suspect_ms2:
                    st.warning(
                        t("gravity_ms2_warning", lang, med_az=med_az, norm=norm_val)
                    )
            unit_conversions = (
                {a: "m/s2_to_g" for a in ACCELERATION_COLUMNS}
                if input_unit == "ms2"
                else None
            )
            sampling_rate = None if fs_mode == "auto" else float(fs_manual)
            results = run_evaluation_pipeline(
                raw_frame,
                column_mapping,
                sampling_rate,
                unit_conversions,
                invert,
                device_class,
                resample_uniform=True,
                speed_mps=speed_input if speed_input > 0.0 else None,
            )
        except Exception as exc:  # noqa: BLE001 — surface friendly error to inspector
            st.error(t("config_error_prefix", lang, msg=format_friendly_error(exc, lang)))
            return

        metadata = results["metadata"]
        filtered = results["filtered"]
        jerk_verdict = results["jerk_verdict"]
        dose = results["dose"]
        combined = results["combined"]
        assessment = results["assessment"]
        tb_label = t("time_base_fixed", lang)

        if metadata.get("segments_found", 1) > 1:
            st.warning(
                t(
                    "gap_split_warning",
                    lang,
                    max_gap=metadata["max_gap_s"],
                    n_seg=metadata["segments_found"],
                    dur=float(filtered[TIME_COLUMN].iloc[-1] - filtered[TIME_COLUMN].iloc[0]),
                    rows=len(filtered),
                )
            )

        inverted_str = (
            ", ".join(a for a, v in metadata["axis_inversions"].items() if v)
            or t("none_word", lang)
        )
        st.success(
            t(
                "signal_ready",
                lang,
                n=len(filtered),
                fs=results["fs"],
                time_base=tb_label,
                inverted=inverted_str,
            )
        )

        o1, o2, o3, o4 = st.columns(4)
        o1.metric(t("metric_samples", lang), f"{len(filtered):,}")
        o2.metric(t("metric_fs", lang), f"{results['fs']:.1f} Hz")
        o3.metric(
            t("metric_duration", lang),
            f"{filtered[TIME_COLUMN].iloc[-1] - filtered[TIME_COLUMN].iloc[0]:.2f} s",
        )
        o4.metric(t("metric_device_class", lang), device_class)

        mapped_str = ", ".join(
            f"{k} ← {v}" for k, v in metadata["mapped_columns"].items()
        )
        st.info(
            t(
                "sensor_alignment_info",
                lang,
                mapped=mapped_str,
                inverted=inverted_str,
                time_base=tb_label,
            )
        )
        st.dataframe(
            filtered.head(12), width="stretch", height=260, hide_index=True
        )
        st.caption(t("preview_caption", lang))

    with tab_overall:
        per_j = jerk_verdict["per_axis"]
        jerk_key = "jerk_banner_pass" if jerk_verdict["compliant"] else "jerk_banner_fail"
        jerk_msg = t(
            jerk_key,
            lang,
            axis=jerk_verdict["worst_axis"],
            max_jerk=jerk_verdict["max_jerk_g_per_s"],
            jx=per_j["ax"]["max_jerk_g_per_s"],
            jy=per_j["ay"]["max_jerk_g_per_s"],
            jz=per_j["az"]["max_jerk_g_per_s"],
            limit=jerk_verdict["active_limit_g_per_s"],
            device_class=jerk_verdict["device_class"],
        )
        if jerk_verdict["compliant"]:
            st.success(jerk_msg)
        else:
            st.error(jerk_msg)

        dose_ok = dose["dose_compliant"] and dose["recovery_compliant"]
        dose_banner = t(
            "dose_banner",
            lang,
            status=t("status_pass" if dose_ok else "status_fail", lang),
            dose=dose["total_dose_g_s"],
            tol=dose["tolerance_g_s"],
            rec_status=t("status_ok" if dose["recovery_compliant"] else "status_violated", lang),
        )
        if dose_ok:
            st.success(dose_banner)
        else:
            st.error(dose_banner)

        ell_msg = t(
            "ellipsoid_banner",
            lang,
            status=t("status_pass" if combined["compliant"] else "status_fail", lang),
            max_r3d=combined["max_ratio_3d"],
            viols=len(combined["triaxial_violations"]),
            excl=len(combined["excluded_transients"]),
        )
        if combined["compliant"]:
            st.success(ell_msg)
        else:
            st.error(ell_msg)

        st.info(
            t(
                "rb_banner",
                lang,
                rb=assessment.overall_rb,
                extremity=translate_extremity(assessment.extremity, lang),
                test_status=t(
                    "test_required_yes" if assessment.test_required else "test_required_no",
                    lang,
                ),
            )
        )
        overall_ok = (
            jerk_verdict["compliant"]
            and dose["dose_compliant"]
            and dose["recovery_compliant"]
            and combined["compliant"]
        )
        st.markdown(
            build_compliance_banner_html(overall_ok, lang=lang),
            unsafe_allow_html=True,
        )

    with tab_signal:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric(t("metric_peak_ax", lang), f"{filtered['ax'].abs().max():.2f} g")
        m2.metric(t("metric_peak_ay", lang), f"{filtered['ay'].abs().max():.2f} g")
        m3.metric(t("metric_peak_az", lang), f"{filtered['az'].abs().max():.2f} g")
        m4.metric(
            t("metric_total_duration", lang),
            f"{filtered[TIME_COLUMN].iloc[-1] - filtered[TIME_COLUMN].iloc[0]:.2f} s",
        )
        st.plotly_chart(
            plot_time_series(filtered, jerk_verdict, combined, lang=lang),
            width="stretch",
        )
        st.caption(t("ts_caption", lang))

    with tab_passport:
        col_3d, col_passport = st.columns([1.1, 0.9])
        with col_3d:
            st.plotly_chart(
                plot_3d_ellipsoid(filtered, combined, lang=lang),
                width="stretch",
            )
            ratios_arr = combined["sample_ratios"]["ratio_3d"].to_numpy(dtype=float)
            ref_idx = int(np.argmax(ratios_arr)) if ratios_arr.size else 0
            st.caption(
                t(
                    "ellipsoid_caption",
                    lang,
                    max_r3d=combined["max_ratio_3d"],
                    t_peak=float(filtered[TIME_COLUMN].iloc[ref_idx]),
                    ax_adm=float(combined["adm_x"][ref_idx]),
                    ay_adm=float(combined["adm_y"][ref_idx]),
                    az_adm=float(combined["adm_z"][ref_idx]),
                )
            )

        with col_passport:
            st.markdown(
                build_risk_badge_html(
                    assessment.overall_rb,
                    assessment.extremity,
                    RB_BADGE_COLORS.get(assessment.overall_rb, "#6a1b9a"),
                    lang=lang,
                ),
                unsafe_allow_html=True,
            )
            st.markdown(t("passport_per_axis_header", lang))
            axis_table = build_per_axis_table(assessment.per_axis_levels, lang=lang)
            st.dataframe(
                axis_table.drop(columns=["color"]),
                width="stretch",
                hide_index=True,
            )

            active_rules = [r for r in assessment.restraints if r["met"]]
            st.markdown(
                t(
                    "restraints_header",
                    lang,
                    active=len(active_rules),
                    total=len(assessment.restraints),
                )
            )
            for rule in active_rules:
                req_text = translate_restraint(rule["requirement"], lang)
                st.markdown(
                    f"🟠 **{req_text}** (`{rule['condition']}`, `{rule['clause']}`)"
                )
            if not active_rules:
                st.caption(t("restraints_none", lang))

            st.markdown(t("export_header", lang))
            json_report = build_report(results, lang=lang)
            text_report = build_text_report(
                results, source_name=active_source_name, lang=lang
            )
            stem = report_file_stem()
            dl1, dl2 = st.columns(2)
            dl1.download_button(
                t("btn_download_json", lang),
                data=json.dumps(json_report, indent=2, ensure_ascii=False).encode("utf-8"),
                file_name=f"{stem}_{lang}.json",
                mime="application/json",
            )
            dl2.download_button(
                t("btn_download_text", lang),
                data=text_report.encode("utf-8"),
                file_name=f"{stem}_{lang}.txt",
                mime="text/plain",
            )


if __name__ == "__main__":
    render_dashboard()
