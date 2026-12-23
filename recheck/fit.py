"""Offline selective phishing triage. Takes historical encoded features only."""

from zipfile import ZipFile
from pathlib import Path
import hashlib, json, sys
import numpy as np
from sklearn.model_selection import GroupShuffleSplit
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss


def data(path):
    if (
        hashlib.sha256(path.read_bytes()).hexdigest()
        != "514f582cb44cba17251baf1d59f64cddff16efa2b644d091ce8d2a1e8d492940"
    ):
        raise ValueError("Expected the pinned UCI 327 archive")
    with ZipFile(path) as z:
        raw = z.read("Training Dataset.arff").decode().split("@data")[1]
    d = np.loadtxt(raw.splitlines(), delimiter=",", dtype=int)
    assert d.shape == (11055, 31) and set(np.unique(d[:, -1])) == {-1, 1}
    return d[:, :-1], (d[:, -1] == -1).astype(int)


def split(x):
    groups = np.unique(x, axis=0, return_inverse=True)[1].ravel()

    def holdout(idx, portion, seed):
        a, b = next(
            GroupShuffleSplit(1, test_size=portion, random_state=seed).split(
                x[idx], groups=groups[idx]
            )
        )
        return idx[a], idx[b]

    a, test = holdout(np.arange(len(x)), 0.2, 42)
    train, val = holdout(a, 0.25, 43)
    assert not (
        set(groups[train]) & set(groups[test])
        or set(groups[val]) & set(groups[test])
        or set(groups[val]) & set(groups[train])
    )
    return train, val, test


def measure(y, p, review):
    auto = ~review
    fp = int(((p >= 0.5) & (y == 0) & auto).sum())
    fn = int(((p < 0.5) & (y == 1) & auto).sum())
    return dict(
        review=int(review.sum()),
        auto=int(auto.sum()),
        fp=fp,
        fn=fn,
        error=round((fp + fn) / max(1, int(auto.sum())), 5),
    )


def experiment(x, y):
    tr, va, te = split(x)
    models = [
        LogisticRegression(max_iter=2000),
        ExtraTreesClassifier(n_estimators=240, min_samples_leaf=2, random_state=42),
    ]
    p = np.array([model.fit(x[tr], y[tr]).predict_proba(x)[:, 1] for model in models])
    result = dict(
        split=list(map(len, (tr, va, te))),
        unique=int(len(np.unique(x, axis=0))),
        models={},
    )
    for label, prob in zip(
        ["Logistic", "ExtraTrees", "Blend"], [p[0], p[1], p.mean(0)]
    ):
        scores = dict(
            auc=round(float(roc_auc_score(y[te], prob[te])), 5),
            brier=round(float(brier_score_loss(y[te], prob[te])), 5),
            curve=[],
        )
        uncertainty = 1 - 2 * abs(prob - 0.5)
        for pct in [0, 2, 5, 10, 15, 20, 30]:
            threshold = np.quantile(uncertainty[va], 1 - pct / 100) if pct else 1
            decisions = uncertainty[te] > threshold
            scores["curve"].append(
                dict(
                    target=pct,
                    threshold=round(float(threshold), 6),
                    **measure(y[te], prob[te], decisions),
                )
            )
        result["models"][label] = scores
    # Review routing uses only model predictions. Labels are for retrospective scoring.
    result["cases"] = [
        [int(i), round(a, 8), round(b, 8), int(y[i])]
        for i, (a, b) in zip(te, p[:, te].T)
    ]
    return result


if __name__ == "__main__":
    output = experiment(*data(Path(sys.argv[1])))
    print(output["split"], output["unique"])
    for k, v in output["models"].items():
        print(k, v["auc"], v["curve"][0], v["curve"][3])
    Path(__file__).resolve().parents[1].joinpath("web/recheck.json").write_text(
        json.dumps(output, separators=(",", ":")) + "\n"
    )
