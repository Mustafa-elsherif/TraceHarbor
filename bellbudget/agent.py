"""Bounded, offline policy search. No cloud SDK and no ability to page anyone."""

from itertools import product
from pathlib import Path
import json
import argparse

DATA = Path(__file__).resolve().parents[1] / "web/bell.json"
BASE = ("MAD", 0.99, 12, 3)
GRID = tuple(
    product(
        ["MAD", "Z", "Forest", "Vote"],
        [0.95, 0.98, 0.99, 0.995],
        [1, 6, 12, 24],
        [1, 3, 6, 288],
    )
)


def evaluate(rows, policy):
    model, threshold, cooldown, cap = policy
    pages = hits = outside = windows = 0
    for r in rows:
        events = r["events"]
        windows += len(events)
        seen = set()
        sent = []
        for time, rank in r["signals"][model]:
            if rank < threshold or sent and time - sent[-1] < cooldown:
                continue
            if len(sent) >= cap and time - sent[-cap] < 288:
                continue
            sent.append(time)
            found = next((i for i, (a, b) in enumerate(events) if a <= time < b), None)
            if found is None:
                outside += 1
            else:
                seen.add(found)
        hits += len(seen)
        pages += len(sent)
    return dict(
        streams=len(rows), hits=hits, windows=windows, pages=pages, outside=outside
    )


def propose(train, limit):
    # Select on other streams. Never inspect the target in this function.
    choices = []
    for p in GRID:
        scores = evaluate(train, p)
        if scores["pages"] <= limit * len(train):
            choices.append((-scores["hits"], scores["outside"], scores["pages"], p))
    if not choices:
        return None
    return min(choices)[-1]


def audit(rows, limit):
    if type(limit) is not int or not 0 <= limit <= 100:
        raise ValueError("Expected a page budget from 0 to 100")
    if len(rows) < 2:
        raise ValueError("Need independent training and replay streams")
    actions = []
    for i, target in enumerate(rows):
        policy = propose(rows[:i] + rows[i + 1 :], limit)
        item = dict(
            name=target["name"], policy=policy, reference=evaluate([target], BASE)
        )
        if policy is None:
            item["verdict"] = "abstain"
        else:
            result = evaluate([target], policy)
            item["result"] = result
            if result["pages"] > limit:
                item["verdict"] = "budget exceeded"
            elif result["hits"] < item["reference"]["hits"]:
                item["verdict"] = "coverage regression"
            else:
                item["verdict"] = "human review"
        actions.append(item)
    paired = [a for a in actions if a.get("result")]
    return dict(
        mode="offline audit only",
        candidate_count=len(GRID),
        training_mean_cap=limit,
        paired_streams=len(paired),
        summary={
            name: {
                k: sum(a[name][k] for a in paired)
                for k in ["hits", "windows", "pages", "outside"]
            }
            for name in ["reference", "result"]
        },
        actions=actions,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--budget", type=int, default=12)
    print(
        json.dumps(audit(json.loads(DATA.read_text()), p.parse_args().budget), indent=2)
    )
