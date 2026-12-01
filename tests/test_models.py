import numpy as np
import pandas as pd

from a2.models import (bootstrap_mae, fit_bias_model, fit_lgbm, fit_lgbm_quantiles,
                       fit_linear, metrics, pred_dots_adjusted, pred_global_mean,
                       pred_last, pred_personal_mean)


def examples(n=60, seed=0, names=("A", "B", "C")):
    rng = np.random.default_rng(seed)
    prev = rng.uniform(300, 700, n)
    delta = rng.normal(10, 15, n)
    return pd.DataFrame({
        "Name": rng.choice(list(names), n), "TotalKg": prev + delta, "prev_total": prev,
        "prev_squat": prev * .35, "prev_bench": prev * .25, "prev_deadlift": prev * .4,
        "best_total": prev + 5, "mean_total": prev - 10, "n_prior": rng.integers(1, 10, n),
        "days_since_last": rng.integers(30, 800, n), "days_since_first": rng.integers(800, 3000, n),
        "BodyweightKg": rng.uniform(55, 120, n), "bw_delta": rng.normal(0, 3, n),
        "Age": rng.uniform(18, 60, n), "age_missing": 0,
        "Sex": rng.choice(["M", "F"], n), "Equipment": rng.choice(["Raw", "Wraps", "Single-ply"], n),
        "equip_changed": 0, "prev_dots": prev * .6, "trend": rng.normal(0, 20, n),
        "Tested": 1, "Federation": rng.choice(["F1", "F2"], n), "delta": delta,
        "Date": pd.Timestamp("2020-01-01") + pd.to_timedelta(rng.integers(0, 1500, n), "D"),
    })


def test_metrics_values():
    m = metrics(np.array([100.0, 200.0]), np.array([102.0, 190.0]))
    assert m["mae"] == 6.0
    assert abs(m["rmse"] - np.sqrt(52)) < 1e-9
    assert m["within_2_5"] == 0.5


def test_pred_last():
    ex = examples()
    assert np.array_equal(pred_last(ex, ex), ex.prev_total.to_numpy())


def test_global_and_personal_mean():
    ex = examples()
    assert np.allclose(pred_global_mean(ex, ex), ex.TotalKg.mean())
    assert np.array_equal(pred_personal_mean(ex, ex), ex.mean_total.to_numpy())


def test_dots_adjusted_same_bw_is_last():
    ex = examples()
    ex["bw_delta"] = 0.0
    assert np.allclose(pred_dots_adjusted(ex, ex), ex.prev_total)


def test_dots_adjusted_heavier_predicts_more():
    ex = examples()
    ex["bw_delta"] = 5.0
    assert (pred_dots_adjusted(ex, ex) > ex.prev_total).all()


def test_dots_adjusted_missing_bw():
    ex = examples()
    ex.loc[0, "bw_delta"] = np.nan
    ex.loc[1, "BodyweightKg"] = np.nan
    p = pred_dots_adjusted(ex, ex)
    assert p[0] == ex.prev_total[0] and p[1] == ex.prev_total[1]


def test_bias_model_unseen_lifter():
    tr = examples(names=("A", "B"))
    te = examples(seed=1, names=("C",))
    m = fit_bias_model(tr, lam=5)
    assert np.allclose(m.predict(te), te.prev_total + m.alpha)


def test_bias_model_recovers_bias():
    ex = pd.DataFrame({"Name": ["A"] * 20 + ["B"] * 20, "prev_total": 500.0,
                       "delta": [10.0] * 20 + [-10.0] * 20})
    ex["TotalKg"] = ex.prev_total + ex.delta
    m = fit_bias_model(ex, lam=0)
    assert abs((m.beta["A"] - m.beta["B"]) - 20) < 0.5


def test_bootstrap_identical_models():
    rng = np.random.default_rng(0)
    y = rng.uniform(300, 600, 500)
    p = y + rng.normal(0, 20, 500)
    ci = bootstrap_mae(y, {"last": p, "copy": p.copy()}, ref="last", n=200)
    lo, hi = ci["copy"]["diff_ci"]
    assert lo <= 0 <= hi
    assert ci["last"]["mae_ci"][0] < np.mean(np.abs(p - y)) < ci["last"]["mae_ci"][1]


def test_linear_handles_nan_age():
    tr, te = examples(), examples(seed=1)
    te.loc[0, "Age"] = np.nan
    te.loc[1, "prev_squat"] = np.nan
    for alpha in (0.0, 10.0):
        p = fit_linear(tr, alpha=alpha).predict(te)
        assert np.isfinite(p).all() and len(p) == len(te)


def test_lgbm_unseen_categories():
    tr, va, te = examples(200), examples(100, seed=1), examples(50, seed=2)
    te.loc[0, "Federation"] = "NEWFED"
    te.loc[1, "Equipment"] = "Multi-ply"
    m = fit_lgbm(tr, va, params={"min_data_in_leaf": 5}, num_iter=20)
    p = m.predict(te)
    assert np.isfinite(p).all() and m.best_iter == 20
    q = fit_lgbm_quantiles(tr, va, best_iter=20, params={"min_data_in_leaf": 5})
    lo, hi = q.predict(te)
    assert (lo <= hi).all()
