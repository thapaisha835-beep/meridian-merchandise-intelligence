import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from components.evidence import explorer
from components.ui import plot, comparison, table, pct, ROSE
from utils.analytics import association, summarize
from utils.topics import COMPLAINTS, LARGE, SMALL, TRUE, SIZE, QUALITY, RETURN


def render(d, full, ref, settings):
    all_classes = summarize(d, "class_name", full.rating.mean())
    all_classes["Deviation"] = all_classes.Rating - ref.rating.mean()
    a = all_classes[all_classes.Reviews >= settings.classes]
    st.subheader("Class scorecard")
    search = st.text_input("Search classes", placeholder="e.g. Dresses")
    cols = [
        "class_name",
        "Department",
        "Reviews",
        "Text",
        "Rating",
        "Recommended",
        "Low",
        SIZE,
        QUALITY,
        RETURN,
        "Deviation",
    ]
    display = (
        a[a.class_name.str.contains(search, case=False, regex=False)][cols]
        .rename(columns={"class_name": "Class"})
        .copy()
    )
    formats = {c: "{:.1%}" for c in ["Recommended", "Low", SIZE, QUALITY, RETURN]}
    st.dataframe(
        display.style.map(
            lambda x: "color:#97586A" if x < 0 else "color:#557460",
            subset=["Deviation"],
        ).format({**formats, "Rating": "{:.2f}", "Deviation": "{:+.2f}"}, na_rep="N/A"),
        hide_index=True,
        width="stretch",
    )
    if a.empty:
        st.info(
            "No class meets the scorecard threshold. Lower the minimum in Analysis settings."
        )
    else:
        left, right = st.columns(2)
        with left:
            st.subheader("Mean rating by class")
            comparison(a, "class_name", "Rating", ref.rating.mean())
            st.subheader("Class review volume")
            plot(
                px.bar(
                    a.sort_values("Reviews"),
                    y="class_name",
                    x="Reviews",
                    orientation="h",
                    labels={"class_name": "Class"},
                ),
                max(320, len(a) * 23),
            )
        with right:
            st.subheader("Recommendation with 95% intervals")
            comparison(a, "class_name", "Recommended", ref.recommend_index.mean())
            st.subheader("Sizing direction")
            plot(
                px.bar(
                    a,
                    y="class_name",
                    x=[LARGE, SMALL, TRUE],
                    orientation="h",
                    barmode="group",
                    hover_data=["Text", "Reviews"],
                ).update_xaxes(tickformat=".0%", title="Share of text reviews"),
                max(320, len(a) * 38),
            )
        st.subheader("Compare classes")
        names = list(a.class_name)
        if len(names) < 2:
            st.caption(
                "Broaden the class filters or lower the threshold to compare two classes."
            )
        else:
            c1, c2 = st.columns(2)
            one = c1.selectbox("First class", names)
            two = c2.selectbox("Second class", [s for s in names if s != one])
            pair = (
                a.set_index("class_name")
                .loc[[one, two], cols[1:] + ["Rating margin"]]
                .copy()
            )
            for col in ["Recommended", "Low", SIZE, QUALITY, RETURN]:
                pair[col] = pair[col].map(pct)
            for col in ["Rating", "Deviation", "Rating margin"]:
                pair[col] = pair[col].map(
                    lambda value: f"{value:.3f}" if np.isfinite(value) else "N/A"
                )
            st.dataframe(pair.T.rename_axis("Measure").astype(str), width="stretch")
    h = all_classes[(all_classes.Reviews >= settings.heat) & (all_classes.Text > 0)]
    st.subheader("Complaint concentration")
    if h.empty:
        st.info("No classes have sufficient reviews for the heatmap.")
    else:
        z = h[COMPLAINTS].to_numpy()
        aux = np.stack(
            [
                np.rint(z * h.Text.to_numpy()[:, None]),
                np.broadcast_to(h.Text.to_numpy()[:, None], z.shape),
                np.broadcast_to(h.Reviews.to_numpy()[:, None], z.shape),
            ],
            axis=-1,
        )
        fig = go.Figure(
            go.Heatmap(
                x=COMPLAINTS,
                y=h.class_name,
                z=z,
                customdata=aux,
                colorscale=ROSE,
                texttemplate="%{z:.1%}",
                colorbar=dict(tickformat=".0%"),
                hovertemplate="%{y} · %{x}<br>%{z:.1%} · %{customdata[0]} of %{customdata[1]} text reviews<br>%{customdata[2]} total reviews<extra></extra>",
            )
        )
        plot(fig, max(350, len(h) * 32))
        st.caption("Choose a heatmap row and column to read the matching reviews.")
        c1, c2 = st.columns(2)
        cl = c1.selectbox("Heatmap class", h.class_name)
        topic = c2.selectbox("Heatmap theme", COMPLAINTS)
        with st.expander("Inspect heatmap evidence"):
            explorer(d[d.class_name.eq(cl) & d[topic]], "class")
    st.subheader("Age and recommendation")
    age = summarize(d, "age_group", full.rating.mean())
    table(
        age[
            [
                "age_group",
                "Reviews",
                "Recommended",
                "Recommended lower",
                "Recommended upper",
                "Low",
                "Low lower",
                "Low upper",
            ]
        ]
    )
    result = association(d)
    if result:
        chi, p, df, v, expected = result
        st.write(
            f"χ²({df}) = {chi:.2f} · p = {p:.3g} · Cramér’s V = {v:.3f}. "
            + (
                "The association is small in this sample."
                if v < 0.1
                else "Inspect the group rates and intervals for practical differences."
            )
        )
        if expected < 5:
            st.warning(
                "Some expected counts are below five. The asymptotic p-value can be unreliable."
            )
    else:
        st.caption(
            "Association requires two observed age groups and both recommendation outcomes."
        )
