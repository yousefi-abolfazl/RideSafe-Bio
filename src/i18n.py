"""Centralized bilingual localization (English / Persian) for RideSafe-Bio.

UI-free pure Python module (no streamlit/plotly/matplotlib imports; ADR-3).
Numeric digits, risk codes (RB-1..RB-4), clause citations (§B.5, §B.6, §B.15,
§B.16, §B.11–§B.28), and engineering units (g, g/s, g·s, Hz, m/s) stay in
Latin script across both languages.
"""

from __future__ import annotations

SUPPORTED_LANGUAGES = ("en", "fa")

LANGUAGE_LABELS = {
    "en": "English",
    "fa": "فارسی",
}

TRANSLATIONS: dict[str, dict[str, str]] = {
    "en": {
        "app_title": "🎡 RideSafe-Bio — Acceleration Safety Assessment",
        "app_subtitle": "ISO/CD 17929:2026 biomechanical evaluation — ISO 17842-1 prevails",
        "sidebar_language": "Language / زبان",
        "sidebar_data_source": "Data Source",
        "sidebar_input": "Input",
        "source_synthetic": "Synthetic datasets",
        "source_field": "Field datasets (Tochal)",
        "source_upload": "Upload file",
        "edge_case_dataset": "Edge-case dataset",
        "field_dataset_label": "Tochal field run",
        "btn_generate_load": "Generate & Load",
        "btn_load_field": "Load Field Run",
        "loaded_caption": "Loaded: {name}",
        "loaded_rows_caption": "Loaded: {name} ({rows:,} rows)",
        "uploader_label": "CSV / TXT",
        "sidebar_signal_settings": "Signal Settings",
        "expander_calibration": "⚙️ Sensor Calibration & Preprocessing",
        "input_unit_label": "Input acceleration unit",
        "unit_g": "g (standard gravity)",
        "unit_ms2": "m/s² (auto-convert ÷ 9.80665)",
        "invert_ax": "Invert ax",
        "invert_ay": "Invert ay",
        "invert_az": "Invert az",
        "sampling_rate_label": "Sampling rate",
        "fs_auto": "Auto (from time)",
        "fs_manual": "Manual",
        "fs_manual_input": "fs (Hz)",
        "time_base_fixed": "MCU hardware counter (sensor sampling time)",
        "device_class_label": "Device class",
        "device_class_help": "Jerk limit: family 7 / general 10 / extreme 15 g/s (§B.5)",
        "device_class_family": "family (≤ 7 g/s)",
        "device_class_general": "general (≤ 10 g/s)",
        "device_class_extreme": "extreme (≤ 15 g/s)",
        "speed_label": "Max ride speed (m/s, optional)",
        "speed_help": "Optional kinematic speed for ISO 17929 Table B.1 (leave 0 if unknown).",
        "axis_guide_title": "🧭 Axis guide",
        "axis_guide_caption": (
            "Sensor is seat-mounted near the rider torso/heart. "
            "If the sensor is mounted reversed, use the Invert checkboxes "
            "in the sidebar — arrow meanings stay the same, "
            "only the signal sign flips."
        ),
        "axis_guide_fallback_1": "+X | Forward | pressed into backrest",
        "axis_guide_fallback_2": "-X | Rearward / Braking | thrown forward vs restraint",
        "axis_guide_fallback_3": "±Y (+Y / -Y) | Right / Left (symmetric) | pressed sideways",
        "axis_guide_fallback_4": "+Z | Up | pressed into seat (heavier)",
        "axis_guide_fallback_5": "-Z | Down | airtime / lift-off risk",
        "load_prompt": "Load a dataset or upload a signal file from the sidebar to begin.",
        "tab_overview": "📁 Data Overview",
        "tab_overall": "🚦 Overall Safety Check",
        "tab_signal": "📈 Signal & Kinematics",
        "tab_passport": "🧬 3D Biomechanics & Passport",
        "col_mapping_header": "Column Mapping",
        "col_mapping_caption": "Map the uploaded logger columns onto the canonical axes.",
        "col_none": "(none)",
        "headerless_notice": (
            "Headerless IMU logger file detected ({rows:,} rows). "
            "Automatic column names were assigned."
        ),
        "gravity_ms2_warning": (
            "⚠️ Possible unit mismatch: median |az| = {med_az:.2f} (vector norm ≈ {norm:.2f}). "
            "If your sensor logs in m/s² instead of g, select 'm/s²' under Sensor Calibration."
        ),
        "gap_split_warning": (
            "⚠️ Recording gap detected (max gap {max_gap:.1f} s; {n_seg} segments). "
            "Automatically selected the main continuous ride segment ({dur:.1f} s, {rows:,} samples)."
        ),
        "signal_ready": (
            "Signal ready — {n:,} samples @ {fs:.1f} Hz · unit g · "
            "time basis: {time_base} · inverted: {inverted}"
        ),
        "none_word": "none",
        "metric_samples": "Samples",
        "metric_fs": "Sampling rate",
        "metric_duration": "Ride duration",
        "metric_device_class": "Device class",
        "sensor_alignment_info": (
            "🧭 Sensor alignment — mapped columns: {mapped} · inverted: {inverted} · "
            "time basis: {time_base}"
        ),
        "preview_caption": "First 12 rows of the filtered signal (time, ax, ay, az).",
        "jerk_banner_pass": (
            "🧪 **Jerk §B.5 — PASS** · worst axis {axis} ({max_jerk:.2f} g/s) · "
            "ax: {jx:.2f}, ay: {jy:.2f}, az: {jz:.2f} g/s · limit {limit} g/s ({device_class})"
        ),
        "jerk_banner_fail": (
            "🧪 **Jerk §B.5 — FAIL** · worst axis {axis} ({max_jerk:.2f} g/s) · "
            "ax: {jx:.2f}, ay: {jy:.2f}, az: {jz:.2f} g/s · limit {limit} g/s ({device_class})"
        ),
        "dose_banner": (
            "⚡ **Cumulative dose & recovery §B.15 — {status}** · dose "
            "{dose:.0f} / {tol:.0f} g·s · recovery {rec_status}"
        ),
        "status_pass": "PASS",
        "status_fail": "FAIL",
        "status_ok": "OK",
        "status_violated": "VIOLATED",
        "ellipsoid_banner": (
            "🎯 **3D Ellipsoid §B.6 — {status}** · max R_3D = {max_r3d:.3f} · "
            "{viols} unsafe interval(s) · {excl} transient(s) < 0.2 s exempt (§B.16)"
        ),
        "rb_banner": (
            "🧬 **Biomechanical risk: {rb} ({extremity} extremity)** — "
            "physical test verification {test_status}"
        ),
        "test_required_yes": "REQUIRED (Table B.1 Note 3)",
        "test_required_no": "not required",
        "compliance_pass_html": "&#10004; PASS — Compliant with ISO 17929",
        "compliance_fail_html": "&#10006; NON-COMPLIANT — ISO 17929 criteria violated",
        "badge_extremity": "{extremity} extremity",
        "metric_peak_ax": "Peak |ax|",
        "metric_peak_ay": "Peak |ay|",
        "metric_peak_az": "Peak |az|",
        "metric_total_duration": "Total Duration",
        "ts_xaxis": "time (s)",
        "ts_yaxis": "acceleration (g)",
        "ts_violations_trace": "Violations (§B.5 / §B.6)",
        "ts_caption": (
            "Filtered signal (4-pole causal Butterworth 5 Hz, steady-state init) with "
            "violation peak markers — hover a marker for clause, time and amplitude."
        ),
        "ellipsoid_inside": "inside (safe)",
        "ellipsoid_outside": "outside (violation)",
        "ellipsoid_envelope": "§B.6 envelope (peak R_3D)",
        "ellipsoid_caption": (
            "Acceleration vector vs the §B.6 ellipsoid (green: inside, red x: outside). "
            "Reference envelope shown for active adm limits at peak R_3D = {max_r3d:.3f} "
            "(t = {t_peak:.2f} s; adm: {ax_adm:.2f}, {ay_adm:.2f}, {az_adm:.2f} g)."
        ),
        "passport_per_axis_header": "**Per-Axis Classification (Table B.1)**",
        "table_col_axis": "Axis / Polarity",
        "table_col_level": "Risk Level",
        "not_evaluated": "not evaluated",
        "restraints_header": "**Restraints — {active} of {total} active**",
        "restraints_none": "No restraint requirement triggered by these peaks.",
        "export_header": "**Export Technical Passport**",
        "btn_download_json": "📄 JSON Report",
        "btn_download_text": "📝 Summary Text",
        "parse_error_prefix": "Could not read file: {msg}",
        "config_error_prefix": "Data / configuration error: {msg}",
        "err_empty_file": "The uploaded file is empty. Please select a CSV or TXT file containing acceleration data.",
        "err_short_signal": "The signal has too few rows (at least 2 valid samples are required for analysis).",
        "err_nan_values": "Missing or non-numeric values (NaN/Inf) were found. Clean the signal file before evaluation ({detail}).",
        "err_no_positive_dt": "All timestamps are identical or non-increasing; sampling rate cannot be determined.",
        "err_incomplete_mapping": "Please assign all four columns (time, ax, ay, az) before running evaluation.",
        "err_cutoff_nyquist": "Sampling rate is too low for the standard 5 Hz filter (fs must be > 10 Hz).",
        "err_generic": "Please verify column mapping, time format, and numeric values ({detail}).",
        "extremity_high": "high",
        "extremity_medium": "medium",
        "extremity_low": "low",
        "extremity_negligible": "negligible",
        "meta_speed_applied": "Speed metadata applied to classification",
        "meta_speed_none": "Speed/Height not provided; evaluated based on biomechanical acceleration only",
        "restraint_az4": "Head backrest + waist bar + shoulder harness",
        "restraint_ax_pos3": "Rear restraint (back support)",
        "restraint_ax1": "Head support",
        "restraint_ax_neg2": "Lap bar (between thigh and pelvis)",
        "restraint_ay_dur": "Lap restraint + shoulder stop",
        "restraint_ay_passive": "Passive safety (handrail/support)",
        "report_title": "RideSafe-Bio — Acceleration Safety Inspection Report",
        "report_standard": "Standard",
        "report_source": "Source",
        "report_generated": "Generated",
        "report_time_base": "Time Basis",
        "report_segment": "Segment",
        "report_verdict": "Overall Verdict",
        "report_verdict_pass": "PASS — COMPLIANT",
        "report_verdict_fail": "NON-COMPLIANT",
        "report_risk_level": "Risk Level",
        "report_criteria": "Evaluation Criteria:",
        "report_jerk_line": (
            "  [{status}] Jerk §B.5 — worst {axis} {max_j:.2f} g/s "
            "(ax={jx:.2f}, ay={jy:.2f}, az={jz:.2f}; limit {limit} g/s, {dclass})"
        ),
        "report_dose_line": (
            "  [{status}] Dose §B.15 — {dose:.0f}/{tol:.0f} g·s, "
            "recovery {rec_status}, {count} impulses"
        ),
        "report_3d_line": (
            "  [{status}] 3D Combined §B.6 — max R_3D {max_r3d:.3f} "
            "({viols} unsafe, {excl} exempt < 0.2 s per §B.16)"
        ),
        "report_restraints_header": "Active Restraint Requirements:",
        "report_trace_header": "Violation Traceability:",
        "report_none": "  (none)",
        "report_footer": "RideSafe-Bio — auto-generated; ISO 17842-1 prevails.",
        "source_uploaded_default": "uploaded signal",
        # --- v2.0.0 UI redesign strings (EN) ---
        "app_brand": "RideSafe-Bio",
        "app_tagline": "Biomechanical acceleration safety assessment for amusement rides under ISO/CD 17929:2026 (ISO 17842-1 prevails).",
        "version_badge": "v{version}",
        "step_1_short": "1. Data & Setup",
        "step_2_short": "2. Overall Verdict",
        "step_3_short": "3. Criterion Details",
        "step_4_short": "4. Charts & 3D Ellipsoid",
        "step_5_short": "5. Restraints & Passport",
        "tab_setup": "1. Data & Setup",
        "tab_overall_v2": "2. Overall Verdict",
        "tab_details": "3. Criterion Details",
        "tab_charts": "4. Charts & 3D Ellipsoid",
        "tab_passport_v2": "5. Restraints & Passport",
        "stepper_label": "Inspection workflow",
        "welcome_title": "Start a ride safety inspection",
        "welcome_body": (
            "Choose a built-in Tochal field recording, a synthetic verification scenario, "
            "or upload your own IMU log (CSV/TXT) from the sidebar — or load a sample run below."
        ),
        "welcome_quick_alpine": "Load Alpine Coaster — Run 2 (Field)",
        "welcome_quick_lightning": "Load Lightning Ride — Run 1 (Field)",
        "welcome_quick_3d": "Load 3D Ellipsoid Violation (Synthetic)",
        "next_step_prefix": "Next step:",
        "next_to_step_2": "Open tab 2 (Overall Verdict) to see the 4-criterion safety dashboard and final compliance ruling.",
        "next_to_step_3": "Open tab 3 (Criterion Details) to inspect per-axis jerk values, dose recovery, and traceable violation timestamps.",
        "next_to_step_4": "Open tab 4 (Charts & 3D Ellipsoid) to explore the filtered time-series, 3D triaxial boundary, and 2D plane slices.",
        "next_to_step_5": "Open tab 5 (Restraints & Passport) to review mandatory seat restraints and export the inspection dossier.",
        "card_jerk_title": "Jerk Rate",
        "card_jerk_clause": "§B.5",
        "card_jerk_line1": "Peak: {max_jerk:.2f} g/s ({axis})",
        "card_jerk_line2": "Limit: ≤ {limit:.1f} g/s ({dclass})",
        "card_dose_title": "Dose & Recovery",
        "card_dose_clause": "§B.15",
        "card_dose_line1": "Dose: {dose:.0f} / {tol:.0f} g·s",
        "card_dose_line2": "Recovery (≤ 2 g): {rec_status}",
        "card_ellipsoid_title": "3D Ellipsoid",
        "card_ellipsoid_clause": "§B.6",
        "card_ellipsoid_line1": "Peak R_3D: {max_r3d:.3f} (limit ≤ 1.0)",
        "card_ellipsoid_line2": "{viols} unsafe · {excl} exempt (<0.2 s)",
        "card_rb_title": "Biomechanical Risk",
        "card_rb_clause": "Table B.1",
        "card_rb_line1": "Severity: {extremity} extremity",
        "card_rb_line2": "Physical test: {test_status}",
        "pill_pass_short": "PASS",
        "pill_fail_short": "FAIL",
        "guide_how_to_read": "What is this & what should I look for?",
        "verdict_meta_run": "Run: {source}",
        "verdict_meta_class": "Class: {dclass}",
        "verdict_meta_timebase": "Time base: {time_base}",
        "overall_guide_title": "How to read the Overall Safety Check",
        "overall_guide_body": (
            "A ride passes ISO 17929 only when all three compliance criteria (Jerk §B.5, Dose & Recovery §B.15, "
            "and 3D Ellipsoid §B.6) pass. Biomechanical Risk (RB-1 to RB-4) classifies intensity and testing duty — "
            "an RB-1 or RB-2 tier is not a failure by itself."
        ),
        "details_intro_title": "Criterion-by-Criterion Breakdown",
        "details_intro_body": (
            "Inspect exact measured peaks against each ISO 17929 threshold and trace the exact timestamps "
            "of any safety violation or Clause B.16 short transient exemption."
        ),
        "details_jerk_title": "1. Acceleration Onset Rate — Jerk (§B.5)",
        "details_jerk_what": (
            "What this checks: how abruptly acceleration changes (da/dt). Steep spikes outpace neck and trunk "
            "muscle reflex time (100–200 ms) and raise whiplash risk. Look for any axis exceeding the active ride-class limit."
        ),
        "details_dose_title": "2. Cumulative Exposure Dose & Physiological Recovery (§B.15)",
        "details_dose_what": (
            "What this checks: total vertical acceleration area (dose) across the ride versus the 11,129 g·s tolerance "
            "benchmark, plus whether repeated ≥ 5 g impulses drop back to ≤ 2.0 g between peaks for blood-pressure recovery."
        ),
        "details_3d_title": "3. Simultaneous 3-Axis Loading & Short-Shock Exemption (§B.6 / §B.16)",
        "details_3d_what": (
            "What this checks: whether combined X, Y, and Z accelerations simultaneously cross the triaxial ellipsoid (R_3D > 1.0). "
            "Excursions lasting under 0.2 s are reported below as Clause B.16 exempt track-joint transients."
        ),
        "tbl_col_axis": "Axis",
        "tbl_col_peak_jerk": "Peak |Jerk| (g/s)",
        "tbl_col_limit": "Active Limit (g/s)",
        "tbl_col_status": "Status",
        "tbl_col_clause": "Clause",
        "tbl_col_start": "Start (s)",
        "tbl_col_end": "End (s)",
        "tbl_col_duration": "Duration (s)",
        "tbl_col_peak_val": "Peak Value",
        "details_no_violations": "No sustained safety violations recorded for this run.",
        "details_exempt_header": "Exempt Transients < 0.2 s (Clause B.16 — informational only)",
        "details_no_exempt": "No transient R_3D > 1.0 excursions below 0.2 s.",
        "details_violations_header": "Sustained Violation Intervals",
        "ts_section_title": "Filtered 3-Axis Acceleration Over Time",
        "ts_guide_body": (
            "Smoothed forward/back (ax), side-to-side (ay), and vertical (az) "
            "accelerations after the standard 5 Hz single-pass Butterworth filter. Red markers pinpoint exact peaks "
            "inside Jerk (§B.5) or 3D Ellipsoid (§B.6) violation windows; smooth curves without red markers indicate safe intervals."
        ),
        "legend_safe_zone": "Clean trace = within limits",
        "legend_violation_zone": "Red marker = violation peak (§B.5 / §B.6)",
        "ellipsoid_section_title": "3D Combined Acceleration Safety Boundary (§B.6)",
        "ellipsoid_guide_title": "How to read the 3D Ellipsoid",
        "ellipsoid_guide_body": (
            "Blue surface = ISO 17929 §B.6 allowable limit boundary; each dot = one measured 3-axis acceleration sample; "
            "green dot inside the ellipsoid = safe, red × outside = exceeds the combined triaxial limit. "
            "Drag to rotate and scroll to zoom."
        ),
        "ellipsoid_sum_peak": "Peak R_3D",
        "ellipsoid_sum_status": "§B.6 Status",
        "ellipsoid_sum_outside": "Samples Outside",
        "ellipsoid_sum_exempt": "Exempt < 0.2 s (§B.16)",
        "ellipsoid_outside_fmt": "{outside:,} / {total:,} ({pct:.2f}%)",
        "proj2d_section_title": "2D Pairwise Plane Views (XY, XZ, YZ — Simplified Comparison)",
        "proj2d_guide_body": (
            "Flat 2D projections of normalized accelerations (a / a_adm) against "
            "the blue unit circle (ISO 17842-1 pairwise limit). Notice how points can sit inside every 2D circle yet "
            "turn red × because their simultaneous 3D combination exceeds the ISO 17929 ellipsoid."
        ),
        "proj2d_circle_label": "Unit circle (R_2D = 1.0 limit)",
        "proj2d_safe_label": "Inside 3D limit (safe)",
        "proj2d_viol_label": "Outside 3D limit (R_3D > 1)",
        "passport_guide_title": "Biomechanical Risk Tier & Mandatory Seat Restraints",
        "passport_guide_body": (
            "ISO 17929 Table B.1 assigns the overall risk tier from the worst-case filtered impulse peak across all axes "
            "(and optional ride speed). Clauses B.11–B.28 then map measured peaks and cumulative lateral exposure durations "
            "to required seat restraints."
        ),
        "restraint_status_active": "REQUIRED",
        "restraint_status_inactive": "Not triggered",
        "setup_guide_title": "Signal Verification & Sensor Alignment",
        "setup_guide_body": (
            "Confirm that timestamps use the MCU hardware counter (1 ms ticks, immune to USB-serial jitter), "
            "verify unit scale (g vs. m/s²) and seat mounting polarity using the axis diagram below, then proceed to Step 2."
        ),
        "sidebar_version_note": "RideSafe-Bio {version} · ISO/CD 17929",
    },
    "fa": {
        "app_title": "🎡 RideSafe-Bio — ارزیابی ایمنی شتاب وسایل شهربازی",
        "app_subtitle": "ارزیابی بیومکانیکی بر مبنای ISO/CD 17929:2026 (استاندارد ISO 17842-1 حاکم است)",
        "sidebar_language": "زبان / Language",
        "sidebar_data_source": "منبع داده",
        "sidebar_input": "ورودی",
        "source_synthetic": "دیتاست‌های مصنوعی",
        "source_field": "دیتاست‌های میدانی (توچال)",
        "source_upload": "بارگذاری فایل",
        "edge_case_dataset": "دیتاست مرزی",
        "field_dataset_label": "ران میدانی توچال",
        "btn_generate_load": "تولید و بارگذاری",
        "btn_load_field": "بارگذاری ران میدانی",
        "loaded_caption": "بارگذاری‌شده: {name}",
        "loaded_rows_caption": "بارگذاری‌شده: {name} ({rows:,} ردیف)",
        "uploader_label": "فایل CSV / TXT",
        "sidebar_signal_settings": "تنظیمات سیگنال",
        "expander_calibration": "⚙️ کالیبراسیون حسگر و پیش‌پردازش",
        "input_unit_label": "واحد شتاب ورودی",
        "unit_g": "واحد g (شتاب گرانش استاندارد)",
        "unit_ms2": "واحد m/s² (تبدیل خودکار ÷ 9.80665)",
        "invert_ax": "معکوس‌سازی محور ax",
        "invert_ay": "معکوس‌سازی محور ay",
        "invert_az": "معکوس‌سازی محور az",
        "sampling_rate_label": "نرخ نمونه‌برداری",
        "fs_auto": "خودکار (از ستون زمان)",
        "fs_manual": "دستی",
        "fs_manual_input": "نرخ نمونه‌برداری fs (Hz)",
        "time_base_fixed": "شمارنده سخت‌افزار (زمان نمونه‌برداری سنسور)",
        "device_class_label": "رده‌ی هیجانی وسیله",
        "device_class_help": "سقف جرک: خانوادگی 7 / عمومی 10 / پرهیجان 15 g/s (§B.5)",
        "device_class_family": "خانوادگی — family (≤ 7 g/s)",
        "device_class_general": "عمومی — general (≤ 10 g/s)",
        "device_class_extreme": "پرهیجان — extreme (≤ 15 g/s)",
        "speed_label": "بیشینه سرعت وسیله (m/s، اختیاری)",
        "speed_help": "سرعت خطی اختیاری برای جدول B.1 استاندارد ISO 17929 (در صورت نامشخص بودن 0 بگذارید).",
        "axis_guide_title": "🧭 راهنمای محورهای مختصات",
        "axis_guide_caption": (
            "حسگر روی صندلی نزدیک بالاتنه/قلب سرنشین نصب می‌شود. "
            "در صورت نصب وارونه‌ی حسگر، گزینه‌های معکوس‌سازی در نوار کناری را فعال کنید؛ "
            "معنای جهت‌های استاندارد ثابت می‌ماند و تنها علامت سیگنال برعکس می‌شود."
        ),
        "axis_guide_fallback_1": "+X | رو به جلو | فشردگی سرنشین به پشتی صندلی",
        "axis_guide_fallback_2": "-X | رو به عقب / ترمزگیری | پرتاب به جلو در برابر مهاربند",
        "axis_guide_fallback_3": "±Y (+Y / -Y) | راست و چپ (متقارن) | فشردگی جانبی به کناره‌ی صندلی",
        "axis_guide_fallback_4": "+Z | رو به بالا | فشردگی به کف صندلی (احساس سنگینی)",
        "axis_guide_fallback_5": "-Z | رو به پایین | بی‌وزنی و خطر جدا شدن از صندلی",
        "load_prompt": "برای شروع، از نوار کناری یک دیتاست مصنوعی انتخاب کنید یا فایل سیگنال خود را بارگذاری کنید.",
        "tab_overview": "📁 نمای کلی داده",
        "tab_overall": "🚦 ارزیابی کلان ایمنی",
        "tab_signal": "📈 سیگنال و سینماتیک",
        "tab_passport": "🧬 بیومکانیک سه‌بعدی و پاسپورت",
        "col_mapping_header": "نگاشت ستون‌ها",
        "col_mapping_caption": "ستون‌های فایل لاگر را به محورهای استاندارد نگاشت کنید.",
        "col_none": "(انتخاب‌نشده)",
        "headerless_notice": (
            "فایل لاگر IMU بدون سرستون تشخیص داده شد ({rows:,} ردیف). "
            "نام ستون‌ها به‌صورت خودکار اختصاص یافت."
        ),
        "gravity_ms2_warning": (
            "⚠️ احتمال مغایرت واحد شتاب: میانه‌ی |az| برابر {med_az:.2f} (نرم بردار ≈ {norm:.2f}) است. "
            "اگر خروجی حسگر شما بر حسب m/s² است، در بخش کالیبراسیون حسگر واحد m/s² را انتخاب کنید."
        ),
        "gap_split_warning": (
            "⚠️ وقفه‌ی زمانی در ثبت داده شناسایی شد (بیشینه‌ی گپ {max_gap:.1f} s؛ تعداد {n_seg} بخش). "
            "بخش پیوسته‌ی اصلی راید ({dur:.1f} s، {rows:,} نمونه) به‌طور خودکار انتخاب شد."
        ),
        "signal_ready": (
            "سیگنال آماده است — {n:,} نمونه با نرخ {fs:.1f} Hz · واحد g · "
            "مبنای زمانی: {time_base} · محورهای معکوس‌شده: {inverted}"
        ),
        "none_word": "هیچ‌کدام",
        "metric_samples": "تعداد نمونه",
        "metric_fs": "نرخ نمونه‌برداری",
        "metric_duration": "مدت زمان راید",
        "metric_device_class": "رده‌ی وسیله",
        "sensor_alignment_info": (
            "🧭 هم‌ترازی حسگر — نگاشت ستون‌ها: {mapped} · معکوس‌شده: {inverted} · "
            "مبنای زمانی: {time_base}"
        ),
        "preview_caption": "۱۲ ردیف نخست سیگنال فیلترشده (time, ax, ay, az).",
        "jerk_banner_pass": (
            "🧪 **نرخ جرک §B.5 — قبول (PASS)** · بدترین محور {axis} ({max_jerk:.2f} g/s) · "
            "ax: {jx:.2f}، ay: {jy:.2f}، az: {jz:.2f} g/s · حد مجاز {limit} g/s ({device_class})"
        ),
        "jerk_banner_fail": (
            "🧪 **نرخ جرک §B.5 — نقض (FAIL)** · بدترین محور {axis} ({max_jerk:.2f} g/s) · "
            "ax: {jx:.2f}، ay: {jy:.2f}، az: {jz:.2f} g/s · حد مجاز {limit} g/s ({device_class})"
        ),
        "dose_banner": (
            "⚡ **دوز تجمعی و بازیابی §B.15 — {status}** · دوز "
            "{dose:.0f} / {tol:.0f} g·s · وضعیت بازیابی: {rec_status}"
        ),
        "status_pass": "قبول (PASS)",
        "status_fail": "نقض (FAIL)",
        "status_ok": "تأیید",
        "status_violated": "نقض‌شده",
        "ellipsoid_banner": (
            "🎯 **بیضی‌گون سه‌بعدی §B.6 — {status}** · بیشینه‌ی R_3D = {max_r3d:.3f} · "
            "{viols} بازه‌ی ناامن · {excl} گذرای زیر 0.2 s معاف (§B.16)"
        ),
        "rb_banner": (
            "🧬 **رده‌ی ریسک بیومکانیکی: {rb} (شدت {extremity})** — "
            "آزمون فیزیکی تأییدشده: {test_status}"
        ),
        "test_required_yes": "الزامی (Table B.1 Note 3)",
        "test_required_no": "غیرالزامی",
        "compliance_pass_html": "&#10004; قبول (PASS) — منطبق با استاندارد ISO 17929",
        "compliance_fail_html": "&#10006; عدم انطباق (NON-COMPLIANT) — نقض معیارهای ISO 17929",
        "badge_extremity": "شدت {extremity}",
        "metric_peak_ax": "بیشینه‌ی |ax|",
        "metric_peak_ay": "بیشینه‌ی |ay|",
        "metric_peak_az": "بیشینه‌ی |az|",
        "metric_total_duration": "مدت کل",
        "ts_xaxis": "زمان (s)",
        "ts_yaxis": "شتاب (g)",
        "ts_violations_trace": "نقاط نقض (§B.5 / §B.6)",
        "ts_caption": (
            "سیگنال فیلترشده (باترورث علّی چهارقطبه 5 Hz با مقداردهی پایا) همراه با نشانگر "
            "قله‌های نقض؛ برای مشاهده‌ی بند استاندارد، زمان و دامنه روی نشانگرها بروید."
        ),
        "ellipsoid_inside": "داخل مرز (ایمن)",
        "ellipsoid_outside": "خارج مرز (نقض)",
        "ellipsoid_envelope": "مرز بیضی‌گون §B.6 (قله‌ی R_3D)",
        "ellipsoid_caption": (
            "بردار شتاب سه‌محوره در برابر بیضی‌گون §B.6 (سبز: ایمن، ضربدر قرمز: خارج از مرز). "
            "سطح مرجع متناظر با حدود adm لحظه‌ی بیشینه‌ی R_3D = {max_r3d:.3f} "
            "(t = {t_peak:.2f} s؛ حدود: {ax_adm:.2f}، {ay_adm:.2f}، {az_adm:.2f} g) رسم شده است."
        ),
        "passport_per_axis_header": "**رده‌بندی ریسک به‌تفکیک محور (Table B.1)**",
        "table_col_axis": "محور / قطبیت",
        "table_col_level": "رده‌ی ریسک",
        "not_evaluated": "ارزیابی‌نشده",
        "restraints_header": "**مهاربندهای الزامی — {active} مورد فعال از {total}**",
        "restraints_none": "هیچ الزام مهاربندی با این دامنه‌ها فعال نشد.",
        "export_header": "**دریافت شناسنامه‌ی فنی (پاسپورت)**",
        "btn_download_json": "📄 گزارش JSON",
        "btn_download_text": "📝 خلاصه‌ی متنی",
        "parse_error_prefix": "خواندن فایل ناموفق بود: {msg}",
        "config_error_prefix": "خطا در داده یا تنظیمات: {msg}",
        "err_empty_file": "فایل بارگذاری‌شده خالی است. لطفاً یک فایل CSV یا TXT دارای داده‌ی شتاب انتخاب کنید.",
        "err_short_signal": "تعداد ردیف‌های سیگنال بسیار کم است (حداقل 2 نمونه‌ی معتبر برای تحلیل لازم است).",
        "err_nan_values": "مقادیر نامعتبر یا خالی (NaN/Inf) در فایل وجود دارد. پیش از ارزیابی فایل را پاک‌سازی کنید ({detail}).",
        "err_no_positive_dt": "همه‌ی برچسب‌های زمانی یکسان یا غیرصعودی هستند و امکان برآورد نرخ نمونه‌برداری وجود ندارد.",
        "err_incomplete_mapping": "لطفاً هر چهار ستون (time, ax, ay, az) را پیش از اجرای ارزیابی انتخاب کنید.",
        "err_cutoff_nyquist": "نرخ نمونه‌برداری برای فیلتر استاندارد 5 Hz بسیار پایین است (fs باید بزرگ‌تر از 10 Hz باشد).",
        "err_generic": "لطفاً نگاشت ستون‌ها، قالب زمان و عددی بودن مقادیر را بررسی کنید ({detail}).",
        "extremity_high": "بالا (high)",
        "extremity_medium": "متوسط (medium)",
        "extremity_low": "کم (low)",
        "extremity_negligible": "ناچیز (negligible)",
        "meta_speed_applied": "سرعت وسیله در رده‌بندی ریسک اعمال شد",
        "meta_speed_none": "سرعت/ارتفاع وارد نشده است؛ ارزیابی تنها بر اساس شتاب بیومکانیکی انجام شد",
        "restraint_az4": "تکیه‌گاه سر صلب + میله‌ی کمری + مهاربند شانه",
        "restraint_ax_pos3": "مهاربند پشتی صندلی (تکیه‌گاه کمر)",
        "restraint_ax1": "تکیه‌گاه سر صلب",
        "restraint_ax_neg2": "میله‌ی لگنی (بین ران و لگن)",
        "restraint_ay_dur": "مهاربند لگنی + مهار شانه‌ی جانبی",
        "restraint_ay_passive": "ایمنی غیرفعال (دستگیره / تکیه‌گاه جانبی)",
        "report_title": "RideSafe-Bio — گزارش بازرسی ایمنی شتاب سرنشین",
        "report_standard": "استاندارد",
        "report_source": "منبع داده",
        "report_generated": "زمان تولید",
        "report_time_base": "مبنای زمانی",
        "report_segment": "بخش سیگنال",
        "report_verdict": "حکم نهایی",
        "report_verdict_pass": "قبول (PASS — COMPLIANT)",
        "report_verdict_fail": "عدم انطباق (NON-COMPLIANT)",
        "report_risk_level": "رده‌ی ریسک",
        "report_criteria": "معیارهای ارزیابی:",
        "report_jerk_line": (
            "  [{status}] جرک §B.5 — بدترین محور {axis} با {max_j:.2f} g/s "
            "(ax={jx:.2f}، ay={jy:.2f}، az={jz:.2f}؛ حد {limit} g/s، {dclass})"
        ),
        "report_dose_line": (
            "  [{status}] دوز §B.15 — {dose:.0f}/{tol:.0f} g·s، "
            "بازیابی: {rec_status}، تعداد تکانه‌ها: {count}"
        ),
        "report_3d_line": (
            "  [{status}] بیضی‌گون سه‌بعدی §B.6 — بیشینه‌ی R_3D = {max_r3d:.3f} "
            "({viols} بازه‌ی ناامن، {excl} گذرای معاف < 0.2 s طبق §B.16)"
        ),
        "report_restraints_header": "الزامات مهاربند صندلی:",
        "report_trace_header": "ردیابی بازه‌های نقض:",
        "report_none": "  (موردی ثبت نشد)",
        "report_footer": "RideSafe-Bio — تولید خودکار؛ استاندارد ISO 17842-1 حاکم است.",
        "source_uploaded_default": "سیگنال بارگذاری‌شده",
        # --- v2.0.0 UI redesign strings (FA) ---
        "app_brand": "RideSafe-Bio",
        "app_tagline": "ارزیابی بیومکانیکی ایمنی شتاب سرنشین در وسایل شهربازی بر مبنای ISO/CD 17929:2026 (استاندارد ISO 17842-1 حاکم است).",
        "version_badge": "نسخه {version}",
        "step_1_short": "۱. بارگذاری و تنظیمات",
        "step_2_short": "۲. حکم نهایی و داشبورد",
        "step_3_short": "۳. جزئیات هر معیار",
        "step_4_short": "۴. نمودارها و بیضوی سه‌بعدی",
        "step_5_short": "۵. مهاربندها و پاسپورت",
        "tab_setup": "۱. بارگذاری و تنظیمات",
        "tab_overall_v2": "۲. حکم نهایی و داشبورد",
        "tab_details": "۳. جزئیات هر معیار",
        "tab_charts": "۴. نمودارها و بیضوی سه‌بعدی",
        "tab_passport_v2": "۵. مهاربندها و پاسپورت",
        "stepper_label": "مسیر گام‌به‌گام بازرسی",
        "welcome_title": "شروع بازرسی ایمنی شتاب",
        "welcome_body": (
            "یک ران میدانی توچال یا دیتاست مرزی را از نوار کناری انتخاب کنید، فایل IMU خودتان (CSV/TXT) را بارگذاری کنید، "
            "یا همین‌جا با یک کلیک یکی از اجراهای نمونه را باز کنید."
        ),
        "welcome_quick_alpine": "بارگذاری سورتمه آلپاین — ران ۲ (میدانی)",
        "welcome_quick_lightning": "بارگذاری ترن صاعقه — ران ۱ (میدانی)",
        "welcome_quick_3d": "بارگذاری نقض بیضوی سه‌بعدی (مصنوعی)",
        "next_step_prefix": "گام بعدی:",
        "next_to_step_2": "به تب ۲ (حکم نهایی و داشبورد) بروید تا ۴ کارت وضعیت معیارها و حکم نهایی انطباق را ببینید.",
        "next_to_step_3": "به تب ۳ (جزئیات هر معیار) بروید تا مقادیر جرک هر محور، وضعیت بازیابی دوز و زمان دقیق نقض‌ها را بررسی کنید.",
        "next_to_step_4": "به تب ۴ (نمودارها و بیضوی سه‌بعدی) بروید تا نمودار شتاب، بیضوی سه‌بعدی §B.6 و برش‌های دوبعدی را ببینید.",
        "next_to_step_5": "به تب ۵ (مهاربندها و پاسپورت) بروید تا الزامات مهاربند صندلی را مرور و گزارش فنی را دانلود کنید.",
        "card_jerk_title": "نرخ جرک (تغییر شتاب)",
        "card_jerk_clause": "§B.5",
        "card_jerk_line1": "بیشینه: {max_jerk:.2f} g/s (محور {axis})",
        "card_jerk_line2": "حد مجاز: ≤ {limit:.1f} g/s ({dclass})",
        "card_dose_title": "دوز و بازیابی",
        "card_dose_clause": "§B.15",
        "card_dose_line1": "دوز کل: {dose:.0f} / {tol:.0f} g·s",
        "card_dose_line2": "بازیابی (≤ 2 g): {rec_status}",
        "card_ellipsoid_title": "بیضوی سه‌بعدی",
        "card_ellipsoid_clause": "§B.6",
        "card_ellipsoid_line1": "بیشینه R_3D: {max_r3d:.3f} (حد ≤ 1.0)",
        "card_ellipsoid_line2": "{viols} بازه ناامن · {excl} معاف (<0.2 s)",
        "card_rb_title": "ریسک بیومکانیکی",
        "card_rb_clause": "Table B.1",
        "card_rb_line1": "شدت: {extremity}",
        "card_rb_line2": "آزمون فیزیکی: {test_status}",
        "pill_pass_short": "قبول (PASS)",
        "pill_fail_short": "نقض (FAIL)",
        "guide_how_to_read": "این نمودار چیست و به چه چیزی نگاه کنم؟",
        "verdict_meta_run": "اجرا: {source}",
        "verdict_meta_class": "رده وسیله: {dclass}",
        "verdict_meta_timebase": "مبنای زمانی: {time_base}",
        "overall_guide_title": "راهنمای خواندن داشبورد حکم نهایی",
        "overall_guide_body": (
            "وسیله تفریحی تنها زمانی منطبق با ISO 17929 است که هر سه معیار انطباق (جرک §B.5، دوز و بازیابی §B.15 و بیضوی سه‌بعدی §B.6) "
            "قبول شوند. رده ریسک بیومکانیکی (RB-1 تا RB-4) بیانگر شدت وسیله و الزام آزمون فیزیکی است و به‌تنهایی به‌معنای ردشدن نیست."
        ),
        "details_intro_title": "بررسی دقیق هر معیار استاندارد",
        "details_intro_body": (
            "مقادیر دقیق اندازه‌گیری‌شده را در برابر حدود مجاز ISO 17929 بررسی کنید و زمان دقیق هر نقض یا گذرای معاف‌شده تحت بند B.16 را ببینید."
        ),
        "details_jerk_title": "۱. نرخ تغییر شتاب — جرک (§B.5)",
        "details_jerk_what": (
            "این معیار چه می‌سنجد: سرعت تندشدن شتاب (da/dt). جهش‌های ناگهانی سریع‌تر از زمان واکنش عضلات گردن و تنه (100 تا 200 ms) "
            "خطر آسیب شلاقی ایجاد می‌کنند. بررسی کنید آیا بیشینه هر محور از حد مجاز رده وسیله عبور کرده است یا نه."
        ),
        "details_dose_title": "۲. دوز تجمعی شتاب و بازیابی فیزیولوژیک (§B.15)",
        "details_dose_what": (
            "این معیار چه می‌سنجد: مجموع سطح زیر منحنی شتاب عمودی در کل راید در مقایسه با آستانه 11,129 g·s، و همچنین افت شتاب "
            "به ≤ 2.0 g میان تکانه‌های پیاپی ≥ 5 g برای بازیابی جریان خون مغزی."
        ),
        "details_3d_title": "۳. بارگذاری هم‌زمان سه‌محوره و معافیت شوک گذرا (§B.6 / §B.16)",
        "details_3d_what": (
            "این معیار چه می‌سنجد: آیا ترکیب هم‌زمان شتاب در محورهای X، Y و Z از مرز بیضوی سه‌بعدی (R_3D > 1.0) بیرون زده است یا نه. "
            "عبورهای کوتاه‌تر از 0.2 s به‌عنوان شوک گذرای درز ریل (بند B.16) صرفاً جهت گزارش ثبت می‌شوند و نقض قطعی نیستند."
        ),
        "tbl_col_axis": "محور",
        "tbl_col_peak_jerk": "بیشینه |جرک| (g/s)",
        "tbl_col_limit": "حد مجاز (g/s)",
        "tbl_col_status": "وضعیت",
        "tbl_col_clause": "بند استاندارد",
        "tbl_col_start": "شروع (s)",
        "tbl_col_end": "پایان (s)",
        "tbl_col_duration": "مدت (s)",
        "tbl_col_peak_val": "مقدار قله",
        "details_no_violations": "هیچ بازه نقض پایداری برای این اجرا ثبت نشده است.",
        "details_exempt_header": "گذراهای معاف زیر 0.2 s (بند B.16 — صرفاً اطلاعاتی)",
        "details_no_exempt": "هیچ عبور گذرای R_3D > 1.0 با مدت زیر 0.2 s ثبت نشد.",
        "details_violations_header": "بازه‌های نقض پایدار",
        "ts_section_title": "نمودار زمانی شتاب فیلترشده در سه محور",
        "ts_guide_body": (
            "شتاب هموارشده طولی (ax)، جانبی (ay) و عمودی (az) پس از فیلتر استاندارد باترورث 5 Hz. "
            "نقطه‌های قرمز قله دقیق بازه‌های نقض جرک (§B.5) یا بیضوی سه‌بعدی (§B.6) را نشان می‌دهند؛ بخش‌های بدون نقطه قرمز ایمن هستند."
        ),
        "legend_safe_zone": "مسیر پیوسته بدون نشانگر = در محدوده امن",
        "legend_violation_zone": "نقطه قرمز = قله بازه نقض (§B.5 / §B.6)",
        "ellipsoid_section_title": "مرز ایمنی سه‌بعدی شتاب ترکیبی (§B.6)",
        "ellipsoid_guide_title": "راهنمای ساده خواندن بیضوی سه‌بعدی",
        "ellipsoid_guide_body": (
            "سطح آبی = مرز مجاز استاندارد (ISO 17929 §B.6)؛ هر نقطه = یک نمونه شتاب اندازه‌گیری‌شده در سه محور؛ "
            "نقطه سبز داخل بیضی = امن، ضربدر قرمز بیرون بیضی = عبور از حد مجاز سه‌محوره. "
            "برای چرخاندن نمودار بکشید و برای زوم اسکرول کنید."
        ),
        "ellipsoid_sum_peak": "بیشینه R_3D",
        "ellipsoid_sum_status": "وضعیت §B.6",
        "ellipsoid_sum_outside": "نمونه‌های بیرون از مرز",
        "ellipsoid_sum_exempt": "گذرای معاف < 0.2 s (§B.16)",
        "ellipsoid_outside_fmt": "{outside:,} از {total:,} ({pct:.2f}%)",
        "proj2d_section_title": "برش‌های دوبعدی صفحه‌ای (XY، XZ، YZ — نمای ساده‌تر برای مقایسه)",
        "proj2d_guide_body": (
            "تصویر دوبعدی شتاب‌های نرمال‌شده (a / a_adm) در برابر دایره واحد آبی (مرز جفتی ISO 17842-1). "
            "نقطه‌هایی که داخل دایره‌های دوبعدی هستند اما ضربدر قرمز دارند نشان می‌دهند که ترکیب هم‌زمان سه‌محوره از مرز ISO 17929 عبور کرده است."
        ),
        "proj2d_circle_label": "دایره واحد (حد R_2D = 1.0)",
        "proj2d_safe_label": "داخل مرز سه‌بعدی (امن)",
        "proj2d_viol_label": "بیرون مرز سه‌بعدی (R_3D > 1)",
        "passport_guide_title": "رده‌بندی ریسک بیومکانیکی و مهاربندهای الزامی صندلی",
        "passport_guide_body": (
            "جدول B.1 استاندارد ISO 17929 رده ریسک کلی را از بدترین قله تکانه فیلترشده در تمام محورها (و سرعت اختیاری) تعیین می‌کند. "
            "بندهای B.11 تا B.28 بر اساس دامنه‌ها و مدت‌زمان مواجهه جانبی، مهاربندهای الزامی صندلی را استخراج می‌کنند."
        ),
        "restraint_status_active": "الزامی",
        "restraint_status_inactive": "فعال نشده",
        "setup_guide_title": "تأیید سیگنال و هم‌ترازی حسگر",
        "setup_guide_body": (
            "اطمینان حاصل کنید مبنای زمانی شمارنده سخت‌افزاری MCU (گام‌های 1 ms بدون جیتر سریال) است، واحد شتاب (g یا m/s²) "
            "و جهت نصب حسگر را با راهنمای محورها تطبیق دهید و سپس به گام ۲ بروید."
        ),
        "sidebar_version_note": "RideSafe-Bio نسخه {version} · ISO/CD 17929",
    },
}

