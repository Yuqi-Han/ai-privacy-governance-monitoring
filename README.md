# AI Privacy & Governance Monitoring System

[Yuqi Han](https://github.com/Yuqi-Han) · **02 / Privacy operations** · Synthetic study · [Read-only demo](https://yuqi-han.github.io/ai-privacy-governance-monitoring/)

A healthcare privacy analyst has two queues to investigate. Which AI workflows failed to report, and which potential identifiers still need a decision? This independent Python and SQLite project follows both from scheduled delivery through review and remediation.

**Explore the demo** · [Download main](https://github.com/Yuqi-Han/ai-privacy-governance-monitoring/archive/refs/heads/main.zip) · [Review guide](docs/runbook.md) · [SQL definitions](docs/metrics.md) · [Automated checks](https://github.com/Yuqi-Han/ai-privacy-governance-monitoring/actions/workflows/checks.yml)

Extract the archive and open **reports/index.html** in a browser. The offline dashboard includes searchable cases, evidence summaries, history and performance reports. To record a decision, double-click **START.bat** on Windows or run `python run.py --serve` with Python 3.10+. The app runs locally with the Python standard library.

## Dashboard walkthrough

Compare **Batch coverage** with **Case queue** and **Review performance**. Five scheduled batches have unknown results. Exclude them from any claim of zero alerts.

[![AI privacy walkthrough, with numbered steps and captions](https://raw.githubusercontent.com/Yuqi-Han/Yuqi-Han/main/assets/p2.gif)](https://yuqi-han.github.io/ai-privacy-governance-monitoring/)

<details>
<summary>Static preview</summary>

![Coverage, intake volume and open work across four fictional healthcare AI workflows](docs/images/overview.png)

</details>


## What I would investigate first

- **Coverage.** Appeal drafts failed on December 21. Benefit answers delivered three artifacts with zero alerts. Only the second scan supports a zero count. Five of the 172 scheduled batches still have unknown results.
- **Review backlog.** Of 53 open cases, 40 need a decision and 13 await remediation. Benefit answers has the largest number of overdue first decisions (8). I would review these cases alongside the failed delivery.
- **A misleading signal.** Open **Case queue → Reopened history → AG-0019**. A support ticket resembles a member ID. A second reviewer upheld the dismissal. The reason and both decisions remain visible.

### Review performance

The initial snapshot covers 43 simulated days and 7,964 synthetic artifacts. Reviewers met the demo target on 252 of 302 evaluated cases (83.4%). The denominator includes 23 overdue cases without a first decision. Another 17 cases are still within their review window.

![First decision targets, overdue cases and aging by workflow](docs/images/performance.png)

### Try an investigation

On the local server, find **IN-20261221-1-001** in the open queue. Read the evidence summary. Try **Assign → Escalate → Confirm → Resolve**, then **Reopen** if new evidence arrives. Each save checks the current version. Changes stay under the ignored work directory.

![Simulated medical record signal and reviewer decisions](docs/images/review.png)

## Replay a failed delivery

Run these commands in the project root. Stop the local server first. The second import should skip both batches.

```bash
python -m unittest -v
python run.py --ingest examples/recovery.csv
python run.py --ingest examples/recovery.csv
python run.py --export
```

Open **work/reports/index.html**. Coverage rises from 167 to 169 completed batches. Four signals enter the queue, including two from a late referral file. They count toward the original scheduled cohort, while their review clock starts on receipt. The prior day's closing backlog stays at 47.

## How it works

```mermaid
flowchart TD
    A["Daily scenario CSV"] --> B{"Valid batch?"}
    B -->|Conflict| C["Roll back file"]
    B -->|Replay| D["Skip identical batch"]
    B -->|New| E["Record receipt"]
    E --> F["Screen synthetic artifacts"]
    F --> G["Review and append decisions"]
    G --> H["First decision and backlog SQL"]
    E --> I["Batch coverage SQL"]
    I --> J["Read-only dashboard"]
    H --> J
```

| Analyst question | Implementation | Reproducible output |
| --- | --- | --- |
| Did the expected files arrive? | [Daily intake](intake.py) | [Batch ledger](reports/batches.csv), [receipts](reports/receipts.csv) |
| What needs follow-up? | [Screening and decisions](monitor.py) | [Cases](reports/cases.csv), [history](reports/history.csv) |
| Was the first decision on time? | [Milestones](sql/service.sql), [aggregation](performance.py) | [Case detail](reports/service.csv), [team results](reports/performance.csv) |
| How much work remained each day? | [Backlog reconciliation](sql/backlog.sql) | [Daily balances](reports/backlog.csv) |
| How did scheduled cohorts change? | [Cohort SQL](sql/metrics.sql) | [Daily](reports/daily.csv), [weekly](reports/weekly.csv), [monthly](reports/monthly.csv), [workflow](reports/project.csv) |

## Scope

All workflows, thresholds, reviewer roles and outcomes are fictional. The initial history is scripted. Nine categories of rule-based signals illustrate triage in AI prompts, responses, transcripts and summaries. This demo does not train a model, process customer records, authenticate reviewers or certify compliance. The reviewed dismissal share is not a classifier false positive rate. Use only the documented scenario codes.

[Release notes](docs/v2.md) · [Run locally or publish a static copy](docs/runbook.md)

---

**Related studies** · [Quality & masking](https://github.com/Yuqi-Han/healthcare-data-quality-framework) · [Data catalog](https://github.com/Yuqi-Han/healthcare-data-governance-catalog) · [Responsible AI](https://github.com/Yuqi-Han/healthcare-responsible-ai-analytics)

[Back to Yuqi Han’s portfolio](https://github.com/Yuqi-Han)
