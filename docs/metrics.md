# Measurement guide

The public simulation spans November 9 through December 21, 2026. The first 42 days come from a deterministic fixture. Day 43 comes from a CSV. The maximum scheduled day is the simulation clock. Actions on one day are ordered by event sequence. The clock has calendar-day precision.

## Three distinct dates

- Scheduled day identifies an expected batch within a workflow. The cohort reports group by this date. Late recovery can revise prior cohort totals.
- Receipt day is when an alert enters the review queue. Its age is the current simulation day minus the receipt day, including time before any reopening.
- Event day tracks an action. Daily balances use these dates. A late arrival cannot create work in an earlier balance.

## Operational measures

| Metric | Calculation |
| --- | --- |
| First decision | Earliest Confirm or Dismiss event. Assignment and escalation do not qualify. |
| SLA target | High priority within one calendar day, medium within three. Exactly on the boundary counts as on time. These are illustrative choices. |
| SLA attainment | On-time first decisions / (all first decisions + overdue cases without a first decision). Open cases still within target are excluded. The baseline has 252 on time, 27 late, 23 overdue and 17 still within target. |
| Mean review time | Mean days from receipt through first decision among cases with a decision. |
| Median closure time | Median days from receipt through the latest dismissal or resolution for currently closed cases. Reopened open cases are excluded. |
| Escalation share | Cases ever escalated / all cases. |
| Reopen share | Cases ever reopened / cases ever dismissed or resolved. Multiple reopenings count once per case. |
| Open inventory | Pending, Escalated and Confirmed. Age bands are 0–2, 3–7 and 8+ days. Reopening preserves first-decision history. |
| Closing balance | Starting open + arrivals + reopening events − dismissal and resolution events. Confirming a finding leaves it open. |
| Daily closure share | Closure events / (starting open + arrivals + reopening events). The grain is events, including repeat closures. |
| Coverage | Completed batches / expected batches. Missing and failed scans have unknown counts. Zero alerts require a completed scan. |
| Dismissed share | Currently dismissed / (dismissed + confirmed + resolved). The baseline has 146/279. Reopening removes the case from this denominator until a new decision. |

Undefined ratios and empty time samples display N/A. Weeks start on Monday. The final week and both months are partial. Daily, weekly, monthly and project reports use the latest state. They answer a different question from event-day balances. For instance, an earlier decision can still count for SLA after the case is reopened.

## Signal interpretation

The first matching rule assigns one category per synthetic artifact. Member ID, labeled DOB, medical record reference, labeled name, home address and policy ID receive high priority. Email, phone, unqualified date and provider reference receive medium priority. Provider references alone do not establish patient identity. The placeholder patterns only support the included synthetic vocabulary. No recall or real-world accuracy estimate is available.
