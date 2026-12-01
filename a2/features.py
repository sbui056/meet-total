"""DOTS points and next-meet examples built only from a lifter's earlier meets."""
import numpy as np
import pandas as pd

DOTS_COEF = {
    "M": (-307.75076, 24.0900756, -0.1918759221, 0.0007391293, -0.000001093),
    "F": (-57.96288, 13.6175032, -0.1126655495, 0.0005158568, -0.0000010706),
}
DOTS_BW_RANGE = {"M": (40.0, 210.0), "F": (40.0, 150.0)}

TRAIN_END = pd.Timestamp("2023-01-01")
VAL_END = pd.Timestamp("2024-01-01")


def dots_denominator(bw, sex):
    """DOTS polynomial in bodyweight (clamped to the formula's range)."""
    bw = np.asarray(bw, dtype=float)
    sex = np.asarray(sex)
    out = np.full(bw.shape, np.nan)
    for s, (a, b, c, d, e) in DOTS_COEF.items():
        m = sex == s
        lo, hi = DOTS_BW_RANGE[s]
        x = np.clip(bw[m], lo, hi)
        out[m] = a + b * x + c * x**2 + d * x**3 + e * x**4
    return out


def dots(total, bw, sex):
    return np.asarray(total, dtype=float) * 500.0 / dots_denominator(bw, sex)


TREND_CLIP = 100.0  # kg/year; meets a few days apart otherwise give absurd slopes


def _trend(df, g, k=3):
    """Least-squares slope (kg/year) of total vs. date over the last k prior meets,
    clipped to +-TREND_CLIP."""
    xs, ys = [], []
    for lag in range(1, k + 1):
        same = df["Name"].shift(lag).eq(df["Name"]).to_numpy()
        x = (df["Date"].shift(lag) - df["Date"]).dt.days.to_numpy() / 365.25
        y = df["TotalKg"].shift(lag).to_numpy()
        xs.append(np.where(same, x, np.nan))
        ys.append(np.where(same, y, np.nan))
    x, y = np.vstack(xs), np.vstack(ys)
    ok = ~np.isnan(x)
    n = ok.sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        xm = np.nansum(x, axis=0) / n
        ym = np.nansum(y, axis=0) / n
        sxy = np.nansum((x - xm) * (y - ym), axis=0)
        sxx = np.nansum((x - xm) ** 2, axis=0)
        slope = np.where((n >= 2) & (sxx > 1e-12), sxy / sxx, 0.0)
    return np.clip(slope, -TREND_CLIP, TREND_CLIP)


def build_examples(df):
    """One row per meet after a lifter's first: features from earlier meets only.

    Expects `clean()` output (one row per Name/Date, sorted by Name, Date).
    """
    df = df.sort_values(["Name", "Date"]).reset_index(drop=True)
    g = df.groupby("Name", sort=False)
    prev = g.shift(1)
    out = pd.DataFrame({
        "Name": df["Name"],
        "Date": df["Date"],
        "TotalKg": df["TotalKg"],
        "prev_total": prev["TotalKg"],
        "prev_squat": prev["Best3SquatKg"],
        "prev_bench": prev["Best3BenchKg"],
        "prev_deadlift": prev["Best3DeadliftKg"],
        "best_total": g["TotalKg"].cummax().groupby(df["Name"], sort=False).shift(1),
        "mean_total": ((g["TotalKg"].cumsum() - df["TotalKg"])
                       / g.cumcount().replace(0, np.nan)),
        "n_prior": g.cumcount(),
        "days_since_last": (df["Date"] - prev["Date"]).dt.days,
        "days_since_first": (df["Date"] - g["Date"].transform("first")).dt.days,
        "BodyweightKg": df["BodyweightKg"],
        "bw_delta": df["BodyweightKg"] - prev["BodyweightKg"],
        "Age": df["Age"],
        "age_missing": df["Age"].isna().astype(int),
        "Sex": df["Sex"],
        "Equipment": df["Equipment"],
        "equip_changed": (df["Equipment"] != prev["Equipment"]).astype(int),
        "prev_dots": dots(prev["TotalKg"], prev["BodyweightKg"], df["Sex"]),
        "trend": _trend(df, g),
        "Tested": (df["Tested"] == "Yes").astype(int),
        "Federation": df["Federation"].astype(str),
    })
    out["delta"] = out["TotalKg"] - out["prev_total"]
    out["split"] = np.where(out["Date"] < TRAIN_END, "train",
                            np.where(out["Date"] < VAL_END, "val", "test"))
    return out[out["n_prior"] >= 1].reset_index(drop=True)


def drop_outliers(ex, lo=0.5, hi=2.0):
    """Drop pairs whose total ratio is implausible (likely two people sharing a name).

    Uses the target, so call it on train and validation only.
    """
    r = ex["TotalKg"] / ex["prev_total"]
    keep = (r >= lo) & (r <= hi)
    return ex[keep], int((~keep).sum())
