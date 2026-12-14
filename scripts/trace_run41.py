#!/usr/bin/env python3
"""Run #41 targeted traces (copy of run #39). Run #39 targeted traces (copy of run #38 + repayBorrow sizing, run #38 rec #3).
Run #38 targeted traces (BIN = hot wallet 2 since run #38; borrow amounts decoded, run #37 rec #4).
Run #37 targeted traces (after collector/followup/rails). Writes D["run37_traces"].
(19) run #36 rec #3: rail liveness - last value-bearing tx per tracked exchange wallet, silent > 48h flagged.
(20) run #36 rec #1: kucoin-whale-holds - erd15ku2r2j6 balance and outbound.
(21) run #36 rec #6: OTC operator vault erd1drc22z7h <-> Unknown Whale I legs.
(22) run #34/#35/#36 rec: Hatom borrow -> swap/stake -> supply join on the EGLD money market.
(18) run #35 rec #5/#6: KuCoin + MEXC per-day EGLD withdrawals in the window, and destination class of every KuCoin withdrawal >= 100 EGLD (one hop).
(16) run #33 rec #5: seller chain erd1hl5y4a -> erd1079hvt0 -> erd1hhvfrw (+ one-shot hops) total EGLD to Binance.com since Oct 9.
(17) run #33 rec #4: Binance Staking custody erd1rf4hv70 outbound / delegation since Oct 22 (binance-custody-hold).
(15) run #32 rec #1/#2: one-hop trace of any withdraw leg > 1,000 EGLD out of the Binance de-staking wallet erd1r3w62vq and the ninjastaking unbond wallet erd1me5hmqt5qg (destination resolution).
(13) run #31 rec #4: ninjastaking 26,699 unbond wallet erd1me5hmqt5qg - status and any move.
(14) run #31 rec #5: USDC bridge redemption trace - USDC in/out of the xBridge Tokens Wrapper in the window, by wallet, and whether those wallets sold EGLD for USDC first.
(5) run #29 rec #2: collector-side exit-route scan over EVERY withdraw call > 3,000 EGLD, next hop classified.
(6) run #29 rec #1: Binance.com per-day value-bearing deposits/withdrawals since Oct 9 08:04; funder wallets re-deposit check.
(7) run #29 rec #3: OTC desk terminal erd1y27r22 resolution.
(8) run #29 rec #5: Hatom EGLD money-market call history Oct 5 -> now (withdraw vs liquidation).
(1) Largest EGLD deposits into the Binance.com hot wallet in the window: who sent, and where did the sender's EGLD come from (provider withdraw? DEX?)
(2) The 11,000 EGLD Binance withdrawal: recipient and onward hop.
(3) The OTC desk's first post-halt outbound: timestamps, routers, terminals.
(4) Exit-route scan (run #28 rec #3): every provider withdraw call > 1,000 EGLD in the follow-up decode -> where did the sender's EGLD go next.
"""
import json,time,urllib.request,urllib.parse
REPO="/Users/ls/Documents/MultiversX/projects/onchain-quant-agent";SNAP=f"{REPO}/data/collected/2026-12-14.json"
D=json.load(open(SNAP));API="https://api.multiversx.com";WIN=D["_period"]["window_start_ts"]
kn=json.load(open(f"{REPO}/data/known-addresses.json"));LM={}
for s,e in kn.items():
    if isinstance(e,dict):
        for a,m in e.items():
            if isinstance(m,dict) and a.startswith("erd1"): LM[a]=(m.get("name"),m.get("category"))
def get(p,**q):
    url=API+p+("?"+urllib.parse.urlencode(q) if q else "");d=1.5
    for a in range(7):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"intel-agent/41-trace"}),timeout=40) as r: return json.loads(r.read().decode())
        except Exception as e:
            if a==6: return {"__error__":str(e)}
            time.sleep(d);d=min(d*2,30)
def txs(a,after=0,n=100,**kw):
    r=get(f"/accounts/{a}/transactions",size=n,after=after,order="desc",status="success",**kw);time.sleep(0.45);return r if isinstance(r,list) else []
def eg(t): return int(t.get("value","0"))/1e18
BIN="erd1ts0g6r0hn2tme5t53epyp9lurm7893v52c30xp5zur05mm92r4hqx6jd26"   # run #38: hot wallet 2 is the live rail
OLDBIN="erd1sdslvlxvfnnflzj42l8czrcngq3xjjzkjp3rgul4ttk6hntr4qdsv6sets"
T={}
# (1) deposits
dep=[t for t in txs(BIN,WIN,100,receiver=BIN) if eg(t)>=500]
dep+= [t for t in txs(BIN,WIN+0,100,receiver=BIN,**{"from":100}) if eg(t)>=500] if len(dep)>=1 else []
by={}
for t in dep:
    by.setdefault(t["sender"],[]).append({"egld":eg(t),"ts":t["timestamp"],"hash":t["txHash"]})
rows=[]
for s,l in sorted(by.items(),key=lambda kv:-sum(x["egld"] for x in kv[1]))[:8]:
    info=get(f"/accounts/{s}");time.sleep(0.4)
    inb=txs(s,WIN-86400*14,40,receiver=s)
    src={}
    for t in inb:
        if eg(t)>=100: src.setdefault(t["sender"],[]).append({"egld":eg(t),"fn":t.get("function"),"ts":t["timestamp"]})
    rows.append({"sender":s,"label":LM.get(s),"total_egld":sum(x["egld"] for x in l),"n":len(l),"deposits":l[:6],
                 "balance_egld":int(info.get("balance","0"))/1e18 if isinstance(info,dict) else None,
                 "inbound_sources_14d":[{"from":k,"label":LM.get(k),"egld":sum(x["egld"] for x in v),"fns":sorted({x["fn"] or "transfer" for x in v})} for k,v in sorted(src.items(),key=lambda kv:-sum(x["egld"] for x in kv[1]))[:5]]})
T["binance_depositors"]=rows
# (2) the 11,000 withdrawal
big=[t for t in txs(BIN,WIN,100,sender=BIN) if eg(t)>=5000]
w=[]
for t in big:
    r=t["receiver"];o=txs(r,t["timestamp"]-60,20,sender=r)
    w.append({"receiver":r,"egld":eg(t),"ts":t["timestamp"],"label":LM.get(r),"onward":[{"to":x["receiver"],"label":LM.get(x["receiver"]),"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"]} for x in o if eg(x)>0][:5]})
