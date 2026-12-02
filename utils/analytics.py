import numpy as np
import pandas as pd
import streamlit as st
from scipy.stats import chi2_contingency, t
from statsmodels.stats.proportion import proportion_confint
from utils.topics import TOPICS, SIZE, COMBINED


def wilson(count, n):
    return (
        proportion_confint(count, n, method="wilson")
        if np.all(np.asarray(n) > 0)
        else (np.nan, np.nan)
    )


def adjusted(mean, n, prior, strength):
    return (mean * n + prior * strength) / (n + strength)


@st.cache_data(max_entries=24, show_spinner=False)
def summarize(
    d: pd.DataFrame, key: str, prior: float, strength: int = 20
) -> pd.DataFrame:
    if key in ("class_name", "department_name"):
        d = d.dropna(subset=["class_name", "division_name", "department_name"])
    g = d.groupby(key, observed=True)
    a = g.agg(
        Reviews=("rating", "size"),
        Text=("has_text", "sum"),
        Rating=("rating", "mean"),
        Recommended=("recommend_index", "mean"),
        Low=("low", "mean"),
        sd=("rating", "std"),
        Class=("class_name", "first"),
        Department=("department_name", "first"),
    )
    a["Adjusted"] = adjusted(a.Rating, a.Reviews, prior, strength)
    for topic in [*TOPICS, SIZE, COMBINED]:
        a[topic] = g[topic].sum() / a.Text.replace(0, np.nan)
    for metric, col in [("Recommended", "recommend_index"), ("Low", "low")]:
        a[metric + " lower"], a[metric + " upper"] = wilson(g[col].sum(), a.Reviews)
    a["Rating margin"] = (
        t.ppf(0.975, (a.Reviews - 1).clip(lower=1)) * a.sd / np.sqrt(a.Reviews)
    )
    return a.drop(columns="sd").reset_index()


def impact(d: pd.DataFrame, baseline: float) -> pd.DataFrame:
    eligible = d[d.has_text]
    rows = []
    for topic in [*TOPICS, SIZE, COMBINED]:
        subset = eligible[eligible[topic]]
        rows.append(
            dict(
                Theme=topic,
                Matches=len(subset),
                Text=len(eligible),
                Prevalence=eligible[topic].mean(),
                Rating=subset.rating.mean(),
                Recommended=subset.recommend_index.mean(),
                Nonrecommended=1 - subset.recommend_index.mean(),
                Low=subset.low.mean(),
                Deviation=subset.rating.mean() - baseline,
                Absent=eligible.loc[~eligible[topic], "rating"].mean(),
            )
        )
    return pd.DataFrame(rows)


def association(d: pd.DataFrame):
    counts = pd.crosstab(d.age_group, d.recommend_index)
    if min(counts.shape) < 2:
        return None
    chi, p, df, expected = chi2_contingency(counts, correction=False)
    return (
        chi,
        p,
        df,
        np.sqrt(chi / (counts.values.sum() * (min(counts.shape) - 1))),
        expected.min(),
    )


def csv_bytes(d: pd.DataFrame) -> bytes:
    return d.to_csv(index=False).encode("utf-8-sig")
