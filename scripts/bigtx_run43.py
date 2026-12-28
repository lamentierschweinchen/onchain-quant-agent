#!/usr/bin/env python3
"""Run #43: follow-ups on last week's open items. Large transactions now come from the rails pass (complete paging).
(1) D["run43_unlock"]: erd1s0p8hjnh, state of the 469,213 EGLD Figment unbond and every move since Dec 21, two hops.
(2) D["run43_unlock_calendar"]: open unbonding positions of this window's unDelegate callers, by unlock day.
(3) D["run43_hub_dec17_24"]: OTC desk netting for the first full week after Upbit reopened (delivery-price-relevance-2).
(4) D["run43_depositors"]: one hop back and forward for Binance hot wallet 2's largest unlabeled depositors, Whale B and erd17sy7rxg3.
Run after the follow-up pass."""
import json, os, sys, time, urllib.request, urllib.parse
from collections import Counter
REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"; SNAP = os.environ.get("SNAP") or f"{REPO}/data/collected/2026-12-28.json"
sys.path.insert(0, f"{REPO}/scripts")
from otc_hub import make_hub
D = json.load(open(SNAP)); W = D["_period"]["window_start_ts"]
kn = json.load(open(f"{REPO}/data/known-addresses.json")); LM, CM = {}, {}
for e in kn.values():
    if isinstance(e, dict):
        for a, m in e.items():
            if isinstance(m, dict) and a.startswith("erd1"): LM[a] = m.get("name", "Unknown"); CM[a] = m.get("category", "unknown")
def get(path, params=None):
    u = "https://api.multiversx.com" + path + ("?" + urllib.parse.urlencode(params) if params else ""); d = 1.5
    for i in range(7):
        try:
            r = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "intel-agent/43-big"}), timeout=40).read()); time.sleep(0.25); return r
        except Exception as e: err = str(e); time.sleep(d); d = min(d * 2, 20)
    return {"__error__": err}
eg = lambda t: int(t.get("value") or 0) / 1e18
def outs(a, after): 
    r = get(f"/accounts/{a}/transactions", {"size": 50, "after": after, "order": "asc", "status": "success", "sender": a})
    return r if isinstance(r, list) else []
S = "erd1s0p8hjnhhen9hfeer0gzm6ggjk73pgzjwshs0n6eglzu9u4st2jqkxyyjg"
ac, dl, o = get(f"/accounts/{S}"), get(f"/accounts/{S}/delegation"), outs(S, W)
legs = [{"to": t["receiver"], "label": LM.get(t["receiver"]), "cat": CM.get(t["receiver"]), "egld": eg(t), "fn": t.get("function"), "ts": t["timestamp"], "hash": t["txHash"]} for t in o]
hop = {l["to"]: [{"to": t["receiver"], "label": LM.get(t["receiver"]), "cat": CM.get(t["receiver"]), "egld": eg(t), "ts": t["timestamp"]} for t in outs(l["to"], l["ts"]) if eg(t) >= 1]
       for l in legs if l["egld"] >= 1000 and not l["cat"] == "exchange"}
D["run43_unlock"] = {"wallet": S, "checked_ts": int(time.time()), "balance_egld": int(ac["balance"]) / 1e18, "nonce": ac["nonce"], "provider": dl[0]["contract"] if dl else None, "provider_label": "Figment",
    "unbondable_egld": sum(int(x["userUnBondable"]) for x in dl) / 1e18, "still_unbonding_egld": sum(int(u["amount"]) for x in dl for u in x["userUndelegatedList"] if u["seconds"] > 0) / 1e18,
    "undelegated_egld": 469212.76, "undelegate_ts": 1797440335, "out_since_dec21": legs, "second_hop": hop}
print("[unlock]", D["run43_unlock"])
cal, pos = Counter(), []
now = D["_period"].get("window_end_ts") or int(time.time())
for v in D.get("unbonding_pool") or []:
    for u in v.get("pending_unbonding") or []:
        e, sec = u["amount_egld"], u["seconds_remaining"]
        day = "ready" if not sec else time.strftime("%Y-%m-%d", time.gmtime(now + sec))
        cal[day] += e
        if e >= 5000: pos.append({"wallet": v["wallet"], "label": LM.get(v["wallet"]), "egld": e, "unlock_day": day, "contract": u["contract"]})
