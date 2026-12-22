#!/usr/bin/env python3
"""Run #42 follow-up pass (run sequentially AFTER collect_run41.py, never alongside).

Adapted from run #26: (4) now pulls only the EGLD 90d series (MEX incident closed).


(1) Recover any paged query the main pass recorded as an error (run #23 rule).
(2) WITHDRAW AMOUNTS (run #25 rec #5): decode the EGLD returned by every
    `withdraw` call found in the all-provider scan, from the transaction's
    smart-contract results. Turns the run #25 "matured queue" timing argument
    into a measured figure.
(3) ADDRESS POISONING: two wallets whose first/last characters mimic the OTC
    desks spray 0.0001 EGLD at the pipeline's routers. Measure how many routers
    they touched, and whether any value above dust was ever sent TO them.
(4) Dashboard series: CoinGecko EGLD 90d (delivery-share backfill), MEX hourly
    14d (incident recovery), and the MEX/WEGLD pair's own call history since
    Sep 13 (pause -> resume timeline).
Writes back into data/collected/2026-12-21.json.
"""
import json, time, urllib.request, urllib.parse
from collections import Counter

REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"
RD = "2026-12-21"
SNAP = f"{REPO}/data/collected/{RD}.json"
API = "https://api.multiversx.com"
D = json.load(open(SNAP))
ERRORS = []


def get(url, retries=7):
    if not url.startswith("http"):
        url = API + url
    delay = 1.5
    for a in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "intel-agent/35-followup"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            if a == retries:
                ERRORS.append({"url": url, "error": str(e)})
                return {"__error__": str(e)}
            time.sleep(delay)
            delay = min(delay * 2, 30.0)


def q(path, **params):
    return get(path + "?" + urllib.parse.urlencode(params))


def paged(addr, after, before=None, direction="sender", max_pages=40):
    out, frm = [], 0
    for _ in range(max_pages):
        p = {"size": 50, "from": frm, "after": after, "order": "desc", "status": "success", direction: addr}
        if before:
            p["before"] = before
        b = q(f"/accounts/{addr}/transactions", **p)
        time.sleep(0.25)
        if isinstance(b, dict):
            return out, b.get("__error__")
        out += b
        if len(b) < 50:
            return out, None
        frm += 50
    return out, "page-cap"



# (0) run #27: re-fetch account infos/txs that the main pass lost to HTTP 429
refetched=[]
for a,rec in D["accounts"].items():
    for key,path,params in (("info",f"/accounts/{a}",None),
                            ("txs",f"/accounts/{a}/transactions",{"size":40,"after":D["_period"]["window_start_ts"],"order":"desc","status":"success"})):
        v=rec.get(key)
        if isinstance(v,dict) and "__error__" in v:
            nv=get(path+("?"+urllib.parse.urlencode(params) if params else ""))
            time.sleep(0.35)
            rec[key]=nv
            refetched.append({"address":a,"field":key,"ok":not (isinstance(nv,dict) and "__error__" in nv)})
D["followup_refetched_accounts"]=refetched
print(f"[refetch] {len(refetched)} account fields re-fetched, {sum(1 for x in refetched if x['ok'])} ok")
for k in list(D.keys()):
    v=D[k]
    if isinstance(v,dict) and "__error__" in v and k not in ("_period",):
        print("  top-level error field:",k)

# (1) recover main-pass paged errors ------------------------------------------
# run #42 fix: recovered rows used to be counted and thrown away, so the desk netting kept a missing leg.
# Desk rows are now written back and the netting that depends on them is recomputed.
import sys
sys.path.insert(0, f"{REPO}/scripts")
from txpager import fetch_all
from otc_hub import make_hub
def getp(path, params=None): return get(path + ("?" + urllib.parse.urlencode(params) if params else ""))
RESTART2 = 1790263800
W_START = D["_period"]["window_start_ts"]; W_END = D["_period"].get("window_end_ts") or int(D["liveness"]["0"]["timestamp"])
DESK_TAGS = {"desk7d": ("desk_outbound_paged", "desk_inbound_paged", W_START, "otc_hub_trace"),
             "wave4": ("desk_outbound_wave4", "desk_inbound_wave4", RESTART2, "otc_hub_trace_wave4")}
recovered, stale = [], set()
for e in D.get("_paged_errors") or []:
    spec = DESK_TAGS.get(e["tag"])
    if spec:
        txs, err = fetch_all(getp, e["address"], e["direction"], spec[2], W_END)
        if err is None:
            D[spec[0] if e["direction"] == "sender" else spec[1]][e["address"]]["txs"] = txs
            stale.add(e["tag"])
    else:   # no known destination: report it, the audit gate surfaces it
        txs, err = paged(e["address"], W_START, before=W_END, direction=e["direction"])
    recovered.append({**e, "recovered_txs": len(txs), "recovery_error": err, "written_back": bool(spec) and err is None})
    print(f"[recover] {e['address'][:14]} {e['direction']} {e['tag']}: {len(txs)} txs err={err} written_back={recovered[-1]['written_back']}")