T["binance_big_withdrawals"]=w
# (3) desk outbound
desk=["erd1v6x9egd2j5cmr57cugxukfnn647q2zuy57nu68t0y6qpu6ztaypshcxnk5","erd1z7fnqf4mjknsx289t9qf9kv5yr2fts7uv8ssmuknq7546f8e6ceq2nm63r"]
dd={}
for a in desk:
    dd[a]={"out":[{"to":t["receiver"],"label":LM.get(t["receiver"]),"egld":eg(t),"ts":t["timestamp"]} for t in txs(a,WIN,100,sender=a) if eg(t)>0],
           "in":[{"from":t["sender"],"label":LM.get(t["sender"]),"egld":eg(t),"ts":t["timestamp"]} for t in txs(a,WIN,100,receiver=a) if eg(t)>0.01]}
T["desks"]=dd
# (4) exit-route scan over big withdraws
WDL=(D.get("withdraw_decoded") or {}).get("largest") or []
ex=[]
for w_ in WDL[:6]:
    s=w_["sender"];o=txs(s,w_["timestamp"]-30,30,sender=s)
    ex.append({"sender":s,"label":LM.get(s),"provider":w_.get("identity"),"withdrawn_egld":w_["egld_returned"],"ts":w_["timestamp"],
               "next":[{"to":x["receiver"],"label":LM.get(x["receiver"]),"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"]} for x in reversed(o) if eg(x)>0 or x.get("function")][:6]})
T["exit_routes"]=ex

# (5) exit-route scan, every withdraw > 3,000 EGLD, classified next hop
MM={LM_a for LM_a,v in LM.items()}
def klass(to,fn,sender):
    lab=LM.get(to)
    cat=lab[1] if lab else None
    if cat=="exchange" or cat=="exchange_router" or cat=="router": return "cex"
    if cat=="bridge": return "bridge"
    if fn in ("delegate","stake","reDelegateRewards") or (to.startswith("erd1qqqqqqqqqqqqqqqpqqqqqqqqqqqqqqqqqqqqqqqqqqqqq") ): return "re-delegate"
    if cat=="defi" or (fn and ("swap" in fn.lower() or fn in ("ESDTTransfer","MultiESDTNFTTransfer","wrapEgld"))): return "dex/defi"
    if cat=="validator": return "re-delegate"
    return "wallet"
ALLW=[x for x in ((D.get("withdraw_decoded") or {}).get("largest") or []) if (x.get("egld_returned") or 0)>3000]
# 'largest' only keeps 15; widen from the full leg list via the follow-up decode if present
full=[x for x in (D.get("withdraw_legs_decoded_all") or []) if (x.get("egld_returned") or 0)>3000]
if full: ALLW=full
scan=[]
for w_ in ALLW:
    s_=w_["sender"]
    o=txs(s_,w_["timestamp"]-30,30,sender=s_)
    ADMIN={"withdraw","claimRewards","unDelegate","reDelegateRewards","unStake","unBond"}
    nxt=[x for x in reversed(o) if x["timestamp"]>=w_["timestamp"] and (eg(x)>0 or (x.get("function") and x.get("function") not in ADMIN))][:6]   # run #30: a zero-value withdraw/claim is the exit call itself, not a re-delegation
    info=get(f"/accounts/{s_}");time.sleep(0.3)
    bal=int(info.get("balance","0"))/1e18 if isinstance(info,dict) and "balance" in info else None
    hops=[{"to":x["receiver"],"label":(LM.get(x["receiver"]) or [None])[0],"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"],"class":klass(x["receiver"],x.get("function"),s_)} for x in nxt]
    big=[h for h in hops if h["egld"]>=0.5*w_["egld_returned"] or h["class"]=="re-delegate"]
    route=("internal" if (LM.get(s_) or [None,None])[1] in ("exchange","exchange_ops") else big[0]["class"]) if big or (LM.get(s_) or [None,None])[1] in ("exchange","exchange_ops") else ("held" if bal is not None and bal>=0.8*w_["egld_returned"] else "split/unresolved")
    scan.append({"sender":s_,"sender_label":(LM.get(s_) or [None])[0],"sender_category":(LM.get(s_) or [None,None])[1],
                 "provider":w_.get("identity") or w_.get("provider"),"withdrawn_egld":w_["egld_returned"],"ts":w_["timestamp"],
                 "balance_now":bal,"route":route,"next":hops})
T["exit_route_scan"]={"threshold_egld":3000,"calls":len(scan),"rows":scan,
    "by_route":{r:{"n":sum(1 for x in scan if x["route"]==r),"egld":sum(x["withdrawn_egld"] for x in scan if x["route"]==r)} for r in sorted({x["route"] for x in scan})}}
print("[exit-scan]",T["exit_route_scan"]["by_route"])

# (6) Binance.com daily rails since Oct 9 08:04 UTC
BREOPEN=1791532800+8*3600+4*60   # 2026-10-09 08:04 UTC
def pall(a,side,after):
    out,frm=[],0
    while frm<8000:
        b=get(f"/accounts/{a}/transactions",size=50,**{"from":frm},after=after,order="asc",status="success",**{side:a})
        time.sleep(0.4)
        if not isinstance(b,list): return out,b.get("__error__")
        out+=b
        if len(b)<50: return out,None
        frm+=50
    return out,"cap"
import datetime as _dt
days={}
bdep,e1=pall(BIN,"receiver",BREOPEN); bwd,e2=pall(BIN,"sender",BREOPEN)
for t in bdep:
    if eg(t)<1: continue
    d=_dt.datetime.utcfromtimestamp(t["timestamp"]).strftime("%Y-%m-%d"); r=days.setdefault(d,{"dep_n":0,"dep_egld":0.0,"wd_n":0,"wd_egld":0.0,"dep_senders":set(),"wd_receivers":set()})
    r["dep_n"]+=1;r["dep_egld"]+=eg(t);r["dep_senders"].add(t["sender"])
for t in bwd:
    if eg(t)<1: continue
    d=_dt.datetime.utcfromtimestamp(t["timestamp"]).strftime("%Y-%m-%d"); r=days.setdefault(d,{"dep_n":0,"dep_egld":0.0,"wd_n":0,"wd_egld":0.0,"dep_senders":set(),"wd_receivers":set()})
    r["wd_n"]+=1;r["wd_egld"]+=eg(t);r["wd_receivers"].add(t["receiver"])