_RESTRAINT_KEY_MAP = {
    "Head backrest + waist bar + shoulder harness": "restraint_az4",
    "Rear restraint (back support)": "restraint_ax_pos3",
    "Head support": "restraint_ax1",
    "Lap bar (between thigh and pelvis)": "restraint_ax_neg2",
    "Lap restraint + shoulder stop": "restraint_ay_dur",
    "Passive safety (handrail/support)": "restraint_ay_passive",
}


def t(key: str, lang: str = "en", **kwargs) -> str:
    """Look up localized text for key in the chosen language (fallback to English)."""
    table = TRANSLATIONS.get(lang, TRANSLATIONS["en"])
    template = table.get(key, TRANSLATIONS["en"][key])
    return template.format(**kwargs) if kwargs else template


def translate_restraint(requirement_en: str, lang: str = "en") -> str:
    key = _RESTRAINT_KEY_MAP.get(requirement_en)
    if key is None:
        return requirement_en
    return t(key, lang)


def translate_extremity(extremity: str, lang: str = "en") -> str:
    key = f"extremity_{extremity}"
    return t(key, lang) if key in TRANSLATIONS["en"] else extremity


def translate_metadata_status(status: str, lang: str = "en") -> str:
    if "applied" in status.lower():
        return t("meta_speed_applied", lang)
    return t("meta_speed_none", lang)


