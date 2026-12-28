#!/usr/bin/env python3
"""Run #43 extra pass (after adhoc_run41.py). Writes D["run43_extra"] and D["upbit_krw"].
Standing passes folded in this run (run #39 recs #2, #3):
(U) Upbit public candles: daily (60d) and hourly (200h) KRW-EGLD plus daily KRW-USDT, every run.
(H) Hatom EGLD money market: every /transfers row in the window (contract results included), balance, last borrow.
Run #39 open items:
(A) gate-fresh-wallet-identity: erd1nl5fcr6 legs in the window (Gate.io two-way, distinct counterparties, largest destinations).
(B) equinoxecapital 18,000 unDelegate wallet erd1zj7vzv6f: withdraw call and one hop (run #39 rec #4).
(C) Hatom supplier-exit receiver erd1aujn5qer: did the 9,208 EGLD move?
"""
import json, time, urllib.request, urllib.parse
from collections import Counter
REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"; SNAP = __import__("os").environ.get("SNAP") or f"{REPO}/data/collected/2026-12-28.json"
D = json.load(open(SNAP)); WIN = D["_period"]["window_start_ts"]
kn = json.load(open(f"{REPO}/data/known-addresses.json")); LM = {}
for s, e in kn.items():
    if isinstance(e, dict):
        for a, m in e.items():
            if isinstance(m, dict) and a.startswith("erd1"): LM[a] = (m.get("name"), m.get("category"))
def lab(a): return (LM.get(a) or [None])[0]
def cat(a): return (LM.get(a) or [None, None])[1]
def getu(u):
    err = None
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "intel-agent/43-extra", "Accept": "application/json"}), timeout=40) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            err = str(e); time.sleep(2 * (i + 1))
    return {"__error__": err}
def get(p, **q): return getu("https://api.multiversx.com" + p + ("?" + urllib.parse.urlencode(q) if q else ""))
def pall(path, cap=3000, **q):
    out, frm = [], 0
    while frm < cap:
        b = get(path, size=50, **{"from": frm}, **q); time.sleep(0.4)
        if not isinstance(b, list): return out, b.get("__error__")
        out += b
        if len(b) < 50: return out, None
        frm += 50
    return out, "cap"
def eg(t): return int(t.get("value") or 0) / 1e18
def info(a):
    i = get(f"/accounts/{a}"); time.sleep(0.3)
    return {"balance_egld": int(i.get("balance", "0")) / 1e18, "nonce": i.get("nonce")} if isinstance(i, dict) and "balance" in i else {"error": str(i)[:120]}
X = {}

# (U) Upbit candles
UB = "https://api.upbit.com/v1/candles"
up = {"days": getu(f"{UB}/days?market=KRW-EGLD&count=60"), "usdt_days": getu(f"{UB}/days?market=KRW-USDT&count=60"),
      "hourly": getu(f"{UB}/minutes/60?market=KRW-EGLD&count=200"), "usdt_hourly": getu(f"{UB}/minutes/60?market=KRW-USDT&count=200"),
      "fetched_at": int(time.time()), "source": "api.upbit.com/v1/candles (public, no key)"}
X["upbit_errors"] = [k for k, v in up.items() if isinstance(v, dict) and "__error__" in v]
print("[upbit]", {k: (len(v) if isinstance(v, list) else v) for k, v in up.items()})

# (H) Hatom EGLD money market transfers
MM = "erd1qqqqqqqqqqqqqpgq35qkf34a8svu4r2zmfzuztmeltqclapv78ss5jleq3"
tr, e3 = pall(f"/accounts/{MM}/transfers", cap=5000, after=WIN, order="asc")
agg = Counter(); n = Counter(); fns = Counter()
for t in tr:
    d = "out" if t["sender"] == MM else "in"
    cp = t["receiver"] if d == "out" else t["sender"]
    k = f"{d}|{t.get('type')}|{t.get('function')}|{cp}"
    agg[k] += eg(t); n[k] += 1; fns[f"{d}|{t.get('function')}"] += 1
