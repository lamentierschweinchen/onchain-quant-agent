#!/usr/bin/env python3
"""Run #42: complete the large-transaction set and repair the desk inbound list.
(1) accounts[].txs keeps only the newest page per wallet, so busy wallets lose their large transfers. Page the
    wallets that carried the week (Binance hot wallet 2, Upbit, Bybit, KuCoin, Unknown Whale erd1hl5y4a) and keep
    every transfer >= 5,000 EGLD. Writes D["run42_large_txs"].
(2) UPbit OTC Desk 7d inbound failed (DNS) and the follow-up only counted it; rebuild it from the wave4 paging,
    which covers the same wallet and window.
(3) Figment unDelegate of 469,213 EGLD: call, wallet state and unlock time. Writes D["run42_unlock"]."""
import json, time, urllib.request, urllib.parse, threading
from concurrent.futures import ThreadPoolExecutor
SNAP = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent/data/collected/2026-12-21.json"
D = json.load(open(SNAP)); W = D["_period"]["window_start_ts"]; END = int(time.time())
lock = threading.Lock(); last = [0.0]
def g(path, **q):
    u = "https://api.multiversx.com" + path + ("?" + urllib.parse.urlencode(q) if q else "")
    for i in range(7):
        with lock:
            time.sleep(max(0, last[0] + 0.26 - time.time())); last[0] = time.time()
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "intel-agent/42-big"}), timeout=40).read())
        except Exception as e: err = e; time.sleep(2 * (i + 1))
    raise RuntimeError(f"{u}: {err}")
def page(a):
    n = g(f"/accounts/{a}/transactions/count", after=W, before=END, status="success")
    with ThreadPoolExecutor(6) as ex:
        out = [t for b in ex.map(lambda f: g(f"/accounts/{a}/transactions", size=50, after=W, before=END, status="success", order="asc", **{"from": f}), range(0, n, 50)) for t in b]
    print(a[:12], "count", n, "fetched", len(out)); return out
big = {}
WAL = [next(a for a in D["accounts"] if a.startswith(p)) for p in ("erd1ts0g6r0h", "erd1fcxu3f0h", "erd1vj3efd5c", "erd1ty4pvmjt", "erd1hl5y4ahk")]
for a in WAL:
    for t in page(a):
        if int(t.get("value") or 0) >= 5000 * 10**18: big[t["txHash"]] = {k: t[k] for k in ("txHash", "timestamp", "sender", "receiver", "value")}
UD = "erd1v6x9egd2j5cmr57cugxukfnn647q2zuy57nu68t0y6qpu6ztaypshcxnk5"
if not D["desk_inbound_paged"][UD]["txs"]:
    D["desk_inbound_paged"][UD]["txs"] = [t for t in D["desk_inbound_wave4"][UD]["txs"] if t["timestamp"] >= W]
    D["desk_inbound_paged"][UD]["_source"] = "rebuilt from desk_inbound_wave4 (7d query failed on DNS)"
S = "erd1s0p8hjnhhen9hfeer0gzm6ggjk73pgzjwshs0n6eglzu9u4st2jqkxyyjg"
now = int(time.time()); dl = g(f"/accounts/{S}/delegation"); ac = g(f"/accounts/{S}")
u = dl[0]["userUndelegatedList"][0]
D["run42_unlock"] = {"wallet": S, "provider": dl[0]["contract"], "provider_label": "Figment", "undelegated_egld": int(u["amount"]) / 1e18, "undelegate_ts": 1797440335,
  "tx": "066396de7f652fe2138ee3ce816048a715c08395ea8d125b5188124cfa8b8630", "unlock_ts_est": now + int(u["seconds"]), "active_stake_left": int(dl[0]["userActiveStake"]) / 1e18, "balance_egld": int(ac["balance"]) / 1e18}
D["run42_large_txs"] = sorted(big.values(), key=lambda t: -int(t["value"]))
json.dump(D, open(SNAP, "w"))
print("big", len(big), "desk in", len(D["desk_inbound_paged"][UD]["txs"]), sum(int(t["value"]) for t in D["desk_inbound_paged"][UD]["txs"]) / 1e18, D["run42_unlock"], time.strftime("%F %T", time.gmtime(D["run42_unlock"]["unlock_ts_est"])))
for t in D["run42_large_txs"][:28]: print(time.strftime("%d %H:%M", time.gmtime(t["timestamp"])), t["sender"][:12], t["receiver"][:12], round(int(t["value"]) / 1e18))
