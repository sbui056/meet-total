import numpy as np
import pandas as pd

from a2.data import clean


def row(name, date, total, event="SBD", place="1", sex="M", meet="Meet A",
        sq=None, bp=None, dl=None):
    sq = total * 0.35 if sq is None else sq
    bp = total * 0.25 if bp is None else bp
    dl = total - sq - bp if dl is None else dl
    return dict(Name=name, Sex=sex, Event=event, Equipment="Raw", Age=30.0,
                BodyweightKg=90.0, Best3SquatKg=sq, Best3BenchKg=bp,
                Best3DeadliftKg=dl, TotalKg=total, Place=place, Dots=300.0,
                Tested="Yes", Country="USA", Federation="FED",
                Date=pd.Timestamp(date), MeetName=meet)


def frame(rows):
    return pd.DataFrame(rows)


def test_clean_keeps_only_valid_sbd():
    df = frame([
        row("A", "2020-01-01", 500),
        row("B", "2020-01-01", 200, event="B"),
        row("C", "2020-01-01", np.nan),
        row("D", "2020-01-01", 400, place="DQ"),
        row("E", "2020-01-01", 400, sex="Mx"),
        row("F", "2020-01-01", 0),
        row("G", "2020-01-01", 450, place="G"),
        row("H", "2020-01-01", 450, place="NS"),
    ])
    out, _ = clean(df)
    assert list(out["Name"]) == ["A"]


def test_clean_dedups_divisions():
    df = frame([
        row("A", "2020-01-01", 500, meet="Meet A"),
        row("A", "2020-01-01", 510, meet="Meet B"),
    ])
    out, _ = clean(df)
    assert len(out) == 1
    assert out["TotalKg"].iloc[0] == 510


def test_clean_drops_relisted_meet():
    lifts = dict(sq=200, bp=120, dl=230)
    df = frame([
        row("A", "2020-01-01", 550, **lifts),
        row("A", "2020-01-04", 550, meet="Relisted", **lifts),
        row("B", "2020-01-01", 550, **lifts),
        row("B", "2020-01-05", 550, meet="Next", **lifts),
    ])
    out, _ = clean(df)
    assert list(out.loc[out.Name == "A", "Date"]) == [pd.Timestamp("2020-01-01")]
    assert len(out[out.Name == "B"]) == 2


def test_clean_sorted_and_log():
    df = frame([
        row("B", "2021-01-01", 500),
        row("A", "2022-01-01", 520),
        row("A", "2020-01-01", 480),
        row("B", "2019-01-01", 450),
    ])
    out, log = clean(df)
    keys = list(zip(out["Name"], out["Date"]))
    assert keys == sorted(keys)
    assert log[-1][1] == len(out)
    assert out.index.equals(pd.RangeIndex(len(out)))
