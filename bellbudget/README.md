# BellBudget · bounded incident notifications

[Inspect the executed budget sensitivity study](study.ipynb)

[Run the CloudWatch replay](https://mustafa-elsherif.github.io/TraceHarbor/bell.html)

![Actual browser capture of the metric traces](../docs/bell.jpg)

**Question.** Which recorded event windows remain visible when a responder can only accept a limited number of pages? The contribution is a sample-by-sample replay comparing the same detector with and without a rolling budget. The experiment separates duplicate pages from unique detected windows and records each suppressed count.

## Data and scoring

Use the 17 realAWSCloudwatch series from [NAB](https://github.com/numenta/NAB/tree/ea702d75cc2258d9d7dd35ca8e5e2539d71f3140) by Numenta under the [included MIT license](NAB-LICENSE.txt). Inspired by [Lavin and Ahmad](https://arxiv.org/abs/1510.03336). This is a new event-coverage metric, not the NAB competition score. The historical series are not current infrastructure telemetry.

Keep the first observation per timestamp, removing 22 duplicates. Use the first quarter of each series for fitting, the second for score ranks and the final half for evaluation. There are 67,718 unique within-series time samples and 17 eligible windows starting in the final halves. Each value sees 48 preceding samples. Detectors are rolling Z, median absolute deviation, Isolation Forest on five causal features and the median of their three empirical ranks. Ties use the lower rank. Historical gaps mean 288 observations may span more than 24 hours.

At the 99th percentile with a 12-observation cooldown, the MAD rule without a cap produced 362 notifications, 312 outside labels and 15 windows hit. Capping each stream at three per 288 observations gave 203 notifications, 174 outside labels and 14 windows hit. Extra pages inside the same window do not raise coverage. A page outside a label is not proof of a false alarm. The default illustrates the tradeoff rather than a tuned operating point.

## Reproduce from the repository root

    python -m pip install numpy==2.3.5 scikit-learn==1.8.0
    curl -fL https://codeload.github.com/numenta/NAB/zip/ea702d75cc2258d9d7dd35ca8e5e2539d71f3140 -o nab.zip
    python bellbudget/fit.py nab.zip
    node --test tests/studies.test.mjs
    python -m http.server 8000 --bind 127.0.0.1 --directory web

The pinned commit is checked in the ZIP comment. Source checksums, evaluation samples and ranks at or above 0.95 are stored in web/bell.json. Changing the rank floor requires rebuilding. The export has zero-based positions relative to each held-out suffix.

Photo credit: [Rack with varoius servers](https://commons.wikimedia.org/wiki/File:Rack_with_varoius_servers.jpg), Aaron Hall, [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/). Resized JPEG, metadata removed, displayed cropped. The image retains CC BY-SA 2.0. It illustrates server equipment and is unrelated to the AWS traces.

## Additional deployment and analysis

Serve only the five required files with a non-root container. Build from the repository root in a clean checkout. Validate your chosen base image and pin its digest for production.

    docker build -f bellbudget/Containerfile -t bellbudget .
    docker run --rm --read-only --tmpfs /tmp -p 127.0.0.1:8080:8080 bellbudget

The self-hosted root opens the replay. Run node bellbudget/sweep.mjs to regenerate [the nondominated settings](frontier.json) across 256 policies. A setting is dominated if another matches or beats its coverage with no more notifications or outside pages, with at least one strict improvement. The sweep is retrospective and uses test labels. It cannot be used as an unbiased estimate for a newly selected production policy.

## Bounded policy agent and read-only MCP

Run python -m bellbudget.agent --budget 12 to print an [audit](audit.json). The input is a target on **mean training pages per stream over the held-out suffix**, separate from the 288-observation rolling cap. For every target stream the agent excludes that entire stream from policy search, evaluates 256 choices on the remaining 16, rejects over-budget choices and ranks alternatives by coverage, outside pages and total pages. No feasible candidate means abstention. It then replays the frozen choice on the excluded stream and flags overruns or coverage regressions before human review. There are no cloud credentials, LLM requests, corrective actions or notification permissions.

On the archived 17 folds the agent hit 15 of 17 windows with 152 pages, 125 outside annotations. The fixed reference hit 14 with 203 pages, 174 outside. Three excluded streams exceeded the 12-page target. This is retrospective cross-stream policy selection on the same benchmark used for exploration. Related cloud metrics may co-vary. No production guarantee or live deployment follows from this test.

After installing the root requirements, configure a local MCP client to launch python -m bellbudget.tools in this repository as a stdio subprocess. Use describe_streams, baseline(name), and review_budget(budget) to inspect the same experiment without shell or arbitrary file inputs.
