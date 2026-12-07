"""Intent classifier + hybrid retriever, trained at start-up from poc/data (takes < 1 s)."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import make_pipeline, make_union

DATA = Path(__file__).resolve().parents[1] / "poc" / "data"
TAU = 0.3  # confidence threshold for escalation (calibrated in poc/experiment.py)


def _tok(s: str) -> list[str]:
    return "".join(ch.lower() if ch.isalnum() else " " for ch in s).split()


def _norm(x):
    x = np.asarray(x, float)
    return (x - x.min()) / (x.max() - x.min() + 1e-9)


class Engine:
    def __init__(self, data_dir: Path = DATA):
        df = pd.read_csv(data_dir / "intents.csv")
        self.escalate = json.load(open(data_dir / "escalate_intents.json"))
        kb = json.load(open(data_dir / "kb.json", encoding="utf-8"))
        self.ids = [d["doc_id"] for d in kb]
        self.docs = {d["doc_id"]: d["text"] for d in kb}

        self.clf = make_pipeline(
            make_union(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
                       TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
            LogisticRegression(C=10, max_iter=2000))
        self.clf.fit(df.text, df.intent)

        texts = [self.docs[i] for i in self.ids]
        self.bm25 = BM25Okapi([_tok(t) for t in texts])
        self.tfc = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True).fit(texts + list(df.text))
        self.Dc = self.tfc.transform(texts)

    def classify(self, text: str) -> tuple[str, float, dict]:
        p = self.clf.predict_proba([text])[0]
        probs = dict(zip(self.clf.classes_, p))
        intent = max(probs, key=probs.get)
        return intent, float(probs[intent]), probs

    def retrieve(self, text: str, probs: dict, k: int = 3) -> list[dict]:
        s = 0.5 * _norm(self.bm25.get_scores(_tok(text))) + \
            0.5 * _norm(cosine_similarity(self.tfc.transform([text]), self.Dc)[0])
        s = s + 0.5 * np.array([probs.get(i, 0.0) for i in self.ids])   # intent prior
        order = np.argsort(-s)[:k]
        return [{"doc_id": self.ids[i], "text": self.docs[self.ids[i]], "score": round(float(s[i]), 3)} for i in order]
