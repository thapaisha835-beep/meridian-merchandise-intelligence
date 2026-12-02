import streamlit as st
from utils.data import AGE
from utils.topics import TOPICS
from utils.analytics import csv_bytes

LABELS = {
    "division_name": "Division",
    "department_name": "Department",
    "class_name": "Class",
    "age_group": "Age group",
    "age": "Age range",
    "rating": "Rating range",
    "recommend_index": "Recommendation",
    "topics": "Review topic",
    "clothing_id": "Product ID",
}


def defaults(d):
    return {
        **dict.fromkeys(LABELS, ()),
        "age": (int(d.age.min()), int(d.age.max())),
        "rating": (1, 5),
        "clothing_id": "",
    }


def subset(d, values, base):
    for name, value in values.items():
        if value == base[name] or not value:
            continue
        if name in ["age", "rating"]:
            d = d[d[name].between(*value)]
        elif name == "topics":
            d = d[d[list(value)].any(axis=1)]
        elif name == "clothing_id":
            d = d[d.clothing_id.astype(str).str.contains(value, regex=False)]
        else:
            d = d[d[name].isin(value)]
    return d


def filters(d):
    base = defaults(d)
    ss = st.session_state
    ss.setdefault("applied", base.copy())

    def reset(keys):
        for k in keys:
            ss["f_" + k] = (
                base[k] if k in ["age", "rating", "clothing_id"] else list(base[k])
            )
            ss.applied[k] = base[k]

    active = {k: v for k, v in ss.applied.items() if v != base[k]}
    with st.expander(
        f"Catalogue filters  ·  {len(active)} active", icon=":material/tune:"
    ):
        cols = st.columns(3)
        scope = d
        draft = {}
        for i, (name, label) in enumerate(LABELS.items()):
            key = "f_" + name
            with cols[i % 3]:
                if name in ["age", "rating"]:
                    pair = base[name]
                    value = st.slider(label, *pair, value=pair, key=key)
                elif name == "clothing_id":
                    value = st.text_input(
                        label, key=key, placeholder="Search identifier"
                    )
                else:
                    options = (
                        list(TOPICS)
                        if name == "topics"
                        else AGE
                        if name == "age_group"
                        else sorted(scope[name].dropna().unique())
                    )
                    if key in ss and any(item not in options for item in ss[key]):
                        ss[key] = [v for v in ss[key] if v in options]
                    kwargs = (
                        {
                            "format_func": lambda v: (
                                "Recommended" if v else "Not recommended"
                            )
                        }
                        if name == "recommend_index"
                        else {}
                    )
                    value = tuple(st.multiselect(label, options, key=key, **kwargs))
                    if name in ["division_name", "department_name"] and value:
                        scope = scope[scope[name].isin(value)]
                draft[name] = value
        left, right = st.columns(2)
        if left.button("Apply filters", type="primary", icon=":material/check:"):
            ss.applied = draft
            st.rerun()
        right.button("Reset filters", on_click=reset, args=(list(base),))
    if active:
        with st.container(horizontal=True):
            for k, v in active.items():
                desc = ", ".join(map(str, v)) if isinstance(v, tuple) else str(v)
                st.button(
                    f"{LABELS[k]} · {desc} ×",
                    key="clear_" + k,
                    on_click=reset,
                    args=([k],),
                )
    result = subset(d, ss.applied, base)
    a, b = st.columns([3, 1])
    a.caption(
        f"{len(result):,} matching reviews   /   {result.clothing_id.nunique():,} products"
    )
    b.download_button(
        "Export reviews",
        lambda: csv_bytes(result),
        file_name="meridian-reviews.csv",
        mime="text/csv",
        icon=":material/download:",
        on_click="ignore",
    )
    return result
