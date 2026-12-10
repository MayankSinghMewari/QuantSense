"""
Export the stored signals as static JSON for the dashboard to load directly.

Why this exists
---------------
The dashboard used to read every signal through the deployed FastAPI function.
That cost far more than it looked like it should, for two reasons that
compounded:

1. PyMongo gives every MongoClient a background monitor thread per replica-set
   member, each waking on `heartbeatFrequencyMS` (10s by default) to send a
   `hello` over TLS, plus an SRV-polling thread for a `mongodb+srv://` URL. On
   a classic serverless host the instance freezes between requests and those
   threads never run. Vercel's Fluid compute deliberately keeps instances warm
   — which is why it bills Active CPU — so the threads ran continuously, with
   no traffic, for the life of every warm instance.

2. Every StockCard fetched its own signal, so one page load fired one request
   per visible ticker — up to 105 of them, each of which could warm another
   instance.

Together they burned 30 hours of Active CPU in a single day against a 4-hour
monthly allowance, and the account was paused.

The data behind all of it is regenerated once a day by `python main.py
signals`. Serving a once-a-day dataset from a live database on every request
is paying for freshness that does not exist, so it is exported here instead
and served from the CDN as files. The API still exists and still runs locally;
it is simply not what the public demo depends on.

Usage
-----
    python main.py signals          # regenerate the signals in MongoDB
    python scripts/export_static.py # then refresh the files below

Writes, under dashboard/public/data/:
    signals.json          every ticker's latest signal, keyed by ticker
    history/<slug>.json   60 days of prices for one ticker
    meta.json             counts and freshness, for the dashboard footer
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pymongo import MongoClient  # noqa: E402

from config import ALL_TICKERS, DB_NAME, MONGO_URL  # noqa: E402

OUT = ROOT / "dashboard" / "public" / "data"
HISTORY_DAYS = 60

# Fields the dashboard chart actually reads. Asking for these by name keeps
# the files small and stops an unrelated pipeline column from doubling them.
HISTORY_FIELDS = {
    "_id": 0, "date": 1, "close": 1, "ma_20": 1, "ma_50": 1,
    "bb_upper": 1, "bb_lower": 1, "volume": 1, "rsi": 1,
}


def slug(ticker: str) -> str:
    """
    A ticker as a filename.

    Tickers carry characters that have no business in a path or a URL —
    "^GSPC" percent-encodes to %5E and "GC=F" has an equals sign — so each one
    maps to a conservative slug. The dashboard computes the same slug from the
    same rule, and `_check_slugs` refuses to run if two tickers ever collide.
    """
    return re.sub(r"[^A-Za-z0-9]", "_", ticker)


def _check_slugs(tickers: list[str]) -> None:
    seen: dict[str, str] = {}
    for t in tickers:
        s = slug(t)
        if s in seen:
            raise SystemExit(
                f"Slug collision: {t!r} and {seen[s]!r} both map to {s!r}. "
                "Change slug() before exporting, or one file would overwrite "
                "the other and a ticker would silently show another's chart."
            )
        seen[s] = t


def _plain(value):
    """Make a Mongo document JSON-serialisable without losing meaning."""
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value


def _write(path: Path, payload) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    # separators drop the spaces reportlab-style pretty printing would add;
    # these files are served, not read by hand.
    text = json.dumps(_plain(payload), separators=(",", ":"))
    path.write_text(text, encoding="utf-8")
    return len(text.encode("utf-8"))


def main() -> int:
    _check_slugs(ALL_TICKERS)

    client = MongoClient(MONGO_URL, serverSelectionTimeoutMS=15000)
    db = client[DB_NAME]

    # One aggregation for every ticker's newest signal, rather than a query
    # per ticker: this is a build step, but there is no reason to make it 105
    # round trips.
    latest = list(db["signals"].aggregate([
        {"$sort": {"generated_at": -1}},
        {"$group": {"_id": "$ticker", "doc": {"$first": "$$ROOT"}}},
        {"$replaceRoot": {"newRoot": "$doc"}},
        {"$project": {"_id": 0}},
    ]))
    signals = {doc["ticker"]: doc for doc in latest if doc.get("ticker")}
    if not signals:
        raise SystemExit(
            "No signals in MongoDB - run `python main.py signals` first. "
            "Refusing to write an empty export over a good one."
        )

    # Wipe and rewrite, so a ticker dropped from config.py does not leave a
    # stale file behind that the dashboard could still link to.
    if OUT.exists():
        shutil.rmtree(OUT)

    newest = max((s.get("generated_at") for s in signals.values() if s.get("generated_at")),
                 default=None)
    total = _write(OUT / "signals.json", {
        "count": len(signals),
        "generated_at": newest,
        "signals": signals,
    })

    missing, history_bytes = [], 0
    for ticker in ALL_TICKERS:
        records = list(db["stock_prices"]
                       .find({"ticker": ticker}, HISTORY_FIELDS)
                       .sort("date", -1)
                       .limit(HISTORY_DAYS))
        if not records:
            missing.append(ticker)
            continue
        records.reverse()
        for r in records:
            if isinstance(r.get("date"), datetime):
                r["date"] = r["date"].strftime("%d %b")
        history_bytes += _write(
            OUT / "history" / f"{slug(ticker)}.json",
            {"ticker": ticker, "data": records},
        )

    _write(OUT / "meta.json", {
        "generated_at": newest,
        "signals_stored": len(signals),
        "tickers_tracked": len(ALL_TICKERS),
        "exported_at": datetime.now(timezone.utc).isoformat(),
    })

    client.close()

    print(f"signals.json      {len(signals):>4} tickers  {total / 1024:.0f} KB")
    print(f"history/*.json    {len(ALL_TICKERS) - len(missing):>4} files    "
          f"{history_bytes / 1024:.0f} KB")
    if missing:
        print(f"no price history for {len(missing)}: {', '.join(missing[:8])}"
              + (" ..." if len(missing) > 8 else ""))
    print(f"-> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
