# TraceHarbor

**Finds the minutes when a service went wrong, and lets an AI assistant look into them without giving it the keys.**

[**Explore the alerts**](https://mustafa-elsherif.github.io/TraceHarbor/) · [CloudWatch replay](https://mustafa-elsherif.github.io/TraceHarbor/bell.html) · [Phishing review](https://mustafa-elsherif.github.io/TraceHarbor/recheck.html) · [Connect an MCP client](#connect-an-mcp-client)

[![The alert explorer: a list of alerts, and one of them with its latency against the usual](docs/explorer.webp)](https://mustafa-elsherif.github.io/TraceHarbor/)

## Real-data tools

- **[BellBudget](https://mustafa-elsherif.github.io/TraceHarbor/bell.html)** replays 17 AWS CloudWatch metrics under a rolling notification cap. [Evaluation and attribution](bellbudget/README.md).
- **[Recheck](https://mustafa-elsherif.github.io/TraceHarbor/recheck.html)** studies human review on 2,258 held-out phishing records with identical feature vectors kept together. [Model card](recheck/README.md).

## Synthetic incident explorer

[Measured results](web/metrics.json) · [MCP tools](server.py) · [Custom integration](SERVICES.md)

TraceHarbor converts ordered request logs into a local SQLite investigation index. An MCP client can inspect alert history, compare training baselines and check neighboring regions. The public dashboard replays the top 50 alerts from a **synthetic** benchmark. No service credentials are required.

## What the experiment found

**1,107,284 requests → 8,640 minute windows → 2,880 held-out windows.** There were 103 positive test windows in six injected incidents. Every method uses the same time boundaries.

![A simple rule beats the forest here. F1 on injected faults. Both are shown.](docs/diagrams/results.webp)

| Detector | Precision | Recall | F1 | Average precision |
| --- | ---: | ---: | ---: | ---: |
| Isolation Forest | 0.660 | 0.680 | 0.670 | 0.757 |
| Maximum absolute median deviation scaled by MAD | 0.720 | 1.000 | 0.837 | 1.000 |

The statistical baseline wins on these large synthetic shifts. The random forest of isolation trees can give similar scores to different extremes. The index exposes Isolation Forest alerts so their failure modes can be inspected. The comparison is offline and one simulation seed cannot establish production performance.

## Run locally

Python 3.12, Node.js 24 for dashboard tests. Use a fresh directory and virtual environment.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python pipeline.py
python investigate.py
python -m unittest discover -s tests -v
node --test
python -m http.server 8080 --directory web --bind 127.0.0.1
```

The first pipeline run creates `trace.sqlite`. Existing indexes are protected against replacement. Use `--db another.sqlite` for another run. The static dashboard at http://localhost:8080 uses only generated fixtures. Regenerate them with `python investigate.py --export-demo`. A custom CSV is never exported by this command.

## Connect an MCP client

A [release](https://github.com/Mustafa-elsherif/TraceHarbor/releases) includes a Python zip application. Install the pinned requirements and point your client at `TraceHarbor.pyz` instead of `server.py` to use it. The bundle contains the local tool code only. Keep the database separate. Build your own with `python bundle.py` and verify the published archive against its accompanying SHA-256 file.

Set the server working directory to the repository containing your locally generated `trace.sqlite`. Use absolute paths for the interpreter and script. The configuration shape depends on your client.

```json
{
  "mcpServers": {
    "traceharbor": {
      "command": "/absolute/path/TraceHarbor/.venv/bin/python",
      "args": ["/absolute/path/TraceHarbor/server.py"],
      "cwd": "/absolute/path/TraceHarbor"
    }
  }
}
```

| Tool | Parameters | Result |
| --- | --- | --- |
| list_alerts | limit from 1 to 50 | Highest scores with service, region and minute |
| window_history | service, region, minute | Prior 15 minutes plus selected minute |
| investigate_alert | service, region, minute | Evidence, decision path and optional peer checks |

Try asking a connected client to list three alerts, investigate the highest and explain which observations support its conclusion. The local agent is a bounded rule-based workflow with no hosted LLM. It checks the training baseline, branches to peer review when latency rises at least 50%, errors increase by five percentage points or volume changes by 40%, and returns inconclusive when no rule fires. A flag is a lead for review and cannot establish a root cause.

## Bring your own ordered stream

Run `python pipeline.py --csv events.csv --db custom.sqlite` with this header and schema.

```csv
minute,service,region,latency_ms,error
0,checkout,east,83.1,0
0,checkout,east,119.4,1
```

The example shows two rows only. Every service-region pair needs continuous minutes from 0 through at least 480, in chronological order. Service and region begin with a lowercase letter followed by up to 31 lowercase letters, digits, underscores or hyphens. Latency ranges from 0 to 600,000 ms, error is 0 or 1. Limits are 128 groups, 10,000 minutes and 10,000 requests per group per minute. Gaps fail validation. A minute with no requests needs a different ingestion policy.

## Architecture and controls

![How it works. Requests: One minute at a time in memory. Aggregates: Count, p95 and error share, on disk. Isolation Forest: One for each service and region (Below the threshold: quiet). Alert: The minute, and how far off it was. Investigator: Fixed queries only, read-only, with its evidence.](docs/diagrams/how-it-works.webp)

- **Data engineering** — [pipeline.py](pipeline.py) keeps a single minute of raw requests in memory, computes count, p95 and error fraction, then writes indexed aggregates to disk. Fitting loads one group of aggregates at a time. This is single-node processing.
- **Unsupervised learning** — One 96-tree Isolation Forest per group. Minutes 0–359 fit the model, 360–479 determine a 99th percentile threshold, and 480 onward are scored. Ratios above one trigger an alert. Injected labels are excluded from fitting.
- **Tool boundaries** — The [investigator](investigate.py) uses a fixed read-only index, parameterized queries, bounded results and no arbitrary query or file tool. The [stdio test](tests/test_stdio.py) launches a real server and calls each tool. Check what your MCP client transmits before exposing private information.
- **Delivery** — GitHub Actions tests both runtimes before publishing the synthetic dashboard to Pages.

[MIT](LICENSE) · [Security policy](SECURITY.md) · [Mustafa ElSherif](https://github.com/Mustafa-elsherif)