def format_friendly_error(exc: Exception, lang: str = "en") -> str:
    """Turn technical exceptions into inspector-readable guidance."""
    raw = str(exc)
    low = raw.lower()
    if "empty" in low or "no columns to parse" in low:
        return t("err_empty_file", lang)
    if "nan" in low or "inf" in low or "non-numeric" in low or "could not convert string" in low:
        return t("err_nan_values", lang, detail=raw)
    if "at least 2" in low or "too small" in low or "padlen" in low:
        return t("err_short_signal", lang)
    if "no positive time steps" in low or "non-increasing" in low:
        return t("err_no_positive_dt", lang)
    if "incomplete" in low:
        return t("err_incomplete_mapping", lang)
    if "nyquist" in low:
        return t("err_cutoff_nyquist", lang)
    return t("err_generic", lang, detail=raw)


def get_rtl_css() -> str:
    """CSS injection for Persian RTL layout with Vazirmatn typography.

    Keeps Streamlit's outer responsive sidebar shell in native LTR on mobile
    (<= 768px) because Streamlit collapses the sidebar via physical LTR
    `transform: translateX(-sidebarWidth)`. Applying `direction: rtl` to
    `html`/`stAppViewContainer` on narrow viewports anchors the sidebar on the
    right while its collapse transform still shifts it left across the screen,
    leaving a ~40px sliver with vertically wrapped characters. All inner
    content (main block + sidebar controls) stays RTL across all viewports,
    and desktop (>= 769px) keeps the sidebar cleanly on the right with a
    matching RTL collapse guard.
    """
    return """
<style>
@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;600;700;800&display=swap');

/* Typography across the app without disturbing Streamlit's outer layout shell */
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stSidebar"] {
    font-family: 'Vazirmatn', 'Tahoma', 'Segoe UI', sans-serif !important;
}

/* Content-scoped RTL on ALL viewports (main dashboard + inner sidebar widgets) */
[data-testid="stMainBlockContainer"],
[data-testid="stSidebarUserContent"],
.stMarkdown, .stHeading, .stAlert, .stMetric, .stTabs, .stRadio, .stSelectbox, .stCheckbox,
.stNumberInput, .stButton, .stDownloadButton, .stFileUploader,
[data-testid="stExpander"], [data-testid="stHeading"],
[data-testid="stHeadingWithActionElements"] {
    direction: rtl;
    text-align: right;
    font-family: 'Vazirmatn', 'Tahoma', 'Segoe UI', sans-serif !important;
}

/* Force all headings (main + sidebar) full-width & right-aligned in RTL */
[data-testid="stElementContainer"]:has([data-testid="stHeading"]),
[data-testid="stElementContainer"]:has([data-testid="stHeadingWithActionElements"]),
[data-testid="stHeading"],
[data-testid="stHeadingWithActionElements"],
[data-testid="stMainBlockContainer"] h1,
[data-testid="stMainBlockContainer"] h2,
[data-testid="stMainBlockContainer"] h3,
[data-testid="stMainBlockContainer"] h4,
[data-testid="stMainBlockContainer"] h5,
[data-testid="stMainBlockContainer"] h6,
[data-testid="stSidebarUserContent"] h1,
[data-testid="stSidebarUserContent"] h2,
[data-testid="stSidebarUserContent"] h3,
[data-testid="stSidebarUserContent"] h4,
[data-testid="stSidebarUserContent"] h5,
[data-testid="stSidebarUserContent"] h6 {
    width: 100% !important;
    direction: rtl !important;
    text-align: right !important;
    justify-content: flex-start !important;
    font-family: 'Vazirmatn', 'Tahoma', 'Segoe UI', sans-serif !important;
}
[data-testid="stHeaderActionElements"] {
    margin-left: 0 !important;
    margin-right: 0.5rem !important;
}
[data-testid="stMarkdownContainer"] ul,
[data-testid="stMarkdownContainer"] ol {
    direction: rtl !important;
    text-align: right !important;
}

/* Never let a collapsed sidebar leak a narrow sliver or stray resize handle */
section[data-testid="stSidebar"][data-collapsed="true"],
section[data-testid="stSidebar"][aria-expanded="false"] {
    visibility: hidden !important;
    pointer-events: none !important;
    overflow: hidden !important;
}

/* Desktop (>= 769px): place sidebar on the right and mirror its collapse direction */
@media (min-width: 769px) {
    [data-testid="stAppViewContainer"] {
        direction: rtl;
    }
    section[data-testid="stSidebar"] {
        direction: rtl;
        text-align: right;
    }
    section[data-testid="stSidebar"][data-collapsed="true"],
    section[data-testid="stSidebar"][aria-expanded="false"] {
        transform: translateX(100%) !important;
    }
}

/* Mobile / narrow screens (<= 768px): keep Streamlit's native LTR drawer geometry */
@media (max-width: 768px) {
    html, body, .stApp, [data-testid="stAppViewContainer"],
    section[data-testid="stSidebar"], [data-testid="stSidebarContent"],
    [data-testid="stHeader"] {
        direction: ltr !important;
    }
    [data-testid="stSidebarUserContent"] {
        direction: rtl !important;
        text-align: right !important;
    }
}

[data-testid="stMetricValue"], [data-testid="stMetricDelta"], code, pre {
    direction: ltr;
    unicode-bidi: embed;
}
.js-plotly-plot, .js-plotly-plot * {
    direction: ltr !important;
}
</style>
"""


