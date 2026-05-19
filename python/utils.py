import numpy as np
import pandas as pd
from scipy import stats


def two_proportion_z_test(x_a, n_a, x_b, n_b):
    p_a = x_a / n_a
    p_b = x_b / n_b
    p_pool = (x_a + x_b) / (n_a + n_b)
    se = np.sqrt(p_pool * (1 - p_pool) * (1.0 / n_a + 1.0 / n_b))
    z = (p_b - p_a) / se if se > 0 else 0.0
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))
    return z, p_value


def wilson_ci(x, n, alpha=0.05):
    if n == 0:
        return (np.nan, np.nan)
    z = stats.norm.ppf(1 - alpha / 2)
    p = x / n
    denom = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def proportion_test(x_a, n_a, x_b, n_b, alpha=0.05):
    p_a = x_a / n_a
    p_b = x_b / n_b
    z_stat, p_value = two_proportion_z_test(x_a, n_a, x_b, n_b)
    return {
        'rate_control': p_a,
        'rate_treatment': p_b,
        'ci_control': wilson_ci(x_a, n_a, alpha),
        'ci_treatment': wilson_ci(x_b, n_b, alpha),
        'abs_lift': p_b - p_a,
        'rel_lift': (p_b - p_a) / p_a if p_a > 0 else np.nan,
        'z_stat': z_stat,
        'p_value': p_value,
        'n_control': n_a,
        'n_treatment': n_b,
    }


def srm_test(n_a, n_b, expected_ratio=0.5):
    observed = np.array([n_a, n_b])
    total = n_a + n_b
    expected = np.array([total * expected_ratio, total * (1 - expected_ratio)])
    chi2, p_value = stats.chisquare(observed, expected)
    return {
        'chi2': chi2,
        'p_value': p_value,
        'srm_detected': p_value < 0.001,
        'observed_ratio_control': n_a / total,
        'observed_ratio_treatment': n_b / total,
    }


def cohens_h(p1, p2):
    return 2 * np.arcsin(np.sqrt(p2)) - 2 * np.arcsin(np.sqrt(p1))


def post_hoc_power(p1, p2, n_per_group, alpha=0.05):
    h = abs(cohens_h(p1, p2))
    z_alpha = stats.norm.ppf(1 - alpha / 2)
    z_beta = h * np.sqrt(n_per_group / 2) - z_alpha
    return float(stats.norm.cdf(z_beta))


def required_sample_size(p1, mde, alpha=0.05, power=0.8):
    p2 = p1 + mde
    h = abs(cohens_h(p1, p2))
    if h == 0:
        return np.inf
    z_alpha = stats.norm.ppf(1 - alpha / 2)
    z_beta = stats.norm.ppf(power)
    n = ((z_alpha + z_beta) / h) ** 2 * 2
    return int(np.ceil(n))


def bh_fdr(p_values):
    p = np.asarray(p_values, dtype=float)
    n = len(p)
    if n == 0:
        return p
    order = np.argsort(p)
    ranked = p[order]
    adj_sorted = ranked * n / (np.arange(n) + 1)
    adj_sorted = np.minimum.accumulate(adj_sorted[::-1])[::-1]
    adj_sorted = np.minimum(adj_sorted, 1.0)
    out = np.empty(n)
    out[order] = adj_sorted
    return out


def segment_analysis(df, segment_col, group_col, outcome_col,
                     control_label='control', treatment_label='treatment', alpha=0.05):
    rows = []
    for segment in sorted(df[segment_col].dropna().unique()):
        subset = df[df[segment_col] == segment]
        a = subset[subset[group_col] == control_label]
        b = subset[subset[group_col] == treatment_label]
        if len(a) == 0 or len(b) == 0:
            continue
        test = proportion_test(
            int(a[outcome_col].sum()), len(a),
            int(b[outcome_col].sum()), len(b),
            alpha=alpha,
        )
        test['segment'] = segment
        rows.append(test)
    if not rows:
        return pd.DataFrame()
    p_adj = bh_fdr([r['p_value'] for r in rows])
    for r, pa in zip(rows, p_adj):
        r['p_value_adj'] = pa
    return pd.DataFrame(rows)


def continuous_test(values_a, values_b):
    a = np.asarray(values_a, dtype=float)
    b = np.asarray(values_b, dtype=float)
    a = a[~np.isnan(a)]
    b = b[~np.isnan(b)]
    t_stat, p_value_t = stats.ttest_ind(a, b, equal_var=False)
    u_stat, p_value_mw = stats.mannwhitneyu(a, b, alternative='two-sided')
    return {
        'mean_control': float(np.mean(a)),
        'mean_treatment': float(np.mean(b)),
        'median_control': float(np.median(a)),
        'median_treatment': float(np.median(b)),
        'std_control': float(np.std(a, ddof=1)),
        'std_treatment': float(np.std(b, ddof=1)),
        'n_control': len(a),
        'n_treatment': len(b),
        't_stat': float(t_stat),
        'p_value_t': float(p_value_t),
        'u_stat': float(u_stat),
        'p_value_mw': float(p_value_mw),
    }


def format_pct(x, digits=2):
    return f"{x*100:.{digits}f}%"


def format_p(p):
    if p < 0.001:
        return "p < 0.001"
    return f"p = {p:.3f}"
