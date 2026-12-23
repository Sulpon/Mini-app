"""Pull every trade from the XAU/USD Notion database and write data.json.

Needs two environment variables:
  NOTION_TOKEN        - internal integration secret (starts with ntn_ or secret_)
  NOTION_DATABASE_ID  - defaults to the XAU/USD backtest database
"""
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone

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
    if t in ("select", "status"):
        return v["name"] if v else None
    if t == "multi_select":
        return [x["name"] for x in v]
    if t == "number":
        return v
    if t == "date":
        return v
    return None


LOCAL = timezone(timedelta(hours=5))  # Asia/Qyzylorda


def first(v):
    return v[0] if isinstance(v, list) and v else (v or "")


def main():
    # Early-entry estimates were read from the screenshots, so Notion has no column for them.
    with open("early_entry.json", encoding="utf-8") as f:
        early = json.load(f)
    trades = []
    for row in query():
        p = row["properties"]
        start = (val(p, "Entry Time") or {}).get("start")
        max_rr = val(p, "Max RR")
        if not start or max_rr is None:
            continue  # empty or unfinished row
        when = datetime.fromisoformat(start.replace("Z", "+00:00"))
        if when.tzinfo:
            when = when.astimezone(LOCAL)
        number = val(p, "Pair") or row["id"][:6]
        context = val(p, "Context") or []
        frames = {c.split(" ", 1)[0]: [] for c in context}
        for c in context:
            frame, _, side = c.partition(" ")
            frames[frame].append(side)
        trades.append({
            "id": number,
            "n": int(number) if number.isdigit() else number,
            "date": when.strftime("%Y-%m-%d"),
            "time": when.strftime("%H:%M"),
            "kz": val(p, "KZ"),
            "setup": first(val(p, "Setup")),
            "bias": first(val(p, "Daily Bias")),
            "htf": first(val(p, "Pro/Counter HTF")),
            "strategy": first(val(p, "Strategy")),
            "confluences": val(p, "Confluences") or [],
            "context": context,
            "maxRR": max_rr,
            "ddBefore": val(p, "Drawdown before 1RR"),
            "ddAfter": val(p, "Drawdown after 1RR"),
            "comment": val(p, "Comments") or "",
            "url": row.get("url", ""),
            **early.get(number, {}),
            **({"atFormation": True} if (val(p, "Comments") or "").startswith("Candle that formed") else {}),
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
