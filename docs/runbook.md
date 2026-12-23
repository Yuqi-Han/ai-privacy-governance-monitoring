# Local runbook

Use a writable folder outside other repositories. Extract the whole ZIP before launching. Python 3.10+ with SQLite is the only runtime prerequisite. Open reports/index.html directly for offline viewing without Python.

## Windows

- Double-click START.bat to open a local browser session. If the browser stays closed, copy the address shown in the terminal.
- In PowerShell, run `py -3 -m unittest -v` to check the installation. If the launcher is absent, use `python` in place of `py -3`.
- Run `py -3 run.py --serve --no-browser` for manual browser startup.
- Stop with Ctrl+C. Run `py -3 run.py --export` to write a private copy of the HTML, SVG and CSV reports.
- If PowerShell script execution is restricted, use START.bat or the Python commands. No security policy change is needed.

## Review procedure

1. Check incomplete batch coverage before interpreting alert totals. A missing scan needs source follow-up even if the rest of the day looks quiet.
2. Open a pending item. Assign it to the analyst or escalate ambiguous context to a privacy lead.
3. Dismiss a template or operational reference with a reason. Confirm an identifier that the exercise treats as a finding.
4. Resolve a confirmed item after simulated removal or replacement. Reopen a closed item for quality review or new evidence.
5. If another tab saved the same case, refresh and review its latest decision before retrying.

Use one server at a time. To restart the exercise, stop the server and rename work to a backup folder outside the repository. The next launch creates a new database. Public reports never read this local database.

## Verification

Run `python -m unittest -v` and `python run.py` from the repository root. The CI workflow checks the report diff on Windows and Linux. Its separate browser job installs Playwright and Chromium, opens the offline view, exercises a local copy and uploads two screenshots. To run that optional check yourself, install Playwright in a separate environment, run `python -m playwright install chromium`, then `python browser_check.py`. The main application requires no browser automation dependencies.

Do not publish work, database files, browser sessions or real input files. A static host may serve reports/index.html alone. Review actions require the local Python process.
