# AI Privacy & Governance Monitoring System

A local review desk for potential PHI and PII in synthetic healthcare AI prompts, responses, transcripts and summaries. Python screens each example, SQLite tracks decisions, and a self-contained dashboard shows which cases still need attention.

![Daily alert volume and monitoring coverage](reports/overview.svg)

## What needs attention?

On December 20, three workflows delivered their daily batches. Referral routing did not. The six alerts recorded that day cover only the three completed scans. Treating the missing batch as a clean scan would overstate coverage.

Across the six-week demo, **47 cases remain open**. Of those, 34 still need a decision and 13 have a confirmed finding awaiting remediation. A reviewer can close a case, reopen it when evidence changes, and reconstruct the earlier decision.

## Try it in two minutes

1. Download and extract the repository. Open **reports/index.html** in a modern browser to explore the read-only snapshot offline.
2. For a working queue, double-click **START.bat** on Windows or run `python run.py --serve` with Python 3.10 or newer. The app uses the standard library and a random loopback port. Keep the terminal open.
3. Choose **Case queue → Reopened history** and open **AG-0019**. A ticket reference looked like a member identifier. The analyst dismissed it, a quality review reopened it, and a privacy lead recorded the final decision.
4. Select **Open**, search for **AG-0279**, and inspect the evidence summary. Try **Escalate → Context unclear**, then **Dismiss → Operational reference**. Each save adds an event. The original intake stays in the same reporting period.
5. Press Ctrl+C in the terminal to stop the server. Run `python run.py --export` to save your session under `work/reports/`.

## Design

```mermaid
flowchart TD
    A["Expected daily batches"] --> B{"Scan completed?"}
    B -->|No| C["Missing or failed batch"]
    B -->|Yes| D["Screen synthetic artifacts"]
    D --> E["Review candidate signals"]
    E --> F["Append decision history"]
    F --> G["Latest case state"]
    G --> H["SQL cohort reports"]
    C --> H
    D --> I["Complete batch counts"]
    I --> H
```

| Question | Evidence |
| --- | --- |
| Did every workflow report? | [Batch ledger](reports/batches.csv) separates failed, missing and completed scans. |
| Which cases need follow-up? | [Queue](reports/cases.csv) includes owner, age, priority and a controlled evidence description. |
| Who changed a decision? | [Event log](reports/history.csv) preserves each step and the simulated reviewer role. |
| How do results vary over time? | [Daily](reports/daily.csv), [weekly](reports/weekly.csv), [monthly](reports/monthly.csv) and [workflow](reports/project.csv) cohorts use the latest decision for each alert. |

## Reproduce the analysis

```bash
python -m unittest -v
python run.py
python run.py --serve
```

The first command runs the core tests. The second rebuilds the public snapshot in memory. The third starts a persistent local session. Windows users can also run `./Run.ps1 -TestOnly` or `./Run.ps1 -Export` in PowerShell. See the [runbook](docs/runbook.md) for troubleshooting and browser checks.

- [monitor.py](monitor.py) generates the fixture, screens signals and validates transitions.
- [Schema](sql/schema.sql) defines the batch ledger, event guards and latest-state view.
- [Metrics](sql/metrics.sql) aggregates at batch grain before grouping by period.
- [run.py](run.py) serves the dashboard and exports a separate snapshot.
- [Metric definitions and limitations](docs/metrics.md) explain the denominator and reporting window.

## Scope and privacy

This independent portfolio simulation uses fictional workflows, generated content and scripted initial decisions. All processing runs locally. The sample rules only recognize a few constructed patterns. No AI model is trained or called. A match prompts review and cannot establish a privacy incident on its own.

The app accepts only the included fixture and controlled decisions. It has no production identity provider, clinical integration or compliance certification. Keep real patient data, employer records and credentials out of this project.