T["binance_daily"]={"since_utc":"2026-10-09 08:04","errors":[e1,e2],
    "days":{d:{**{k:v for k,v in r.items() if not isinstance(v,set)},"distinct_depositors":len(r["dep_senders"]),"distinct_withdrawers":len(r["wd_receivers"])} for d,r in sorted(days.items())},
    "top_deposits_window":sorted(({"from":t["sender"],"label":(LM.get(t["sender"]) or [None])[0],"egld":eg(t),"ts":t["timestamp"]} for t in bdep if t["timestamp"]>=WIN),key=lambda x:-x["egld"])[:10],
    "top_withdrawals_window":sorted(({"to":t["receiver"],"label":(LM.get(t["receiver"]) or [None])[0],"egld":eg(t),"ts":t["timestamp"]} for t in bwd if t["timestamp"]>=WIN),key=lambda x:-x["egld"])[:10]}
print("[binance-daily]",{d:(round(v["dep_egld"]),round(v["wd_egld"])) for d,v in T["binance_daily"]["days"].items()})
FUND={"erd1hl5y4a":"erd1hl5y4ahk2a52rf4znn69a62w8skjputp7h3wxfsyyq3kykj0j2uqt7vqmy",
      "erd1hhvfrw":"erd1hhvfrwvqj5jhxqwlac9vftwgnlkv0s9y7xy7xp98vehlq74qee6srkqgdh",
      "erd1vxa2vk":"erd1vxa2vkdd945k0d6v8dscm8pwt56ueujdtzsyghh6zu4c4lf0kyjqaqkhd2",
      "erd137cw9q":"erd137cw9q46yzsx9wftk85m8x2n40yj6uzfcccqunut689thhr67nwsvnujun",
      "erd14ds7pk":"erd14ds7pkqm0aj70tjyd8yswunqgn0rfjztt82rzy983rrpyu34ygwqdjjml3"}
fr={}
for k,a in FUND.items():
    info=get(f"/accounts/{a}");time.sleep(0.3)
    o=txs(a,WIN,50,sender=a); i=txs(a,WIN,50,receiver=a)
    fr[k]={"address":a,"balance_egld":int(info.get("balance","0"))/1e18 if isinstance(info,dict) and "balance" in info else None,
           "out":[{"to":x["receiver"],"label":(LM.get(x["receiver"]) or [None])[0],"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"]} for x in o if eg(x)>=1][:10],
           "in":[{"from":x["sender"],"label":(LM.get(x["sender"]) or [None])[0],"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"]} for x in i if eg(x)>=1][:10]}
    fr[k]["to_binance_egld"]=sum(x["egld"] for x in fr[k]["out"] if x["to"] in (BIN,FUND["erd137cw9q"]))
T["binance_funders"]=fr
print("[funders]",{k:(round(v["balance_egld"] or 0),round(v["to_binance_egld"]),len(v["out"])) for k,v in fr.items()})

# (7) OTC desk terminal erd1y27r22
TERM="erd1y27r22e4svp6g985ednf0nnd383pq2tmhkkzf3g58wems07kgc5stex2ne"
info=get(f"/accounts/{TERM}");time.sleep(0.3)
o=txs(TERM,1790263800,50,sender=TERM); i=txs(TERM,1790263800,50,receiver=TERM)
T["desk_terminal"]={"address":TERM,"info":{k:info.get(k) for k in ("balance","nonce","username","timestamp","isGuarded")} if isinstance(info,dict) else info,
    "out":[{"to":x["receiver"],"label":(LM.get(x["receiver"]) or [None])[0],"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"]} for x in o][:15],
    "in":[{"from":x["sender"],"label":(LM.get(x["sender"]) or [None])[0],"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"]} for x in i][:15]}
print("[terminal]",T["desk_terminal"]["info"],len(o),len(i))

# (8) Hatom EGLD money market call history since Oct 5
MMK="erd1qqqqqqqqqqqqqpgq35qkf34a8svu4r2zmfzuztmeltqclapv78ss5jleq3"
from collections import Counter as _C
calls,err=pall(MMK,"receiver",WIN)
fn=_C(); fn_senders={}
for t in calls:
    f_=t.get("function") or "transfer"; fn[f_]+=1; fn_senders.setdefault(f_,set()).add(t["sender"])
liq=[t for t in calls if "liquid" in (t.get("function") or "").lower()]
red=[t for t in calls if (t.get("function") or "") in ("redeem","withdraw","exitMarket","redeemUnderlying")]
T["hatom_egld_mm"]={"since_utc":"window start","calls":len(calls),"error":err,
    "by_function":{k:{"n":v,"distinct_senders":len(fn_senders[k])} for k,v in fn.most_common(15)},
    "liquidation_calls":len(liq),"redeem_calls":len(red),
    "redeem_senders_top":_C(t["sender"] for t in red).most_common(8)}
print("[hatom-mm]",T["hatom_egld_mm"]["by_function"])


# (9) run #30 rec #1: Binance 320,002 unbond - still pending? any move from the de-staking wallet?
DESTAKE="erd1r3w62vqmsux5e38p6vnueatmfcs8nr5lmg3s97x6rafqpgxfae0sxv9z0v"
BSTAKE="erd1qqqqqqqqqqqqqqqpqqqqqqqqqqqqqqqqqqqqqqqqqqqqqc0llllsayxegu"
dl=get(f"/accounts/{DESTAKE}/delegation");time.sleep(0.3)
info=get(f"/accounts/{DESTAKE}");time.sleep(0.3)
o=txs(DESTAKE,WIN,50,sender=DESTAKE); i=txs(DESTAKE,WIN,50,receiver=DESTAKE)
T["binance_unbond"]={"wallet":DESTAKE,"balance_egld":int(info.get("balance","0"))/1e18 if isinstance(info,dict) and "balance" in info else None,
  "delegation":dl if isinstance(dl,list) else [dl],
  "out":[{"to":x["receiver"],"label":(LM.get(x["receiver"]) or [None])[0],"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"]} for x in o][:15],
  "in":[{"from":x["sender"],"label":(LM.get(x["sender"]) or [None])[0],"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"]} for x in i][:15]}
print("[binance-unbond]",T["binance_unbond"]["balance_egld"],json.dumps(T["binance_unbond"]["delegation"],default=str)[:600],len(o),len(i))
# (10) run #30 rec #3: cross-venue arbitrage wallets - in/out by venue in the window
ARB={"erd1d2anjjha":"erd1d2anjjhad4xlcrcu8jkk99yhrflsg5skavxqpkxwamxq80lmmglqzw605j",
     "erd13sytuz92":"erd13sytuz92vyz0h0l52xzw3xmuy3msulhxyzdu7h0feankdakxs9sq49uzdt",
     "erd1reh7sy2c":"erd1reh7sy2c4x53wdgtgq53lnesljgsyuwlel5tq684uemn83k0et4sn3d6lc"}
