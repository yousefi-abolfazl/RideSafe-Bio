"""Shared signal preprocessing for both standards engines (ADR-1).

Single implementation point for the standard 5 Hz Butterworth low-pass
filter (ISO 17842-1 section I.2.1 / ASTM F2137), sensor column mapping,
unit conversion, axis inversion, timestamp parsing (MCU hardware counter
and legacy wall-clock), gap segmentation, and uniform time resampling.
UI-free by project convention section 4: imports only numpy/scipy/pandas.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd
from scipy.signal import butter, sosfilt, sosfilt_zi, sosfiltfilt

from src.config import (
    ACCELERATION_COLUMNS,
    FILTER_DEFAULTS,
    MCU_COUNTER_UNIT_S,
    MS2_TO_G,
    ROLLOVER_THRESHOLD_S,
    SEGMENT_GAP_THRESHOLD_S,
    TIME_COLUMN,
)


def _validate_finite_numeric(df: pd.DataFrame, columns: list[str]) -> None:
    """Reject missing (NaN), infinite (Inf), or non-numeric samples loudly."""
    for col in columns:
        raw_series = df[col]
        numeric = pd.to_numeric(raw_series, errors="coerce").to_numpy(dtype=float)
        invalid = ~np.isfinite(numeric)
        if invalid.any():
            first_idx = int(np.flatnonzero(invalid)[0])
            bad_val = raw_series.iloc[first_idx]
            total_bad = int(invalid.sum())
            raise ValueError(
                f"Non-numeric or missing (NaN/Inf) value in column {col!r} "
                f"at row {first_idx + 1}: {bad_val!r} ({total_bad} invalid row(s) total)"
            )


def apply_butterworth_lowpass(
    df: pd.DataFrame,
    column_mapping: dict[str, str],
    sampling_rate: float,
    filter_params: dict | None = None,
) -> pd.DataFrame:
    """Apply the standard 4-pole 5 Hz Butterworth low-pass to accel columns.

    ISO 17842-1 section I.2.1 mandates a single-pass filter, so the default
    implementation is causal sosfilt initialized to steady-state values[0]
    (zi = sosfilt_zi(sos) * values[0]) to prevent artificial t=0 step spikes
    on non-zero-offset signals (e.g. gravity baseline or biased waveforms).
    zero_phase=True switches to sosfiltfilt for exploratory work only (ADR-7).
    """
    params = dict(FILTER_DEFAULTS)
    if filter_params:
        params.update(filter_params)

    order = params["order"]
    cutoff = params["cutoff_hz"]
    if order < 1:
        raise ValueError(f"Filter order must be >= 1, got {order}")
    if cutoff <= 0:
        raise ValueError(f"Cutoff frequency must be positive, got {cutoff}")
    _validate_sampling_rate(sampling_rate)
    if cutoff >= sampling_rate / 2:
        raise ValueError(
            f"Cutoff {cutoff} Hz must be below Nyquist "
            f"{sampling_rate / 2} Hz for sampling_rate={sampling_rate}"
        )
    if len(df) < 2:
        raise ValueError(
            f"Signal must contain at least 2 samples for filtering, got {len(df)}"
        )

    sos = butter(
        int(order),
        float(cutoff),
        btype="low",
        output="sos",
        fs=float(sampling_rate),
    )

    accel_columns = [c for c in column_mapping.values() if c in df.columns]
    accel_columns = [c for c in accel_columns if c != TIME_COLUMN]
    if not accel_columns:
        raise ValueError(
            "No acceleration columns found via column_mapping "
            f"(mapping={column_mapping}, columns={list(df.columns)})"
        )

    _validate_finite_numeric(df, accel_columns)

    filtered = df.copy()
    method = "filtfilt" if params.get("zero_phase") else "sos"
    min_padlen = 3 * (2 * len(sos) + 1)
    if method == "filtfilt" and len(df) <= min_padlen:
        raise ValueError(
            f"Signal length ({len(df)}) is too short for zero-phase filtfilt "
            f"(need > {min_padlen} samples)"
        )

    zi_base = sosfilt_zi(sos) if method == "sos" else None
    for column in accel_columns:
        values = pd.to_numeric(filtered[column], errors="raise").to_numpy(dtype=float)
        if method == "filtfilt":
            values = sosfiltfilt(sos, values)
        else:
            values, _ = sosfilt(sos, values, zi=zi_base * values[0])
        filtered[column] = values
    return filtered


def convert_clock_timestamps(
    stamps: pd.Series,
    rollover_threshold_s: float = ROLLOVER_THRESHOLD_S,
) -> tuple[np.ndarray, dict]:
    """Convert a raw time column to seconds relative to the earliest sample.

    Supports:
    - Finite numeric seconds (pass-through relative to minimum).
    - IMU logger stamps ``HH:MM:SS(.mmm)? <mcu_counter_ms>``: extracts the
      trailing hardware millisecond counter (1 ms/tick, uniform 10 ms at
      100 Hz) to eliminate USB-serial wall-clock transfer jitter.
    """
    if rollover_threshold_s <= 0 or not np.isfinite(rollover_threshold_s):
        raise ValueError(
            "rollover_threshold_s must be finite and positive, "
            f"got {rollover_threshold_s}"
        )
    raw = stamps.reset_index(drop=True)
    if len(raw) == 0:
        raise ValueError("Time column is empty; at least 2 samples are required.")

    mcu_pattern = re.compile(
        r"^\d{1,2}:[0-5]\d:[0-5]\d(?:\.\d{1,3})?\s+(\d+)$"
    )
    numeric_series = pd.to_numeric(raw, errors="coerce")
    is_numeric = numeric_series.notna().to_numpy()

    seconds = np.empty(len(raw), dtype=float)
    has_mcu = False

    for index, value in enumerate(raw):
        if is_numeric[index]:
            num_val = float(numeric_series.iloc[index])
            if not np.isfinite(num_val):
                raise ValueError(
                    f"Non-finite time value (NaN/Inf) at line {index + 1}: {value!r}"
                )
            seconds[index] = num_val
            continue
        text = str(value).strip()
        match = mcu_pattern.match(text)
        if match is None:
            raise ValueError(
                f"Unparseable time value at line {index + 1}: {value!r}; "
                "expected HH:MM:SS.mmm <mcu_counter_ms> or numeric seconds"
            )
        seconds[index] = float(int(match.group(1))) * MCU_COUNTER_UNIT_S
        has_mcu = True

    if is_numeric.any() and has_mcu:
        first_numeric = int(np.flatnonzero(is_numeric)[0])
        first_mcu = int(np.flatnonzero(~is_numeric)[0])
        raise ValueError(
            "Mixed time column: numeric seconds and MCU counter stamps cannot be "
            f"combined (line {first_numeric + 1} is numeric "
            f"{raw.iloc[first_numeric]!r} but line {first_mcu + 1} is "
            f"logger stamp {raw.iloc[first_mcu]!r})"
        )

    jumps = np.diff(seconds)
    worst = int(np.argmin(jumps)) if jumps.size else -1
    if worst >= 0 and jumps[worst] < -rollover_threshold_s:
        raise ValueError(
            f"Hardware counter jumped backwards by {-jumps[worst]:.3f} s between lines "
            f"{worst + 1} and {worst + 2} ({seconds[worst]:.3f} -> "
            f"{seconds[worst + 1]:.3f}); rollover threshold is "
            f"{rollover_threshold_s} s"
        )

    seconds -= seconds.min()

    ties = int(len(seconds) - np.unique(seconds).size)
    metadata = {
        "time_format_detected": "mcu_counter" if has_mcu else "seconds",
        "time_base_used": "mcu_counter",
        "rows_in": int(len(raw)),
        "rows_out": int(len(raw)),
        "tied_stamps": ties,
        "rollover_threshold_s": float(rollover_threshold_s),
    }
    return seconds, metadata


def prepare_uniform_segment(
    df: pd.DataFrame,
    sampling_rate: float | None = None,
    gap_threshold_s: float = SEGMENT_GAP_THRESHOLD_S,
) -> tuple[pd.DataFrame, dict]:
    """Split recording on pauses > gap_threshold_s and resample onto a uniform grid.

    Selects the longest continuous ride segment so long pre-ride pauses
    (e.g. 5.7 min in Alpine R1) do not corrupt filtering, duration, or dose.
    If the selected segment is already uniformly sampled (within 1e-6 relative
    tolerance), samples pass through without interpolation.
    """
    if len(df) < 2:
        raise ValueError(
            f"Signal must contain at least 2 samples, got {len(df)}"
        )
    time = df[TIME_COLUMN].to_numpy(dtype=float)
    diffs = np.diff(time)
    gap_indices = np.flatnonzero(diffs > gap_threshold_s)
    max_gap_s = float(diffs.max()) if diffs.size else 0.0

    cuts = np.r_[0, gap_indices + 1, len(df)]
    segments = [(int(s), int(e)) for s, e in zip(cuts[:-1], cuts[1:])]
    best_idx = max(
        range(len(segments)),
        key=lambda i: (float(time[segments[i][1] - 1] - time[segments[i][0]]),
                       segments[i][1] - segments[i][0]),
    )
    seg_start, seg_end = segments[best_idx]
    seg = df.iloc[seg_start:seg_end].copy().reset_index(drop=True)
    t_seg = seg[TIME_COLUMN].to_numpy(dtype=float)

    t_unique, unique_idx = np.unique(t_seg, return_index=True)
    if t_unique.size < 2:
        raise ValueError(
            "Time column has no positive time steps in the active segment; "
            "cannot determine sampling rate."
        )

    if sampling_rate is not None:
        _validate_sampling_rate(sampling_rate)
        fs_used = float(sampling_rate)
    else:
        fs_used = _estimate_sampling_rate(pd.Series(t_unique))

    dt_u = 1.0 / fs_used
    dt_actual = np.diff(t_unique)
    already_uniform = (
        t_unique.size == t_seg.size
        and float(np.max(np.abs(dt_actual - dt_u))) <= 1e-6 * dt_u
    )

    rows_before = int(len(seg))
    if already_uniform:
        out = seg.copy()
        out[TIME_COLUMN] = t_seg - t_seg[0]
        resampled = False
    else:
        t_grid = np.arange(t_unique[0], t_unique[-1], dt_u)
        if t_grid.size < 2:
            t_grid = np.linspace(t_unique[0], t_unique[-1], max(2, int(round((t_unique[-1] - t_unique[0]) * fs_used)) + 1))
        data_out: dict[str, np.ndarray] = {TIME_COLUMN: t_grid - t_unique[0]}
        for axis in ACCELERATION_COLUMNS:
            if axis in seg.columns:
                vals = seg[axis].to_numpy(dtype=float)[unique_idx]
                data_out[axis] = np.interp(t_grid, t_unique, vals)
        out = pd.DataFrame(data_out)
        resampled = True

    seg_meta = {
        "sampling_rate": fs_used,
        "segments_found": len(segments),
        "selected_segment_index": int(best_idx),
        "dropped_segments": len(segments) - 1,
        "max_gap_s": max_gap_s,
        "gap_threshold_s": float(gap_threshold_s),
        "resampled": resampled,
        "rows_before_resample": rows_before,
        "rows_after_resample": int(len(out)),
    }
    return out.reset_index(drop=True), seg_meta


def standardize_signal_frame(
    df: pd.DataFrame,
    column_mapping: dict[str, str],
    sampling_rate: float | None = None,
    unit_conversions: dict[str, str] | None = None,
    axis_inversions: dict[str, bool] | None = None,
    rollover_threshold_s: float = ROLLOVER_THRESHOLD_S,
    resample_uniform: bool = False,
    gap_threshold_s: float = SEGMENT_GAP_THRESHOLD_S,
) -> tuple[pd.DataFrame, dict]:
    """Map a raw logger frame onto the canonical time/ax/ay/az layout.

    Applies MCU hardware counter timestamp parsing (or numeric seconds),
    finite-number validation, unit conversion (e.g. m/s² -> g), per-axis
    sign inversion, and optional gap-splitting + uniform resampling.
    """
    if column_mapping is None:
        raise ValueError("column_mapping must not be None; use {} for canonical input")
    if len(df) < 2:
        raise ValueError(
            f"Signal must contain at least 2 samples, got {len(df)}"
        )
    missing = [m for m in column_mapping.values() if m not in df.columns]
    if missing:
        raise ValueError(
            f"column_mapping refers to missing columns: {missing}; "
            f"available: {list(df.columns)}"
        )
    frame = df.rename(columns={v: k for k, v in column_mapping.items()})

    standard_columns = [TIME_COLUMN, *ACCELERATION_COLUMNS]
    missing_accel = [c for c in ACCELERATION_COLUMNS if c not in frame.columns]
    if missing_accel:
        raise ValueError(
            f"Standard columns missing after mapping: {missing_accel}"
        )

    _validate_finite_numeric(frame, list(ACCELERATION_COLUMNS))
    for axis in ACCELERATION_COLUMNS:
        frame[axis] = pd.to_numeric(frame[axis], errors="raise").to_numpy(dtype=float)

    time_metadata: dict = {}
    if TIME_COLUMN in frame.columns:
        seconds, time_metadata = convert_clock_timestamps(
            frame[TIME_COLUMN],
            rollover_threshold_s=rollover_threshold_s,
        )
        frame[TIME_COLUMN] = seconds
        frame = frame.sort_values(TIME_COLUMN, kind="stable").reset_index(drop=True)
        if sampling_rate is None:
            sampling_rate = _estimate_sampling_rate(frame[TIME_COLUMN])
        else:
            _validate_sampling_rate(sampling_rate)
        applied_sampling_rate = float(sampling_rate)
    elif sampling_rate is not None:
        _validate_sampling_rate(sampling_rate)
        frame[TIME_COLUMN] = np.arange(len(frame)) / float(sampling_rate)
        applied_sampling_rate = float(sampling_rate)
        time_metadata = {
            "time_format_detected": "synthetic",
            "time_base_used": "mcu_counter",
        }
    else:
        raise ValueError(
            "Neither a time column nor a sampling_rate was provided; "
            "cannot reconstruct the time base. Supply one of them."
        )

    conversions_applied: dict[str, str] = {}
    if unit_conversions:
        for axis, conversion in unit_conversions.items():
            if axis not in frame.columns:
                raise ValueError(f"Unit conversion target {axis!r} is not a column")
            if conversion == "m/s2_to_g":
                frame[axis] = frame[axis].to_numpy(dtype=float) / MS2_TO_G
                conversions_applied[axis] = conversion
            else:
                raise ValueError(f"Unsupported unit conversion: {conversion!r}")

    inversions_applied: dict[str, bool] = {}
    if axis_inversions:
        for axis, invert in axis_inversions.items():
            if axis not in frame.columns:
                raise ValueError(f"Inversion target {axis!r} is not a column")
            if invert:
                frame[axis] = -frame[axis].to_numpy(dtype=float)
            inversions_applied[axis] = bool(invert)

    out_frame = frame[standard_columns].reset_index(drop=True)
    seg_meta: dict = {
        "segments_found": 1,
        "selected_segment_index": 0,
        "dropped_segments": 0,
        "max_gap_s": 0.0,
        "gap_threshold_s": float(gap_threshold_s),
        "resampled": False,
        "rows_before_resample": int(len(out_frame)),
        "rows_after_resample": int(len(out_frame)),
    }
    if resample_uniform:
        out_frame, seg_meta = prepare_uniform_segment(
            out_frame,
            sampling_rate=applied_sampling_rate if sampling_rate is not None else None,
            gap_threshold_s=gap_threshold_s,
        )
        applied_sampling_rate = seg_meta["sampling_rate"]

    metadata = {
        "sampling_rate": applied_sampling_rate,
        "mapped_columns": dict(column_mapping),
        "unit_conversions": conversions_applied,
        "axis_inversions": inversions_applied,
    }
    if time_metadata:
        metadata.update(time_metadata)
        metadata["time_column"] = column_mapping.get("time", TIME_COLUMN)
    metadata.update(seg_meta)
    return out_frame, metadata


def _estimate_sampling_rate(time_values: pd.Series) -> float:
    """Infer fs as inverse of the median positive time step (robust to dropouts)."""
    time = time_values.to_numpy(dtype=float)
    if time.size < 2:
        raise ValueError("Need at least 2 time samples to estimate fs")
    steps = np.diff(time)
    positive = steps[steps > 0]
    if positive.size == 0:
        raise ValueError("Time column is non-increasing; cannot estimate fs")
    median_step = float(np.median(positive))
    if median_step <= 0:
        raise ValueError("Median time step is not positive; cannot estimate fs")
    return 1.0 / median_step


def _validate_sampling_rate(sampling_rate: float) -> None:
    value = float(sampling_rate)
    if not np.isfinite(value) or value <= 0:
        raise ValueError(f"sampling_rate must be finite and positive, got {sampling_rate}")
