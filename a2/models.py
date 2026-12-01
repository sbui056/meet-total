"""Metrics, baselines and models for next-meet total prediction.

Every model predicts the change from the last total (`delta`) and reports totals.
"""
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, Ridge

from a2.features import dots_denominator


# ---------------------------------------------------------------- metrics
def metrics(y, yhat):
    y, yhat = np.asarray(y, float), np.asarray(yhat, float)
    err = yhat - y
    return {"mae": float(np.mean(np.abs(err))),
            "rmse": float(np.sqrt(np.mean(err ** 2))),
            "within_2_5": float(np.mean(np.abs(err) <= 0.025 * y))}


def bootstrap_mae(y, preds, ref="last", n=1000, seed=0):
    """MAE 95% CI per model and paired 95% CI of (model MAE - ref MAE)."""
    y = np.asarray(y, float)
    names = list(preds)
    err = np.vstack([np.abs(np.asarray(preds[k], float) - y) for k in names])
    rng = np.random.default_rng(seed)
    boot = np.empty((n, len(names)))
    for b in range(n):
        idx = rng.integers(0, len(y), len(y))
        boot[b] = err[:, idx].mean(axis=1)
    r = names.index(ref)
    out = {}
    for i, k in enumerate(names):
        diff = boot[:, i] - boot[:, r]
        out[k] = {"mae": float(err[i].mean()),
                  "mae_ci": [float(v) for v in np.percentile(boot[:, i], [2.5, 97.5])],
                  "diff": float(err[i].mean() - err[r].mean()),
                  "diff_ci": [float(v) for v in np.percentile(diff, [2.5, 97.5])]}
    return out


# ---------------------------------------------------------------- baselines
def pred_global_mean(train_df, df):
    return np.full(len(df), train_df["TotalKg"].mean())


def pred_last(train_df, df):
    return df["prev_total"].to_numpy(dtype=float)


def pred_personal_mean(train_df, df):
    return df["mean_total"].to_numpy(dtype=float)


def pred_dots_adjusted(train_df, df):
    """Hold last meet's DOTS fixed and rescale to today's bodyweight."""
    bw_now = df["BodyweightKg"].to_numpy(dtype=float)
    bw_prev = bw_now - df["bw_delta"].to_numpy(dtype=float)
    sex = df["Sex"].to_numpy()
    ratio = dots_denominator(bw_now, sex) / dots_denominator(bw_prev, sex)
    last = df["prev_total"].to_numpy(dtype=float)
    return np.where(np.isfinite(ratio), last * ratio, last)


# ---------------------------------------------------------------- linear / ridge
LINEAR_FEATURES = ["prev_total", "prev_squat", "prev_bench", "prev_deadlift",
                   "best_total", "mean_total", "log_n_prior", "log_days_since_last",
                   "days_since_first", "BodyweightKg", "bw_delta", "Age", "age_sq",
                   "age_missing", "equip_changed", "prev_dots", "trend", "Tested"]
CATEGORICAL = ["Sex", "Equipment"]


def _numeric(df):
    X = pd.DataFrame(index=df.index)
    for c in LINEAR_FEATURES:
        if c == "log_n_prior":
            X[c] = np.log1p(df["n_prior"])
        elif c == "log_days_since_last":
            X[c] = np.log1p(df["days_since_last"].clip(lower=0))
        elif c == "age_sq":
            X[c] = df["Age"] ** 2
        else:
            X[c] = df[c]
    return X.astype(float)


def design_matrix(df, fit_state=None):
    """Numeric features (train-median imputed; `age_missing` flags missing age),
    one-hot Sex and Equipment (first category dropped), standardized with train stats."""
    X = _numeric(df)
    if fit_state is None:
        fit_state = {"median": X.median(),
                     "cats": {c: sorted(df[c].astype(str).unique()) for c in CATEGORICAL}}
    X = X.fillna(fit_state["median"]).fillna(0.0)
    for c, levels in fit_state["cats"].items():
        v = df[c].astype(str)
        for lev in levels[1:]:
            X[f"{c}={lev}"] = (v == lev).astype(float)
    if "mean" not in fit_state:
        fit_state["mean"] = X.mean()
        fit_state["std"] = X.std().replace(0, 1.0).fillna(1.0)
    X = (X - fit_state["mean"]) / fit_state["std"]
    fit_state["columns"] = list(X.columns)
    return X.to_numpy(), fit_state


class LinearDeltaModel:
    def __init__(self, est, state):
        self.est, self.state = est, state

    def predict(self, df):
        X, _ = design_matrix(df, self.state)
        return df["prev_total"].to_numpy(float) + self.est.predict(X)

    def coefficients(self):
        return pd.Series(self.est.coef_, index=self.state["columns"])


