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
    get_app_css,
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

_VERSION_FILE = Path(__file__).resolve().parent / "VERSION"
APP_VERSION = (
    _VERSION_FILE.read_text(encoding="utf-8").strip()
    if _VERSION_FILE.is_file()
    else "2.0.0"
)

TAB_TITLES = (
    t("tab_setup", "en"),
    t("tab_overall_v2", "en"),
    t("tab_details", "en"),
    t("tab_charts", "en"),
    t("tab_passport_v2", "en"),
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
    dir_val = "rtl" if lang == "fa" else "ltr"
    return (
        f'<div style="display:inline-flex;align-items:center;gap:14px;'
        f'padding:10px 20px;border-radius:12px;background:{color}1a;'
        f'border:1.5px solid {color};margin:4px 0;direction:{dir_val};">'
        f'<span style="font-size:28px;font-weight:800;padding:2px 12px;'
        f'border-radius:999px;background:{color};color:#ffffff;direction:ltr;">'
        f'{level}</span>'
        f'<span style="font-size:15px;font-weight:600;'
        f'color:var(--text-color, {color});">'
        f'{subtitle}</span></div>'
    )


def build_compliance_banner_html(
    compliant: bool,
    lang: str = "en",
    source_name: str | None = None,
    device_class: str | None = None,
    time_base: str | None = None,
) -> str:
    """HTML for the full-width PASS/FAIL verdict banner (with run & MCU metadata)."""
    cls = "is-pass" if compliant else "is-fail"
    accent = "#2e7d32" if compliant else "#b71c1c"
    symbol = "&#10004;" if compliant else "&#10006;"
    raw_label = t("compliance_pass_html" if compliant else "compliance_fail_html", lang)
    clean_label = raw_label.replace("&#10004;", "").replace("&#10006;", "").strip()
    meta_chips: list[str] = []
    if source_name:
        meta_chips.append(
            f'<span class="rs-meta-chip">{t("verdict_meta_run", lang, source=source_name)}</span>'
        )
    if device_class:
        meta_chips.append(
            f'<span class="rs-meta-chip">{t("verdict_meta_class", lang, dclass=device_class)}</span>'
        )
    if time_base:
        meta_chips.append(
            f'<span class="rs-meta-chip">{t("verdict_meta_timebase", lang, time_base=time_base)}</span>'
        )
    meta_html = (
        f'<div class="rs-verdict-meta">{"".join(meta_chips)}</div>' if meta_chips else ""
    )
    return (
        f'<div class="rs-verdict-banner {cls}" style="border-color:{accent};">'
        f'<div class="rs-verdict-main">'
        f'<span class="rs-verdict-dot" style="background:{accent};">{symbol}</span>'
        f'<span>{clean_label}</span></div>'
        f'{meta_html}</div>'
    )


def build_header_html(lang: str = "en") -> str:
    """Workspace header bar with brand name, ISO tagline, and version badge."""
    ver = t("version_badge", lang, version=APP_VERSION)
    return (
        '<div class="rs-header">'
        f'<div><h1 class="rs-header-title">{t("app_brand", lang)}</h1>'
        f'<p class="rs-header-sub">{t("app_tagline", lang)}</p></div>'
        f'<span class="rs-version-chip">{ver}</span>'
        '</div>'
    )


def build_chart_guide_html(
    title: str,
    body: str,
    legend_items: list[tuple[str, str]] | None = None,
    lang: str = "en",
) -> str:
    """Self-explanatory guide box above or beside a chart/section."""
    legend_html = ""
    if legend_items:
        chips = "".join(
            f'<span class="rs-legend-item">'
            f'<span class="rs-swatch" style="background:{color};"></span>'
            f'<span>{label}</span></span>'
            for color, label in legend_items
        )
        legend_html = f'<div class="rs-legend-row">{chips}</div>'
    return (
        '<div class="rs-guide-box">'
        f'<div class="rs-guide-title">{title}</div>'
        f'<p class="rs-guide-body">{body}</p>'
        f'{legend_html}</div>'
    )


def build_overall_cards_html(
    results: dict,
    active_source_name: str,
    device_class: str,
    lang: str = "en",
) -> str:
    """Render the 4 equal-height Overall Safety Check cards + final verdict banner."""
    jerk_verdict = results["jerk_verdict"]
    dose = results["dose"]
    combined = results["combined"]
    assessment: RiskAssessment = results["assessment"]

    pass_txt = t("status_pass", lang)
    fail_txt = t("status_fail", lang)

    jerk_ok = bool(jerk_verdict["compliant"])
    dose_ok = bool(dose["dose_compliant"] and dose["recovery_compliant"])
    ell_ok = bool(combined["compliant"])
    overall_ok = jerk_ok and dose_ok and ell_ok

    rec_status = t("status_ok" if dose["recovery_compliant"] else "status_violated", lang)
    rb_color = RB_BADGE_COLORS.get(assessment.overall_rb, "#6a1b9a")
    ext_label = translate_extremity(assessment.extremity, lang)
    test_label = t(
        "test_required_yes" if assessment.test_required else "test_required_no", lang
    )

    def _card(title: str, clause: str, pill_text: str, tone_cls: str, pill_cls: str,
              line1: str, line2: str, custom_border: str = "", custom_bg: str = "",
              custom_pill_bg: str = "") -> str:
        style_parts = []
        if custom_border:
            style_parts.append(f"border-color:{custom_border}")
        if custom_bg:
            style_parts.append(f"background:{custom_bg}")
        card_style = f' style="{";".join(style_parts)}"' if style_parts else ""
        pill_style = f' style="background:{custom_pill_bg}"' if custom_pill_bg else ""
        return (
            f'<div class="rs-status-card {tone_cls}"{card_style}>'
            f'<div class="rs-card-head">'
            f'<span class="rs-card-title">{title}</span>'
            f'<span class="rs-card-clause">{clause}</span></div>'
            f'<div class="rs-status-pill {pill_cls}"{pill_style}>{pill_text}</div>'
            f'<div class="rs-card-details">'
            f'<div>{line1}</div>'
            f'<div class="rs-card-detail-sub">{line2}</div></div></div>'
        )

    c1 = _card(
        t("card_jerk_title", lang),
        t("card_jerk_clause", lang),
        pass_txt if jerk_ok else fail_txt,
        "tone-pass" if jerk_ok else "tone-fail",
        "pill-pass" if jerk_ok else "pill-fail",
        t("card_jerk_line1", lang, max_jerk=jerk_verdict["max_jerk_g_per_s"], axis=jerk_verdict["worst_axis"]),
        t("card_jerk_line2", lang, limit=jerk_verdict["active_limit_g_per_s"], dclass=device_class),
    )
    c2 = _card(
        t("card_dose_title", lang),
        t("card_dose_clause", lang),
        pass_txt if dose_ok else fail_txt,
        "tone-pass" if dose_ok else "tone-fail",
        "pill-pass" if dose_ok else "pill-fail",
        t("card_dose_line1", lang, dose=dose["total_dose_g_s"], tol=dose["tolerance_g_s"]),
        t("card_dose_line2", lang, rec_status=rec_status),
    )
    c3 = _card(
        t("card_ellipsoid_title", lang),
        t("card_ellipsoid_clause", lang),
        pass_txt if ell_ok else fail_txt,
        "tone-pass" if ell_ok else "tone-fail",
        "pill-pass" if ell_ok else "pill-fail",
        t("card_ellipsoid_line1", lang, max_r3d=combined["max_ratio_3d"]),
        t("card_ellipsoid_line2", lang, viols=len(combined["triaxial_violations"]), excl=len(combined["excluded_transients"])),
    )
    c4 = _card(
        t("card_rb_title", lang),
        t("card_rb_clause", lang),
        assessment.overall_rb,
        "",
        "",
        t("card_rb_line1", lang, extremity=ext_label),
        t("card_rb_line2", lang, test_status=test_label),
        custom_border=rb_color,
        custom_bg=f"{rb_color}14",
        custom_pill_bg=rb_color,
    )

    banner = build_compliance_banner_html(
        overall_ok,
        lang=lang,
        source_name=active_source_name,
        device_class=device_class,
        time_base=t("time_base_fixed", lang),
    )
    return f'<div class="rs-card-grid">{c1}{c2}{c3}{c4}</div>{banner}'


def build_ellipsoid_summary_html(
    filtered: pd.DataFrame, combined: dict, lang: str = "en"
) -> str:
    """Compact text summary bar for the 3D ellipsoid (peak R_3D, status, outside count, exempt)."""
    ratios = combined["sample_ratios"]["ratio_3d"].to_numpy(dtype=float)
    total_n = int(ratios.size)
    outside_n = int(np.sum(ratios > 1.0))
    pct = (100.0 * outside_n / total_n) if total_n > 0 else 0.0
    ell_ok = bool(combined["compliant"])
    status_txt = t("status_pass" if ell_ok else "status_fail", lang)
    pill_cls = "pill-pass" if ell_ok else "pill-fail"
    out_fmt = t("ellipsoid_outside_fmt", lang, outside=outside_n, total=total_n, pct=pct)
    excl_n = len(combined["excluded_transients"])
    return (
        '<div class="rs-ellipsoid-summary">'
        f'<div class="rs-summary-cell"><div class="rs-summary-lbl">{t("ellipsoid_sum_peak", lang)}</div>'
        f'<div class="rs-summary-val">{combined["max_ratio_3d"]:.3f}</div></div>'
        f'<div class="rs-summary-cell"><div class="rs-summary-lbl">{t("ellipsoid_sum_status", lang)}</div>'
        f'<div class="rs-summary-val"><span class="rs-status-pill {pill_cls}" '
        f'style="font-size:0.80rem;padding:2px 10px;margin:0;">{status_txt}</span></div></div>'
        f'<div class="rs-summary-cell"><div class="rs-summary-lbl">{t("ellipsoid_sum_outside", lang)}</div>'
        f'<div class="rs-summary-val">{out_fmt}</div></div>'
        f'<div class="rs-summary-cell"><div class="rs-summary-lbl">{t("ellipsoid_sum_exempt", lang)}</div>'
        f'<div class="rs-summary-val">{excl_n}</div></div>'
        '</div>'
    )


def build_restraint_checklist_html(restraints: list[dict], lang: str = "en") -> str:
    """Flat 6-rule restraint checklist showing active vs. not-triggered status."""
    rows = []
    for rule in restraints:
        active = bool(rule.get("met"))
        req_text = translate_restraint(rule["requirement"], lang)
        cond_display = str(rule["condition"]).replace("ax(|)", "|ax|").replace("ax(+)", "+ax")
        row_cls = "rs-restraint-row is-active" if active else "rs-restraint-row"
        badge_cls = "rs-badge-sm is-req" if active else "rs-badge-sm is-idle"
        badge_txt = t(
            "restraint_status_active" if active else "restraint_status_inactive", lang
        )
        rows.append(
            f'<div class="{row_cls}">'
            f'<div><div class="rs-restraint-name">{req_text}</div>'
            f'<div class="rs-restraint-cond">{cond_display} · {rule["clause"]}</div></div>'
            f'<span class="{badge_cls}">{badge_txt}</span></div>'
        )
    return f'<div class="rs-restraint-list">{"".join(rows)}</div>'


def build_next_step_html(message: str, lang: str = "en") -> str:
    """Quiet next-step cue at the bottom of a tab."""
    return f'<div class="rs-next-step"><strong>{t("next_step_prefix", lang)}</strong> {message}</div>'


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

    fig.update_xaxes(
        rangeslider=dict(visible=False),
        gridcolor="rgba(128,140,160,0.20)",
        zerolinecolor="rgba(128,140,160,0.35)",
    )
    fig.update_yaxes(
        gridcolor="rgba(128,140,160,0.20)",
        zerolinecolor="rgba(128,140,160,0.35)",
    )
    fig.update_layout(
        xaxis_title=t("ts_xaxis", lang),
        yaxis_title=t("ts_yaxis", lang),
        height=430,
        margin=dict(l=48, r=20, t=44, b=40),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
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
            marker=dict(size=3.2, color="rgba(21,128,61,0.82)", colorbar=None),
        )
    )
    fig.add_trace(
        go.Scatter3d(
            x=ax[~inside],
            y=ay[~inside],
            z=az[~inside],
            mode="markers",
            name=t("ellipsoid_outside", lang),
            marker=dict(size=4.8, color="rgba(220,38,38,0.95)", symbol="x"),
        )
    )

    adm_x = combined.get("adm_x", combined.get("_adm_x"))
    adm_y = combined.get("adm_y", combined.get("_adm_y"))
    adm_z = combined.get("adm_z", combined.get("_adm_z"))
    ref_idx = int(np.argmax(ratio_full)) if ratio_full.size else 0
    scale_x = float(adm_x[ref_idx])
    scale_y = float(adm_y[ref_idx])
    scale_z = float(adm_z[ref_idx])

    # Parametric ellipsoid with explicit outward-facing triangles for smooth 3D Phong shading
    nu, nv = 48, 24
    u = np.linspace(0.0, 2.0 * np.pi, nu, endpoint=False)
    v = np.linspace(0.0, np.pi, nv)
    xs = scale_x * np.outer(np.cos(u), np.sin(v))
    ys = scale_y * np.outer(np.sin(u), np.sin(v))
    zs = scale_z * np.outer(np.ones_like(u), np.cos(v))

    iu = np.arange(nu)
    iv = np.arange(nv - 1)
    u0, v0 = np.meshgrid(iu, iv, indexing="ij")
    u1 = (u0 + 1) % nu
    v1 = v0 + 1
    p00 = (u0 * nv + v0).ravel()
    p10 = (u1 * nv + v0).ravel()
    p01 = (u0 * nv + v1).ravel()
    p11 = (u1 * nv + v1).ravel()
    tri_i = np.concatenate([p00, p10])
    tri_j = np.concatenate([p10, p11])
    tri_k = np.concatenate([p01, p01])

    fig.add_trace(
        go.Mesh3d(
            x=xs.ravel(),
            y=ys.ravel(),
            z=zs.ravel(),
            i=tri_i,
            j=tri_j,
            k=tri_k,
            intensity=zs.ravel(),
            colorscale=[[0.0, "#1d4ed8"], [0.5, "#3b82f6"], [1.0, "#93c5fd"]],
            showscale=False,
            flatshading=False,
            opacity=0.28,
            lighting=dict(
                ambient=0.45,
                diffuse=0.85,
                specular=0.48,
                roughness=0.38,
                fresnel=0.60,
            ),
            lightposition=dict(x=120, y=160, z=220),
            name=t("ellipsoid_envelope", lang),
            hoverinfo="name",
        )
    )

    lim_x = max(scale_x, float(np.max(np.abs(ax))) if ax.size else 1.0) * 1.08
    lim_y = max(scale_y, float(np.max(np.abs(ay))) if ay.size else 1.0) * 1.08
    lim_z = max(scale_z, float(np.max(np.abs(az))) if az.size else 1.0) * 1.08

    def _axis_cfg(title_txt: str, lim: float) -> dict:
        dtick = 1.0 if lim <= 2.6 else (2.0 if lim <= 6.8 else None)
        cfg = dict(
            title=dict(text=title_txt, font=dict(size=14)),
            range=[-lim, lim],
            tickfont=dict(size=12),
            backgroundcolor="rgba(0,0,0,0)",
            gridcolor="rgba(128,140,160,0.32)",
            zerolinecolor="rgba(100,116,139,0.55)",
            showspikes=False,
        )
        if dtick is not None:
            cfg["dtick"] = dtick
        else:
            cfg["nticks"] = 5
        return cfg

    fig.update_layout(
        scene=dict(
            xaxis=_axis_cfg("ax (g)", lim_x),
            yaxis=_axis_cfg("ay (g)", lim_y),
            zaxis=_axis_cfg("az (g)", lim_z),
            aspectmode="cube",
            bgcolor="rgba(0,0,0,0)",
            camera=dict(
                eye=dict(x=1.55, y=-1.55, z=1.05),
                up=dict(x=0.0, y=0.0, z=1.0),
                center=dict(x=0.0, y=0.0, z=-0.03),
            ),
        ),
        height=520,
        margin=dict(l=4, r=4, t=12, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="top", y=0.99, xanchor="left", x=0),
    )
    return fig


