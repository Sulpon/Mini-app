"""Pull every trade from the XAU/USD Notion database and write data.json.

Needs two environment variables:
  NOTION_TOKEN        - internal integration secret (starts with ntn_ or secret_)
  NOTION_DATABASE_ID  - defaults to the XAU/USD backtest database
"""
import json
import os
import urllib.request
from datetime import datetime, timezone

TOKEN = os.environ["NOTION_TOKEN"]
DB_ID = os.environ.get("NOTION_DATABASE_ID") or "ea8ae45db2f0838ea12101a285c28ebf"
URL = f"https://api.notion.com/v1/databases/{DB_ID}/query"


def query():
    rows, cursor = [], None
    while True:
        body = {"page_size": 100}
        if cursor:
            body["start_cursor"] = cursor
        req = urllib.request.Request(
            URL,
            data=json.dumps(body).encode(),
            method="POST",
            headers={
                "Authorization": f"Bearer {TOKEN}",
                "Notion-Version": "2022-06-28",
                "Content-Type": "application/json",
            },
        )
        with urllib.request.urlopen(req) as r:
            page = json.load(r)
        rows += page["results"]
        if not page.get("has_more"):
            return rows
        cursor = page["next_cursor"]


def val(props, name):
    p = props.get(name)
    if not p:
        return None
    t = p["type"]
    v = p[t]
    if t in ("title", "rich_text"):
        return "".join(x["plain_text"] for x in v).strip()
    if t == "select":
        return v["name"] if v else None
    if t == "multi_select":
        return [x["name"] for x in v]
    if t == "number":
        return v
    if t == "date":
        return v
    return None


def tick(props, name):
    return val(props, name) == "✅"


def main():
    trades = []
    for row in query():
        p = row["properties"]
        date = val(p, "Entry Time") or {}
        trades.append({
            "id": val(p, "Pair") or row["id"][:6],
            "start": date.get("start"),
            "end": date.get("end"),
            "kz": val(p, "KZ"),
            "tf": val(p, "TF"),
            "bias": val(p, "Pro/Counter HTF"),
            "context": val(p, "Context") or [],
            "setup": val(p, "Multi-select") or [],
            "r1": tick(p, "1RR"),
            "r3": tick(p, "3RR"),
            "r5": tick(p, "5RR"),
            "ddBefore": val(p, "Drawdown before 1RR"),
            "ddAfter": val(p, "Drawdown after 1RR"),
            "maxRR": val(p, "Max RR"),
            "comments": val(p, "Comments") or "",
        })
    out = {
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "trades": trades,
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"Wrote {len(trades)} trades")


if __name__ == "__main__":
    main()
