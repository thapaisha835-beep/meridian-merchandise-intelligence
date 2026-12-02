import math
import re
from html import escape
import streamlit as st
from utils.analytics import csv_bytes
from utils.topics import TOPICS


def marked(text: str, query: str):
    if not query:
        return escape(text)
    parts = re.split("(" + re.escape(query) + ")", text, flags=re.I)
    return "".join(
        "<mark>" + escape(s) + "</mark>" if i % 2 else escape(s)
        for i, s in enumerate(parts)
    )


def explorer(d, prefix):
    st.subheader("Review evidence")
    key = lambda s: prefix + "_" + s
    query = st.text_input("Find words in reviews or titles", key=key("query")).strip()
    a, b, c, e = st.columns(4)
    products = a.multiselect(
        "Product", sorted(d.clothing_id.unique()), key=key("product")
    )
    ratings = b.multiselect("Stars", range(1, 6), key=key("stars"))
    themes = c.multiselect("Detected theme", TOPICS, key=key("topics"))
    rec = e.selectbox(
        "Decision", ["Both", "Recommended", "Not recommended"], key=key("rec")
    )
    if products:
        d = d[d.clothing_id.isin(products)]
    if ratings:
        d = d[d.rating.isin(ratings)]
    if themes:
        d = d[d[themes].any(axis=1)]
    if rec != "Both":
        d = d[d.recommend_index.eq(int(rec == "Recommended"))]
    if query:
        d = d[
            (d.title + " " + d.review_text).str.contains(query, case=False, regex=False)
        ]
    order = st.selectbox(
        "Review order",
        ["Most helpful", "Lowest rating", "Highest rating", "Source order"],
        key=key("order"),
    )
    col, ascending = {
        "Most helpful": ("alike_feedback_count", False),
        "Lowest rating": ("rating", True),
        "Highest rating": ("rating", False),
        "Source order": ("s.no", True),
    }[order]
    d = d.sort_values(
        [col, "s.no"] if col != "s.no" else [col],
        ascending=[ascending, True] if col != "s.no" else ascending,
    )
    st.download_button(
        f"Download {len(d):,} review records",
        lambda: csv_bytes(d),
        file_name=prefix + "-reviews.csv",
        mime="text/csv",
        key=key("export"),
        on_click="ignore",
    )
    if d.empty:
        st.info("No reviews match these evidence filters.")
        return
    pages = math.ceil(len(d) / 8)
    page = st.number_input(f"Page of {pages:,}", 1, pages, key=key("page"))
    for _, r in d.iloc[(page - 1) * 8 : page * 8].iterrows():
        with st.expander(
            f"{r.rating} stars  ·  Product {r.clothing_id}  ·  {r.alike_feedback_count} helpful votes  ·  Review {r['s.no']}"
        ):
            st.caption(
                f"{r.class_name}   /   "
                + ("Recommended" if r.recommend_index else "Not recommended")
            )
            st.html(
                "<b>"
                + marked(r.title, query)
                + "</b><p>"
                + marked(r.review_text or "No review body supplied.", query)
                + "</p>"
            )
            st.caption(
                "Themes · "
                + (", ".join(t for t in TOPICS if r[t]) or "No dictionary match")
            )
