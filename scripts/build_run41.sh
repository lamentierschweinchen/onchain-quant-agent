#!/usr/bin/env bash
# Run #41: rebuild the report end to end from data/collected (no API calls).
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/assemble_run41_report.py >/dev/null
python3 scripts/assemble_run41_stage2.py
python3 scripts/inject_reward_behavior.py --report reports/2026-12-14.json --source data/collected/delegator_behavior_2026-12-14.json >/dev/null
python3 scripts/postfix_run41.py
python3 scripts/markdown_run41.py
