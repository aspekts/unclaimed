"""Start the API offline on localhost with one command, from a clean checkout.

    uv run python scripts/serve.py [--port 8000]
    UNCLAIMED_PE_PROVIDER=local uv run --extra policyengine python scripts/serve.py

Defaults for an offline demo, each overridable from the environment: the synthetic
council resolver instead of the live postcodes.io lookup (unrecognised postcodes fall
back to manual council selection), and the app's own defaults for everything else
(Glasgow draft pack, committed snapshots, recorded PolicyEngine fixtures). Binds
127.0.0.1 only, with no access log, because access logs record URLs. The app's own
defaults are unchanged; this script only sets environment variables that are unset.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import uvicorn

SERVICES = Path(__file__).resolve().parents[1]
OFFLINE = {"UNCLAIMED_GEOGRAPHY": "synthetic"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    for name, value in OFFLINE.items():
        os.environ.setdefault(name, value)
    shown = ("UNCLAIMED_RULE_PACK", "UNCLAIMED_DECISION_DATA", "UNCLAIMED_PE_PROVIDER")
    settings = {name: os.environ.get(name, "default") for name in (*OFFLINE, *shown)}
    shown_settings = ", ".join(f"{k}={v}" for k, v in settings.items())
    print(f"Unclaimed API (offline): {shown_settings}", flush=True)
    uvicorn.run(
        "decision.app:app",
        app_dir=str(SERVICES),
        host="127.0.0.1",
        port=args.port,
        access_log=False,
    )


if __name__ == "__main__":
    main()