mm = info(MM)
lastb = get(f"/accounts/{MM}/transactions", size=1, order="desc", function="borrow"); time.sleep(0.3)
X["hatom_mm_transfers"] = {"window_start_ts": WIN, "transfers": len(tr), "error": e3, "balance_egld": mm.get("balance_egld"),
    "last_borrow_ts": lastb[0]["timestamp"] if isinstance(lastb, list) and lastb else None,
    "egld_in": sum(eg(t) for t in tr if t["receiver"] == MM), "egld_out": sum(eg(t) for t in tr if t["sender"] == MM),
    "by_direction_function": dict(fns),
    "rows": [{"key": k, "n": n[k], "egld": v, "label": lab(k.split("|")[3])} for k, v in agg.most_common(30)]}
print("[hatom-mm]", {k: v for k, v in X["hatom_mm_transfers"].items() if k != "rows"})

# (A) Gate.io fresh wallet
GATE = "erd1p4vy5n9mlkdys7xczegj398xtyvw2nawz00nnfh4yr7fpjh297cqtsu7lw"
NL = "erd1nl5fcr6tclfr34vycvjetvgzn9eg53mdrxm29n9ny9spt4zddshs73yd0p"
ii, e1 = pall(f"/accounts/{NL}/transactions", after=WIN, order="asc", status="success", receiver=NL)
oo, e2 = pall(f"/accounts/{NL}/transactions", after=WIN, order="asc", status="success", sender=NL)
fin, fout = Counter(), Counter()
for t in ii:
    if eg(t) >= 0.01: fin[t["sender"]] += eg(t)
for t in oo:
    if eg(t) >= 0.01: fout[t["receiver"]] += eg(t)
g_old = info(GATE); g_new = info(NL)
X["gate_fresh_wallet"] = {"address": NL, "info": g_new, "gate_old_info": g_old, "errors": [e1, e2],
    "in_txs": len(ii), "out_txs": len(oo),
    "in_from_gate_egld": fin.get(GATE, 0.0), "out_to_gate_egld": fout.get(GATE, 0.0),
    "in_other_egld": sum(v for k, v in fin.items() if k != GATE), "in_other_counterparties": sum(1 for k in fin if k != GATE),
    "out_other_egld": sum(v for k, v in fout.items() if k != GATE), "out_other_counterparties": sum(1 for k in fout if k != GATE),
    "out_to_exchanges_egld": sum(v for k, v in fout.items() if cat(k) == "exchange" and k != GATE),
    "largest_out_share_pct": (fout.most_common(1)[0][1] / sum(fout.values()) * 100) if fout else None,
    "top_out": [{"to": k, "label": lab(k), "egld": v} for k, v in fout.most_common(10)],
    "top_in": [{"from": k, "label": lab(k), "egld": v} for k, v in fin.most_common(10)]}
# run #40 rec #5: one hop back from erd1nl5fcr6's top depositors (are they customer deposit addresses?)
_back = {}
for _src, _v in fin.most_common(8):
    if _src == GATE: continue
    _bi, _ = pall(f"/accounts/{_src}/transactions", cap=200, after=WIN - 14 * 86400, order="desc", status="success", receiver=_src)
    _fc = Counter(); [_fc.update({t["sender"]: eg(t)}) for t in _bi if eg(t) >= 1]
    _si = info(_src)
    _back[_src] = {"label": lab(_src), "sent_to_gate2_egld": _v, "nonce": _si.get("nonce"), "balance_egld": _si.get("balance_egld"),
                   "funders": [{"from": k, "label": lab(k), "cat": cat(k), "egld": v} for k, v in _fc.most_common(5)]}
X["gate_fresh_wallet_backtrace"] = _back
print("[gate-fresh]", {k: v for k, v in X["gate_fresh_wallet"].items() if k not in ("top_out", "top_in")})

