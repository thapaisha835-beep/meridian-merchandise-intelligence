import io
import numpy as np
import pandas as pd
import pytest
from components.filters import defaults, subset
from components.evidence import marked
from utils.data import catalogue, preprocess, FIELDS
from utils.analytics import summarize, impact, adjusted, wilson, csv_bytes, association
from utils.topics import *
from utils.language import language
from views.about import validation


@pytest.fixture(scope="module")
def catalogue_data():
    return catalogue()


def test_reference(catalogue_data):
    d, a = catalogue_data
    assert validation(d, a)["Within rounding"].all()
    assert a["Extreme contradictions"] == 41 and a["Age above 90"] == 13
    assert association(d)[3] == pytest.approx(0.047, abs=0.001)


def test_clean_and_denominators():
    rows = [
        [
            1,
            25,
            "Initmates",
            "Tops",
            "Knits",
            5,
            None,
            "too tight and flimsy, returned",
            0,
            1,
            1,
        ],
        [
            2,
            25,
            "Initmates",
            "Tops",
            "Knits",
            5,
            None,
            "too tight and flimsy, returned",
            0,
            1,
            1,
        ],
        [3, 26, None, None, None, 7, None, None, 1, 5, 1],
    ]
    d, a = preprocess(pd.DataFrame(rows, columns=[c + " " for c in FIELDS]))
    assert (
        len(d) == 2
        and a["Duplicate reviews removed"] == 1
        and d.division_name.iloc[0] == "Intimates"
    )
    assert list(d.age_group) == ["18–25", "26–35"]
    assert list(d.has_text) == [True, False] and list(d.words) == [5, 0]
    assert d.contradiction.sum() == 1
    b = impact(d, 3).set_index("Theme")
    assert b.loc[COMBINED, "Matches"] == 1 and b.loc[SIZE, "Prevalence"] == 1
    s = summarize(d, "class_name", 3)
    assert s.Reviews.sum() == 1 and s["Rating margin"].isna().all()
    assert np.isnan(impact(d.iloc[1:], 5).Prevalence.iloc[0])
    assert impact(d.iloc[0:0], 5).Matches.sum() == 0


@pytest.mark.parametrize("field,value", [("rating", 0), ("recommend_index", 2)])
def test_invalid(catalogue_data, field, value):
    row = catalogue_data[0].iloc[:1].copy()
    row[field] = value
    with pytest.raises(ValueError, match="invalid"):
        preprocess(row)


@pytest.mark.parametrize(
    "topic,body,outcome",
    [
        (QUALITY, "Not flimsy, but poor quality.", True),
        (QUALITY, "It is not flimsy.", False),
        (SHEER, "not at all sheer", False),
        (SMALL, "I would size up.", True),
        (TRUE, "fits as expected", True),
        (ITCH, "stitchy detail", False),
        (RETURN, "I sent it back.", True),
    ],
)
def test_match(topic, body, outcome):
    assert matches(body, topic) == outcome


def test_statistics():
    assert adjusted(3, 20, 4, 20) == 3.5 and adjusted(3, 20, 4, 0) == 3
    assert wilson(0, 1) == pytest.approx((0, 0.793450686))
    assert np.isnan(wilson(0, 0)[0])


def test_priority_workflows(catalogue_data):
    d = catalogue_data[0]
    a = summarize(d, "clothing_id", d.rating.mean())
    eligible = a[a.Reviews >= 30]
    assert eligible.nsmallest(5, "Adjusted").clothing_id.tolist() == [
        1084,
        986,
        1079,
        838,
        870,
    ]
    assert (
        eligible.nsmallest(5, "Rating").clothing_id.tolist()
        != eligible.nsmallest(5, "Adjusted").clothing_id.tolist()
    )
    dresses = eligible[(eligible.Class == "Dresses") & (eligible[SIZE] > 0)].nsmallest(
        3, "Adjusted"
    )
    assert len(dresses) == 3 and dresses.Adjusted.max() < d.rating.mean()
    classes = summarize(d, "class_name", d.rating.mean())
    ranked = classes[classes.Reviews >= 300].nlargest(3, SHEER)
    assert len(ranked) == 3 and ranked[SHEER].min() > 0
    themes = impact(d, d.rating.mean()).set_index("Theme")
    assert themes.loc[QUALITY, "Rating"] < themes.loc[SIZE, "Rating"]
    assert d[(d.rating == 3) & (d.recommend_index == 0)].shape[0] > 0
    detail = d[d.clothing_id == 1084]
    assert len(pd.read_csv(io.BytesIO(csv_bytes(detail)))) == 72
    assert len(subset(d, {"clothing_id": "absent"}, defaults(d))) == 0
    assert "&lt;script&gt;" in marked("<script>blue", "blue")


def test_language():
    result = language(
        pd.Series(["not soft", "not soft", "very soft", "soft"]),
        pd.Series([0, 0, 1, 1]),
        2,
        2,
    )
    assert result.iloc[0].Phrase == "not soft" and result.iloc[0]["Log odds"] < 0