D["followup_recovered_errors"] = recovered
if stale:
    _kn = json.load(open(f"{REPO}/data/known-addresses.json"))
    _lm, _cm = {}, {}
    for _s in _kn.values():
        if isinstance(_s, dict):
            for _a, _m in _s.items():
                if isinstance(_m, dict): _lm[_a] = _m.get("name", "Unknown"); _cm[_a] = _m.get("category", "unknown")
    hub_trace, _ = make_hub(getp, _lm, _cm, {a: v["label"] for a, v in D["desk_outbound_paged"].items()},
                            {"erd1vd76pwhl4dyeyd8gylv6mkkvy7g4dnfezjuyp4j4x3wwnauga57q53m3z0": "OTC operator (Unknown Whale I)"})
    for tag in sorted(stale):
        ok_, ik_, st_, hk_ = DESK_TAGS[tag]
        D[hk_] = {**hub_trace(D[ok_], D[ik_], st_, before=W_END), "_recomputed": "follow-up pass, after recovering a desk query",
                  **({"_window": D[hk_]["_window"]} if "_window" in D[hk_] else {})}
        vn = D[hk_]["venue_netting"]; print(f"[recover] {hk_} recomputed: out {vn['gross_out']:,.0f} in {vn['gross_in']:,.0f} one-way {vn['net_one_way']:,.0f}")

# (2) withdraw amounts ----------------------------------------------------------
legs = D.get("withdraw_legs") or []
print(f"[withdraw] decoding {len(legs)} withdraw calls")
decoded = []
for i, leg in enumerate(legs):
    tx = get(f"/transactions/{leg['txHash']}?withScResults=true")
    time.sleep(0.2)
    amt = None
    if isinstance(tx, dict) and "__error__" not in tx:
        amt = 0.0
        for r in tx.get("results") or []:
            if r.get("receiver") == leg["sender"]:
                try:
                    amt += int(r.get("value", "0")) / 1e18
                except Exception:
                    pass
        if amt == 0.0:
            for o in tx.get("operations") or []:
                if o.get("action") == "transfer" and o.get("type") == "egld" and o.get("receiver") == leg["sender"]:
                    amt += int(o.get("value", "0")) / 1e18
    decoded.append({**leg, "egld_returned": amt})
    if i % 100 == 0:
        print(f"   {i}/{len(legs)}")
tot = sum(x["egld_returned"] or 0 for x in decoded)
by_prov = Counter()
for x in decoded:
    by_prov[x["identity"] or x["provider"]] += x["egld_returned"] or 0
D["withdraw_decoded"] = {
    "calls": len(decoded),
    "decoded_ok": sum(1 for x in decoded if x["egld_returned"] is not None),
    "egld_returned_total": tot,
    "by_provider_top": by_prov.most_common(12),
    "largest": sorted(decoded, key=lambda x: -(x["egld_returned"] or 0))[:15],
}
D["withdraw_legs_decoded_all"] = [x for x in decoded if (x["egld_returned"] or 0) > 1000]   # run #29 rec #2
print(f"[withdraw] {tot:,.0f} EGLD returned across {len(decoded)} calls")

# (3) address poisoning ----------------------------------------------------------
POISON = {
    "erd1z7wyqlr64qhr5k3wu9qa4d6c6wszxx8s5n9qc7067ds9f9pv3stqppm63r":
        "mimics OTC Distribution Wallet erd1z7fnqf...nm63r",
    "erd1v6k4dxe72tg0d43pvxrhq0zhlg0z5p0r4jeww2wtazv8kjn0cugsryxnk5":
        "mimics UPbit OTC Desk erd1v6x9egd...hcxnk5",
}
start30 = D["_period"]["window_start_ts"] - 23 * 86400
pz = {}
for a, note in POISON.items():
    info = get(f"/accounts/{a}")
    time.sleep(0.25)
    out, oerr = paged(a, start30, direction="sender", max_pages=40)
    inn, ierr = paged(a, start30, direction="receiver", max_pages=20)
    targets = Counter(t["receiver"] for t in out)
    real_in = [{"from": t["sender"], "egld": int(t.get("value", "0")) / 1e18, "ts": t["timestamp"],
                "hash": t["txHash"]} for t in inn if int(t.get("value", "0")) > 10**16]
    pz[a] = {"note": note,
             "nonce": info.get("nonce") if isinstance(info, dict) else None,
             "balance_egld": int(info.get("balance", "0")) / 1e18 if isinstance(info, dict) and "balance" in info else None,
             "created_ts": info.get("timestamp") if isinstance(info, dict) else None,
             "dust_txs_30d": len(out), "distinct_targets_30d": len(targets),
             "outbound_error": oerr, "inbound_error": ierr,
             "inbound_above_0_01_egld": real_in,
             "inbound_total_egld": sum(int(t.get("value", "0")) for t in inn) / 1e18,
             "funders": Counter(t["sender"] for t in inn).most_common(5)}
    print(f"[poison] {a[:14]}..{a[-6:]}: nonce {pz[a]['nonce']}, {len(out)} dust txs to {len(targets)} targets, "
          f"{len(real_in)} inbound > 0.01 EGLD")
D["address_poisoning"] = pz

# (4) dashboard series -----------------------------------------------------------
D["dash_cg_egld_90d"] = get("https://api.coingecko.com/api/v3/coins/elrond-erd-2/market_chart?vs_currency=usd&days=90&interval=daily")
time.sleep(2)
D["_followup_errors"] = ERRORS
json.dump(D, open(SNAP, "w"))
print("followup written; errors:", len(ERRORS))
