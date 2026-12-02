import pandas as pd
import plotly.express as px
import streamlit as st
from components.ui import plot, table
from components.evidence import explorer
from utils.analytics import impact, csv_bytes
from utils.language import language
from utils.topics import TOPICS, TRUE, PRAISE, RETURN


def render(d, full, ref, settings):
    mode = st.radio(
        "Review population",
        ["All selected reviews", "Three-star reviews"],
        horizontal=True,
    )
    if mode.startswith("Three"):
        d = d[d.rating == 3]
        if d.empty:
            st.info("The selection contains no three-star reviews.")
            return
        yes = d.recommend_index.sum()
        st.write(
            f"{yes:,} recommend and {len(d) - yes:,} do not recommend among {len(d):,} three-star reviews."
        )
    a = impact(d, ref.rating.mean())
    st.subheader("Theme impact")
    table(a)
    b = a[a.Theme.isin(TOPICS) & a.Matches.gt(0)].copy()
    b["Category"] = b.Theme.map(
        lambda s: (
            "Positive fit or feedback"
            if s in [TRUE, PRAISE]
            else "Return mention"
            if s == RETURN
            else "Complaint"
        )
    )
    if not b.empty:
        st.subheader("Frequency and severity")
        fig = px.scatter(
            b,
            x="Prevalence",
            y="Low",
            size="Matches",
            color="Category",
            symbol="Category",
            hover_name="Theme",
            hover_data=["Matches", "Text"],
            size_max=35,
        )
        threshold = b.Prevalence.median()
        severity = d.loc[d.has_text, "low"].mean()
        fig.add_vline(x=threshold, line_dash="dot")
        fig.add_hline(y=severity, line_dash="dot")
        fig.update_xaxes(title="Share of text reviews", tickformat=".0%")
        fig.update_yaxes(title="Low ratings among matches", tickformat=".0%")
        plot(fig, 390)
        st.caption(
            f"Dividers mark median prevalence across observed topics ({threshold:.1%}) and the low-rating share of text-bearing reviews ({severity:.1%})."
        )
    st.subheader("Language of recommendation")
    left, right = st.columns(2)
    gram = left.radio("Phrase length", ["Unigrams", "Bigrams"], horizontal=True)
    minimum = right.number_input("Minimum documents per term", 1, 1000, 10)
    evidence = d[d.has_text]
    terms = language(
        full.review_text,
        evidence.recommend_index,
        minimum,
        1 if gram == "Unigrams" else 2,
    )
    if terms.empty:
        st.info(
            "Language comparison needs both recommendation groups and terms meeting the document threshold."
        )
    else:
        v = pd.concat(
            [terms[terms["Log odds"] < 0].head(8), terms[terms["Log odds"] > 0].tail(8)]
        )
        fig = px.bar(
            v,
            y="Phrase",
            x="Log odds",
            orientation="h",
            color="Log odds",
            color_continuous_scale=["#97586A", "#E8E9ED", "#557460"],
            color_continuous_midpoint=0,
        )
        plot(fig.update_layout(coloraxis_showscale=False), 430)
    st.caption(
        "Positive log odds favour recommending reviews. Each term counts once per document. Both presence and absence counts receive 0.5 smoothing."
    )
    explorer(d, "voice")
    with st.expander("Sample reviews for manual topic validation"):
        t = st.selectbox("Topic to validate", TOPICS)
        n = st.number_input("Reviews per predicted group", 1, 200, 20)
        seed = st.number_input("Sampling seed", 0, 1000000, 42)
        sample = (
            pd.concat(
                [
                    g.sample(min(n, len(g)), random_state=seed)
                    for _, g in evidence.groupby(t)
                ]
            )
            if len(evidence)
            else evidence
        )
        sample = (
            sample[["s.no", "review_text", t]]
            .rename(columns={t: "predicted_match"})
            .assign(topic=t, human_annotation="", reviewer_comments="")
        )
        st.caption(
            f"{len(sample):,} text reviews sampled across available flagged and unflagged groups."
        )
        st.download_button(
            "Download annotation sample",
            csv_bytes(sample),
            "annotation.csv",
            mime="text/csv",
        )
