# Changelog

All notable changes to RideSafe-Bio are documented in this file.

## [2.0.0] — 2026-12-05 (UI Redesign — Presentation Layer Only)

### Added
- **5-Step Guided Inspection Workflow:** Clear step-by-step flow across the dashboard: (1) Data & Setup, (2) Overall Verdict & Dashboard, (3) Criterion Details, (4) Charts & 3D Ellipsoid, and (5) Restraints & Safety Passport, with a persistent top progress rail and quick-start preset buttons on the empty state.
- **Unified Design Token System (`get_app_css`):** Semantic CSS custom properties supporting both Light and Dark themes (WCAG contrast ≥ 4.5:1), tabular numeric readouts (`tabular-nums`), consistent spacing/radii, and full English LTR + Persian RTL (`Vazirmatn`) support without nested cards.
- **4-Card Equal-Height Overall Safety Check Grid:** Side-by-side semantic cards for **Jerk (§B.5)**, **Dose & Recovery (§B.15)**, **3D Ellipsoid (§B.6)**, and **Biomechanical Risk (Table B.1)** with `4×1` desktop and `2×2` mobile layouts, paired with a full-width compliance verdict banner showing active run name, device class, and MCU hardware counter time base.
- **Self-Explanatory Visualizations:** Every chart and section now includes a plain non-technical title, a concise "What is this and what should I look for?" guide, readable legends, and clear safe vs. violation zone labels.
- **3D Ellipsoid Comprehension Aids & 2D Projections:** Dedicated plain-language guide box alongside the 3D `§B.6` ellipsoid (blue surface = allowable boundary, green dots inside = safe, red × outside = exceeds limit), a live summary bar (peak `R_3D`, PASS/FAIL status, count and share of outside samples, `< 0.2 s` exempt transients), and a companion 2D pairwise projections chart (`XY`, `XZ`, `YZ` normalized slices against the unit circle).
- **Criterion Details & Complete Restraint Transparency:** Per-axis jerk breakdown (`ax`, `ay`, `az` vs. active limit), traceable violation and `§B.16` exempt transient tables, and a full 6-rule restraint status checklist explaining why each rule triggered or remained inactive.
- **Version Metadata:** Added `VERSION` (`2.0.0`), `CHANGELOG.md`, and visible app version badge in the interface.

### Unchanged (Verified Bit-for-Bit Identical)
- Mathematical model and evaluation engine (`src/preprocessing.py`, `src/iso17929_engine.py`, `src/config.py`) untouched — all 5 field datasets produce identical numerical outputs before and after redesign.

## [1.0.0] — Stable Baseline (`v1.0.0-stable-before-redesign`)
- Initial bilingual (EN/FA RTL) Streamlit dashboard implementing ISO/CD 17929 evaluation with MCU hardware counter time base, gap-splitting/resampling, 5 Hz single-pass steady-state Butterworth filtering, 3-axis jerk, cumulative dose/recovery, 3D triaxial ellipsoid (`§B.6`/`§B.16`), RB-1..RB-4 classification, and seat restraint derivation.