D["run43_unlock_calendar"] = {"basis": "wallets that unDelegated in this window and were traced", "by_day": dict(sorted(cal.items())), "positions_5k": sorted(pos, key=lambda p: -p["egld"])}
print("[calendar]", {k: round(v) for k, v in sorted(cal.items())}, [(p["wallet"][:12], round(p["egld"]), p["unlock_day"]) for p in D["run43_unlock_calendar"]["positions_5k"][:10]])
A0, A1 = 1797499920, 1798104720   # Dec 17 09:32 -> Dec 24 09:32 UTC
cut = lambda b: {k: {**v, "txs": [t for t in v["txs"] if A0 <= t["timestamp"] < A1]} for k, v in b.items()}
hub, _ = make_hub(get, LM, CM, {a: v["label"] for a, v in D["desk_outbound_paged"].items()}, {"erd1vd76pwhl4dyeyd8gylv6mkkvy7g4dnfezjuyp4j4x3wwnauga57q53m3z0": "OTC operator (Unknown Whale I)"})
h = hub(cut(D["desk_outbound_wave4"]), cut(D["desk_inbound_wave4"]), A0, before=A1)
cgu = lambda c: json.loads(urllib.request.urlopen(urllib.request.Request(f"https://api.coingecko.com/api/v3/coins/{c}/market_chart?vs_currency=usd&days=14", headers={"User-Agent": "intel-agent"}), timeout=40).read())["prices"]
px = {}
for c in ("elrond-erd-2", "bitcoin"):
    s = cgu(c); time.sleep(4); near = lambda t: min(s, key=lambda p: abs(p[0] / 1000 - t))[1]
    px[c] = {"start": near(A0), "end": near(A1), "change_pct": (near(A1) / near(A0) - 1) * 100}
D["run43_hub_dec17_24"] = {"start_ts": A0, "end_ts": A1, "venue_netting": h["venue_netting"], "price": px, "egld_minus_btc_pp": px["elrond-erd-2"]["change_pct"] - px["bitcoin"]["change_pct"]}
print("[dec17-24]", h["venue_netting"]["gross_out"], h["venue_netting"]["gross_in"], h["venue_netting"]["net_one_way"], px)
dep = [x["from"] for x in D["run43_adhoc"]["hot2"]["top_depositors"][:6]]
WB = next(a for a, n in LM.items() if (n or "").startswith("Unknown Whale B"))
R = {}
for a in dict.fromkeys(dep + [WB]):
    row = {"label": LM.get(a), "info": {k: get(f"/accounts/{a}").get(k) for k in ("balance", "nonce")}, "errors": []}
    for side, cp in (("receiver", "sender"), ("sender", "receiver")):
        c, f = Counter(), 0
        while f < 1000:
            b = get(f"/accounts/{a}/transactions", {"size": 50, "from": f, "after": W, "order": "asc", "status": "success", side: a})
            if not isinstance(b, list): row["errors"].append(b.get("__error__")); break
            for t in b: c[t[cp]] += eg(t)
            if len(b) < 50: break
            f += 50
        else: row["errors"].append("cap")
        row["in" if side == "receiver" else "out"] = [{"addr": k, "label": LM.get(k), "cat": CM.get(k), "egld": v} for k, v in c.most_common(6) if v >= 1]
    R[a] = row
    print("[dep]", a[:14], row["label"], round(int(row["info"]["balance"] or 0) / 1e18), row["errors"], "IN", [((x["label"] or x["addr"][:12])[:34], round(x["egld"])) for x in row["in"][:5]], "OUT", [((x["label"] or x["addr"][:12])[:34], round(x["egld"])) for x in row["out"][:4]])
D["run43_depositors"] = R
json.dump(D, open(SNAP, "w")); print("written")
