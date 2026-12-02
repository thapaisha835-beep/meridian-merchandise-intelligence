from html import escape
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils.topics import TOPICS, SIZE, COMBINED
from utils.analytics import summarize

PALETTE = [
    "#42566E",
    "#8295AC",
    "#C3AB82",
    "#82998A",
    "#AD939C",
    "#706D82",
    "#A6A9B0",
    "#343A40",
]
STARS = ["#97586A", "#AD939C", "#C3AB82", "#8295AC", "#42566E"]
ROSE = ["#F7EFF1", "#97586A"]
TEMPLATE = go.layout.Template(
    layout=dict(
        colorway=PALETTE,
        font=dict(family="Inter, Segoe UI, sans-serif", color="#343A40", size=12),
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis=dict(gridcolor="#E8E9ED", zeroline=False),
        yaxis=dict(gridcolor="#E8E9ED", zeroline=False),
    )
)


def plot(fig, height=310, **kwargs):
    fig.update_layout(
        template=TEMPLATE,
        margin=dict(l=12, r=16, t=24, b=12),
        height=height,
        legend=dict(orientation="h", y=-0.24),
        hoverlabel=dict(bgcolor="white"),
    )
    return st.plotly_chart(
        fig,
        theme=None,
        width="stretch",
        config={"displaylogo": False, "responsive": True},
        **kwargs,
    )


def pct(x):
    return f"{x:.1%}" if pd.notna(x) else "—"


def cards(items):
    html = ""
    for label, val, caption, tip in items:
        html += f'<div class="metric" tabindex="0" title="{escape(tip, quote=True)}"><span>{escape(label)}</span><strong>{escape(str(val))}</strong><small>{escape(caption)}</small></div>'
    st.html('<div class="metrics">' + html + "</div>")


def table(data):
    rates = [*TOPICS, SIZE, COMBINED, "Recommended", "Nonrecommended", "Low", "Prevalence"]
    view = data.copy()
    config = {}
    for c in view:
        if c in rates or c.endswith((" lower", " upper")):
            view[c] = view[c] * 100
            config[c] = st.column_config.NumberColumn(c + " (%)", format="%.2f")
        elif pd.api.types.is_float_dtype(view[c]):
            config[c] = st.column_config.NumberColumn(format="%.3f")
    st.dataframe(view, hide_index=True, width="stretch", column_config=config)


def distribution(d):
    counts = d.rating.value_counts().reindex(range(1, 6), fill_value=0)
    fig = go.Figure(
        go.Bar(
            x=counts.index,
            y=counts / len(d),
            marker_color=STARS,
            customdata=counts,
            text=[pct(n / len(d)) for n in counts],
            textposition="outside",
            hovertemplate="%{x} stars · %{customdata:,} reviews<br>%{y:.1%}<extra></extra>",
        )
    )
    fig.update_yaxes(
        tickformat=".0%",
        rangemode="tozero",
        range=[0, min(1.18, counts.max() / len(d) * 1.22)],
    )
    fig.update_xaxes(title="Star rating", dtick=1)
    plot(fig)


def comparison(a, key, metric, baseline):
    b = a.sort_values(metric)
    horizontal = key == "class_name"
    errors = {}
    if metric in ("Recommended", "Low"):
        errors["error_x" if horizontal else "error_y"] = np.maximum(
            0, b[metric + " upper"] - b[metric]
        )
        errors["error_x_minus" if horizontal else "error_y_minus"] = np.maximum(
            0, b[metric] - b[metric + " lower"]
        )
    fig = px.scatter(
        b,
        x=metric if horizontal else key,
        y=key if horizontal else metric,
        size="Reviews",
        size_max=22,
        hover_data={"Reviews": True, metric: ":.2f"},
        labels={"class_name": "Class", "age_group": "Age group", "rating": "Stars"},
        **errors,
    )
    if horizontal:
        fig.add_vline(x=baseline, line_dash="dot", line_color=PALETTE[2])
    else:
        fig.add_hline(y=baseline, line_dash="dot", line_color=PALETTE[2])
    if metric in ("Recommended", "Low"):
        (fig.update_xaxes if horizontal else fig.update_yaxes)(tickformat=".0%")
    plot(fig, max(290, len(a) * 23) if horizontal else 290)
