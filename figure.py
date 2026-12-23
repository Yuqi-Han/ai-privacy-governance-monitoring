"""Draw the README chart from the same daily aggregates used by the dashboard."""


def chart(data):
    summary = data["all"][0]
    parts = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="350" viewBox="0 0 1060 350">
    <title>Daily synthetic AI privacy alerts and batch coverage</title>
    <rect width="1060" height="350" rx="16" fill="#112b3b"/>
    <g font-family="Segoe UI,Arial,sans-serif" fill="#ffffff">
    <text x="38" y="42" font-size="16" fill="#86e4d2" letter-spacing="2">PRIVACY OPERATIONS   /   SYNTHETIC DEMO</text>''']
    open_count = sum(c["state"] in ("Pending", "Escalated", "Confirmed") for c in data["cases"])
    cards = [(f'{summary["scanned"]:,}', "Artifacts scanned"), (summary["alerts"], "Alerts"),
             (open_count, "Open cases"), (f'{summary["complete"]}/{summary["expected"]}', "Complete batches")]
    for i, (value, label) in enumerate(cards):
        x = 38 + i * 252
        parts.append(f'<text x="{x}" y="96" font-size="35" font-weight="bold">{value}</text>')
        parts.append(f'<text x="{x}" y="122" fill="#c2d5df" font-size="16">{label}</text>')
    parts.append('<text x="38" y="173" font-size="18">Alerts by intake date</text>')
    parts.append('<text x="1020" text-anchor="end" y="173" fill="#ffbf83" font-size="15">Orange indicates incomplete coverage</text>')
    scale = 103 / max(d["alerts"] for d in data["daily"])
    for i, day in enumerate(data["daily"]):
        x = 38 + i * (980 / len(data["daily"]))
        h = round(day["alerts"] * scale)
        color = "#ffb777" if day["complete"] < day["expected"] else "#57c9ba"
        parts.append(f'<rect x="{x}" y="{296-h}" width="{min(16, 700 / len(data["daily"])):.2f}" height="{h}" rx="3" fill="{color}"/>')
        if i % max(7, len(data["daily"]) // 6) == 0 and x < 980:
            parts.append(f'<text x="{x}" y="322" font-size="14" fill="#c2d5df">{day["period"][5:]}</text>')
    return "".join(parts) + "</g></svg>\n"