arb={}
for k,a in ARB.items():
    info=get(f"/accounts/{a}");time.sleep(0.3)
    o,eo=pall(a,"sender",WIN); i,ei=pall(a,"receiver",WIN)
    vo={};vi={}
    for x in o:
        if eg(x)>0: lab=(LM.get(x["receiver"]) or [x["receiver"][:12]])[0]; vo[lab]=vo.get(lab,0)+eg(x)
    for x in i:
        if eg(x)>0: lab=(LM.get(x["sender"]) or [x["sender"][:12]])[0]; vi[lab]=vi.get(lab,0)+eg(x)
    arb[k]={"address":a,"balance_egld":int(info.get("balance","0"))/1e18 if isinstance(info,dict) and "balance" in info else None,
            "nonce":info.get("nonce") if isinstance(info,dict) else None,"errors":[eo,ei],
            "out_by_counterparty":dict(sorted(vo.items(),key=lambda kv:-kv[1])),"in_by_counterparty":dict(sorted(vi.items(),key=lambda kv:-kv[1])),
            "out_egld":sum(vo.values()),"in_egld":sum(vi.values()),"n_out":sum(1 for x in o if eg(x)>0),"n_in":sum(1 for x in i if eg(x)>0)}
T["arb_wallets"]=arb
print("[arb]",{k:(round(v["in_egld"]),round(v["out_egld"]),v["n_in"],v["n_out"]) for k,v in arb.items()})
# (11) run #30 rec #4: Coinbase routing wallet + Whale B + Mega Whale legs in window
CBR={"cb_routing":"erd1lgdltequh7627rtlacmcp6p5vec7zmu2rxhu7pjwvcja8f4a9gqq9vcc70",
     "whale_b":"erd1at3jm3xvzxhdgt4f695l7l2f6r0tpkqjnemfpc0raam5e9xtjuqqs6fkul",
     "mega":"erd18mv2z6r2ksn4rfmm52tmhkc6x5tz6achmynvxftq4ay927029qqqmqpzfw"}
cb={}
for k,a in CBR.items():
    info=get(f"/accounts/{a}");time.sleep(0.3)
    o=txs(a,WIN,50,sender=a); i=txs(a,WIN,50,receiver=a)
    cb[k]={"address":a,"balance_egld":int(info.get("balance","0"))/1e18 if isinstance(info,dict) and "balance" in info else None,
           "out":[{"to":x["receiver"],"label":(LM.get(x["receiver"]) or [None])[0],"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"]} for x in o if eg(x)>=1][:15],
           "in":[{"from":x["sender"],"label":(LM.get(x["sender"]) or [None])[0],"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"]} for x in i if eg(x)>=1][:15]}
T["coinbase_legs"]=cb
print("[cb-legs]",{k:(round(v["balance_egld"] or 0),len(v["in"]),len(v["out"]),round(sum(x["egld"] for x in v["in"])),round(sum(x["egld"] for x in v["out"]))) for k,v in cb.items()})
# (12) run #30 rec #2: distinct UPbit depositors since restart 2
UP="erd1fcxu3f0hlxyvnp7zvuqmf34zf5w782tst6vuqhm4dwq4ayjspdaqce0q49"
ui,eu=pall(UP,"receiver",1790263800); uo,eo2=pall(UP,"sender",1790263800)
uv=[x for x in ui if eg(x)>0]; uwo=[x for x in uo if eg(x)>0]
T["upbit_depositors"]={"since_utc":"2026-09-24 15:30","errors":[eu,eo2],"deposits":len(uv),"deposit_egld":sum(eg(x) for x in uv),
  "distinct_depositors":len({x["sender"] for x in uv}),"distinct_depositors_in_window":len({x["sender"] for x in uv if x["timestamp"]>=WIN}),
  "withdrawals":len(uwo),"withdrawal_egld":sum(eg(x) for x in uwo),
  "deposits_list":[{"from":x["sender"],"label":(LM.get(x["sender"]) or [None])[0],"egld":eg(x),"ts":x["timestamp"]} for x in uv][-20:]}
print("[upbit]",{k:v for k,v in T["upbit_depositors"].items() if k!="deposits_list"})

# (13) run #31 rec #4: ninjastaking unbond wallet
NINJ="erd1me5hmqt5qg9r9jgw9r936444va6f4qw4uf0y2sgk0hsfhmtwvhnscdu9us"
dl=get(f"/accounts/{NINJ}/delegation");time.sleep(0.3)
info=get(f"/accounts/{NINJ}");time.sleep(0.3)
o=txs(NINJ,WIN-86400*4,50,sender=NINJ); i=txs(NINJ,WIN-86400*4,50,receiver=NINJ)
T["ninjastaking_unbond"]={"wallet":NINJ,"balance_egld":int(info.get("balance","0"))/1e18 if isinstance(info,dict) and "balance" in info else None,
  "delegation":dl if isinstance(dl,list) else [dl],
  "out":[{"to":x["receiver"],"label":(LM.get(x["receiver"]) or [None])[0],"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"]} for x in o][:15],
  "in":[{"from":x["sender"],"label":(LM.get(x["sender"]) or [None])[0],"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"]} for x in i][:15]}
print("[ninja-unbond]",T["ninjastaking_unbond"]["balance_egld"],json.dumps(T["ninjastaking_unbond"]["delegation"],default=str)[:600])
# (14) run #31 rec #5: USDC through the xBridge Tokens Wrapper
WRAP="erd1qqqqqqqqqqqqqpgq305jfaqrdxpzjgf9y5gvzh60mergh866yfkqzqjv2h"
def tpaged(**q):
    out,frm=[],0
    while frm<1000:
        b=get("/transfers",size=50,**{"from":frm},token="USDC-c76f1f",after=WIN,**q);time.sleep(0.4)
        if not isinstance(b,list): return out,b.get("__error__")
        out+=b
        if len(b)<50: return out,None
        frm+=50
    return out,"cap"
def usdc_amt(t):
    tot=0
    for a in (t.get("action") or {}).get("arguments",{}).get("transfers",[]) or []:
        if a.get("token")=="USDC-c76f1f" or a.get("identifier")=="USDC-c76f1f": tot+=int(a.get("value","0"))/1e6
    return tot
uin,e_in=tpaged(receiver=WRAP); uout,e_out=tpaged(sender=WRAP)
def agg(rows,side):
    m={}
    for t in rows:
        w=t[side]; m.setdefault(w,{"usdc":0.0,"n":0}); m[w]["usdc"]+=usdc_amt(t); m[w]["n"]+=1
    return dict(sorted(m.items(),key=lambda kv:-kv[1]["usdc"]))