def get_app_css(lang: str = "en") -> str:
    """Unified v2.0.0 design-token stylesheet (Light/Dark + EN LTR / FA RTL)."""
    is_fa = lang == "fa"
    dir_val = "rtl" if is_fa else "ltr"
    align_val = "right" if is_fa else "left"
    font_import = (
        "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800"
        "&family=JetBrains+Mono:wght@500;600&display=swap');"
    )
    body_font = (
        "'Vazirmatn', 'Tahoma', 'Segoe UI', sans-serif"
        if is_fa
        else "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    )
    return f"""
<style>
{font_import}

:root {{
    --rs-surface: rgba(128, 140, 160, 0.09);
    --rs-canvas: rgba(128, 140, 160, 0.05);
    --rs-text: inherit;
    --rs-border: rgba(128, 140, 160, 0.32);
    --rs-border-strong: rgba(128, 140, 160, 0.50);
    --rs-pass: #15803d;
    --rs-pass-bg: rgba(22, 163, 74, 0.13);
    --rs-fail: #b71c1c;
    --rs-fail-bg: rgba(220, 38, 38, 0.13);
    --rs-warn: #b45309;
    --rs-warn-bg: rgba(217, 119, 6, 0.14);
    --rs-info: #0369a1;
    --rs-info-bg: rgba(14, 165, 233, 0.12);
    --rs-radius: 12px;
    --rs-radius-sm: 8px;
    --rs-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}}

html, body, .stApp {{
    font-family: {body_font};
}}

/* Quiet tabular numerals on all measurements */
.rs-num, [data-testid="stMetricValue"] {{
    font-variant-numeric: tabular-nums;
}}

/* Top Workspace Header */
.rs-header {{
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: 8px 16px;
    padding: 0 0 12px 0;
    margin-bottom: 12px;
    border-bottom: 1px solid var(--rs-border);
    direction: {dir_val};
    text-align: {align_val};
}}
.rs-header-title {{
    margin: 0;
    font-size: 1.65rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: var(--rs-text);
    line-height: 1.2;
}}
.rs-header-sub {{
    margin: 4px 0 0 0;
    font-size: 0.90rem;
    opacity: 0.78;
    color: var(--rs-text);
}}
.rs-version-chip {{
    display: inline-flex;
    align-items: center;
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    font-family: var(--rs-mono);
    border: 1px solid var(--rs-border-strong);
    background: var(--rs-surface);
    color: var(--rs-text);
    direction: ltr;
}}

/* 5-Step Workflow Progress Rail */
.rs-stepper {{
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 8px;
    margin: 0 0 14px 0;
    direction: {dir_val};
}}
.rs-step-pill {{
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 8px 10px;
    border-radius: var(--rs-radius-sm);
    border: 1px solid var(--rs-border);
    background: var(--rs-surface);
    color: var(--rs-text);
    font-size: 0.80rem;
    font-weight: 600;
    line-height: 1.25;
}}
.rs-step-pill.is-ready {{
    border-color: rgba(3, 105, 161, 0.35);
    background: var(--rs-info-bg);
}}
.rs-step-dot {{
    flex: 0 0 22px;
    height: 22px;
    border-radius: 999px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 0.74rem;
    font-weight: 700;
    font-family: var(--rs-mono);
    background: rgba(128, 140, 160, 0.22);
    color: var(--rs-text);
}}
.rs-step-pill.is-ready .rs-step-dot {{
    background: #0369a1;
    color: #ffffff;
}}

/* Overall Safety Check — 4 Equal-Height Cards (4x1 desktop, 2x2 mobile) */
.rs-card-grid {{
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 14px;
    align-items: stretch;
    margin: 10px 0 14px 0;
    direction: {dir_val};
}}
.rs-status-card {{
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: 162px;
    min-width: 0;
    overflow: hidden;
    padding: 15px;
    border-radius: var(--rs-radius);
    border: 1.5px solid var(--rs-border);
    background: var(--rs-surface);
    color: inherit;
    text-align: {align_val};
    box-sizing: border-box;
}}
.rs-status-card.tone-pass {{
    border-color: #16a34a;
    background: var(--rs-pass-bg);
}}
.rs-status-card.tone-fail {{
    border-color: #dc2626;
    background: var(--rs-fail-bg);
}}
.rs-card-head {{
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 5px;
    margin-bottom: 10px;
}}
.rs-card-title {{
    font-size: 0.92rem;
    font-weight: 700;
    color: inherit;
    line-height: 1.25;
}}
.rs-card-clause {{
    font-size: 0.72rem;
    font-family: var(--rs-mono);
    padding: 2px 7px;
    border-radius: 6px;
    border: 1px solid var(--rs-border-strong);
    background: rgba(128, 140, 160, 0.12);
    color: inherit;
    opacity: 0.88;
    white-space: nowrap;
    direction: ltr;
}}
.rs-status-pill {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    align-self: flex-start;
    padding: 5px 13px;
    border-radius: 999px;
    font-size: 0.92rem;
    font-weight: 800;
    letter-spacing: 0.01em;
    color: #ffffff !important;
    margin-bottom: 12px;
    white-space: nowrap;
    direction: {dir_val};
}}
.rs-status-pill.pill-pass {{ background: #15803d; }}
.rs-status-pill.pill-fail {{ background: #b71c1c; }}
.rs-status-pill.pill-warn {{ background: #b45309; }}
.rs-card-details {{
    display: flex;
    flex-direction: column;
    gap: 4px;
    font-size: 0.84rem;
    line-height: 1.4;
    color: var(--rs-text);
    font-variant-numeric: tabular-nums;
}}
.rs-card-detail-sub {{
    opacity: 0.82;
    font-size: 0.80rem;
}}

/* Full-width Final Compliance Verdict Banner */
.rs-verdict-banner {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px 18px;
    padding: 16px 20px;
    border-radius: var(--rs-radius);
    border: 2px solid;
    margin: 4px 0 16px 0;
    direction: {dir_val};
    text-align: {align_val};
}}
.rs-verdict-banner.is-pass {{
    border-color: #2e7d32;
    background: var(--rs-pass-bg);
}}
.rs-verdict-banner.is-fail {{
    border-color: #b71c1c;
    background: var(--rs-fail-bg);
}}
.rs-verdict-main {{
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 1.15rem;
    font-weight: 800;
    color: var(--rs-text);
}}
.rs-verdict-dot {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 28px;
    height: 28px;
    border-radius: 999px;
    color: #ffffff;
    font-size: 0.95rem;
    font-weight: 800;
    flex-shrink: 0;
}}
.rs-verdict-meta {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    font-size: 0.80rem;
    color: var(--rs-text);
}}
.rs-meta-chip {{
    padding: 3px 9px;
    border-radius: 6px;
    border: 1px solid var(--rs-border);
    background: var(--rs-canvas);
    opacity: 0.92;
    font-variant-numeric: tabular-nums;
}}

/* Self-Explanatory Guide Box (flat, no nested cards) */
.rs-guide-box {{
    padding: 12px 16px;
    border-radius: var(--rs-radius-sm);
    border: 1px solid var(--rs-border);
    background: var(--rs-surface);
    color: var(--rs-text);
    margin: 6px 0 14px 0;
    direction: {dir_val};
    text-align: {align_val};
}}
.rs-guide-title {{
    font-size: 0.92rem;
    font-weight: 700;
    margin: 0 0 4px 0;
    color: var(--rs-text);
}}
.rs-guide-body {{
    font-size: 0.85rem;
    line-height: 1.55;
    margin: 0;
    opacity: 0.88;
}}
.rs-legend-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    margin-top: 8px;
    font-size: 0.80rem;
    font-weight: 600;
}}
.rs-legend-item {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
}}
.rs-swatch {{
    width: 11px;
    height: 11px;
    border-radius: 999px;
    display: inline-block;
    flex-shrink: 0;
}}

/* 3D Ellipsoid Summary Bar */
.rs-ellipsoid-summary {{
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    margin: 8px 0 12px 0;
    direction: {dir_val};
}}
.rs-summary-cell {{
    padding: 10px 12px;
    border-radius: var(--rs-radius-sm);
    border: 1px solid var(--rs-border);
    background: var(--rs-surface);
    text-align: {align_val};
}}
.rs-summary-lbl {{
    font-size: 0.76rem;
    opacity: 0.78;
    margin-bottom: 3px;
}}
.rs-summary-val {{
    font-size: 0.98rem;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    color: var(--rs-text);
}}

/* Restraint Checklist Rows */
.rs-restraint-list {{
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin: 8px 0 14px 0;
    direction: {dir_val};
}}
.rs-restraint-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 10px 14px;
    border-radius: var(--rs-radius-sm);
    border: 1px solid var(--rs-border);
    background: var(--rs-surface);
    text-align: {align_val};
}}
.rs-restraint-row.is-active {{
    border-color: #b45309;
    background: var(--rs-warn-bg);
}}
.rs-restraint-name {{
    font-size: 0.88rem;
    font-weight: 700;
    color: var(--rs-text);
}}
.rs-restraint-cond {{
    font-size: 0.77rem;
    opacity: 0.80;
    font-family: var(--rs-mono);
    direction: ltr;
    unicode-bidi: embed;
}}
.rs-badge-sm {{
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 700;
    white-space: nowrap;
    flex-shrink: 0;
}}
.rs-badge-sm.is-req {{
    background: #b45309;
    color: #ffffff;
}}
.rs-badge-sm.is-idle {{
    background: rgba(128, 140, 160, 0.22);
    color: var(--rs-text);
    opacity: 0.82;
}}

/* Quiet Next-Step Footer Cue */
.rs-next-step {{
    margin-top: 14px;
    padding: 9px 14px;
    border-radius: var(--rs-radius-sm);
    border: 1px dashed var(--rs-border-strong);
    font-size: 0.83rem;
    color: var(--rs-text);
    opacity: 0.86;
    direction: {dir_val};
    text-align: {align_val};
}}

/* Mobile Responsive Rules (<= 768px): 2x2 Overall Cards & Compact Stepper */
@media (max-width: 768px) {{
    .rs-header-title {{
        font-size: 1.32rem;
    }}
    .rs-stepper {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 6px;
    }}
    .rs-card-grid {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 10px;
    }}
    .rs-status-card {{
        min-height: 146px;
        padding: 12px;
    }}
    .rs-status-pill {{
        font-size: 0.92rem;
        padding: 4px 10px;
    }}
    .rs-ellipsoid-summary {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 8px;
    }}
    .rs-verdict-banner {{
        padding: 12px 14px;
    }}
    .rs-verdict-main {{
        font-size: 1.0rem;
    }}
}}
</style>
"""
