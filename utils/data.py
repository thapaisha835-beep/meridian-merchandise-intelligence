from pathlib import Path
import pandas as pd
import streamlit as st
from utils.topics import TOPICS, matches, LARGE, SMALL, SIZE, QUALITY, RETURN, COMBINED

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {
    "s.no": "Source row identifier",
    "age": "Reviewer age in years",
    "division_name": "Catalogue division",
    "department_name": "Merchandising department",
    "class_name": "Product class",
    "clothing_id": "Product identifier",
    "title": "Review headline",
    "review_text": "Review body",
    "alike_feedback_count": "Helpful votes",
    "rating": "Stars from 1 to 5",
    "recommend_index": "Recommendation (1 = yes, 0 = no)",
}
AGE = ["18–25", "26–35", "36–45", "46–55", "56–65", "66+"]


def preprocess(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    d = raw.rename(columns=lambda c: c.strip()).copy()
    missing = set(FIELDS) - set(d)
    if missing:
        raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
    d = d[list(FIELDS)]
    for c in [
        "age",
        "rating",
        "recommend_index",
        "alike_feedback_count",
        "clothing_id",
    ]:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    for c in ["title", "review_text", "division_name", "department_name", "class_name"]:
        d[c] = d[c].astype("string").str.strip().replace("", pd.NA)
    d.division_name = d.division_name.replace("Initmates", "Intimates")
    d = d.drop_duplicates(subset=list(FIELDS)[1:]).reset_index(drop=True)
    for c, allowed in [("rating", range(1, 6)), ("recommend_index", [0, 1])]:
        if not d[c].isin(allowed).all():
            raise ValueError(
                f"{(~d[c].isin(allowed)).sum()} invalid or missing values in {c}"
            )
    d["has_text"] = d.review_text.notna()
    d[["title", "review_text"]] = d[["title", "review_text"]].fillna("")
    d["words"] = d.review_text.str.count(r"\b[\w’'-]+\b")
    d["age_group"] = pd.cut(d.age, [17, 25, 35, 45, 55, 65, float("inf")], labels=AGE)
    d["age_above_90"] = d.age.gt(90)
    d["low"] = d.rating.le(2)
    d["contradiction"] = ((d.rating == 1) & (d.recommend_index == 1)) | (
        (d.rating == 5) & (d.recommend_index == 0)
    )
    for topic in TOPICS:
        d[topic] = d.review_text.map(lambda s: matches(s, topic)).astype(bool)
    d[SIZE] = d[LARGE] | d[SMALL]
    d[COMBINED] = d[QUALITY] | d[RETURN]
    audit = {
        "Original records": len(raw),
        "Duplicate reviews removed": len(raw) - len(d),
        "Cleaned reviews": len(d),
        "Missing review text": int((~d.has_text).sum()),
        "Missing titles": int(d.title.eq("").sum()),
        "Missing product classifications": int(
            d[["class_name", "division_name", "department_name"]]
            .isna()
            .any(axis=1)
            .sum()
        ),
        "Age above 90": int(d.age_above_90.sum()),
        "Rating / recommendation disagree": int(
            (
                (d.low & d.recommend_index.eq(1))
                | (d.rating.ge(4) & d.recommend_index.eq(0))
            ).sum()
        ),
        "Extreme contradictions": int(d.contradiction.sum()),
        "Possible encoding artifacts": int(
            (d.title + " " + d.review_text).str.contains("[�ÃÂ]").sum()
        ),
    }
    return d, audit


@st.cache_data(show_spinner="Preparing catalogue and review themes…", max_entries=2)
def load(path: Path, version: tuple) -> tuple[pd.DataFrame, dict]:
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return preprocess(pd.read_csv(path, encoding=encoding))
        except UnicodeDecodeError:
            if encoding == "cp1252":
                raise


def catalogue():
    filename = "Women Dresses Reviews Dataset .csv"
    path = next(
        (p for p in (ROOT / filename, ROOT / "data" / filename) if p.is_file()), None
    )
    if path is None:
        raise FileNotFoundError(
            f"Place {filename} in the project root or data directory."
        )
    sources = [path, Path(__file__), ROOT / "utils/topics.py"]
    return load(path, tuple((p.stat().st_mtime_ns, p.stat().st_size) for p in sources))
