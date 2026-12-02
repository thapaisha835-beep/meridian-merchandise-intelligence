import plotly.express as px
import streamlit as st
from components.ui import cards, pct, plot, distribution, comparison, table
from utils.analytics import summarize, impact
from utils.topics import SIZE, QUALITY, RETURN, COMPLAINTS


def render(d, full, ref, settings):
    prior = full.rating.mean()
    text = d[d.has_text]
    items = [
        (
            "Reviews",
            f"{len(d):,}",
            "Cleaned records",
            "Distinct substantive reviews in the selection",
        ),
        (
            "Products",
            f"{d.clothing_id.nunique():,}",
            "Catalogue identifiers",
            "Distinct product IDs in the selection",
        ),
        (
            "Average rating",
            f"{d.rating.mean():.2f}",
            "Out of 5 stars",
            "Arithmetic mean across selected reviews",
        ),
        (
            "Recommended",
            pct(d.recommend_index.mean()),
            "Of all reviews",
            "Share with a positive recommendation",
        ),
        (
            "Low ratings",
            pct(d.low.mean()),
            "1 or 2 stars",
            "Share of all reviews with one or two stars",
        ),
    ]
    for topic, label in [
        (SIZE, "Sizing complaints"),
        (QUALITY, "Quality complaints"),
        (RETURN, "Return mentions"),
    ]:
        items.append(
            (
                label,
                pct(text[topic].mean()),
                f"{len(text):,} text reviews",
                "Share of text-bearing reviews matching " + topic,
            )
        )
    cards(items)
    classes = (
        summarize(d, "class_name", prior)
        .query("Reviews >= @settings.classes")
        .sort_values("Rating")
    )
    products = (
        summarize(d, "clothing_id", prior, settings.k)
        .query("Reviews >= @settings.products")
        .sort_values("Adjusted")
    )
    topics = impact(d, ref.rating.mean())
    st.subheader("Merchandising priorities")
    if not classes.empty:
        r = classes.iloc[0]
        st.write(
            f"**{r.class_name}** has the lowest eligible class mean at {r.Rating:.2f} stars across {r.Reviews:,} reviews."
        )
    if not products.empty:
        r = products.iloc[0]
        st.write(
            f"Inspect **product {int(r.clothing_id)}** first by adjusted rating ({r.Adjusted:.2f} stars, {int(r.Reviews)} reviews)."
        )
    risks = (
        topics[topics.Theme.isin(COMPLAINTS)]
        .dropna(subset=["Rating"])
        .sort_values("Rating")
    )
    if not risks.empty:
        r = risks.iloc[0]
        st.write(
            f"**{r.Theme}** has the lowest complaint-theme mean ({r.Rating:.2f} stars across {r.Matches:,} matches)."
        )
    fit, quality = (topics.loc[topics.Theme.eq(t)].iloc[0] for t in (SIZE, QUALITY))
    if fit.Matches and quality.Matches:
        st.write(
            f"Sizing mentions average **{fit.Rating:.2f} stars** ({fit.Matches:,} reviews), compared with **{quality.Rating:.2f}** for quality ({quality.Matches:,})."
        )
    if classes.empty or products.empty:
        st.caption("Some groups fall below the current review thresholds.")
    with st.container(horizontal=True):
        if not classes.empty:
            st.button(
                "Compare eligible classes",
                on_click=st.session_state.update,
                args=({"navigation": "Class Health"},),
            )
        if not products.empty:
            priority = int(products.iloc[0].clothing_id)
            st.button(
                f"Inspect product {priority}",
                on_click=st.session_state.update,
                args=({"navigation": "Product Radar", "detail_product": priority},),
            )
    left, right = st.columns(2)
    with left.container(border=True):
        st.subheader("Customer rating distribution")
        distribution(d)
        st.caption(f"Five-star share · {pct(d.rating.eq(5).mean())}")
    with right.container(border=True):
        st.subheader("Recommendation by star rating")
        comparison(
            summarize(d, "rating", prior),
            "rating",
            "Recommended",
            ref.recommend_index.mean(),
        )
        grey = d[d.rating.eq(3)]
        st.caption(
            f"Three-star reviews · {pct(grey.recommend_index.mean())} recommend ({len(grey):,} reviews). Bars show Wilson 95% intervals."
        )
    with left.container(border=True):
        st.subheader("Class performance")
        if not classes.empty:
            comparison(classes, "class_name", "Rating", ref.rating.mean())
        else:
            st.caption("No classes meet the minimum review count.")
    with right.container(border=True):
        st.subheader("Complaint frequency and severity")
        table(
            topics[topics.Theme.isin([SIZE, QUALITY, RETURN])][
                ["Theme", "Matches", "Text", "Prevalence", "Rating", "Low"]
            ]
        )
        if not risks.empty:
            plot(
                px.scatter(
                    risks,
                    x="Prevalence",
                    y="Rating",
                    size="Matches",
                    hover_name="Theme",
                ).update_xaxes(tickformat=".0%")
            )
    with left.container(border=True):
        st.subheader("Priority products")
        table(
            products.head(5)[["clothing_id", "Class", "Reviews", "Adjusted"]].rename(
                columns={"clothing_id": "Product"}
            )
        )
    with right.container(border=True):
        st.subheader("Reviewer age")
        plot(px.histogram(d, x="age", nbins=20, labels={"age": "Age (years)"}), 220)
