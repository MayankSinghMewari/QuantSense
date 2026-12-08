"""
Serverless entry point for Vercel.

Vercel's Python runtime looks for an ASGI `app` here. The real API lives in
`signals/signal_api.py`, so put the repository root on the import path and
mount it under /api — the same prefix the rewrite in vercel.json sends here,
so a request for /api/signals/all reaches the /signals/all route unchanged.
No second copy of the routes, nothing to keep in sync.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi import FastAPI  # noqa: E402

from signals.signal_api import app as signals_app  # noqa: E402

app = FastAPI(title="QuantSense", docs_url=None, redoc_url=None)
app.mount("/api", signals_app)

__all__ = ["app"]