def plot_2d_projections(
    filtered: pd.DataFrame,
    combined: dict,
    max_points: int = 5000,
    lang: str = "en",
) -> "go.Figure":
    """Normalized 2D pairwise plane views (XY, XZ, YZ) vs. unit circle (R_2D = 1.0)."""
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    ratio_full = combined["sample_ratios"]["ratio_3d"].to_numpy(dtype=float)
    adm_x = np.asarray(combined.get("adm_x", combined.get("_adm_x")), dtype=float)
    adm_y = np.asarray(combined.get("adm_y", combined.get("_adm_y")), dtype=float)
    adm_z = np.asarray(combined.get("adm_z", combined.get("_adm_z")), dtype=float)

    stride = max(int(np.ceil(len(filtered) / max_points)), 1)
    nx = (filtered["ax"].to_numpy(dtype=float) / adm_x)[::stride]
    ny = (filtered["ay"].to_numpy(dtype=float) / adm_y)[::stride]
    nz = (filtered["az"].to_numpy(dtype=float) / adm_z)[::stride]
    ratio = ratio_full[::stride]
    inside = ratio <= 1.0

    pw = combined.get("pairwise_results", {})
    titles = (
        f"XY (max R_2D = {pw.get('XY', {}).get('max_ratio', 0.0):.2f})",
        f"XZ (max R_2D = {pw.get('XZ', {}).get('max_ratio', 0.0):.2f})",
        f"YZ (max R_2D = {pw.get('YZ', {}).get('max_ratio', 0.0):.2f})",
    )
    fig = make_subplots(rows=1, cols=3, subplot_titles=titles, horizontal_spacing=0.08)

    theta = np.linspace(0, 2 * np.pi, 120)
    cx, cy = np.cos(theta), np.sin(theta)
    planes = [
        (1, nx, ny, "ax / adm_x", "ay / adm_y"),
        (2, nx, nz, "ax / adm_x", "az / adm_z"),
        (3, ny, nz, "ay / adm_y", "az / adm_z"),
    ]
    for col, px, py, xl, yl in planes:
        show = col == 1
        fig.add_trace(
            go.Scatter(
                x=cx,
                y=cy,
                mode="lines",
                name=t("proj2d_circle_label", lang),
                line=dict(color="#2563eb", width=2),
                showlegend=show,
                hoverinfo="skip",
            ),
            row=1,
            col=col,
        )
        fig.add_trace(
            go.Scattergl(
                x=px[inside],
                y=py[inside],
                mode="markers",
                name=t("proj2d_safe_label", lang),
                marker=dict(size=3.5, color="rgba(22,163,74,0.55)"),
                showlegend=show,
            ),
            row=1,
            col=col,
        )
        fig.add_trace(
            go.Scattergl(
                x=px[~inside],
                y=py[~inside],
                mode="markers",
                name=t("proj2d_viol_label", lang),
                marker=dict(size=5.5, color="rgba(220,38,38,0.92)", symbol="x"),
                showlegend=show,
            ),
            row=1,
            col=col,
        )
        fig.update_xaxes(
            title_text=xl,
            range=[-1.25, 1.25],
            gridcolor="rgba(128,140,160,0.20)",
            zerolinecolor="rgba(128,140,160,0.35)",
            row=1,
            col=col,
        )
        fig.update_yaxes(
            title_text=yl,
            range=[-1.25, 1.25],
            gridcolor="rgba(128,140,160,0.20)",
            zerolinecolor="rgba(128,140,160,0.35)",
            row=1,
            col=col,
        )

    fig.update_layout(
        height=360,
        margin=dict(l=36, r=16, t=42, b=68),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="top", y=-0.24, xanchor="center", x=0.5),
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
    """Streamlit script body: language switch, sidebar controls, and 5-step guided workflow."""
    st.set_page_config(
        page_title=f"RideSafe-Bio v{APP_VERSION}",
        page_icon="🛡️",
        layout="wide",
    )

    if "lang" not in st.session_state:
        st.session_state["lang"] = "en"
    if "source_mode" not in st.session_state:
        st.session_state["source_mode"] = "field"
    if "device_class" not in st.session_state:
        st.session_state["device_class"] = "extreme"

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
            options=("field", "synthetic", "upload"),
            format_func=lambda m: t(f"source_{m}", lang),
            key="source_mode",
        )

        raw_frame: pd.DataFrame | None = None
        active_source_name: str = t("source_uploaded_default", lang)

        if source_mode == "synthetic":
            dataset_name = st.selectbox(
                t("edge_case_dataset", lang), sorted(DATASET_BUILDERS), index=0
            )
            if st.button(t("btn_generate_load", lang), type="primary", use_container_width=True):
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
            default_field = st.session_state.get("loaded_field_name", "Alpine R2")
            field_idx = field_options.index(default_field) if default_field in field_options else 0
            field_name = st.selectbox(
                t("field_dataset_label", lang),
                field_options,
                index=field_idx,
                format_func=lambda k: FIELD_DATASETS[k][1],
            )
            if st.button(t("btn_load_field", lang), type="primary", use_container_width=True):
                st.session_state["loaded_field_name"] = field_name
                st.session_state["loaded_mode"] = "field"
                st.session_state["invert_az"] = True
            if st.session_state.get("loaded_mode") == "field" and "loaded_field_name" in st.session_state:
                chosen = st.session_state["loaded_field_name"]
                raw_frame = load_field_dataset(chosen)
                active_source_name = FIELD_DATASETS[chosen][1] if chosen in FIELD_DATASETS else chosen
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
            format_func=lambda c: t(f"device_class_{c}", lang),
            help=t("device_class_help", lang),
            key="device_class",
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

        st.divider()
        st.caption(t("sidebar_version_note", lang, version=APP_VERSION))

    # Inject unified design-token CSS + Persian RTL CSS when active
    st.markdown(get_app_css(lang), unsafe_allow_html=True)
    if lang == "fa":
        st.markdown(get_rtl_css(), unsafe_allow_html=True)

    st.markdown(build_header_html(lang), unsafe_allow_html=True)

    def _quick_load_field(run_key: str) -> None:
        st.session_state["source_mode"] = "field"
        st.session_state["loaded_field_name"] = run_key
        st.session_state["loaded_mode"] = "field"
        st.session_state["invert_az"] = True
        st.session_state["device_class"] = "extreme"

    def _quick_load_synth(ds_name: str) -> None:
        DATASET_BUILDERS[ds_name]("data")
        st.session_state["source_mode"] = "synthetic"
        st.session_state["loaded_path"] = f"data/{ds_name}"
        st.session_state["loaded_dataset_name"] = ds_name
        st.session_state["loaded_mode"] = "synthetic"
        st.session_state["invert_az"] = False
        st.session_state["device_class"] = "extreme"

    if raw_frame is None:
        st.markdown(
            build_chart_guide_html(t("welcome_title", lang), t("welcome_body", lang), lang=lang),
            unsafe_allow_html=True,
        )
        q1, q2, q3 = st.columns(3)
        q1.button(
            t("welcome_quick_alpine", lang),
            type="primary",
            use_container_width=True,
            on_click=_quick_load_field,
            args=("Alpine R2",),
        )
        q2.button(
            t("welcome_quick_lightning", lang),
            use_container_width=True,
            on_click=_quick_load_field,
            args=("Lightning R1",),
        )
        q3.button(
            t("welcome_quick_3d", lang),
            use_container_width=True,
            on_click=_quick_load_synth,
            args=("data_3d_combined_violation.csv",),
        )

        with st.expander(t("axis_guide_title", lang), expanded=True):
            guide_image = load_axis_guide_image()
            if guide_image is not None:
                st.image(str(guide_image), width="stretch")
            else:
                st.markdown(build_axis_guide_fallback_markdown(lang))
            st.caption(t("axis_guide_caption", lang))
        return

    # Resolve column mapping before rendering tabs so all 5 steps share one evaluated run
    none_label = t("col_none", lang)
    col_list = [none_label] + [str(c) for c in raw_frame.columns]
    default_map = suggest_default_mapping(list(raw_frame.columns))

    tab_titles_i18n = (
        t("tab_setup", lang),
        t("tab_overall_v2", lang),
        t("tab_details", lang),
        t("tab_charts", lang),
        t("tab_passport_v2", lang),
    )
    tab_setup, tab_overall, tab_details, tab_charts, tab_passport = st.tabs(tab_titles_i18n)

    with tab_setup:
        st.markdown(
            build_chart_guide_html(t("setup_guide_title", lang), t("setup_guide_body", lang), lang=lang),
            unsafe_allow_html=True,
        )
        if raw_frame.attrs.get("headerless_detected"):
            st.info(t("headerless_notice", lang, rows=len(raw_frame)))

        st.subheader(t("col_mapping_header", lang))
        st.caption(t("col_mapping_caption", lang))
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

        with st.expander(t("axis_guide_title", lang), expanded=False):
            guide_image = load_axis_guide_image()
            if guide_image is not None:
                st.image(str(guide_image), width="stretch")
            else:
                st.markdown(build_axis_guide_fallback_markdown(lang))
            st.caption(t("axis_guide_caption", lang))

        st.dataframe(
            filtered.head(12), width="stretch", height=240, hide_index=True
        )
        st.caption(t("preview_caption", lang))
        st.markdown(build_next_step_html(t("next_to_step_2", lang), lang), unsafe_allow_html=True)

    with tab_overall:
        st.markdown(
            build_overall_cards_html(results, active_source_name, device_class, lang=lang),
            unsafe_allow_html=True,
        )
        st.markdown(
            build_chart_guide_html(
                t("overall_guide_title", lang),
                t("overall_guide_body", lang),
                legend_items=[
                    ("#15803d", t("status_pass", lang)),
                    ("#b71c1c", t("status_fail", lang)),
                    ("#6a1b9a", "RB-1 / RB-2 / RB-3 / RB-4"),
                ],
                lang=lang,
            ),
            unsafe_allow_html=True,
        )
        st.markdown(build_next_step_html(t("next_to_step_3", lang), lang), unsafe_allow_html=True)

    with tab_details:
        st.markdown(
            build_chart_guide_html(t("details_intro_title", lang), t("details_intro_body", lang), lang=lang),
            unsafe_allow_html=True,
        )

        # 1. Jerk per-axis breakdown
        st.subheader(t("details_jerk_title", lang))
        st.caption(t("details_jerk_what", lang))
        per_j = jerk_verdict["per_axis"]
        limit_val = float(jerk_verdict["active_limit_g_per_s"])
        jerk_rows = []
        for ax_key in ACCELERATION_COLUMNS:
            v = per_j[ax_key]
            jerk_rows.append(
                {
                    t("tbl_col_axis", lang): ax_key,
                    t("tbl_col_peak_jerk", lang): round(float(v["max_jerk_g_per_s"]), 2),
                    t("tbl_col_limit", lang): limit_val,
                    t("tbl_col_status", lang): t("status_pass" if v["compliant"] else "status_fail", lang),
                }
            )
        st.dataframe(pd.DataFrame(jerk_rows), width="stretch", hide_index=True)

        # 2. Dose & Recovery breakdown
        st.subheader(t("details_dose_title", lang))
        st.caption(t("details_dose_what", lang))
        d1, d2, d3 = st.columns(3)
        d1.metric("Dose (g·s)", f"{dose['total_dose_g_s']:.1f} / {dose['tolerance_g_s']:.0f}")
        d2.metric("Impulses (az)", f"{dose['impulse_count']}")
        d3.metric(
            "Recovery (≤ 2.0 g)",
            t("status_ok" if dose["recovery_compliant"] else "status_violated", lang),
        )

        # 3. 3D Combined & Traceable Intervals
        st.subheader(t("details_3d_title", lang))
        st.caption(t("details_3d_what", lang))

        st.markdown(f"**{t('details_violations_header', lang)}**")
        viol_rows = []
        for iv in jerk_verdict["violation_intervals"]:
            viol_rows.append(
                {
                    t("tbl_col_clause", lang): f"§B.5 ({iv.get('axis', jerk_verdict['axis'])})",
                    t("tbl_col_start", lang): round(float(iv["start_s"]), 2),
                    t("tbl_col_end", lang): round(float(iv["end_s"]), 2),
                    t("tbl_col_duration", lang): round(float(iv["end_s"] - iv["start_s"]), 3),
                    t("tbl_col_peak_val", lang): f"{iv['peak_jerk_g_per_s']:.2f} g/s",
                }
            )
        for iv in combined["triaxial_violations"]:
            viol_rows.append(
                {
                    t("tbl_col_clause", lang): "§B.6 (3D)",
                    t("tbl_col_start", lang): round(float(iv["start_s"]), 2),
                    t("tbl_col_end", lang): round(float(iv["end_s"]), 2),
                    t("tbl_col_duration", lang): round(float(iv["duration_s"]), 3),
                    t("tbl_col_peak_val", lang): f"R_3D = {iv['peak_ratio']:.3f}",
                }
            )
        if viol_rows:
            st.dataframe(pd.DataFrame(viol_rows), width="stretch", hide_index=True)
        else:
            st.success(t("details_no_violations", lang))

        st.markdown(f"**{t('details_exempt_header', lang)}**")
        excl_rows = [
            {
                t("tbl_col_clause", lang): "§B.16 (< 0.2 s)",
                t("tbl_col_start", lang): round(float(iv["start_s"]), 2),
                t("tbl_col_end", lang): round(float(iv["end_s"]), 2),
                t("tbl_col_duration", lang): round(float(iv["duration_s"]), 3),
                t("tbl_col_peak_val", lang): f"R_3D = {iv['peak_ratio']:.3f}",
            }
            for iv in combined["excluded_transients"]
        ]
        if excl_rows:
            st.dataframe(pd.DataFrame(excl_rows), width="stretch", hide_index=True)
        else:
            st.caption(t("details_no_exempt", lang))

        st.markdown(build_next_step_html(t("next_to_step_4", lang), lang), unsafe_allow_html=True)

    with tab_charts:
        # 4A. Filtered 3-axis time-series
        st.subheader(t("ts_section_title", lang))
        st.markdown(
            build_chart_guide_html(
                t("guide_how_to_read", lang),
                t("ts_guide_body", lang),
                legend_items=[
                    ("#1f77b4", "ax"),
                    ("#2ca02c", "ay"),
                    ("#9467bd", "az"),
                    ("#64748b", t("legend_safe_zone", lang)),
                    ("#d62728", t("legend_violation_zone", lang)),
                ],
                lang=lang,
            ),
            unsafe_allow_html=True,
        )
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

        st.divider()

        # 4B. 3D Combined Acceleration Ellipsoid with dedicated plain-language guide & summary bar
        st.subheader(t("ellipsoid_section_title", lang))
        st.markdown(
            build_chart_guide_html(
                t("ellipsoid_guide_title", lang),
                t("ellipsoid_guide_body", lang),
                legend_items=[
                    ("#2563eb", t("ellipsoid_envelope", lang)),
                    ("#16a34a", t("ellipsoid_inside", lang)),
                    ("#dc2626", t("ellipsoid_outside", lang)),
                ],
                lang=lang,
            ),
            unsafe_allow_html=True,
        )
        st.markdown(
            build_ellipsoid_summary_html(filtered, combined, lang=lang),
            unsafe_allow_html=True,
        )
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

        st.divider()

        # 4C. Companion 2D Pairwise Projections (XY / XZ / YZ)
        st.subheader(t("proj2d_section_title", lang))
        st.markdown(
            build_chart_guide_html(
                t("guide_how_to_read", lang),
                t("proj2d_guide_body", lang),
                legend_items=[
                    ("#2563eb", t("proj2d_circle_label", lang)),
                    ("#16a34a", t("proj2d_safe_label", lang)),
                    ("#dc2626", t("proj2d_viol_label", lang)),
                ],
                lang=lang,
            ),
            unsafe_allow_html=True,
        )
        st.plotly_chart(
            plot_2d_projections(filtered, combined, lang=lang),
            width="stretch",
        )
        st.markdown(build_next_step_html(t("next_to_step_5", lang), lang), unsafe_allow_html=True)

    with tab_passport:
        st.markdown(
            build_chart_guide_html(t("passport_guide_title", lang), t("passport_guide_body", lang), lang=lang),
            unsafe_allow_html=True,
        )
        col_rb, col_rest = st.columns([0.95, 1.05])
        with col_rb:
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
                use_container_width=True,
            )
            dl2.download_button(
                t("btn_download_text", lang),
                data=text_report.encode("utf-8"),
                file_name=f"{stem}_{lang}.txt",
                mime="text/plain",
                use_container_width=True,
            )

        with col_rest:
            active_rules = [r for r in assessment.restraints if r["met"]]
            st.markdown(
                t(
                    "restraints_header",
                    lang,
                    active=len(active_rules),
                    total=len(assessment.restraints),
                )
            )
            st.markdown(
                build_restraint_checklist_html(assessment.restraints, lang=lang),
                unsafe_allow_html=True,
            )
            if not active_rules:
                st.caption(t("restraints_none", lang))


if __name__ == "__main__":
    render_dashboard()
