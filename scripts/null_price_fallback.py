#!/usr/bin/env python3
"""Null-price fallback for TVL tokens, run as a collection pass (run #38 rec #4).

Usage: python3 scripts/null_price_fallback.py <REPORT_DATE> <PREVIOUS_COLLECTED_DATE>

Run #38 found three Hatom tokens (SWTAO-356a25, HUSDC-d80042, HWTAO-2e9136) with a null
/tokens price and hand-patched them. This pass does the same derivation every run:

  price_today = base_today x (price_prev / base_prev)      (methodology: run #11 ratio fallback)

The base comes from an external reference whenever the asset has one (run #38 rule): TAO from
CoinGecko, USDC at the wrapped USDC token's API price (about $1). A chain price for the base that
differs from the external reference by more than 2x is rejected and logged. Any token whose API
price is present is left untouched, but its ratio to the base is recorded so the next run has a
fresh prior. Writes back into data/collected/<REPORT_DATE>.json:
  tvl_tokens[t].price / marketCap / _derived   (only for null-priced tokens)
  dataapi_refetch_log["null_price_fallback"]   (every decision)
"""
import json, sys, time, urllib.request

REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"
RD, PD = sys.argv[1], sys.argv[2]
SNAP = f"{REPO}/data/collected/{RD}.json"
D = json.load(open(SNAP)); P = json.load(open(f"{REPO}/data/collected/{PD}.json"))
BASE_OF = {"SWTAO-356a25": "TAO", "HWTAO-2e9136": "TAO", "HUSDC-d80042": "USDC"}


def cg(ids):
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={ids}&vs_currencies=usd"
    for a in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "intel-agent/fallback"}), timeout=30) as r:
                return json.loads(r.read().decode())
        except Exception:
            time.sleep(3 * (a + 1))
    return {}


def base_today():
    g = cg("bittensor,usd-coin")
    tao = (g.get("bittensor") or {}).get("usd")
    usdc = ((D.get("tvl_tokens") or {}).get("USDC-c76f1f") or {}).get("price") or (g.get("usd-coin") or {}).get("usd") or 1.0
    return {"TAO": tao, "USDC": usdc}


def base_prev():
    # previous run's base: recorded by this pass from run #39 on; run #38 recorded it in its own log keys
    log = P.get("dataapi_refetch_log") or {}
    nb = (log.get("null_price_fallback") or {}).get("base_today") if isinstance(log, dict) else None
    if nb: return nb
    rej = log.get("run38_wtao_api_price_rejected") if isinstance(log, dict) else None
    return {"TAO": (rej or {}).get("coingecko_tao") or 192.15, "USDC": 0.999883}


bt, bp = base_today(), base_prev()
out = {"base_today": bt, "base_prev": bp, "decisions": []}
chain_tao = ((D.get("tvl_tokens") or {}).get("WTAO-4f5363") or {}).get("price")
if chain_tao and bt.get("TAO"):
    ratio = chain_tao / bt["TAO"]
    out["wtao_chain_vs_coingecko"] = {"chain": chain_tao, "coingecko": bt["TAO"], "ratio": ratio, "rejected": ratio > 2 or ratio < 0.5}
for tok, base in BASE_OF.items():
    t = (D.get("tvl_tokens") or {}).get(tok)
    if not isinstance(t, dict):
        out["decisions"].append({"token": tok, "action": "missing_from_snapshot"}); continue
    supply = float(t.get("circulatingSupply") or t.get("supply") or 0)
    if t.get("price") not in (None, 0):
        out["decisions"].append({"token": tok, "action": "api_price_present", "price": t["price"],
                                 "ratio_to_base": t["price"] / bt[base] if bt.get(base) else None}); continue
    pt = (P.get("tvl_tokens") or {}).get(tok) or {}
    if not pt.get("price") or not bp.get(base) or not bt.get(base):
        out["decisions"].append({"token": tok, "action": "no_prior_or_base", "prev_price": pt.get("price"), "base_today": bt.get(base)}); continue
    r = pt["price"] / bp[base]; px = bt[base] * r
    t["price"] = px; t["marketCap"] = px * supply
    t["_derived"] = f"API null price; price = {base} {bt[base]:.6g} (external reference) x prior ratio {r:.6g} (null_price_fallback.py)."
    out["decisions"].append({"token": tok, "action": "derived", "price": px, "marketCap": t["marketCap"], "ratio": r, "base": base, "base_price": bt[base]})
if not isinstance(D.get("dataapi_refetch_log"), dict):
    D["dataapi_refetch_log"] = {"collector": D.get("dataapi_refetch_log")}
D["dataapi_refetch_log"]["null_price_fallback"] = out
json.dump(D, open(SNAP, "w"))
print(json.dumps(out, indent=1))
