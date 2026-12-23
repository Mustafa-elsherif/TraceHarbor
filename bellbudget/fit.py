"""Strictly causal CloudWatch replay with a capped incident notification budget."""

from zipfile import ZipFile
from pathlib import Path
import json, sys, csv, io, hashlib
import numpy as np
from sklearn.ensemble import IsolationForest


def dataset(path):
    with ZipFile(path) as z:
        if z.comment.decode() != "ea702d75cc2258d9d7dd35ca8e5e2539d71f3140":
            raise ValueError("Expected NAB reference commit")
        prefix = z.namelist()[0]
        windows = json.loads(z.read(prefix + "labels/combined_windows.json"))
        for name, ranges in windows.items():
            if not name.startswith("realAWSCloudwatch/"):
                continue
            blob = z.read(prefix + "data/" + name)
            rows = list(csv.DictReader(io.StringIO(blob.decode())))
            times = np.array([r["timestamp"] for r in rows], dtype="datetime64[s]")
            times, first = np.unique(times, return_index=True)
            rows = [rows[i] for i in first]
            assert np.all(np.diff(times) > np.timedelta64(0, "s"))
            bounds = [
                [
                    int(times.searchsorted(np.datetime64(a))),
                    int(times.searchsorted(np.datetime64(b), side="right")),
                ]
                for a, b in ranges
            ]
            yield (
                name.split("/")[-1][:-4],
                np.array([float(r["value"]) for r in rows]),
                bounds,
                hashlib.sha256(blob).hexdigest(),
            )


def detect(values):
    history = np.lib.stride_tricks.sliding_window_view(values, 49)
    past, x = history[:, :-1], history[:, -1]
    avg = past.mean(1)
    med = np.median(past, axis=1)
    sd = past.std(1)
    mad = np.median(abs(past - med[:, None]), axis=1)
    cut = len(values) // 4
    floor = max(1e-9, np.std(values[:cut]) * 0.01)
    features = np.column_stack(
        [x, x - past[:, -1], x - avg, sd, abs(x - med) / (1.4826 * mad + floor)]
    )
    train = cut - 48
    model = IsolationForest(n_estimators=90, random_state=42).fit(features[:train])
    signals = {
        "Z": abs(x - avg) / (sd + floor),
        "MAD": features[:, -1],
        "Forest": -model.score_samples(features),
    }
    # First quarter used to fit. Next quarter calibrates ranks. Final half is held out.
    start = len(values) // 2
    ranks = {}
    for key, s in signals.items():
        calibration = np.sort(s[train : start - 48])
        ranks[key] = np.searchsorted(calibration, s[start - 48 :], side="left") / len(
            calibration
        )
    ranks["Vote"] = np.median(list(ranks.values()), axis=0)
    return start, ranks


def dispatch(scores, cutoff, cooldown, budget):
    sent = []
    for t, v in enumerate(scores):
        if v < cutoff or (sent and t - sent[-1] < cooldown):
            continue
        if len(sent) >= budget and t - sent[-budget] < 288:
            continue
        sent.append(t)
    return sent


def replay(path):
    results = []
    for name, values, ranges, digest in dataset(path):
        start, ranks = detect(values)
        eligible = [[a - start, b - start] for a, b in ranges if a >= start and b > a]
        results.append(
            dict(
                name=name,
                sha256=digest,
                n=len(values),
                start=start,
                events=eligible,
                samples=np.round(values[start:], 5).tolist(),
                signals={
                    k: [
                        [int(i), round(float(v), 7)]
                        for i, v in enumerate(s)
                        if v >= 0.95
                    ]
                    for k, s in ranks.items()
                },
            )
        )
    return results


if __name__ == "__main__":
    rows = replay(Path(sys.argv[1]))
    print(len(rows), sum(r["n"] for r in rows), sum(len(r["events"]) for r in rows))
    Path(__file__).resolve().parents[1].joinpath("web/bell.json").write_text(
        json.dumps(rows, separators=(",", ":")) + "\n"
    )
