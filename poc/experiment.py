"""PoC experiments: intent classification, retrieval, escalation, fairness, ablation.
Template-disjoint test split: templates F3 and I3 of every intent are never seen in training."""
import json, time, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import make_pipeline, make_union
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.naive_bayes import MultinomialNB
from sklearn.dummy import DummyClassifier
from sklearn.model_selection import GroupKFold, cross_val_score
from sklearn.metrics import (accuracy_score, precision_recall_fscore_support, confusion_matrix,
                             ConfusionMatrixDisplay, recall_score)
from sklearn.metrics.pairwise import cosine_similarity
from rank_bm25 import BM25Okapi

R = {}
df = pd.read_csv("data/intents.csv")
test_mask = df.template.isin(["F3", "I3"])
tr, te = df[~test_mask].reset_index(drop=True), df[test_mask].reset_index(drop=True)
R["split"] = {"train": len(tr), "test": len(te), "intents": df.intent.nunique()}
ESC = json.load(open("data/escalate_intents.json"))

def feats(kind="word+char"):
    w = TfidfVectorizer(lowercase=True, ngram_range=(1, 2), sublinear_tf=True, min_df=1)
    c = TfidfVectorizer(lowercase=True, analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)
    return {"word": w, "char": c, "word+char": make_union(w, c)}[kind]

models = {
    "Baseline (majority)": make_pipeline(feats("word"), DummyClassifier(strategy="most_frequent")),
    "Multinomial NB": make_pipeline(feats(), MultinomialNB(alpha=0.1)),
    "Logistic Regression": make_pipeline(feats(), LogisticRegression(C=10, max_iter=2000)),
    "Linear SVM": make_pipeline(feats(), LinearSVC(C=1.0)),
}
rows = []
groups = tr.intent + "_" + tr.template
for name, m in models.items():
    cv = cross_val_score(m, tr.text, tr.intent, cv=GroupKFold(5), groups=groups, scoring="f1_macro")
    t0 = time.perf_counter(); m.fit(tr.text, tr.intent); fit_s = time.perf_counter() - t0
    t0 = time.perf_counter()
    for _ in range(5): pred = m.predict(te.text)
    ms = (time.perf_counter() - t0) / 5 / len(te) * 1000
    p, r, f, _ = precision_recall_fscore_support(te.intent, pred, average="macro", zero_division=0)
    rows.append({"model": name, "cv_macroF1": cv.mean(), "cv_std": cv.std(), "test_acc": accuracy_score(te.intent, pred),
                 "test_P": p, "test_R": r, "test_F1": f, "ms_per_query": ms, "fit_s": fit_s})
res = pd.DataFrame(rows); R["models"] = res.round(4).to_dict("records"); print(res.round(3).to_string())

best = models["Logistic Regression"]
pred = best.predict(te.text); proba = best.predict_proba(te.text); conf = proba.max(1)
labels = sorted(df.intent.unique())
fig, ax = plt.subplots(figsize=(10, 9))
ConfusionMatrixDisplay(confusion_matrix(te.intent, pred, labels=labels), display_labels=labels).plot(
    ax=ax, xticks_rotation=60, colorbar=False, cmap="Blues")
ax.set_title("Confusion matrix – Logistic Regression (template-disjoint test set)")
plt.tight_layout(); plt.savefig("fig_confusion_matrix.png", dpi=160); plt.close()

# per-intent F1
p, r, f, s = precision_recall_fscore_support(te.intent, pred, labels=labels, zero_division=0)
R["per_intent"] = pd.DataFrame({"intent": labels, "P": p, "R": r, "F1": f, "n": s}).round(3).to_dict("records")

# Escalation policy: escalate if predicted intent is escalation-type OR confidence < tau
y_esc = te.intent.map(ESC).values
esc_rows = []
for tau in [0.0, 0.3, 0.4, 0.5]:
    e = np.array([ESC[pi] for pi in pred]) | (conf < tau)
    tp = (e & y_esc).sum(); fp = (e & ~y_esc).sum(); fn = (~e & y_esc).sum()
    esc_rows.append({"tau": tau, "precision": tp / max(tp + fp, 1), "recall": tp / max(tp + fn, 1),
                     "escalation_rate": e.mean()})
R["escalation"] = pd.DataFrame(esc_rows).round(3).to_dict("records")
TAU = 0.3
esc_pred = np.array([ESC[pi] for pi in pred]) | (conf < TAU)

# Fairness by register (quality-of-service)
fr = []
for g, idx in te.groupby("register").groups.items():
    idx = np.array(list(idx)); yt, yp = te.intent.values[idx], pred[idx]
    ye, ep = y_esc[idx], esc_pred[idx]
    tpr = (ep & ye).sum() / max(ye.sum(), 1); fpr = (ep & ~ye).sum() / max((~ye).sum(), 1)
    fr.append({"register": g, "n": len(idx), "accuracy": accuracy_score(yt, yp),
               "macroF1": precision_recall_fscore_support(yt, yp, average="macro", zero_division=0)[2],
               "esc_TPR": tpr, "esc_FPR": fpr})