def fit_linear(train_df, alpha=0.0):
    X, state = design_matrix(train_df)
    est = LinearRegression() if alpha == 0 else Ridge(alpha=alpha)
    est.fit(X, train_df["delta"].to_numpy(float))
    return LinearDeltaModel(est, state)


# ---------------------------------------------------------------- bias model
class BiasModel:
    def __init__(self, alpha, beta):
        self.alpha, self.beta = alpha, beta

    def predict(self, df):
        b = df["Name"].map(self.beta).fillna(0.0).to_numpy()
        return df["prev_total"].to_numpy(float) + self.alpha + b


def fit_bias_model(train_df, lam, iters=10):
    """delta ~ alpha + beta[lifter], with L2 penalty lam on beta (course bias model).
    Lifters unseen in training get beta = 0."""
    codes, names = pd.factorize(train_df["Name"])
    delta = train_df["delta"].to_numpy(float)
    n_u = np.bincount(codes, minlength=len(names))
    beta = np.zeros(len(names))
    alpha = 0.0
    for _ in range(iters):
        alpha = float(np.mean(delta - beta[codes]))
        beta = np.bincount(codes, weights=delta - alpha, minlength=len(names)) / (lam + n_u)
    return BiasModel(alpha, pd.Series(beta, index=names))


# ---------------------------------------------------------------- LightGBM
LGBM_NUMERIC = ["prev_total", "prev_squat", "prev_bench", "prev_deadlift", "best_total",
                "mean_total", "n_prior", "days_since_last", "days_since_first",
                "BodyweightKg", "bw_delta", "Age", "equip_changed", "prev_dots",
                "trend", "Tested", "year"]
LGBM_CATEGORICAL = ["Sex", "Equipment", "Federation"]
DEFAULT_LGBM = {"objective": "l1", "learning_rate": 0.05, "num_leaves": 127,
                "min_data_in_leaf": 200, "feature_fraction": 0.9, "bagging_fraction": 0.8,
                "bagging_freq": 1, "num_threads": 8, "seed": 0, "verbose": -1}


def _lgbm_frame(df, cats, drop):
    X = pd.DataFrame(index=df.index)
    for c in LGBM_NUMERIC:
        if c in drop:
            continue
        X[c] = df["Date"].dt.year if c == "year" else df[c]
    for c in LGBM_CATEGORICAL:
        if c in drop:
            continue
        v = df[c].astype(str)
        if c == "Federation":
            v = v.where(v.isin(cats[c]), "other")
        X[c] = pd.Categorical(v, categories=cats[c])
    return X


def _lgbm_cats(train_df):
    fed = train_df["Federation"].astype(str).value_counts().index[:50].tolist() + ["other"]
    return {"Sex": sorted(train_df["Sex"].astype(str).unique()),
            "Equipment": sorted(train_df["Equipment"].astype(str).unique()),
            "Federation": fed}


class LGBMDeltaModel:
    def __init__(self, booster, cats, drop, best_iter):
        self.booster, self.cats, self.drop, self.best_iter = booster, cats, drop, best_iter

    def predict(self, df):
        X = _lgbm_frame(df, self.cats, self.drop)
        return df["prev_total"].to_numpy(float) + self.booster.predict(
            X, num_iteration=self.best_iter)


def fit_lgbm(train_df, val_df, params=None, num_iter=None, drop=()):
    """Gradient boosting on delta. Early stopping on validation MAE unless num_iter is given."""
    p = {**DEFAULT_LGBM, **(params or {})}
    drop = list(drop)
    cats = _lgbm_cats(train_df)
    dtr = lgb.Dataset(_lgbm_frame(train_df, cats, drop), train_df["delta"].to_numpy(float))
    if num_iter is None:
        dva = lgb.Dataset(_lgbm_frame(val_df, cats, drop), val_df["delta"].to_numpy(float),
                          reference=dtr)
        booster = lgb.train({**p, "metric": "l1"}, dtr, num_boost_round=3000, valid_sets=[dva],
                            callbacks=[lgb.early_stopping(100, verbose=False)])
        best = booster.best_iteration
    else:
        booster = lgb.train(p, dtr, num_boost_round=num_iter)
        best = num_iter
    return LGBMDeltaModel(booster, cats, drop, best)


class QuantilePair:
    def __init__(self, lo, hi):
        self.lo, self.hi = lo, hi

    def predict(self, df):
        a, b = self.lo.predict(df), self.hi.predict(df)
        return np.minimum(a, b), np.maximum(a, b)


def fit_lgbm_quantiles(train_df, val_df, best_iter, alphas=(0.1, 0.9), params=None):
    """Two quantile models giving an 80% interval for the next total."""
    models = [fit_lgbm(train_df, val_df, {**(params or {}), "objective": "quantile",
                                          "alpha": a}, num_iter=best_iter) for a in alphas]
    return QuantilePair(*models)
