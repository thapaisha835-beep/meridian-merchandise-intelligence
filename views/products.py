import pandas as pd
import plotly.express as px
import streamlit as st
from components.ui import distribution, plot, table, cards, pct, ROSE
from components.evidence import explorer
from utils.analytics import summarize, impact, csv_bytes
from utils.topics import TOPICS, SIZE, QUALITY, RETURN, COMBINED


def render(d, full, ref, settings):
    prior = full.rating.mean()
    frame = summarize(d, "clothing_id", prior, settings.k)
    a = frame[frame.Reviews >= settings.products].copy()
    c1, c2, c3 = st.columns(3)
    axis = c1.radio("Radar rating", ["Rating", "Adjusted"], horizontal=True)
    theme = c2.selectbox("Products mentioning", ["Any theme", SIZE, *TOPICS])
    order = c3.selectbox(
        "Ranking direction", ["Lowest adjusted first", "Highest adjusted first"]
    )
    top = c1.number_input("Ranking length", 1, 200, 10)
    search = c2.text_input("Find product ID")
    risk = c3.toggle(
        "Below benchmark only", help="Adjusted rating below the active mean"
    )
    if theme != "Any theme":
        a = a[a[theme] > 0]
    if risk:
        a = a[a.Adjusted < ref.rating.mean()]
    a = a[a.clothing_id.astype(str).str.contains(search, regex=False)].sort_values(
        ["Adjusted", "clothing_id"], ascending=[order.startswith("Lowest"), True]
    )
    ss = st.session_state
    ss.setdefault("watchlist", [])
    if ss.watchlist:
        with st.expander(f"Investigation watchlist · {len(ss.watchlist)} products"):
            selected = st.multiselect("Remove products", ss.watchlist)
            if st.button("Remove selected", disabled=not selected):
                ss.watchlist = [i for i in ss.watchlist if i not in selected]
                st.rerun()
            st.download_button(
                "Export watchlist",
                csv_bytes(pd.DataFrame({"Product ID": ss.watchlist})),
                "watchlist.csv",
            )
    if a.empty:
        st.info(
            "No products meet these criteria. Change the minimum review count or broaden your search."
        )
        return
    st.subheader("Review volume and product ratings")
    a["Product"] = a.clothing_id.astype(str)
    a["Label"] = a.Product.where(a.index.isin(a.nsmallest(5, "Adjusted").index), "")
    fig = px.scatter(
        a,
        x="Reviews",
        y=axis,
        color=COMBINED,
        log_x=True,
        text="Label",
        custom_data=["Product"],
        hover_name="Product",
        hover_data=[
            "Class",
            "Reviews",
            "Text",
            "Rating",
            "Adjusted",
            "Recommended",
            "Low",
            SIZE,
            QUALITY,
            RETURN,
        ],
        color_continuous_scale=ROSE,
    )
    fig.update_traces(marker_size=10, textposition="top center")
    fig.update_layout(
        coloraxis_colorbar=dict(title="Return / quality", tickformat=".0%")
    )
    fig.add_hline(
        y=ref.rating.mean(),
        line_dash="dot",
        annotation_text=f"Benchmark {ref.rating.mean():.2f}",
    )
    event = plot(fig, 400, key="radar", on_select="rerun", selection_mode="points")
    options = a.clothing_id.tolist()
    points = event.selection.points
    latest = tuple(p["customdata"][0] for p in points if p.get("customdata"))
    if latest != ss.get("last_points"):
        ss.last_points = latest
        if latest and int(latest[-1]) in options:
            ss.detail_product = int(latest[-1])
    if ss.get("detail_product") not in options:
        ss.detail_product = options[0]
    st.subheader("Product ranking")
    table(
        a.head(top)[
            [
                "Product",
                "Class",
                "Reviews",
                "Text",
                "Rating",
                "Adjusted",
                "Recommended",
                "Low",
                SIZE,
                QUALITY,
                RETURN,
                COMBINED,
            ]
        ]
    )
    product = st.selectbox("Inspect product", options, key="detail_product")
    r = a[a.clothing_id == product].iloc[0]
    evidence = d[d.clothing_id == product]
    st.subheader(f"Product {product} · {r.Class}")
    if r.Reviews < 30:
        st.warning("Fewer than 30 reviews support this product estimate.")
    cards(
        [
            (
                "Review volume",
                f"{r.Reviews:,}",
                f"{r.Text:,} with text",
                "Selected reviews",
            ),
            ("Raw rating", f"{r.Rating:.2f}", "Out of 5 stars", "Arithmetic mean"),
            (
                "Adjusted rating",
                f"{r.Adjusted:.2f}",
                f"{r.Adjusted - ref.rating.mean():+.2f} vs benchmark",
                "Adjusted toward the complete catalogue mean",
            ),
            (
                "Recommended",
                pct(r.Recommended),
                f"95% CI {pct(r['Recommended lower'])}–{pct(r['Recommended upper'])}",
                "Wilson interval",
            ),
        ]
    )
    if st.button(
        "Add to watchlist", disabled=product in ss.watchlist, icon=":material/bookmark:"
    ):
        ss.watchlist = [*ss.watchlist, product]
        st.rerun()
    left, right = st.columns(2)
    with left:
        distribution(evidence)
    with right:
        table(impact(evidence, prior)[["Theme", "Matches", "Text", "Prevalence"]])
    explorer(evidence, "product")