fr = pd.DataFrame(fr); R["fairness"] = fr.round(3).to_dict("records")
R["fairness_gaps"] = {"accuracy_gap_pp": round((fr.accuracy.max() - fr.accuracy.min()) * 100, 1),
                      "TPR_gap": round(fr.esc_TPR.max() - fr.esc_TPR.min(), 3),
                      "FPR_gap": round(fr.esc_FPR.max() - fr.esc_FPR.min(), 3)}
plt.figure(figsize=(6, 3.6)); plt.bar(fr.register, fr.accuracy, color=["#4C78A8", "#72B7B2", "#F58518"])
for i, v in enumerate(fr.accuracy): plt.text(i, v + 0.01, f"{v:.2f}", ha="center")
plt.ylim(0, 1.05); plt.ylabel("Accuracy"); plt.title("Intent accuracy per register (fairness check)")
plt.tight_layout(); plt.savefig("fig_fairness_register.png", dpi=160); plt.close()

# Ablation
abl = []
def run(name, m, trd):
    m.fit(trd.text, trd.intent); pr = m.predict(te.text)
    abl.append({"config": name, "test_F1": precision_recall_fscore_support(te.intent, pr, average="macro", zero_division=0)[2],
                "F1_informal": precision_recall_fscore_support(te.intent[te.register == "informal"], pr[te.register == "informal"], average="macro", zero_division=0)[2],
                "F1_typo": precision_recall_fscore_support(te.intent[te.register == "typo"], pr[te.register == "typo"], average="macro", zero_division=0)[2]})
LR = lambda: LogisticRegression(C=10, max_iter=2000)
run("LR word+char (full)", make_pipeline(feats("word+char"), LR()), tr)
run("− char n-grams (word only)", make_pipeline(feats("word"), LR()), tr)
run("− word n-grams (char only)", make_pipeline(feats("char"), LR()), tr)
run("− informal & typo training data", make_pipeline(feats("word+char"), LR()), tr[tr.register == "formal"])
R["ablation"] = pd.DataFrame(abl).round(3).to_dict("records"); print(pd.DataFrame(abl).round(3))

# Explainability: top positive features per intent (linear model => exact additive contributions)
w_vec = TfidfVectorizer(lowercase=True, ngram_range=(1, 2), sublinear_tf=True)
Xw = w_vec.fit_transform(tr.text); lr_w = LogisticRegression(C=10, max_iter=2000).fit(Xw, tr.intent)
fn = np.array(w_vec.get_feature_names_out())
R["top_features"] = {c: list(fn[np.argsort(lr_w.coef_[i])[::-1][:5]]) for i, c in enumerate(lr_w.classes_)}

# Retrieval
kb = json.load(open("data/kb.json")); ids = [d["doc_id"] for d in kb]; texts = [d["text"] for d in kb]
tok = lambda s: [t for t in "".join(ch.lower() if ch.isalnum() else " " for ch in s).split()]
bm25 = BM25Okapi([tok(t) for t in texts])
tfw = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True).fit(texts + list(tr.text))
tfc = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True).fit(texts + list(tr.text))
Dw, Dc = tfw.transform(texts), tfc.transform(texts)
def norm(x): x = np.asarray(x, float); return (x - x.min()) / (x.max() - x.min() + 1e-9)
def scores(q, method):
    if method == "BM25": return np.array(bm25.get_scores(tok(q)))
    if method == "TF-IDF word": return cosine_similarity(tfw.transform([q]), Dw)[0]
    if method == "TF-IDF char": return cosine_similarity(tfc.transform([q]), Dc)[0]
    if method == "Hybrid (BM25 + char)": return 0.5 * norm(scores(q, "BM25")) + 0.5 * norm(scores(q, "TF-IDF char"))
    if method == "Hybrid + intent prior":
        s = scores(q, "Hybrid (BM25 + char)"); pp = dict(zip(best.classes_, best.predict_proba([q])[0]))
        return s + 0.5 * np.array([pp.get(i, 0) for i in ids])
ret = []
for mth in ["TF-IDF word", "BM25", "TF-IDF char", "Hybrid (BM25 + char)", "Hybrid + intent prior"]:
    rr, r1, r3 = [], [], []
    for q, gold in zip(te.text, te.intent):
        order = [ids[i] for i in np.argsort(-scores(q, mth))]; rank = order.index(gold) + 1
        rr.append(1 / rank); r1.append(rank <= 1); r3.append(rank <= 3)
    ret.append({"method": mth, "Recall@1": np.mean(r1), "Recall@3": np.mean(r3), "MRR": np.mean(rr)})
R["retrieval"] = pd.DataFrame(ret).round(3).to_dict("records"); print(pd.DataFrame(ret).round(3))

json.dump(R, open("results.json", "w"), indent=1, ensure_ascii=False, default=float)
print(json.dumps({k: R[k] for k in ["split", "escalation", "fairness", "fairness_gaps"]}, indent=1, default=float))
