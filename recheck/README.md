# Recheck · selective phishing classification

[Inspect the executed threshold audit](study.ipynb)

[Try the review desk](https://mustafa-elsherif.github.io/TraceHarbor/recheck.html)

![Actual browser capture of the review queue](../docs/recheck.jpg)

**Question.** How much uncertainty can a reviewer remove from automatic decisions at a chosen workload? A local router orders archived rows by uncertainty. An evaluator joins labels only after routing. Exported queues contain record IDs and scores only. No URLs, browser extensions, network scanners or live blocking.

**Contribution.** Couple a validation-calibrated review target with a duplicate-resistant evaluation and an inspectable queue. Compare a linear classifier, 240 randomized trees and an equal probability blend. The inspiration is [selective classification](https://mlanthology.org/neurips/2017/geifman2017neurips-selective/). No theoretical risk guarantee is assumed.

[UCI Phishing Websites](https://doi.org/10.24432/C51W2X) by Rami Mohammad and Lee McCluskey, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Extracted 30 encoded features from Training Dataset.arff, mapped −1 to phishing and published derived predictions with original zero-based row indices. The 11,055 samples contain 5,785 unique feature vectors. Two seeded group splits keep exact duplicates together. Train 6,514, validation 2,283, test 2,258. No timestamp or domain split is available. Modern site performance is unknown.

| Model | ROC AUC | No deferral errors | Reviewed at 10% target | Errors among remaining |
|---|---:|---:|---:|---:|
| Logistic |0.97550|171|192|97 / 2066|
| ExtraTrees |0.98969|124|216|38 / 2042|
| Blend |0.98619|141|212|64 / 2046|

Uncertainty is 1 − 2 × distance to 0.5. The threshold is the validation quantile. Actual review volume varies on test. Scores are model estimates without probability calibration. Human errors and review costs are unmeasured. Results on the automatic subset alone say nothing about overall correctness after review.

## Reproduction from the repository root

    python -m pip install numpy==2.3.5 scikit-learn==1.8.0
    curl -fL 'https://archive.ics.uci.edu/static/public/327/phishing+websites.zip' -o uci.zip
    python recheck/fit.py uci.zip
    node --test tests/studies.test.mjs
    python -m http.server 8000 --directory web --bind 127.0.0.1

The script checks the archive digest. No need to download the data for browser replay. The precomputed file contains retrospective labels. It is an evaluation tool, not a secure examination system.

## Airplane mode

[Download the standalone desk](https://mustafa-elsherif.github.io/TraceHarbor/recheck-offline.html) or run python recheck/pack.py to build it. Open the saved HTML directly in a modern browser. Inline script execution is restricted to a content hash and network data connections are disabled. External attribution links still require a connection.
