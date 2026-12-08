"""
Check that MONGO_URL points at a reachable database.

    python check_db.py

Worth running before a long backfill: the pipeline fetches years of history
for a hundred tickers, and discovering a bad connection string at the end of
that is a waste of an afternoon. Prints what it is connecting to with the
password masked, so the output is safe to paste when something is wrong.
"""

from __future__ import annotations

import os
import re
import sys

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import ConfigurationError, OperationFailure, PyMongoError

# This script does not import config, which is where the project normally
# loads .env, so it has to do it itself or it reports "not set" for a
# setting that is sitting right there in the file.
load_dotenv()


def masked(uri: str) -> str:
    return re.sub(r"://([^:/@]+):[^@]*@", r"://\1:***@", uri)


def main() -> int:
    uri = os.environ.get("MONGO_URL", "").strip()

    if not uri:
        print("MONGO_URL is not set in this terminal.")
        print("  $env:MONGO_URL = 'mongodb+srv://user:pass@host/'")
        return 1

    # The placeholders people paste by accident, including mine.
    for bad in ("<db_password>", "xxxxx", "YOURPASS", "your atlas string", "<"):
        if bad in uri:
            print(f"MONGO_URL still contains the placeholder {bad!r}.")
            print(f"  got: {masked(uri)}")
            print("  Copy the string from Atlas with its copy button, then")
            print("  replace only <db_password> with your real password.")
            return 1

    print(f"connecting to: {masked(uri)}")
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=8000)
        client.admin.command("ping")
    except ConfigurationError as exc:
        print(f"\nFAILED - the hostname does not resolve:\n  {exc}")
        print("\n  The cluster address is wrong. Re-copy it from Atlas.")
        return 1
    except OperationFailure as exc:
        print(f"\nFAILED - the server rejected the credentials:\n  {exc}")
        print("\n  Check the username and password under Database Access.")
        print("  A password with @ : / ? # [ ] % must be percent-encoded.")
        return 1
    except PyMongoError as exc:
        print(f"\nFAILED - could not reach the server:\n  {exc}")
        print("\n  Usually Network Access: it must list 0.0.0.0/0, not just")
        print("  your current IP, or Hugging Face will be blocked too.")
        return 1

    print("connected")
    db_name = os.environ.get("DB_NAME", "quantsense")
    names = client[db_name].list_collection_names()
    print(f"database '{db_name}': {len(names)} collections {sorted(names) or '(empty - run the pipeline)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
