import pandas as pd
import streamlit as st
from utils.data import FIELDS, ROOT
from utils.topics import PATTERNS

EXPECTED = {
    "Original records": 23486,
    "Duplicate reviews removed": 21,
    "Cleaned reviews": 23465,
    "Unique products": 1206,
    "Average rating": 4.19535478,
    "Recommendation rate": 0.822203,
    "Low-rating rate": 0.102578,
    "Median age": 41,
    "Products with 30+ reviews": 139,
    "Missing review text": 825,
    "Missing titles": 3789,
    "Missing product classifications": 14,
}


def validation(d, audit):
    values = {
        **audit,
        "Unique products": d.clothing_id.nunique(),
        "Average rating": d.rating.mean(),
        "Recommendation rate": d.recommend_index.mean(),
        "Low-rating rate": d.low.mean(),
        "Median age": d.age.median(),
        "Products with 30+ reviews": int(d.clothing_id.value_counts().ge(30).sum()),
    }
    return pd.DataFrame(
        [
            {
                "Measure": k,
                "Observed": values[k],
                "Proposal benchmark": v,
                "Within rounding": abs(values[k] - v) < 0.000001,
            }
            for k, v in EXPECTED.items()
        ]
    )


def render(d, audit):
    st.subheader("Catalogue and study design")
    st.markdown((ROOT / "docs/methodology.md").read_text(encoding="utf-8"))
    st.subheader("Full-catalogue validation")
    st.dataframe(validation(d, audit), hide_index=True, width="stretch")
    with st.expander("Cleaning audit", expanded=True):
        st.dataframe(
            pd.DataFrame(audit.items(), columns=["Check", "Records"]), hide_index=True
        )
    with st.expander("Source data dictionary"):
        st.dataframe(
            pd.DataFrame(FIELDS.items(), columns=["Field", "Definition"]),
            hide_index=True,
        )
    with st.expander("Topic dictionary"):
        st.dataframe(
            pd.DataFrame(PATTERNS.items(), columns=["Theme", "Expression"]),
            hide_index=True,
        )