uin_by=agg(uin,"sender"); uout_by=agg(uout,"receiver")
dest={}
for t in uin:
    fa=((t.get("action") or {}).get("arguments") or {}).get("functionArgs") or []
    try: tk=bytes.fromhex(fa[0]).decode()
    except Exception: tk="?"
    dest[tk]=dest.get(tk,0)+usdc_amt(t)
# did the top unwrappers sell EGLD for USDC in the 7 days before? (swap calls with value>0 to a DEX pair)
sellers={}
for w,v in list(uin_by.items())[:6]:
    o=txs(w,WIN-86400*7,50,sender=w)
    sw=[x for x in o if eg(x)>0 and (x.get("function") or "").lower().startswith("swap")]
    ins=txs(w,WIN-86400*7,50,receiver=w)
    cex=[x for x in ins if (LM.get(x["sender"]) or [None,None])[1] in ("exchange",)]
    sellers[w]={"label":(LM.get(w) or [None])[0],"usdc_unwrapped":v["usdc"],"egld_swapped_7d":sum(eg(x) for x in sw),"swap_calls_7d":len(sw),
                "cex_inbound_7d_txs":len(cex)}
T["usdc_bridge"]={"wrapper":WRAP,"errors":[e_in,e_out],"unwrap_txs":len(uin),"unwrap_usdc":sum(v["usdc"] for v in uin_by.values()),
  "unwrap_by_destination_token":dest,"wrap_txs":len(uout),"wrap_usdc":sum(v["usdc"] for v in uout_by.values()),
  "top_unwrappers":dict(list(uin_by.items())[:8]),"top_wrappers":dict(list(uout_by.items())[:8]),"unwrapper_egld_sales":sellers}
# run #40 rec #6: daily USDC bridge series (unwrap = USDC into the wrapper, i.e. leaving for Ethereum)
_dy={}
for _rows,_k in ((uin,"unwrap_usdc"),(uout,"wrap_usdc")):
    for _t in _rows:
        _d=time.strftime("%Y-%m-%d",time.gmtime(_t["timestamp"])); _dy.setdefault(_d,{"unwrap_usdc":0.0,"wrap_usdc":0.0}); _dy[_d][_k]+=usdc_amt(_t)
T["usdc_bridge"]["daily"]=dict(sorted(_dy.items()))
print("[usdc-bridge]",{k:v for k,v in T["usdc_bridge"].items() if k in ("errors","unwrap_txs","unwrap_usdc","wrap_txs","wrap_usdc")})

# (15) run #32 rec #1/#2: one hop past the unbond wallets
hop={}
for k,w in (("binance_unbond",DESTAKE),("ninjastaking_unbond",NINJ)):
    legs=[x for x in T[k]["out"] if x["egld"]>=1000]
    rows=[]
    for x in legs:
        o2=txs(x["to"],x["ts"]-30,30,sender=x["to"])
        info2=get(f"/accounts/{x['to']}");time.sleep(0.3)
        rows.append({**x,"to_category":(LM.get(x["to"]) or [None,None])[1],
                     "to_balance_egld":int(info2.get("balance","0"))/1e18 if isinstance(info2,dict) and "balance" in info2 else None,
                     "onward":[{"to":y["receiver"],"label":(LM.get(y["receiver"]) or [None])[0],"category":(LM.get(y["receiver"]) or [None,None])[1],"egld":eg(y),"fn":y.get("function"),"ts":y["timestamp"]} for y in reversed(o2) if y["timestamp"]>=x["ts"] and eg(y)>0][:8]})
    hop[k]={"legs_ge_1000":len(legs),"rows":rows}
T["unbond_destinations"]=hop
print("[unbond-dest]",json.dumps({k:[(r["egld"],r["label"],[(o["label"],round(o["egld"])) for o in r["onward"]]) for r in v["rows"]] for k,v in hop.items()},default=str)[:1500])

# (16) run #33 rec #5: seller chain as one entity, EGLD routed to Binance.com since the Oct 9 reopening
SELLER={"erd1hl5y4a":"erd1hl5y4ahk2a52rf4znn69a62w8skjputp7h3wxfsyyq3kykj0j2uqt7vqmy",
        "erd1079hvt0":"erd1079hvt0a2tha0jr6gykh5ft7nuvgrlt07c6tkuzm8zkyyc66v72qgt9u6p",
        "erd1hhvfrw":"erd1hhvfrwvqj5jhxqwlac9vftwgnlkv0s9y7xy7xp98vehlq74qee6srkqgdh",
        "erd1rgm4td29":"erd1rgm4td296wxwxnepwets5wnwsea7jy5u4lw4xt2sa535khgsjcdqfag6j4",
        "erd1rcty49":"erd1rcty49rmvv6z80exv2l4pj2cgnnyqkjs639ss2cz0r5nkr8s4rnqfu5v0n"}
SADDR=set(SELLER.values())
sc={}
for k,a in SELLER.items():
    info=get(f"/accounts/{a}");time.sleep(0.3)
    o,eo=pall(a,"sender",BREOPEN)
    vo=[x for x in o if eg(x)>0]
    to_bin=sum(eg(x) for x in vo if x["receiver"]==BIN)
    to_chain=sum(eg(x) for x in vo if x["receiver"] in SADDR)
    hops={}
    for x in vo:
        r_=x["receiver"]
        if r_ in SADDR or r_==BIN: continue
        hops[r_]=hops.get(r_,0)+eg(x)
    sc[k]={"address":a,"balance_egld":int(info.get("balance","0"))/1e18 if isinstance(info,dict) and "balance" in info else None,
           "nonce":info.get("nonce") if isinstance(info,dict) else None,"error":eo,"out_txs":len(vo),"out_egld":sum(eg(x) for x in vo),
           "to_binance_egld":to_bin,"to_chain_egld":to_chain,
           "to_binance_in_window_egld":sum(eg(x) for x in vo if x["receiver"]==BIN and x["timestamp"]>=WIN),
           "other_destinations":dict(sorted(hops.items(),key=lambda kv:-kv[1])[:10])}
# fresh one-shot hops that received from erd1hhvfrw in the window and then paid Binance
newhops=[]
for r_,v in sc["erd1hhvfrw"]["other_destinations"].items():
    if v<1000: continue
    o2=txs(r_,BREOPEN,30,sender=r_); info2=get(f"/accounts/{r_}");time.sleep(0.3)
    newhops.append({"address":r_,"label":(LM.get(r_) or [None])[0],"received_egld":v,"nonce":info2.get("nonce") if isinstance(info2,dict) else None,
                    "to_binance_egld":sum(eg(x) for x in o2 if x["receiver"]==BIN),
                    "onward":[{"to":x["receiver"],"label":(LM.get(x["receiver"]) or [None])[0],"egld":eg(x),"ts":x["timestamp"]} for x in o2 if eg(x)>0][:6]})
