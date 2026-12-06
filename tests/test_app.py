"""Unit tests for pure helpers in app.py (project convention 7)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import (  # noqa: E402
    build_column_mapping,
    detect_delimiter,
    load_uploaded_file,
    suggest_default_mapping,
)


def test_detect_delimiter_comma():
    assert detect_delimiter("t,ax,ay,az\n0,1,2,3\n1,4,5,6\n") == ","


def test_detect_delimiter_semicolon():
    assert detect_delimiter("t;ax;ay;az\n0;1;2;3\n1;4;5;6\n") == ";"


def test_detect_delimiter_tab():
    assert detect_delimiter("t\tax\tay\taz\n0\t1\t2\t3\n") == "\t"


def test_detect_delimiter_whitespace():
    assert detect_delimiter("t ax ay az\n0 1 2 3\n1 4 5 6\n") == r"\s+"


def test_build_column_mapping_direct():
    mapping = build_column_mapping({"time": "t", "ax": "acc_x",
                                    "ay": "acc_y", "az": "acc_z"})
    assert mapping == {"time": "t", "ax": "acc_x", "ay": "acc_y", "az": "acc_z"}


def test_build_column_mapping_rejects_unassigned():
    with pytest.raises(ValueError, match="incomplete"):
        build_column_mapping({"time": "t", "ax": "", "ay": "y", "az": "z"})


def test_axis_inversion_through_pipeline():
    from src.preprocessing import standardize_signal_frame

    frame = pd.DataFrame({
        "time": [0.0, 0.01, 0.02],
        "ax": [1.0, -1.0, 0.5],
        "ay": [2.0, 2.0, 2.0],
        "az": [0.0, 0.0, 0.0],
    })
    out, meta = standardize_signal_frame(
        frame,
        {"time": "time", "ax": "ax", "ay": "ay", "az": "az"},
        axis_inversions={"ax": True, "ay": False, "az": False},
    )
    assert np.allclose(out["ax"], [-1.0, 1.0, -0.5])
    assert np.allclose(out["ay"], [2.0, 2.0, 2.0])
    assert meta["axis_inversions"]["ax"] is True


def test_load_uploaded_file_csv(tmp_path):
    import io

    path = tmp_path / "sample.csv"
    path.write_text("time,ax,ay,az\n0,1,2,3\n0.002,4,5,6\n")
    buffer = io.BytesIO(path.read_bytes())
    frame = load_uploaded_file(buffer, "sample.csv")
    assert list(frame.columns) == ["time", "ax", "ay", "az"]
    assert len(frame) == 2


def test_load_uploaded_file_semicolon_txt(tmp_path):
    import io

    path = tmp_path / "sample.txt"
    path.write_text("time;ax;ay;az\n0;1;2;3\n0.002;4;5;6\n")
    buffer = io.BytesIO(path.read_bytes())
    frame = load_uploaded_file(buffer, "sample.txt")
    assert list(frame.columns) == ["time", "ax", "ay", "az"]


# --- Task 4.2: plotly charts (structure + performance, no browser) ---------------



from src.datasets import build_all_datasets  # noqa: E402

from src.iso17929_engine import (  # noqa: E402

    calculate_jerk_rate,
    evaluate_3d_combined_inequality,
    evaluate_jerk_compliance,
)
from src.preprocessing import apply_butterworth_lowpass  # noqa: E402
from app import plot_3d_ellipsoid, plot_time_series  # noqa: E402



FS = 500.0
CANONICAL = {"time": "time", "ax": "ax", "ay": "ay", "az": "az"}



@pytest.fixture(scope="module")

def jerk_dataset_results():

    build_all_datasets()

    filtered = apply_butterworth_lowpass(
        pd.read_csv("data/data_jerk_violation.csv"), CANONICAL, FS
    )
    jerk = evaluate_jerk_compliance(
        calculate_jerk_rate(filtered, FS), axis="az", device_class="extreme"
    )
    combined = evaluate_3d_combined_inequality(filtered)
    combined["_adm_x"] = np.full(len(filtered), 5.0)
    combined["_adm_y"] = np.full(len(filtered), 2.0)
    combined["_adm_z"] = np.full(len(filtered), 6.0)
    return filtered, jerk, combined





def test_time_series_structure(jerk_dataset_results):

    filtered, jerk_verdict, combined = jerk_dataset_results

    fig = plot_time_series(filtered, jerk_verdict, combined)

    scatter_traces = [t for t in fig.data if t.type in ("scatter", "scattergl")]
    assert len(scatter_traces) == 4  # ax, ay, az + violation peak markers

    markers = [t for t in fig.data if t.name == "Violations (§B.5 / §B.6)"]
    assert len(markers) == 1

    assert list(fig.layout.shapes) == []  # no full-height shapes anymore

def test_time_series_violation_peak_markers_on_jerk_dataset(jerk_dataset_results):

    import numpy as np

    filtered, jerk_verdict, combined = jerk_dataset_results

    fig = plot_time_series(filtered, jerk_verdict, combined)

    markers = [t for t in fig.data if t.name == "Violations (§B.5 / §B.6)"]
    assert len(markers) == 1
    marker_trace = markers[0]

    intervals = (
        jerk_verdict["violation_intervals"] + combined["triaxial_violations"]
    )
    assert len(marker_trace.x) == len(intervals)
    assert len(intervals) >= 2  # rise + fall jerk violations on this dataset

    az = filtered["az"].to_numpy(dtype=float)
    times = filtered["time"].to_numpy(dtype=float)
    for peak_x, peak_y, hover in zip(
        marker_trace.x, marker_trace.y, marker_trace.text
    ):
        inside = any(
            interval["start_s"] <= peak_x <= interval["end_s"]
            for interval in intervals
        )
        assert inside, f"marker at {peak_x} outside every violation interval"
        idx = int(np.argmin(np.abs(times - peak_x)))
        assert peak_y == pytest.approx(az[idx])  # sits exactly on the az curve
        assert "B.5" in hover





def test_3d_scatter_color_split(jerk_dataset_results):

    filtered, _, combined = jerk_dataset_results

    fig = plot_3d_ellipsoid(filtered, combined)

    scatters = [t for t in fig.data if t.type == "scatter3d"]

    assert len(scatters) == 2  # inside (safe) + outside (violation)

    assert scatters[0].name == "inside (safe)"

    assert scatters[1].name == "outside (violation)"

    mesh = [t for t in fig.data if t.type == "mesh3d"]

    assert len(mesh) == 1  # envelope surface





def test_3d_no_violation_points_on_safe_data():

    build_all_datasets()

    filtered = apply_butterworth_lowpass(
        pd.read_csv("data/data_safe_family.csv"), CANONICAL, FS

    )
    combined = evaluate_3d_combined_inequality(filtered)

    combined["_adm_x"] = np.full(len(filtered), 5.0)
    combined["_adm_y"] = np.full(len(filtered), 2.0)
    combined["_adm_z"] = np.full(len(filtered), 6.0)

    fig = plot_3d_ellipsoid(filtered, combined)

    inside, outside = fig.data[0], fig.data[1]

    assert len(inside.x) > 0
    assert len(outside.x) == 0  # safe dataset: nothing outside the envelope





def test_chart_render_time_under_one_second(jerk_dataset_results):

    import time

    filtered, jerk_verdict, combined = jerk_dataset_results

    start = time.perf_counter()
    plot_time_series(filtered, jerk_verdict, combined)
    plot_3d_ellipsoid(filtered, combined)

    elapsed = time.perf_counter() - start
    assert elapsed < 1.0, f"chart generation took {elapsed:.3f} s"


# --- Task 4.3: risk passport panel (badges + table) ------------------------------



from src.config import RB_BADGE_COLORS  # noqa: E402
from app import build_compliance_banner_html, build_per_axis_table, build_risk_badge_html  # noqa: E402



def test_risk_badge_html_contains_level_color_and_extremity():

    html = build_risk_badge_html("RB-1", "high", RB_BADGE_COLORS["RB-1"])

    assert "RB-1" in html and "extremity" in html

    assert RB_BADGE_COLORS["RB-1"] in html

    # red (FAIL color #b71c1c) must NOT appear in the classification badge

    assert "#b71c1c" not in html





def test_risk_badge_palette_distinct_from_fail_red():

    for level, color in RB_BADGE_COLORS.items():
        html = build_risk_badge_html(level, "x", color)
        assert color in html
        assert "#b71c1c" not in html  # FAIL-only color





def test_compliance_banner_pass_and_fail_variants():

    ok = build_compliance_banner_html(True)

    fail = build_compliance_banner_html(False)

    assert "PASS" in ok and "Compliant with ISO 17929" in ok

    assert "NON-COMPLIANT" in fail

    assert "#2e7d32" in ok and "#b71c1c" in fail  # green vs red





def test_per_axis_table_rows_and_fallback_color():
    table = build_per_axis_table({"+az": "RB-2", "ax": None, "-az": "RB-3"})
    assert list(table.columns) == ["Axis / Polarity", "Risk Level", "color"]
    assert len(table) == 3
    rb2_row = table[table["Axis / Polarity"] == "+az"].iloc[0]
    assert rb2_row["color"] == RB_BADGE_COLORS["RB-2"]
    none_row = table[table["Axis / Polarity"] == "ax"].iloc[0]
    assert none_row["Risk Level"] == "not evaluated"
    assert none_row["color"] == "#9e9e9e"  # gray fallback


# --- Task 4.4: export report builders --------------------------------------------



import json as _json  # noqa: E402

from app import build_report, build_text_report, report_file_stem  # noqa: E402





@pytest.fixture(scope="module")

def safe_results():

    build_all_datasets()

    raw = pd.read_csv("data/data_safe_family.csv")

    from app import CANONICAL, run_evaluation_pipeline

    return run_evaluation_pipeline(

        raw, CANONICAL, 500.0, None,

        {"ax": False, "ay": False, "az": False}, "family",

    )





def test_report_structure_required_keys(safe_results):

    report = build_report(safe_results)

    for key in ("report_type", "generated_at", "standard", "signal",
                "verdicts", "risk", "restraints"):

        assert key in report

    assert report["report_type"] == "ridesafe_bio_assessment"

    for key in ("jerk_b5", "dose_b15", "combined_b6"):

        assert key in report["verdicts"]

    assert report["risk"]["clause"] == "ISO 17929 Table B.1"





def test_report_is_json_serializable(safe_results):

    payload = _json.dumps(build_report(safe_results), ensure_ascii=False)

    assert "ridesafe_bio_assessment" in payload





def test_report_determinism_excluding_timestamp(safe_results):

    a = build_report(safe_results)

    b = build_report(safe_results)

    a.pop("generated_at"), b.pop("generated_at")

    assert a == b





def test_report_field_values_match_engine(safe_results):
    report = build_report(safe_results)
    assert report["risk"]["overall_rb"] == report["risk"]["acceleration_rb"]
    assert (
        report["verdicts"]["jerk_b5"]["compliant"]
        == safe_results["jerk_verdict"]["compliant"]
    )
    assert (
        report["verdicts"]["dose_b15"]["impulse_count"]
        == len(safe_results["impulses"])
    )





def test_text_report_contains_verdict_and_rb(safe_results):

    text = build_text_report(safe_results, source_name="data_safe_family.csv")

    assert "Inspection Report" in text

    assert "PASS — COMPLIANT" in text or "NON-COMPLIANT" in text

    assert "RB-" in text

    assert "Violation Traceability" in text





def test_text_report_flags_failure_on_violating_dataset():

    build_all_datasets()

    raw = pd.read_csv("data/data_jerk_violation.csv")

    from app import CANONICAL, run_evaluation_pipeline

    results = run_evaluation_pipeline(

        raw, CANONICAL, 500.0, None,

        {"ax": False, "ay": False, "az": False}, "extreme",

    )

    text = build_text_report(results, source_name="data_jerk_violation.csv")

    assert "NON-COMPLIANT" in text

    assert "FAIL] Jerk §B.5" in text





def test_report_file_stem_format():

    import re

    assert re.fullmatch(r"ridesafe_report_\d{8}_\d{4}", report_file_stem())

def test_pipeline_surfaces_hard_braking_lap_bar():
    """Hard braking (ax impulses <= -2 g) must surface as a -ax polarity peak
    and activate the B.26 lap-bar restraint through the dashboard pipeline."""
    build_all_datasets()
    from src.synthetic_gen import generate_trapezoid_pulse
    raw = generate_trapezoid_pulse(
        FS, 6.0, plateau_amplitude=2.5, ramp_rate_g_per_s=5.0,
        start_time=1.0, hold_time=1.5, axis="ax",
    )
    raw["ax"] = -raw["ax"]
    from app import CANONICAL, run_evaluation_pipeline
    results = run_evaluation_pipeline(
        raw, CANONICAL, 500.0, None,
        {"ax": False, "ay": False, "az": False}, "general",
    )
    assert results["peaks"]["-ax"] >= 2.0
    assert results["peaks"]["+ax"] == 0.0
    lap = next(r for r in results["assessment"].restraints
               if r["condition"] == "-ax >= 2")
    assert lap["met"] is True

def test_dashboard_tab_structure():
    from app import TAB_TITLES

    assert TAB_TITLES == (
        "1. Data & Setup",
        "2. Overall Verdict",
        "3. Criterion Details",
        "4. Charts & 3D Ellipsoid",
        "5. Restraints & Passport",
    )


def test_v2_ui_helpers_cards_summary_2d_and_css(safe_results):
    from app import (
        build_ellipsoid_summary_html,
        build_header_html,
        build_overall_cards_html,
        plot_2d_projections,
    )
    from src.i18n import get_app_css, t

    for code in ("en", "fa"):
        hdr = build_header_html(code)
        assert "rs-version-chip" not in hdr
        assert "2.0" not in hdr
        assert "2.0" not in t("sidebar_version_note", code)

    cards_en = build_overall_cards_html(safe_results, "data_safe_family.csv", "family", lang="en")
    assert "rs-card-grid" in cards_en
    assert "§B.5" in cards_en
    assert "§B.15" in cards_en
    assert "§B.6" in cards_en
    assert "Table B.1" in cards_en
    assert "MCU hardware counter" in cards_en
    assert "data_safe_family.csv" in cards_en

    cards_fa = build_overall_cards_html(safe_results, "Alpine R2", "extreme", lang="fa")
    assert "شمارنده سخت‌افزار" in cards_fa
    assert "Alpine R2" in cards_fa

    summary = build_ellipsoid_summary_html(safe_results["filtered"], safe_results["combined"], lang="en")
    assert "Peak R_3D" in summary
    assert "Samples Outside" in summary

    fig2d = plot_2d_projections(safe_results["filtered"], safe_results["combined"], lang="en")
    assert len(fig2d.data) == 9  # 3 planes x (unit circle + inside + outside)

    css_en = get_app_css("en")
    css_fa = get_app_css("fa")
    assert "grid-template-columns: repeat(4" in css_en
    assert "grid-template-columns: repeat(2" in css_en  # 2x2 mobile cards
    assert "direction: rtl" in css_fa


# --- Phase 2 regression & bilingual i18n tests (M1-M5, m3, m4, i18n) -------------


def test_m1_tab_passport_block_present_and_m4_no_duplicate_exposure():
    src = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
    assert "with tab_passport:" in src
    assert "_exposure(" not in src
    assert "lookup_adm(" not in src


def test_m2_headerless_field_imu_detected_and_mapped():
    import io

    sample = (
        "16:06:01.213 12533899,0.108,0.029,-1.024,-0.43,0.37\n"
        "16:06:01.224 12533909,0.109,0.028,-1.025,-0.43,0.43\n"
    ).encode("utf-8")
    df = load_uploaded_file(io.BytesIO(sample), "serial_test.txt")
    assert len(df) == 2
    assert df.attrs.get("headerless_detected") is True
    mapping = suggest_default_mapping(list(df.columns))
    assert mapping["time"] == "col_0 (time)"
    assert mapping["ax"] == "col_1 (ax)"
    assert mapping["ay"] == "col_2 (ay)"
    assert mapping["az"] == "col_3 (az)"


def test_m3_empty_upload_raises_clear_error():
    import io

    with pytest.raises(ValueError, match="empty"):
        load_uploaded_file(io.BytesIO(b"   \n"), "empty.csv")


def test_m4_speed_metadata_raises_rb_through_pipeline():
    build_all_datasets()
    raw = pd.read_csv("data/data_safe_family.csv")
    from app import CANONICAL, run_evaluation_pipeline

    res_no_spd = run_evaluation_pipeline(
        raw, CANONICAL, None, None, {"ax": False, "ay": False, "az": False}, "family"
    )
    assert res_no_spd["assessment"].overall_rb == "RB-4"

    res_fast = run_evaluation_pipeline(
        raw, CANONICAL, None, None, {"ax": False, "ay": False, "az": False}, "family",
        speed_mps=25.0,
    )
    assert res_fast["assessment"].acceleration_rb == "RB-4"
    assert res_fast["assessment"].overall_rb == "RB-1"


def test_i18n_en_fa_key_parity_and_bilingual_reports(safe_results):
    from src.i18n import TRANSLATIONS, get_rtl_css, t

    assert set(TRANSLATIONS["en"].keys()) == set(TRANSLATIONS["fa"].keys())
    assert t("time_base_fixed", "fa") == "شمارنده سخت‌افزار (زمان نمونه‌برداری سنسور)"
    assert "wall_clock" not in (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
    assert "wall_clock" not in (Path(__file__).resolve().parents[1] / "src" / "preprocessing.py").read_text(encoding="utf-8")
    assert "direction: rtl" in get_rtl_css()
    assert "Vazirmatn" in get_rtl_css()
    rtl_css = get_rtl_css()
    assert "@media (max-width: 768px)" in rtl_css
    assert "@media (min-width: 769px)" in rtl_css
    assert 'data-collapsed="true"' in rtl_css
    assert 'data-testid="stSidebarUserContent"' in rtl_css
    assert 'data-testid="stHeadingWithActionElements"' in rtl_css
    assert "text-align: right !important" in rtl_css

    rep_fa = build_report(safe_results, lang="fa")
    assert rep_fa["language"] == "fa"
    assert rep_fa["signal"]["time_base"] == "mcu_counter"
    txt_fa = build_text_report(safe_results, source_name="data_safe_family.csv", lang="fa")
    assert "گزارش بازرسی" in txt_fa
    assert "مبنای زمانی: شمارنده سخت‌افزار (زمان نمونه‌برداری سنسور)" in txt_fa
    assert "RB-4" in txt_fa
    assert "§B.5" in txt_fa
    assert "g/s" in txt_fa


def test_builtin_tochal_lightning_r1_gives_29_1_and_rb1():
    from app import build_column_mapping, load_field_dataset, run_evaluation_pipeline, suggest_default_mapping

    df = load_field_dataset("Lightning R1")
    cmap = build_column_mapping(suggest_default_mapping(list(df.columns)))
    res = run_evaluation_pipeline(
        df, cmap, None, None, {"ax": False, "ay": False, "az": True}, "extreme"
    )
    assert round(res["jerk_verdict"]["max_jerk_g_per_s"], 1) == 29.1
    assert res["assessment"].overall_rb == "RB-1"