# (B) equinoxecapital unbond wallet
EQ = "erd1zj7vzv6fv4uuhza44m6763v2j6877wre4zajev5lkuyjn92dlqeqjwyk0x"
eo, _ = pall(f"/accounts/{EQ}/transactions", after=WIN, order="asc", sender=EQ)
ei, _ = pall(f"/accounts/{EQ}/transfers", after=WIN, order="asc", receiver=EQ)
eqi = info(EQ)
legs = [{"to": t["receiver"], "label": lab(t["receiver"]), "egld": eg(t), "fn": t.get("function"), "ts": t["timestamp"], "status": t.get("status")} for t in eo]
ins = [{"from": t["sender"], "label": lab(t["sender"]), "egld": eg(t), "fn": t.get("function"), "type": t.get("type"), "ts": t["timestamp"]} for t in ei if eg(t) >= 1]
hop = {}
for l in legs:
    if l["egld"] >= 1000 and l["to"] not in hop:
        ho, _ = pall(f"/accounts/{l['to']}/transactions", cap=500, after=l["ts"], order="asc", status="success", sender=l["to"])
        dst = Counter(); [dst.update({t["receiver"]: eg(t)}) for t in ho if eg(t) >= 1]
        hop[l["to"]] = {"info": info(l["to"]), "label": lab(l["to"]), "cat": cat(l["to"]), "out_egld": sum(dst.values()),
                        "dests": [{"to": k, "label": lab(k), "cat": cat(k), "egld": v} for k, v in dst.most_common(6)]}
deleg = get(f"/accounts/{EQ}/delegation"); time.sleep(0.3)
X["equinoxe_unbond"] = {"address": EQ, "info": eqi, "out_legs": legs[:30], "in_legs": ins[:30], "onward": hop,
    "delegation": deleg if isinstance(deleg, list) else None}
print("[equinoxe]", eqi, [(l["fn"], round(l["egld"]), l["label"] or l["to"][:12]) for l in legs[:10]], [(i["fn"], round(i["egld"]), i["type"]) for i in ins[:8]], {k[:12]: v["dests"][:3] for k, v in hop.items()})

# (C) Hatom supplier-exit receiver
AU = "erd1aujn5qer3nwlqdtsneqldf4yml639z7qryqxg3s2dg0frl7p97rs7qayeh"
ao, _ = pall(f"/accounts/{AU}/transactions", cap=1500, after=WIN, order="asc", status="success", sender=AU)
dst = Counter(); [dst.update({t["receiver"]: eg(t)}) for t in ao if eg(t) >= 1]
X["hatom_exit_receiver"] = {"address": AU, "info": info(AU), "out_egld": sum(dst.values()), "out_n": len(ao),
    "dests": [{"to": k, "label": lab(k), "cat": cat(k), "egld": v} for k, v in dst.most_common(6)]}
print("[exit-receiver]", X["hatom_exit_receiver"]["info"], round(X["hatom_exit_receiver"]["out_egld"]), X["hatom_exit_receiver"]["dests"][:3])


# (R) run #41 rec #5: standing pass - Upbit reservoir inbound/outbound legs in the window, attributed by sender
UPR = "erd1fcxu3f0hlxyvnp7zvuqmf34zf5w782tst6vuqhm4dwq4ayjspdaqce0q49"
ri, er1 = pall(f"/accounts/{UPR}/transactions", after=WIN, order="asc", status="success", receiver=UPR)
ro, er2 = pall(f"/accounts/{UPR}/transactions", after=WIN, order="asc", status="success", sender=UPR)
rin, rout = Counter(), Counter()
for t in ri:
    if eg(t) >= 1: rin[t["sender"]] += eg(t)
for t in ro:
    if eg(t) >= 1: rout[t["receiver"]] += eg(t)
_rb = {}
for _src, _v in rin.most_common(6):
    if cat(_src) in ("exchange", "otc_desk"): continue
    _bi, _ = pall(f"/accounts/{_src}/transactions", cap=300, after=WIN - 7 * 86400, order="desc", status="success", receiver=_src)
    _fc = Counter(); [_fc.update({t["sender"]: eg(t)}) for t in _bi if eg(t) >= 1]
    _rb[_src] = {"label": lab(_src), "sent_to_upbit_egld": _v, "info": info(_src),
                 "funders": [{"from": k, "label": lab(k), "cat": cat(k), "egld": v} for k, v in _fc.most_common(5)]}
