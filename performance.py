"""Calendar-day metrics for the independent review simulation."""
from statistics import mean, median


def percent(a, b):
    return round(100 * a / b, 1) if b else None


def summarize(rows):
    times = [r["review_days"] for r in rows if r["review_days"] is not None]
    closed = [r["closure_days"] for r in rows if r["closure_days"] is not None]
    open_ages = [r["age"] for r in rows if r["closure_days"] is None]
    met = sum(r["sla"] == "Met" for r in rows)
    overdue = sum(r["sla"] == "Overdue" for r in rows)
    return dict(
        cases=len(rows), decided=len(times), met=met, overdue=overdue,
        sla_pct=percent(met, len(times) + overdue),
        mean_review_days=round(mean(times), 2) if times else None,
        median_closure_days=median(closed) if closed else None,
        escalated_pct=percent(sum(r["escalated"] for r in rows), len(rows)),
        reopened_pct=percent(sum(r["reopened"] for r in rows), sum(r["ever_closed"] for r in rows)),
        age_0_2=sum(v <= 2 for v in open_ages), age_3_7=sum(3 <= v <= 7 for v in open_ages),
        age_8_plus=sum(v >= 8 for v in open_ages))
