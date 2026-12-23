# Data model and interpretation

The simulation covers November 9 through December 20, 2026, inclusive. Each of four workflows expects one batch a day. The clock stays on December 20 for interactive decisions so every run has the same baseline. Within a case, the event sequence breaks ties on the same day.

## Counting rules

| Measure | Definition |
| --- | --- |
| Coverage | 164 completed scans divided by 168 scheduled batches. Two failures and two missing arrivals remain visible. |
| Clear batches | 27 completed scans with zero rule matches. A clear scan offers no assurance about undetected signals. |
| Open | Pending, escalated or confirmed. Confirmed cases stay open until remediation is verified. |
| Undecided | Pending or escalated. Reopening returns a case to pending. |
| Confirmed in cohort reports | Confirmed plus resolved. Both have a positive review decision. |
| Dismissed share | 146 dismissed divided by 279 reviewed cases, or 52.3%. A zero denominator yields N/A. |
| Age | Calendar days from intake through the simulation cutoff, including time before any reopening. |
| Priority | A member ID pattern receives high priority. Other demo patterns receive medium priority. |

The dismissed share describes reviewed alerts. Estimating a classifier's false positive rate would require known negatives across the underlying population. The fixture provides no performance estimate for real data.

Weekly cohorts start on Monday. Both months are partial. A later review changes the original intake cohort. These summaries cannot reconstruct the backlog as it looked on each historical date. Use the ordered event log for individual histories.

## Data handling

The seeded generator scans one short artifact at a time. It retains the first matching category, a priority and a fixed context label. Generated text never enters the case table. The eight example patterns and their initial dispositions are deliberately simple. Email examples use the reserved .invalid suffix. No external API receives artifacts.

A project and day uniquely identify a batch. The fixture loads in a single transaction. A populated database skips the entire seed step, preserving user decisions. There is no live incremental ingestion or automatic recovery of failed scans.

The application checks state, reason, version and event date. SQLite triggers block ordinary updates and deletes on history. The interface assigns role labels for the demonstration. A database administrator could still change the database. This is a single-user example, with no authenticated approvals or tamper-proof storage.
