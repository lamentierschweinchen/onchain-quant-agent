#!/usr/bin/env bash
# Run #43: rebuild the report end to end from data/collected (no API calls).
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/assemble_run43_report.py >/dev/null
python3 scripts/assemble_run43_stage2.py
python3 scripts/inject_reward_behavior.py --report reports/2026-12-28.json --source data/collected/delegator_behavior_2026-12-28.json >/dev/null
python3 scripts/postfix_run43.py
python3 scripts/markdown_run43.py