T["seller_chain"]={"since_utc":"2026-10-09 08:04","wallets":sc,"other_hops_from_hhvfrw":newhops,
    "total_to_binance_egld":sum(v["to_binance_egld"] for v in sc.values())+sum(h["to_binance_egld"] for h in newhops if h["address"] not in SADDR)}
print("[seller-chain]",{k:(round(v["balance_egld"] or 0),round(v["to_binance_egld"]),round(v["to_binance_in_window_egld"])) for k,v in sc.items()},round(T["seller_chain"]["total_to_binance_egld"]))

# (17) run #33 rec #4: Binance Staking custody since the 320,000 return
CUSTW="erd1rf4hv70arudgzus0ymnnsnc4pml0jkywg2xjvzslg0mz4nn2tg7q7k0t6p"
CSINCE=1792660000   # 2026-10-22 ~09:06 UTC, just before the custody receipt
info=get(f"/accounts/{CUSTW}");time.sleep(0.3)
co,ce=pall(CUSTW,"sender",CSINCE); ci,ce2=pall(CUSTW,"receiver",CSINCE)
T["binance_custody"]={"address":CUSTW,"balance_egld":int(info.get("balance","0"))/1e18 if isinstance(info,dict) and "balance" in info else None,
   "errors":[ce,ce2],
   "out":[{"to":x["receiver"],"label":(LM.get(x["receiver"]) or [None])[0],"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"]} for x in co if eg(x)>0 or x.get("function")][:30],
   "in":[{"from":x["sender"],"label":(LM.get(x["sender"]) or [None])[0],"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"]} for x in ci if eg(x)>0][:30],
   "out_to_hot_egld":sum(eg(x) for x in co if x["receiver"] in (BIN,OLDBIN)),"delegated_egld":sum(eg(x) for x in co if x.get("function") in ("delegate","stake")),
   "out_total_egld":sum(eg(x) for x in co)}
print("[custody]",T["binance_custody"]["balance_egld"],T["binance_custody"]["out_total_egld"],T["binance_custody"]["out_to_hot_egld"],T["binance_custody"]["delegated_egld"])

# (18) run #35 rec #5/#6: KuCoin and MEXC per-day withdrawals; KuCoin withdrawal destinations (one hop)
VENUE={"KuCoin":"erd1ty4pvmjtl3mnsjvnsxgcpedd08fsn83f05tu0v5j23wnfce9p86snlkdyy","MEXC":"erd1ezp86jwmcp4fmmu2mfqz0438py392z5wp6kzuqsjldgd68nwt89qshfs0y"}
PREV_WIN=WIN-7*86400
vd={}
for vn,va in VENUE.items():
    wo,e_o=pall(va,"sender",PREV_WIN); wi,e_i=pall(va,"receiver",PREV_WIN)
    days={}
    for t in wo:
        if eg(t)<1: continue
        d=_dt.datetime.utcfromtimestamp(t["timestamp"]).strftime("%Y-%m-%d"); r=days.setdefault(d,{"wd_n":0,"wd_egld":0.0,"dep_n":0,"dep_egld":0.0})
        r["wd_n"]+=1;r["wd_egld"]+=eg(t)
    for t in wi:
        if eg(t)<1: continue
        d=_dt.datetime.utcfromtimestamp(t["timestamp"]).strftime("%Y-%m-%d"); r=days.setdefault(d,{"wd_n":0,"wd_egld":0.0,"dep_n":0,"dep_egld":0.0})
        r["dep_n"]+=1;r["dep_egld"]+=eg(t)
    info=get(f"/accounts/{va}");time.sleep(0.3)
    vd[vn]={"address":va,"errors":[e_o,e_i],"balance_egld":int(info.get("balance","0"))/1e18 if isinstance(info,dict) and "balance" in info else None,
            "days":dict(sorted(days.items())),"since_utc":_dt.datetime.utcfromtimestamp(PREV_WIN).strftime("%Y-%m-%d %H:%M"),
            "_wd":[t for t in wo if eg(t)>=100]}
# destination class, KuCoin withdrawals >= 100 EGLD across both windows (run #35 + run #36)
def klass2(a):
    m=LM.get(a); cat=m[1] if m else None
    if cat in ("exchange","exchange_router","router","exchange_ops"): return "cex:"+(m[0] or "")
    if a.startswith("erd1qqqqqqqqqqqqqpgq"): return "contract"
    if a.startswith("erd1qqqqqqqqqqqqqqqpqqqqqqqqqqqqqqqqqqqqqqqqqqqqq"): return "staking"
    return None
dest=[]; recv={}
for t in vd["KuCoin"]["_wd"]:
    recv.setdefault(t["receiver"],[]).append(t)
for r_,lst in sorted(recv.items(),key=lambda kv:-sum(eg(x) for x in kv[1]))[:25]:
    k0=klass2(r_); tot=sum(eg(x) for x in lst); first=min(x["timestamp"] for x in lst)
    row={"receiver":r_,"label":(LM.get(r_) or [None])[0],"egld":tot,"n":len(lst),"first_ts":first,"direct_class":k0}
    if not k0:
        o2=txs(r_,first-30,40,sender=r_); info2=get(f"/accounts/{r_}");time.sleep(0.3)
        hops=[{"to":y["receiver"],"label":(LM.get(y["receiver"]) or [None])[0],"class":klass2(y["receiver"]) or ("delegate" if y.get("function") in ("delegate","stake") else "wallet"),"egld":eg(y),"fn":y.get("function"),"ts":y["timestamp"]} for y in reversed(o2) if y["timestamp"]>=first and (eg(y)>0 or y.get("function") in ("delegate","stake"))][:8]
        bal2=int(info2.get("balance","0"))/1e18 if isinstance(info2,dict) and "balance" in info2 else None
        out_egld=sum(h["egld"] for h in hops)
        big=[h for h in hops if h["egld"]>=0.3*tot or h["class"]=="delegate"]
        cls=big[0]["class"] if big else ("held" if bal2 is not None and bal2>=0.7*tot else "split/unresolved")
        row.update({"balance_now":bal2,"onward":hops,"onward_egld":out_egld,"route":cls})
    else:
        row["route"]=k0
    dest.append(row)
def bucket(r):
    x=r["route"]
    if x.startswith("cex:"): return "cex"
    return x
by={}
for r in dest:
    b=bucket(r); by.setdefault(b,{"n":0,"egld":0.0}); by[b]["n"]+=1; by[b]["egld"]+=r["egld"]
