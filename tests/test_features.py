import numpy as np
import pandas as pd

from a2.features import build_examples, dots, drop_outliers


def meet(name, date, total, bw=90.0, sex="M", equip="Raw"):
    return dict(Name=name, Sex=sex, Equipment=equip, Age=30.0, BodyweightKg=bw,
                Best3SquatKg=total * 0.35, Best3BenchKg=total * 0.25,
                Best3DeadliftKg=total * 0.40, TotalKg=float(total), Tested="Yes",
                Federation="FED", Date=pd.Timestamp(date), MeetName="m")


def test_dots_matches_dataset():
    got = dots(np.array([455.0, 567.5, 262.5]), np.array([88.1, 116.8, 56.0]),
               np.array(["M", "M", "F"]))
    assert np.all(np.abs(got - np.array([297.43, 328.92, 304.27])) < 0.05)


def test_no_leakage():
    df = pd.DataFrame([meet("A", "2018-01-01", 400), meet("A", "2019-01-01", 420),
                       meet("A", "2020-01-01", 1000)])
    ex = build_examples(df).reset_index(drop=True)
    assert len(ex) == 2
    first, second = ex.iloc[0], ex.iloc[1]
    assert (first.prev_total, first.best_total, first.n_prior) == (400, 400, 1)
    assert (second.best_total, second.mean_total, second.n_prior) == (420, 410, 2)
    assert first.TotalKg == 420 and second.TotalKg == 1000
    feats = ex.drop(columns=["TotalKg", "delta"]).select_dtypes("number")
    assert not (feats == 1000).any().any()
    assert not (feats.abs() > 999).any().any()


def test_first_meet_has_no_example():
    df = pd.DataFrame([meet("A", "2018-01-01", 400)])
    assert len(build_examples(df)) == 0


def test_split_dates():
    df = pd.DataFrame([meet("A", "2020-01-01", 400), meet("A", "2022-12-31", 410),
                       meet("A", "2023-06-01", 420), meet("A", "2024-01-01", 430)])
    ex = build_examples(df)
    assert list(ex["split"]) == ["train", "val", "test"]


def test_trend_slope():
    # totals 400, 420, 440 one year apart -> 20 kg/year before the 4th meet
    df = pd.DataFrame([meet("A", f"{y}-01-01", t) for y, t in
                       [(2015, 400), (2016, 420), (2017, 440), (2018, 450)]])
    ex = build_examples(df).reset_index(drop=True)
    assert ex.trend.iloc[0] == 0
    assert abs(ex.trend.iloc[2] - 20) < 0.1


def test_drop_outliers():
    ex = pd.DataFrame({"TotalKg": [40.0, 110.0, 250.0], "prev_total": [100.0] * 3})
    kept, n = drop_outliers(ex)
    assert n == 2 and list(kept.TotalKg) == [110.0]


def test_trend_clipped_for_close_meets():
    df = pd.DataFrame([meet("A", "2019-01-01", 400), meet("A", "2019-01-08", 450),
                       meet("A", "2019-06-01", 460)])
    ex = build_examples(df).reset_index(drop=True)
    assert ex.trend.iloc[1] == 100.0
