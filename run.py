"""Build a portable snapshot or run an isolated local review session."""
import argparse
import csv
import json
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

from figure import chart
from monitor import ACTIONS, CUTOFF, ROOT, connect, metrics, record, seed


def rows(db, sql):
    return [dict(row) for row in db.execute(sql)]


def snapshot(db):
    data = {p: metrics(db, p) for p in ("daily", "weekly", "monthly", "project", "all")}
    data["cases"] = rows(db, """
        SELECT q.id, q.day, q.project, p.artifact, q.category, q.priority,
               q.state, q.owner, q.age, q.version, q.clue, q.updated
        FROM queue q JOIN projects p USING(project)
        ORDER BY state IN ('Resolved','Dismissed'), priority, age DESC, id
    """)
    data["history"] = rows(db, "SELECT id,day,actor,action,reason,state,owner FROM events ORDER BY id,seq")
    data["batches"] = rows(db, """
        SELECT b.day,b.project,p.team,b.status,b.scanned,
               CASE WHEN b.status='Complete' THEN count(a.id) END AS alerts
        FROM batches b JOIN projects p USING(project)
        LEFT JOIN alerts a ON a.project=b.project AND a.day=b.day
        GROUP BY b.day,b.project ORDER BY b.day DESC,b.project
    """)
    return data


def page(data, token=""):
    html = (ROOT / "web/index.html").read_text(encoding="utf-8")
    payload = json.dumps(dict(data, token=token, actions=ACTIONS, cutoff=CUTOFF.isoformat()))
    return html.replace("__DATA__", payload.replace("<", r"\u003c")).encode()


def export(db, folder):
    folder.mkdir(exist_ok=True, parents=True)
    data = snapshot(db)
    for name, records in data.items():
        if name == "all":
            continue
        with (folder / f"{name}.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=records[0], lineterminator="\n")
            writer.writeheader()
            for row in records:
                writer.writerow({k: "N/A" if v is None else v for k, v in row.items()})
    (folder / "index.html").write_bytes(page(data))
    (folder / "overview.svg").write_bytes(chart(data).encode())
    print(folder / "index.html")


def serve(db, launch=True):
    token = secrets.token_hex(24)

    class Review(BaseHTTPRequestHandler):
        def send(self, status, body, mime="text/plain"):
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get("Host") != host or self.path != "/":
                return self.send(404, b"Unavailable")
            self.send(200, page(snapshot(db), token), "text/html")

        def do_POST(self):
            if (self.path != "/review" or self.headers.get("Host") != host
                    or self.headers.get("Origin") != "http://" + host
                    or self.headers.get("X-Review") != token):
                return self.send(403, b"Reload the local dashboard.")
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 1024:
                    raise ValueError
                item = json.loads(self.rfile.read(size))
                with db:
                    record(db, item["id"], item["action"], item["reason"], item["version"])
            except (ValueError, TypeError, KeyError):
                return self.send(409, b"Case changed or action invalid. Refresh and retry.")
            self.send(200, b"Saved")

    with HTTPServer(("127.0.0.1", 0), Review) as server:
        host = f"127.0.0.1:{server.server_port}"
        print(f"Open http://{host}/   Press Ctrl+C to stop.", flush=True)
        if launch:
            webbrowser.open(f"http://{host}/")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true", help="Review synthetic cases locally")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--export", action="store_true", help="Export local decisions to work/reports")
    args = parser.parse_args()
    local = args.serve or args.export
    work = ROOT / "work"
    if local:
        work.mkdir(exist_ok=True)
    db = connect(work / "review.sqlite" if local else ":memory:")
    seed(db)
    if args.serve:
        serve(db, not args.no_browser)
    else:
        export(db, (work if local else ROOT) / "reports")
    db.close()
