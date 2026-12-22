"""How much more often companies with a flag closed, as observed or with other things held equal."""
import numpy as np

Z = 1.96


def fit(X, y, groups):
    """Logistic regression by Newton's method, with a covariance that allows for related rows within a group."""
    beta = np.zeros(X.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ beta))
        hessian = X.T @ (X * (p * (1 - p))[:, None])
        step = np.linalg.solve(hessian, X.T @ (y - p))
        beta += step
        if np.abs(step).max() < 1e-8:
            break
    else:
        raise RuntimeError("the logistic regression did not converge")
    _, g = np.unique(groups, return_inverse=True)
    residual = y - 1 / (1 + np.exp(-X @ beta))
    scores = np.column_stack([np.bincount(g, residual * X[:, j]) for j in range(X.shape[1])])
    bread, n = np.linalg.inv(hessian), len(scores)
    return beta, bread @ (scores.T @ scores) @ bread * n / (n - 1)


def compare(flag, y, groups, covariates=None):
    """Share of closed companies if all had the flag and if none had it, everything else as it is."""
    y, n = np.asarray(y, float), len(y)
    X = np.column_stack([np.ones(n), np.asarray(flag, float), *([] if covariates is None else [np.asarray(covariates, float)])])
    beta, cov = fit(X, y, groups)
    share, slope = {}, {}
    for value in (0, 1):
        X[:, 1] = value
        p = 1 / (1 + np.exp(-X @ beta))
        share[value], slope[value] = p.mean(), (X * (p * (1 - p))[:, None]).mean(0)
    # delta method
    d = slope[1] - slope[0]
    r = slope[1] / share[1] - slope[0] / share[0]
    half, log_ratio, log_half = Z * np.sqrt(d @ cov @ d), np.log(share[1] / share[0]), Z * np.sqrt(r @ cov @ r)
    out = {"with": share[1], "without": share[0], "difference": share[1] - share[0],
           "difference_low": share[1] - share[0] - half, "difference_high": share[1] - share[0] + half,
           "ratio": np.exp(log_ratio), "ratio_low": np.exp(log_ratio - log_half), "ratio_high": np.exp(log_ratio + log_half)}
    return {k: float(v) for k, v in out.items()}