X["upbit_reservoir_legs"] = {"address": UPR, "info": info(UPR), "errors": [er1, er2],
    "in_egld": sum(rin.values()), "out_egld": sum(rout.values()), "in_n": sum(1 for t in ri if eg(t) >= 1), "out_n": sum(1 for t in ro if eg(t) >= 1),
    "in_by_sender": [{"from": k, "label": lab(k), "cat": cat(k), "egld": v} for k, v in rin.most_common(15)],
    "out_by_receiver": [{"to": k, "label": lab(k), "cat": cat(k), "egld": v} for k, v in rout.most_common(15)],
    "in_by_cat": {c: sum(v for k, v in rin.items() if (cat(k) or "unlabelled") == c) for c in {cat(k) or "unlabelled" for k in rin}},
    "unlabelled_sender_backtrace": _rb,
    "rows": [{"from": t["sender"], "label": lab(t["sender"]), "egld": eg(t), "ts": t["timestamp"]} for t in ri if eg(t) >= 100][:60]}
print("[upbit-reservoir]", {k: v for k, v in X["upbit_reservoir_legs"].items() if k in ("info", "in_egld", "out_egld", "in_by_cat")})

# (Z) run #41 rec #4: relay erd10z8mfc3 - 30d back and forward, funder and destination classes
RL = "erd10z8mfc3muavnghlymr85g8uvjyr858zzd2zt80yp24glx92uad6s5dn8pk"
zi, ez1 = pall(f"/accounts/{RL}/transactions", cap=2000, after=WIN - 23 * 86400, order="asc", status="success", receiver=RL)
zo, ez2 = pall(f"/accounts/{RL}/transactions", cap=2000, after=WIN - 23 * 86400, order="asc", status="success", sender=RL)
zin, zout = Counter(), Counter()
for t in zi:
    if eg(t) >= 1: zin[t["sender"]] += eg(t)
for t in zo:
    if eg(t) >= 1: zout[t["receiver"]] += eg(t)
first = get(f"/accounts/{RL}/transactions", size=1, order="asc"); time.sleep(0.3)
X["relay_10z8"] = {"address": RL, "info": info(RL), "errors": [ez1, ez2], "since_ts": WIN - 23 * 86400,
    "first_tx_ts": first[0]["timestamp"] if isinstance(first, list) and first else None,
    "in_egld": sum(zin.values()), "out_egld": sum(zout.values()),
    "in_window_egld": sum(eg(t) for t in zi if t["timestamp"] >= WIN and eg(t) >= 1), "out_window_egld": sum(eg(t) for t in zo if t["timestamp"] >= WIN and eg(t) >= 1),
    "distinct_funders": len(zin), "distinct_receivers": len(zout),
    "funders": [{"from": k, "label": lab(k), "cat": cat(k), "egld": v} for k, v in zin.most_common(10)],
    "receivers": [{"to": k, "label": lab(k), "cat": cat(k), "egld": v} for k, v in zout.most_common(10)],
    "in_by_cat": {c: sum(v for k, v in zin.items() if (cat(k) or "unlabelled") == c) for c in {cat(k) or "unlabelled" for k in zin}},
    "out_by_cat": {c: sum(v for k, v in zout.items() if (cat(k) or "unlabelled") == c) for c in {cat(k) or "unlabelled" for k in zout}},
    "fn_out": dict(Counter((t.get("function") or "transfer") for t in zo))}
print("[relay-10z8]", {k: v for k, v in X["relay_10z8"].items() if k not in ("funders", "receivers")})

D2 = json.load(open(SNAP)); D2["run43_extra"] = X; D2["upbit_krw"] = up
json.dump(D2, open(SNAP, "w")); print("written")
