from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_investigation_controls():
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=120
    ).run()
    next(b for b in app.button if b.label == "Inspect product 1084").click().run()
    assert app.selectbox(key="detail_product").value == 1084
    next(b for b in app.button if b.label == "Add to watchlist").click().run()
    assert app.session_state["watchlist"] == [1084]
    next(s for s in app.slider if s.label == "Prior strength").set_value(0).run()
    ranking = next(t.value for t in app.dataframe if "Adjusted" in t.value.columns)
    assert (ranking.Adjusted == ranking.Rating).all()
    app.radio(key="navigation").set_value("Class Health").run()
    next(s for s in app.selectbox if s.label == "First class").set_value("Knits").run()
    next(s for s in app.selectbox if s.label == "Second class").set_value("Blouses").run()
    assert any(list(t.value.columns) == ["Knits","Blouses"] for t in app.dataframe)
    next(s for s in app.selectbox if s.label == "Heatmap class").set_value("Blouses").run()
    next(s for s in app.selectbox if s.label == "Heatmap theme").set_value("Sheer / see-through").run()
    assert any("256 review records" in b.label for b in app.get("download_button"))
    app.multiselect(key="f_department_name").set_value(["Tops"]).run()
    app.multiselect(key="f_class_name").set_value(["Knits"]).run()
    app.multiselect(key="f_division_name").set_value(["Intimates"]).run()
    assert not app.multiselect(key="f_class_name").value
    assert not app.multiselect(key="f_department_name").value
    assert not app.exception


def test_full_navigation():
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=120
    ).run()
    assert not app.exception
    app.multiselect(key="f_class_name").set_value(["Dresses"])
    next(b for b in app.button if b.label == "Apply filters").click().run()
    for name in [
        "Class Health",
        "Product Radar",
        "Voice of Customer",
        "About the Data",
        "Executive Overview",
    ]:
        app.radio(key="navigation").set_value(name).run()
        assert not app.exception
        assert app.session_state["applied"]["class_name"] == ("Dresses",)
        if name == "Product Radar":
            app.selectbox(key="detail_product").set_value(1079).run()
            assert any("Product 1079" in s.value for s in app.subheader)
        if name == "Voice of Customer":
            next(r for r in app.radio if r.label == "Review population").set_value(
                "Three-star reviews"
            ).run()
            app.selectbox(key="voice_rec").set_value("Not recommended").run()
            assert not app.exception
    app.text_input(key="f_clothing_id").set_value("missing")
    next(b for b in app.button if b.label == "Apply filters").click().run()
    assert any("No reviews match" in i.value for i in app.info)
    next(b for b in app.button if b.label == "Reset filters").click().run()
    assert not app.exception and any(
        "23,465 matching reviews" in c.value for c in app.caption
    )
