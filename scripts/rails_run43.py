#!/usr/bin/env python3
"""Run #43 (copy of run #39). Run #39 (copy of run #38). Run #38: Binance wallets added to INTERNAL; hot wallet 2 is in the collector exchange set (run #37 rec #3).
Run #29 rail check (run #27 rec #1/#2): value-bearing EGLD deposits and
withdrawals per tracked exchange wallet since restart 2 and inside the window.
Counts from the collector include ESDT spam airdrops; this pass keeps only
transactions with value > 0 EGLD and records distinct counterparties, so
'reopened' means EGLD actually moved. Run AFTER the collector and follow-up.
Writes D["exchange_rails"] into data/collected/2026-10-22.json.
Run #35: window starts at run #33 stored rail end (Oct 22 13:48:49); fixed overhang-absorbed window Oct 19 14:40:28 -> Oct 26 14:40:28 stored as *_ov. Run #33 note: window starts at run #32's stored rail end (Oct 19 14:40:28). The 7-day pass is a TRAILING
7 days ending now (overlaps run #32 by ~4.8 days); the non-overlapping 7-day window run #32 rec #3 asked
for matures Oct 26 and is resolved next run. Stores its own end time in _period.rail_window_end_ts (run #32 rec #6)."""
import json, time, urllib.request, urllib.parse
REPO="/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"
RD="2026-12-28"; SNAP=__import__("os").environ.get("SNAP") or f"{REPO}/data/collected/{RD}.json"
D=json.load(open(SNAP)); API="https://api.multiversx.com"
RESTART2=1790263800
# run #33: run #32 stored its rail end (1792420828 = 2026-10-19 14:40:28 UTC); start exactly there.
RAIL_START=1797863603   # run 42 stored rail end 2026-12-21 14:33:23
OV_START,OV_END=RAIL_START,int(time.time())   # fixed-window reading not needed this run; same as the window
RAIL7_START=int(time.time())-7*86400  # trailing 7 days
WIN=D["_period"]["window_start_ts"]   # run #43: same start as the balances, so flows reconcile with balance changes
def get(path,params):
    url=API+path+"?"+urllib.parse.urlencode(params); d=1.5
    for a in range(7):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"intel-agent/43-rails"}),timeout=40) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            if a==6: return {"__error__":str(e)}
            time.sleep(d); d=min(d*2,30)
import sys; sys.path.insert(0,f"{REPO}/scripts")
from txpager import fetch_all
# run #42 fix: page only the windows this pass reports. It used to start at restart 2 (Sep 24) and stop at 8,000 rows,
# which dropped the newest rows of busy wallets; nothing read the since-restart totals, so they are gone.
RAIL_END=int(time.time()); PAGE_START=min(WIN,RAIL7_START,OV_START)
def paged(addr,side): return fetch_all(get,addr,side,PAGE_START,RAIL_END)
# Exchange-operated wallets whose flows are internal, not customer deposits/withdrawals.
# Crypto.com's daily 02:00 sweep to erd1uskf6 (which stakes with Figment) and the
# 0-value 02:00 bot erd1usslt0 ran before the halt too; counting them dated Crypto.com's
# reopening to Sep 29 when the first customer-like flows were Oct 2 (run #28 correction).
INTERNAL={"erd1uskf6lu8x23mrxfm7gde28jaq6m5wxxws2uw5gf5z6yk6srel7mspeukls",
          "erd1usslt0y60j295kxv6dyxrxjjkznjlptdau4wj5wjnshh02qcs3cq7zukls",
          # run #38: Binance's own wallets (custody, exchange wallets, hot wallets 1 and 2); moves between them are internal
          "erd1rf4hv70arudgzus0ymnnsnc4pml0jkywg2xjvzslg0mz4nn2tg7q7k0t6p","erd1sdslvlxvfnnflzj42l8czrcngq3xjjzkjp3rgul4ttk6hntr4qdsv6sets",
          "erd1ylwuswz9zuk4acuq4aa6d0x9ys293yhlpwg6vpuwntndyej4u44q896zlz","erd1v4ms58e22zjcp08suzqgm9ajmumwxcy4hfkdc23gvynnegjdflmsj6gmaq",
          "erd1ts0g6r0hn2tme5t53epyp9lurm7893v52c30xp5zur05mm92r4hqx6jd26"}
rails={}; big={}   # run #43 (run #42 rec): every transfer >= 5,000 EGLD on a tracked exchange wallet, from complete paging
for a,v in D["exchange_reopen"].items():
    if not ((v.get("sends_since_restart") or 0)+(v.get("receives_since_restart") or 0)): continue
    rec={"label":v["label"]}
    for side,key,cp in (("sender","out","receiver"),("receiver","in","sender")):
        txs,err=paged(a,side)
        for t in txs:
            if int(t.get("value") or 0)>=5000*10**18 and t["timestamp"]>=D["_period"]["window_start_ts"]: big[t["txHash"]]={k:t[k] for k in ("txHash","timestamp","sender","receiver","value")}
        internal=[t for t in txs if int(t.get("value","0"))>0 and t[cp] in INTERNAL]
        val=[t for t in txs if int(t.get("value","0"))>0 and t[cp] not in INTERNAL]
        win=[t for t in val if t["timestamp"]>=WIN]
        w7=[t for t in val if t["timestamp"]>=RAIL7_START]
        wov=[t for t in val if OV_START<=t["timestamp"]<OV_END]
        if err: print("  [RAIL-ERROR]",v["label"],key,err)
        rec[key]={"egld_txs_in_window":len(win),"egld_in_window":sum(int(t["value"]) for t in win)/1e18,
                  "distinct_counterparties_in_window":len({t[cp] for t in win}),
                  "egld_txs_7d":len(w7),"egld_7d":sum(int(t["value"]) for t in w7)/1e18,"distinct_counterparties_7d":len({t[cp] for t in w7}),
                  "by_cp_7d":dict(sorted(((c,sum(int(t["value"]) for t in w7 if t[cp]==c)/1e18) for c in {t[cp] for t in w7}),key=lambda kv:-kv[1])[:15]),
                  "egld_txs_ov":len(wov),"egld_ov":sum(int(t["value"]) for t in wov)/1e18,
                  "by_cp_ov":dict(sorted(((c,sum(int(t["value"]) for t in wov if t[cp]==c)/1e18) for c in {t[cp] for t in wov}),key=lambda kv:-kv[1])[:25]),
                  "error":err,
                  "internal_excluded_txs":len(internal),"internal_excluded_egld":sum(int(t["value"]) for t in internal)/1e18,
                  "top":sorted(({"cp":t[cp],"egld":int(t["value"])/1e18,"ts":t["timestamp"]} for t in win),key=lambda x:-x["egld"])[:5]}
    rails[a]=rec
    print(v["label"],{k:(rec[k]["egld_txs_in_window"],round(rec[k]["egld_in_window"]),rec[k]["distinct_counterparties_in_window"]) for k in ("out","in")})
D["run43_large_txs"]=sorted(big.values(),key=lambda t:-int(t["value"])); D["exchange_rails"]=rails; D["_period"]["rail_window_start_ts"]=WIN; D["_period"]["rail_7d_start_ts"]=RAIL7_START; D["_period"]["rail_window_end_ts"]=RAIL_END
D["_period"]["rail_7d_basis"]="trailing 7d ending at rail_window_end_ts"; D["_period"]["rail_ov_start_ts"]=OV_START; D["_period"]["rail_ov_end_ts"]=OV_END
json.dump(D,open(SNAP,"w")); print("written")