for v in vd.values(): v.pop("_wd",None)
T["venue_daily"]=vd
T["kucoin_destinations"]={"since_utc":vd["KuCoin"]["since_utc"],"min_leg_egld":100,"receivers_traced":len(dest),"total_egld":sum(r["egld"] for r in dest),"by_route":by,"rows":dest}
print("[venue-daily]",{k:{d:(v2["wd_n"],round(v2["wd_egld"]),v2["dep_n"],round(v2["dep_egld"])) for d,v2 in v["days"].items()} for k,v in vd.items()})
print("[kucoin-dest]",by)


# (19) run #36 rec #3: rail liveness per tracked exchange wallet
NOW=int(time.time()); lv={}
for a,v in D["exchange_rails"].items():
    row={"label":v["label"]}
    for side,key in (("sender","last_out"),("receiver","last_in")):
        b=get(f"/accounts/{a}/transactions",size=50,order="desc",status="success",**{side:a});time.sleep(0.4)
        hit=next((t for t in b if eg(t)>=1),None) if isinstance(b,list) else None
        row[key+"_ts"]=hit["timestamp"] if hit else None
        row[key+"_egld"]=eg(hit) if hit else None
        row[key+"_scanned"]=len(b) if isinstance(b,list) else None
        row[key+"_oldest_scanned_ts"]=(b[-1]["timestamp"] if isinstance(b,list) and b else None)
    last=max([x for x in (row["last_out_ts"],row["last_in_ts"]) if x] or [0])
    row["silent_hours"]=round((NOW-last)/3600,1) if last else None
    row["silent_gt_48h"]=(row["silent_hours"] is None) or row["silent_hours"]>48
    lv[a]=row
T["rail_liveness"]={"as_of_ts":NOW,"rows":lv}
print("[liveness]",{v["label"]:v["silent_hours"] for v in lv.values()})

# (20) kucoin-whale-holds
KW="erd15ku2r2j6smlwumftumlpw0mfpqxy32wyt4ewxzyhs3ugsjee8stq2xh84e"
info=get(f"/accounts/{KW}");time.sleep(0.3)
ko=txs(KW,WIN-60,100,sender=KW); ki=txs(KW,WIN-60,100,receiver=KW)
def leg(x,k): return {k:x["receiver" if k=="to" else "sender"],"label":(LM.get(x["receiver" if k=="to" else "sender"]) or [None])[0],"cat":(LM.get(x["receiver" if k=="to" else "sender"]) or [None,None])[1],"egld":eg(x),"fn":x.get("function"),"ts":x["timestamp"]}
T["kucoin_whale"]={"address":KW,"balance_egld":int(info.get("balance","0"))/1e18 if isinstance(info,dict) and "balance" in info else None,
   "out":[leg(x,"to") for x in ko if eg(x)>0 or x.get("function")][:40],"in":[leg(x,"from") for x in ki if eg(x)>0][:40],
   "out_total_egld":sum(eg(x) for x in ko),"to_exchange_egld":sum(eg(x) for x in ko if (LM.get(x["receiver"]) or [None,None])[1] in ("exchange","exchange_router","router","exchange_ops")),
   "max_single_to_exchange_egld":max([eg(x) for x in ko if (LM.get(x["receiver"]) or [None,None])[1] in ("exchange","exchange_router","router","exchange_ops")] or [0])}
print("[kucoin-whale]",T["kucoin_whale"]["balance_egld"],T["kucoin_whale"]["out_total_egld"],T["kucoin_whale"]["to_exchange_egld"])

# (21) OTC operator vault <-> Unknown Whale I
VA="erd1drc22z7hz90sqmugmtwu6pe8kyncg67gv7xulcu4mq92ygyxpacq72xywa"
WI=[a for a,m in LM.items() if m[0] and m[0].startswith("Unknown Whale I") and not m[0].startswith("Unknown Whale II")]
VS=1796688000  # 2026-12-08 00:00 UTC
info=get(f"/accounts/{VA}");time.sleep(0.3)
vo,ve=pall(VA,"sender",VS); vi,ve2=pall(VA,"receiver",VS)
vd_={}
for t in vo:
    if eg(t)<=0: continue
    d=_dt.datetime.utcfromtimestamp(t["timestamp"]).strftime("%Y-%m-%d"); r=vd_.setdefault(d,{"out_n":0,"out_egld":0.0,"out_to_whale_i":0.0,"in_n":0,"in_egld":0.0})
    r["out_n"]+=1;r["out_egld"]+=eg(t)
    if t["receiver"] in WI: r["out_to_whale_i"]+=eg(t)
for t in vi:
    if eg(t)<1: continue
    d=_dt.datetime.utcfromtimestamp(t["timestamp"]).strftime("%Y-%m-%d"); r=vd_.setdefault(d,{"out_n":0,"out_egld":0.0,"out_to_whale_i":0.0,"in_n":0,"in_egld":0.0})
    r["in_n"]+=1;r["in_egld"]+=eg(t)
dests={}
for t in vo:
    if eg(t)>0: dests[t["receiver"]]=dests.get(t["receiver"],0)+eg(t)
wi_bal={}
for a in WI:
    i2=get(f"/accounts/{a}");time.sleep(0.3); wi_bal[a]=int(i2.get("balance","0"))/1e18 if isinstance(i2,dict) and "balance" in i2 else None
T["otc_vault"]={"address":VA,"whale_i":WI,"whale_i_balance":wi_bal,"balance_egld":int(info.get("balance","0"))/1e18 if isinstance(info,dict) and "balance" in info else None,"errors":[ve,ve2],
   "days":dict(sorted(vd_.items())),"out_total_egld":sum(eg(t) for t in vo),"in_total_egld":sum(eg(t) for t in vi if eg(t)>=1),
   "out_by_dest":[{"to":k,"label":(LM.get(k) or [None])[0],"egld":v} for k,v in sorted(dests.items(),key=lambda kv:-kv[1])[:10]],
   "in_window_out_egld":sum(eg(t) for t in vo if t["timestamp"]>=WIN),"in_window_in_egld":sum(eg(t) for t in vi if t["timestamp"]>=WIN and eg(t)>=1)}
print("[vault]",T["otc_vault"]["balance_egld"],T["otc_vault"]["days"])

