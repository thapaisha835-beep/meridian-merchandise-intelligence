from types import SimpleNamespace
import streamlit as st
from utils.data import ROOT, catalogue
from components.filters import filters
from views import overview, classes, products, voice, about

st.set_page_config(
    page_title="Meridian · Merchandise Intelligence",
    page_icon=":material/diamond:",
    layout="wide",
)
st.html(
    "<style>" + (ROOT / "assets/styles.css").read_text(encoding="utf-8") + "</style>"
)
PAGES = {
    "Executive Overview": (
        "dashboard",
        "Catalogue satisfaction, complaint patterns and products to investigate.",
        overview.render,
    ),
    "Class Health": (
        "category",
        "Compare product classes and trace complaint concentrations to individual reviews.",
        classes.render,
    ),
    "Product Radar": (
        "radar",
        "Prioritize products by review volume, adjusted ratings and customer feedback.",
        products.render,
    ),
    "Voice of Customer": (
        "forum",
        "Explore the language behind ratings and recommendations.",
        voice.render,
    ),
    "About the Data": (
        "description",
        "Source records, statistical methods and catalogue validation.",
        about.render,
    ),
}
with st.sidebar:
    st.html(
        '<div class="wordmark">Meridian</div><div class="brandline">Merchandise Intelligence</div>'
        '<div class="byline">By<br>Isha Thapa<br>MDS202615</div>'
    )
    page = st.radio(
        "Workspace",
        list(PAGES),
        format_func=lambda p: f":material/{PAGES[p][0]}:  {p}",
        key="navigation",
    )
    st.divider()
    st.caption("Comparison baseline")
    baseline = st.selectbox(
        "Comparison baseline",
        ["Full catalogue", "Filtered population"],
        label_visibility="collapsed",
    )
    with st.expander("Analysis settings", icon=":material/tune:"):
        k = st.slider(
            "Prior strength",
            0,
            100,
            20,
            help="Prior reviews added at the complete catalogue mean. Zero uses the raw product mean.",
        )
        products_min = st.slider("Minimum product reviews", 1, 200, 30)
        classes_min = st.slider("Minimum class reviews", 1, 1000, 100)
        heat = st.slider("Minimum heatmap reviews", 1, 1500, 300)
    settings = SimpleNamespace(
        k=k, products=products_min, classes=classes_min, heat=heat
    )
try:
    full, audit = catalogue()
except (OSError, ValueError) as error:
    st.error(str(error))
    st.stop()
st.html('<div class="crumb">Meridian  /  Analytics workspace</div>')
st.title(page)
st.write(PAGES[page][1])
d = filters(full)
ref = full if baseline == "Full catalogue" else d
if page == "About the Data":
    about.render(full, audit)
elif d.empty:
    st.info(
        "No reviews match the applied filters. Remove a filter above or reset the catalogue filters."
    )
else:
    st.caption(
        f"Comparison · {baseline}   /   {ref.rating.mean():.2f} stars   /   {ref.recommend_index.mean():.1%} recommended"
    )
    if min(settings.products / 30, settings.classes / 100, settings.heat / 300) < 1:
        st.warning(
            "Review thresholds are below the proposal defaults. Small groups can produce unstable estimates."
        )
    PAGES[page][2](d, full, ref, settings)
st.divider()
st.caption("Meridian   /   Merchandise Intelligence")
