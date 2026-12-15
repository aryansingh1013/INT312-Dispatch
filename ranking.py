import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def rank(rows, mode, interests, history, focus=None):
    if not rows or mode == "Latest":
        return rows
    docs = [f"{r['category']} {r['category']} {r['title']} {r['description']}" for r in rows]
    vectorizer = TfidfVectorizer(stop_words="english", sublinear_tf=True)
    matrix = vectorizer.fit_transform(docs)
    if focus:
        scores = cosine_similarity(matrix, matrix[focus-1]).ravel()
    elif mode == "Trending":
        # Input is ordered newest first. Reward related coverage and recency.
        scores = cosine_similarity(matrix).mean(axis=1) + .04/(1+np.arange(len(rows))/20)
    else:
        query = vectorizer.transform([" ".join(interests)]).toarray()
        read = [i for i,r in enumerate(rows) if r["id"] in history]
        if read:
            query += np.asarray(matrix[read].mean(axis=0))
        scores = cosine_similarity(matrix, query).ravel()
        scores[read] -= 2
    return [rows[i] for i in np.argsort(-scores, kind="stable") if i+1 != focus]