# (22) Hatom borrow -> swap/stake -> supply join (EGLD money market borrowers in the window)
bor=[t for t in calls if (t.get("function") or "")=="borrow"]
bw={}
for t in bor: bw.setdefault(t["sender"],[]).append(t)
SWAPF=("swap","aggregate","composeTasks","multiPairSwap","xo","trade")
SUPF=("mint","mintAndEnterMarket","enterMarkets","supply","addCollateral")
STKF=("delegate","stake")
joins=[]
for s_,lst in sorted(bw.items(),key=lambda kv:-len(kv[1]))[:25]:
    allt=[];frm=0
    while frm<300:
        b=get(f"/accounts/{s_}/transactions",size=50,**{"from":frm},after=WIN,order="asc",status="success",sender=s_);time.sleep(0.4)
        if not isinstance(b,list): break
        allt+=b
        if len(b)<50: break
        frm+=50
    for bt in lst:
        nxt=[x for x in allt if bt["timestamp"]<x["timestamp"]<=bt["timestamp"]+1800]
        fns=[(x.get("function") or "transfer") for x in nxt]
        def has(keys): return any(any(k.lower() in f.lower() for k in keys) for f in fns)
        sw,su,stk=has(SWAPF),has(SUPF),has(STKF)
        xfer=[{"to":x["receiver"],"label":(LM.get(x["receiver"]) or [None])[0],"cat":(LM.get(x["receiver"]) or [None,None])[1],"egld":eg(x)} for x in nxt if eg(x)>=1 and not x.get("function")]
        pattern="loop" if (su and (sw or stk)) else "swap_only" if sw else "resupply_only" if su else "stake_only" if stk else "transfer_out" if xfer else "none_in_30m"
        joins.append({"borrower":s_,"ts":bt["timestamp"],"hash":bt["txHash"],"next_fns_30m":fns[:10],"pattern":pattern,"transfers":xfer[:4]})
# run #37 rec #4: decode the EGLD each borrow paid out, from the transaction's smart-contract results
for j in joins:
    tx=get(f"/transactions/{j['hash']}");time.sleep(0.35)
    amt=None
    if isinstance(tx,dict):
        res=tx.get("results") or []
        amt=sum(int(r.get("value","0") or 0) for r in res if r.get("receiver")==j["borrower"])/1e18
        if not amt:
            for op in tx.get("operations") or []:
                if op.get("receiver")==j["borrower"] and op.get("type")=="egld" and op.get("value"): amt=(amt or 0)+int(op["value"])/1e18
    j["borrowed_egld"]=amt
pc_=_C(j["pattern"] for j in joins)
T["hatom_borrow_join"]={"window_start_ts":WIN,"borrow_calls":len(bor),"borrowers":len(bw),"borrowers_traced":min(len(bw),25),"joined_calls":len(joins),
   "by_pattern":dict(pc_),"borrowed_egld_total":sum(j.get("borrowed_egld") or 0 for j in joins),
   "borrowed_egld_by_pattern":{p:sum(j.get("borrowed_egld") or 0 for j in joins if j["pattern"]==p) for p in pc_},"loop_borrowers":len({j["borrower"] for j in joins if j["pattern"]=="loop"}),"rows":joins[:80]}
print("[hatom-join]",dict(pc_),len(bw))
# run #38 rec #3: size repayments the same way as borrows. repayBorrow pays EGLD in the call value;
# when the value is 0 (WEGLD/ESDT payment or relayed), fall back to the tx's action transfers / operations.
rep=[t for t in calls if "repay" in (t.get("function") or "").lower()]
rrows=[]
for t in rep:
    amt=eg(t)
    if not amt:
        tx=get(f"/transactions/{t['txHash']}");time.sleep(0.35)
        if isinstance(tx,dict):
            for tr in ((tx.get("action") or {}).get("arguments") or {}).get("transfers") or []:
                if (tr.get("token") or tr.get("identifier") or "").startswith(("WEGLD","EGLD")):
                    amt+=int(tr.get("value","0"))/10**int(tr.get("decimals",18))
            if not amt:
                for op in tx.get("operations") or []:
                    if op.get("sender")==t["sender"] and op.get("receiver")==MMK and (op.get("identifier") or "").startswith(("WEGLD","EGLD")) and op.get("value"):
                        amt+=int(op["value"])/10**int(op.get("decimals",18))
    rrows.append({"repayer":t["sender"],"ts":t["timestamp"],"hash":t["txHash"],"repaid_egld":amt,"fn":t.get("function")})
loopers={j["borrower"] for j in joins if j["pattern"]=="loop"}
T["hatom_repay"]={"window_start_ts":WIN,"repay_calls":len(rep),"repayers":len({r["repayer"] for r in rrows}),
   "repaid_egld_total":sum(r["repaid_egld"] for r in rrows),
   "repaid_by_loop_borrowers_egld":sum(r["repaid_egld"] for r in rrows if r["repayer"] in loopers),
   "net_borrow_minus_repay_egld":T["hatom_borrow_join"]["borrowed_egld_total"]-sum(r["repaid_egld"] for r in rrows),
   "note":"borrowed total covers the 25 most active borrowers; repay total covers every repay call",
   "top":sorted(rrows,key=lambda r:-r["repaid_egld"])[:15]}
# run #40 rec #3: per-wallet repay table joined to the run #38 loop borrowers (Nov 16-23 window)
try:
    _r38=json.load(open(f"{REPO}/data/collected/2026-11-23.json"))["run38_traces"]["hatom_borrow_join"]["rows"]
except Exception: _r38=[]
_b38={}
for _j in _r38:
    if _j.get("pattern")=="loop": _b38[_j["borrower"]]=_b38.get(_j["borrower"],0)+(_j.get("borrowed_egld") or 0)
_rw={}
for _r in rrows: _rw[_r["repayer"]]=_rw.get(_r["repayer"],0)+_r["repaid_egld"]
_prior={}
for _k in ("2026-12-07",):
    try:
        for _r in json.load(open(f"{REPO}/data/collected/{_k}.json"))["run40_traces"]["hatom_repay"]["top"]: _prior[_r["repayer"]]=_prior.get(_r["repayer"],0)+_r["repaid_egld"]
    except Exception: pass
T["hatom_repay"]["by_wallet"]=[{"wallet":w,"label":(LM.get(w) or [None])[0],"repaid_egld_window":_rw.get(w,0.0),"repaid_egld_run40_top15":_prior.get(w,0.0),
    "looped_egld_nov16_23":_b38.get(w,0.0)} for w in sorted(set(_rw)|set(_b38),key=lambda w:-(_rw.get(w,0)+_b38.get(w,0)))[:25]]
print("[hatom-repay]",{k:v for k,v in T["hatom_repay"].items() if k!="top"})

D2=json.load(open(SNAP));D2["run41_traces"]=T
json.dump(D2,open(SNAP,"w"))
print(json.dumps(T,indent=1,default=str)[:9000])
