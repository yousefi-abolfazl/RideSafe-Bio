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
