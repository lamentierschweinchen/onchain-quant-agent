#!/usr/bin/env python3
"""Run #39 extra traces (after adhoc_run39.py). Writes D["run39_extra"].
(A) Gate.io's largest withdrawal receiver erd1nl5fcr6 (first tx Nov 26): every value leg since its first tx.
(B) Hatom EGLD money market: all transfers in the window incl. contract results (borrows stopped; where did idle EGLD go?).
(C) The 9,208 EGLD exitMarketAndRedeem by the Oct 20 Binance -> Hatom supplier erd14gdre9z8 and its one-hop receiver.
"""
import json, time, urllib.request, urllib.parse
from collections import Counter
REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"; SNAP = f"{REPO}/data/collected/2026-11-30.json"
D = json.load(open(SNAP)); WIN = D["_period"]["window_start_ts"]
kn = json.load(open(f"{REPO}/data/known-addresses.json")); LM = {}
for s, e in kn.items():
    if isinstance(e, dict):
        for a, m in e.items():
            if isinstance(m, dict) and a.startswith("erd1"): LM[a] = m.get("name")
def get(p, **q):
    u = "https://api.multiversx.com" + p + ("?" + urllib.parse.urlencode(q) if q else "")
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "intel-agent/39-extra"}), timeout=40) as r: return json.loads(r.read().decode())
        except Exception as e:
            err = str(e); time.sleep(2 * (i + 1))
    return {"__error__": err}
def pall(path, **q):
    out, frm = [], 0
    while frm < 3000:
        b = get(path, size=50, **{"from": frm}, **q); time.sleep(0.4)
        if not isinstance(b, list): return out, b.get("__error__")
        out += b
        if len(b) < 50: return out, None
        frm += 50
    return out, "cap"
def eg(t): return int(t.get("value") or 0) / 1e18
X = {}
GATE = "erd1p4vy5n9mlkdys7xczegj398xtyvw2nawz00nnfh4yr7fpjh297cqtsu7lw"
NL = "erd1nl5fcr6tclfr34vycvjetvgzn9eg53mdrxm29n9ny9spt4zddshs73yd0p"
first = get(f"/accounts/{NL}/transactions", size=1, order="asc"); time.sleep(0.3)
acc = get(f"/accounts/{NL}"); time.sleep(0.3)
ft = first[0]["timestamp"] if isinstance(first, list) and first else WIN
ii, e1 = pall(f"/accounts/{NL}/transactions", after=ft - 1, order="asc", status="success", receiver=NL)
oo, e2 = pall(f"/accounts/{NL}/transactions", after=ft - 1, order="asc", status="success", sender=NL)
fin = Counter(); fout = Counter()
for t in ii:
    if eg(t) >= 0.01: fin[t["sender"]] += eg(t)
for t in oo:
    if eg(t) >= 0.01: fout[t["receiver"]] += eg(t)
X["gate_fresh_wallet"] = {"address": NL, "first_tx_ts": ft, "balance_egld": int(acc.get("balance", "0")) / 1e18 if isinstance(acc, dict) else None,
    "nonce": acc.get("nonce") if isinstance(acc, dict) else None, "errors": [e1, e2],
    "in_from_gate_egld": fin.get(GATE, 0.0), "out_to_gate_egld": fout.get(GATE, 0.0),
    "in_other_egld": sum(v for k, v in fin.items() if k != GATE), "in_other_counterparties": sum(1 for k in fin if k != GATE),
    "out_other_egld": sum(v for k, v in fout.items() if k != GATE), "out_other_counterparties": sum(1 for k in fout if k != GATE),
    "zero_value_inbound": sum(1 for t in ii if eg(t) == 0),
    "top_out": [{"to": k, "label": LM.get(k), "egld": v} for k, v in fout.most_common(8)],
    "top_in": [{"from": k, "label": LM.get(k), "egld": v} for k, v in fin.most_common(8)]}
print("[gate-fresh]", {k: v for k, v in X["gate_fresh_wallet"].items() if k not in ("top_out", "top_in")})

MM = "erd1qqqqqqqqqqqqqpgq35qkf34a8svu4r2zmfzuztmeltqclapv78ss5jleq3"
tr, e3 = pall(f"/accounts/{MM}/transfers", after=WIN, order="asc")
agg = Counter(); n = Counter()
for t in tr:
    d = "out" if t["sender"] == MM else "in"
    cp = t["receiver"] if d == "out" else t["sender"]
    k = f"{d}|{t.get('type')}|{t.get('function')}|{cp}"
    agg[k] += eg(t); n[k] += 1
mmacc = get(f"/accounts/{MM}"); time.sleep(0.3)
lastb = get(f"/accounts/{MM}/transactions", size=1, order="desc", function="borrow"); time.sleep(0.3)
X["hatom_mm_transfers"] = {"window_start_ts": WIN, "transfers": len(tr), "error": e3,
    "balance_egld": int(mmacc.get("balance", "0")) / 1e18 if isinstance(mmacc, dict) else None,
    "last_borrow_ts": lastb[0]["timestamp"] if isinstance(lastb, list) and lastb else None,
    "egld_in": sum(eg(t) for t in tr if t["receiver"] == MM), "egld_out": sum(eg(t) for t in tr if t["sender"] == MM),
    "rows": [{"key": k, "n": n[k], "egld": v, "label": LM.get(k.split("|")[3])} for k, v in agg.most_common(25)]}
print("[hatom-mm]", {k: v for k, v in X["hatom_mm_transfers"].items() if k != "rows"})

SUP = "erd14gdre9z87n68q4k82v2ye9xsp5pn2xsty33ezq3azjtd8k4fj5ks0lxm9l"
so, _ = pall(f"/accounts/{SUP}/transactions", after=WIN, order="asc", status="success", sender=SUP)
legs = [{"to": t["receiver"], "label": LM.get(t["receiver"]), "egld": eg(t), "fn": t.get("function"), "ts": t["timestamp"], "hash": t["txHash"]} for t in so]
big = [l for l in legs if l["egld"] >= 1000]
rx = {}
for l in big:
    a = get(f"/accounts/{l['to']}"); time.sleep(0.3)
    o2, _ = pall(f"/accounts/{l['to']}/transactions", after=l["ts"], order="asc", status="success", sender=l["to"])
    rx[l["to"]] = {"balance_egld": int(a.get("balance", "0")) / 1e18 if isinstance(a, dict) else None, "nonce": a.get("nonce") if isinstance(a, dict) else None,
                   "out_since_egld": sum(eg(t) for t in o2), "out_since_n": len(o2)}
redeem = [l for l in legs if (l["fn"] or "").lower().startswith("exitmarketandredeem")]
X["hatom_supplier_exit"] = {"supplier": SUP, "label": LM.get(SUP), "legs": legs[:20], "exit_calls": len(redeem),
    "egld_redeemed": next((r["egld"] for r in X["hatom_mm_transfers"]["rows"] if r["key"].startswith("out|SmartContractResult|transfer|erd1qqqqqqqqqqqqqpgqxp28")), None),
    "onward": rx}
print("[supplier-exit]", X["hatom_supplier_exit"]["exit_calls"], X["hatom_supplier_exit"]["egld_redeemed"], rx)
D2 = json.load(open(SNAP)); D2["run39_extra"] = X
json.dump(D2, open(SNAP, "w")); print("written")
