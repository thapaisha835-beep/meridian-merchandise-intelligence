import re
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS

STOP = ENGLISH_STOP_WORDS - {"no", "not", "never", "nor", "too"}


def tokenize(text: str) -> list[str]:
    text = re.sub(r"n['’]t\b", " not", text.lower())
    return [w for w in re.findall(r"\b[a-z]{2,}\b", text) if w not in STOP]


@st.cache_resource(max_entries=4, show_spinner="Indexing review language…")
def document_terms(bodies: pd.Series, ngram: int):
    """Build a read-only document-presence index shared by filtered populations."""
    vectorizer = CountVectorizer(
        tokenizer=tokenize, token_pattern=None, binary=True, ngram_range=(ngram, ngram)
    )
    try:
        matrix = vectorizer.fit_transform(bodies)
    except ValueError:
        return None
    return matrix, vectorizer.get_feature_names_out(), bodies.index


@st.cache_data(max_entries=12, show_spinner="Comparing review language…")
def language(
    bodies: pd.Series, recommended: pd.Series, minimum: int, ngram: int
) -> pd.DataFrame:
    if recommended.nunique() < 2 or len(recommended) < minimum:
        return pd.DataFrame()
    index = document_terms(bodies, ngram)
    if index is None:
        return pd.DataFrame()
    matrix, names, rows = index
    counts = []
    odds = []
    for value in [1, 0]:
        positions = rows.get_indexer(recommended.index[recommended.eq(value)])
        if (positions < 0).any():
            raise ValueError("Review selection is absent from the language index.")
        count = np.asarray(matrix[positions].sum(axis=0)).ravel()
        counts.append(count)
        odds.append(np.log((count + 0.5) / (len(positions) - count + 0.5)))
    eligible = (counts[0] + counts[1]) >= minimum
    return pd.DataFrame(
        {"Phrase": names[eligible], "Log odds": (odds[0] - odds[1])[eligible]}
    ).sort_values("Log odds")
