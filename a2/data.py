"""Load and clean the OpenPowerlifting bulk CSV (snapshot 2026-11-28, public domain)."""
import os
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
# Download https://openpowerlifting.gitlab.io/opl-csv/files/openpowerlifting-latest.zip and unzip it into data/,
# or point OPL_CSV at the CSV. The results here use the snapshot of 2026-11-28.
DATA_CSV = Path(os.environ.get("OPL_CSV", REPO_ROOT / "data" / "openpowerlifting-2026-11-28"
                                          / "openpowerlifting-2026-11-28-8f6b8c6a.csv"))

USECOLS = ["Name", "Sex", "Event", "Equipment", "Age", "BodyweightKg",
           "Best3SquatKg", "Best3BenchKg", "Best3DeadliftKg", "TotalKg", "Place",
           "Dots", "Tested", "Country", "Federation", "Date", "MeetName"]

INVALID_PLACES = {"DQ", "DD", "G", "NS"}
LIFTS = ["Best3SquatKg", "Best3BenchKg", "Best3DeadliftKg"]


def load_raw(path=DATA_CSV, usecols=USECOLS):
    df = pd.read_csv(path, usecols=usecols, low_memory=False)
    df["Date"] = pd.to_datetime(df["Date"])
    return df


def clean(df):
    """Keep valid full-power results, one row per lifter per date.

    Returns the cleaned frame (sorted by Name, Date, MeetName) and a log of
    (step, rows remaining).
    """
    log = [("All results", len(df))]
    df = df[df["Event"] == "SBD"]
    log.append(("Full power (squat, bench, deadlift)", len(df)))
    df = df[(df["TotalKg"] > 0) & ~df["Place"].astype(str).isin(INVALID_PLACES)]
    log.append(("Valid total (not DQ, guest or no-show)", len(df)))
    df = df[df["Sex"].isin(["M", "F"])]
    log.append(("Sex M or F (DOTS defined)", len(df)))

    # Several divisions or cross-listed meets on one date: keep the best total.
    df = (df.sort_values(["Name", "Date", "TotalKg", "MeetName"],
                         ascending=[True, True, False, True])
            .drop_duplicates(["Name", "Date"], keep="first"))
    log.append(("One row per lifter per date (highest total)", len(df)))

    # The same meet listed twice a few days apart: identical lifts, gap <= 3 days.
    df = df.sort_values(["Name", "Date"]).reset_index(drop=True)
    same_name = df["Name"].eq(df["Name"].shift())
    gap = (df["Date"] - df["Date"].shift()).dt.days
    same_lifts = pd.Series(True, index=df.index)
    for col in LIFTS + ["TotalKg"]:
        prev = df[col].shift()
        same_lifts &= (df[col] == prev) | (df[col].isna() & prev.isna())
    relisted = same_name & (gap <= 3) & same_lifts
    df = df[~relisted]
    log.append(("Drop meets re-listed within 3 days", len(df)))

    df = df.sort_values(["Name", "Date", "MeetName"]).reset_index(drop=True)
    return df, log
