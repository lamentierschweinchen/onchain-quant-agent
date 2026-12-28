#!/usr/bin/env python3
"""Run #43: repair provider scans the collector lost to HTTP 429 (tag provscan). Re-pages each provider with the verified
pager, rebuilds its unDelegate/withdraw rows, and recomputes the unstaking totals and withdraw amounts derived from them.
Run after every other pass has written the snapshot. Idempotent."""
import base64, json, sys, time, urllib.request, urllib.parse
REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"; SNAP = f"{REPO}/data/collected/2026-12-28.json"
sys.path.insert(0, f"{REPO}/scripts")
from txpager import fetch_all
D = json.load(open(SNAP)); W, END = D["_period"]["window_start_ts"], D["_period"]["window_end_ts"]
def get(path, params=None):
    d = 1.5
    for a in range(7):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request("https://api.multiversx.com" + path + ("?" + urllib.parse.urlencode(params) if params else ""), headers={"User-Agent": "intel-agent/43-repair"}), timeout=40).read())
        except Exception as e: err = str(e); time.sleep(d); d = min(d * 2, 20)
    return {"__error__": err}
bad = {e["address"] for e in D["_paged_errors"] if e["tag"].startswith("provscan")}
OLD = {l["txHash"] for l in D["withdraw_legs"]}   # already decoded by the follow-up pass
PV = {p["provider"]: p for p in D["providers"]}; new_wd = []
for a in sorted(bad):
    txs, err = fetch_all(get, a, "receiver", W, END); assert err is None, (a, err)
    key = next((k for k, v in D["provider_inbound_all"].items() if v["address"] == a), a)
    fn, legs = {}, []
    D["withdraw_legs"] = [l for l in D["withdraw_legs"] if l["provider"] != key]
    for t in txs:
        f = t.get("function") or "(transfer)"; fn[f] = fn.get(f, 0) + 1
        if f == "unDelegate":
            parts = base64.b64decode(t.get("data") or "").decode("utf-8", "ignore").split("@")
            legs.append({"sender": t["sender"], "amount_egld": int(parts[1], 16) / 1e18, "timestamp": t["timestamp"], "txHash": t["txHash"]})
        if f == "withdraw":
            l = {"provider": key, "identity": PV[a].get("identity"), "sender": t["sender"], "timestamp": t["timestamp"], "txHash": t["txHash"]}
            D["withdraw_legs"].append(l); new_wd.append(l)
    print(key, "txs", len(txs), "was", D["provider_inbound_all"][key]["tx_count"], "undelegated", sum(l["amount_egld"] for l in legs), "withdraws", fn.get("withdraw", 0))
    D["provider_inbound_all"][key] = {"address": a, "function_counts": fn, "undelegate_legs": legs, "tx_count": len(txs)}
by = {}
for k, v in D["provider_inbound_all"].items():
    for l in v["undelegate_legs"]: by.setdefault(l["sender"], []).append({"provider": k, "amount_egld": l["amount_egld"], "timestamp": l["timestamp"]})
tot = {w: sum(l["amount_egld"] or 0 for l in ls) for w, ls in by.items()}
have = {p["wallet"]: p for p in D["unbonding_pool"]}
for w in sorted(tot, key=lambda w: -tot[w])[:45]:
    if w in have: have[w].update(this_week_undelegated=tot[w], legs=by[w]); continue
    dg, inf = get(f"/accounts/{w}/delegation"), get(f"/accounts/{w}"); time.sleep(0.4)
    pend = [{"contract": r["contract"], "amount_egld": int(u["amount"]) / 1e18, "seconds_remaining": u["seconds"], "days_remaining": round(u["seconds"] / 86400, 2)} for r in dg for u in r.get("userUndelegatedList") or []]
    D["unbonding_pool"].append({"wallet": w, "label": "Unknown", "balance_egld": int(inf["balance"]) / 1e18, "nonce": inf["nonce"], "this_week_undelegated": tot[w], "legs": by[w], "pending_unbonding": pend, "total_pending_egld": sum(x["amount_egld"] for x in pend)})
D["undelegated_this_week_total_egld"] = sum(tot.values()); D["undelegate_callers_count"] = len(tot); D["unbonding_pool_total_egld"] = sum(p["total_pending_egld"] for p in D["unbonding_pool"])
wd = D["withdraw_decoded"]; add = 0.0
for l in new_wd:
    if l["txHash"] in OLD: continue
    tx = get(f"/transactions/{l['txHash']}", {"withScResults": "true"}); time.sleep(0.25)
    e = sum(int(r.get("value") or 0) for r in tx["results"] if r.get("receiver") == l["sender"]) / 1e18
    add += e; wd["calls"] += 1; wd["decoded_ok"] += 1; wd["largest"] = sorted(wd["largest"] + [{**l, "egld_returned": e}], key=lambda x: -(x["egld_returned"] or 0))[:15]
    if e > 1000: D["withdraw_legs_decoded_all"].append({**l, "egld_returned": e})
wd["egld_returned_total"] += add
D["_repaired_provscan"] = sorted(bad)
for r in D.get("followup_recovered_errors") or []:
    if r["address"] in bad: r["written_back"] = True
json.dump(D, open(SNAP, "w"))
print("undelegated", D["undelegated_this_week_total_egld"], D["undelegate_callers_count"], "| withdraw added", add, "total", wd["egld_returned_total"])
