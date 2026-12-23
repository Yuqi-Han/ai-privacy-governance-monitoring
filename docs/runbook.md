# Local runbook

Extract the complete ZIP outside other repositories. Python 3.10+ with SQLite is sufficient. Open reports/index.html in a modern browser without installing Python for read-only use.

## Windows

- Double-click START.bat for a local browser session. The server uses a random loopback port. Copy the printed URL if the browser stays closed. Keep the terminal open.
- From PowerShell run `py -3 -m unittest -v` or `.\Run.ps1 -TestOnly`. Use `python` instead of `py -3` when the launcher is unavailable.
- Stop the server with Ctrl+C. Run `py -3 run.py --export` to refresh work/reports. Restart to continue reviewing. Use one process at a time.
- If script execution is restricted, use the Python commands directly. Keep existing security settings.

## Daily operating procedure

1. Inspect Batch coverage. Investigate missing deliveries and failed jobs separately. Confirm that a zero count belongs to a completed scan.
2. Inspect Review performance. Open an overdue case from its ID. Read the evidence summary, then assign, escalate, confirm or dismiss it with a controlled reason. Resolve a confirmed case after simulated remediation. Reopen a closed case on new evidence. Refresh a stale tab before retrying.
3. In Reports choose the daily, weekly, monthly or workflow view. Compare the scheduled cohort with actual receipts under Delivery log and event-day balances under Review performance.
4. Stop the server before importing a new file. Run the examples below in order on a fresh session. The public report remains unchanged.

```bash
python run.py --ingest examples/recovery.csv
python run.py --ingest examples/recovery.csv
python run.py --ingest examples/day44.csv
python run.py --serve
```

The first command recovers December 20 Referral routing and December 21 Appeal drafts. The second prints two skips. Day 44 reserves four slots but delivers only three, leaving Referral routing missing. After the three commands the ledger should show 172 complete of 176 expected and 325 alerts. Counts assume no other imports.

## Synthetic input contract

Use UTF-8 CSV with the exact header in examples/day43.csv. Supply a scheduled date, one of the four workflow labels, Complete or Failed, and an ordered pipe-separated list of scenario codes. Each code represents one artifact. A clean scan uses clean. A failed scan has an empty list. An omitted workflow on a new day stays Missing.

Allowed codes are clean, mrn, name, address, policy, provider, ticket, dob, release, email and phone. Only these tokens are accepted. Do not supply external text or identifiers. The file limit is 64 KiB with up to 500 codes per row. Use one row per scheduled day and workflow in a file.

Advance by one day per import or recover earlier missing or failed scans. If the same key and ordered content return, the loader skips them. Changed completed batches, duplicate keys within a file, invalid values and date gaps reject the entire incoming file. An existing completed fixture batch cannot be replaced. The ledger remembers prior failed attempts so replaying a failure after recovery cannot undo a success.

## Reproduction and storage

- `python run.py` rebuilds reports in memory from the original 42 days and day43.csv. A fresh public build ignores all local decisions.
- Local mode stores work/review.sqlite and exports under work/reports. Never commit work. Stop the server and move work to a backup outside this repository for a fresh session.
- To continue a V1 session, first back it up with the app stopped. Copy the entire work directory to a fresh V2 root before the first launch. Keep the V1 original. V2 adds receipt tracking, rebuilds the queue view and imports Day 43 once. Prior decisions remain intact.
- For optional browser tests install Playwright in a separate environment, run `python -m playwright install chromium` then `python browser_check.py`. The checks run against a temporary session. GitHub Actions also checks Windows, Linux and the public report diff.

## Publishing the read-only dashboard

Select GitHub Actions under Settings → Pages → Build and deployment → Source. Once Review checks is green, run Publish dashboard manually from Actions on main. Use the URL returned by the deploy job. Only the rebuilt reports/index.html is staged. All embedded synthetic rows are public. The page provides filters and case histories. Writing decisions requires the local server. Repeat the workflow after future updates.
