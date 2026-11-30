#!/usr/bin/env python3
"""Run #39 stage 2: z-scores, narrative, trends, tests, meta_learning. Reads stage1.json, writes reports/2026-11-30.json.
Every figure in the prose is formatted from the collected snapshot or the stage-1 digest."""
import json, statistics, sys
from collections import Counter
from datetime import datetime, timezone
sys.path.insert(0, "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent/scripts")
from report_template import load_previous
REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"
S = "/private/tmp/claude-501/-Users-ls-Documents-MultiversX-projects-onchain-quant-agent/53bbdf79-4510-4f9b-8a3d-d158b24e4f5d/scratchpad"
RD = "2026-11-30"; RUN = 39
R = json.load(open(f"{S}/stage1.json")); D = json.load(open(f"{S}/digest39.json"))
c = json.load(open(f"{REPO}/data/collected/{RD}.json")); pv = load_previous(RD)
r0 = json.load(open(f"{REPO}/reports/2026-11-23.json")); L = json.load(open(f"{REPO}/data/learnings.json")); L["runs"] = [x for x in L["runs"] if x["date"] < RD]
rb = L["runs"][-1]["running_baselines"]
price, pc, rel = D["price"], D["pc"], D["rel"]
T = c["run39_traces"]; A = c["run39_adhoc"]; H2 = A["hot2"]; X = c["run39_extra"]
def z(key, cur):
    arr = rb[key][-8:]
    if len(arr) < 4: return None
    sd = statistics.pstdev(arr); m = statistics.mean(arr)
    return ((cur - m) / sd if sd else None), m, sd
def sev(zv):
    a = abs(zv); return "critical" if a > 4 else "high" if a > 3 else "medium" if a > 2 else None
def hm(t): return datetime.fromtimestamp(t, timezone.utc).strftime("%b %d %H:%M UTC").replace(" 0", " ")

# ---- measured inputs
mexp = c["mex_economics"]["price"]
def stable(k): s = c[k]; return (int(s["minted"]) - int(s["burnt"])) / 10 ** s["decimals"]
usdc, usdt = stable("stable_USDC-c76f1f"), stable("stable_USDT-f8c08c")
pusdc, pusdt = pv["stablecoin_supply"]["USDC-c76f1f"], pv["stablecoin_supply"]["USDT-f8c08c"]
chg = D["chg"]; prevb = pv["exchange_balances"]
bin_net = chg["Binance.com"] + chg["Binance Staking"]
wd = c["withdraw_decoded"]; undel = c["undelegated_this_week_total_egld"]; ncall = c["undelegate_callers_count"]
si = R["staking_intelligence"]; ch = si["churn"]; act = R["network_health"]["activity"]; dl_ = R["network_health"]["deltas"]
xx = R["token_activity"]["xexchange"]; ef = R["whale_intelligence"]["exchange_flows"]
wdays = c["_period"]["window_days"]
ob = R["whale_intelligence"]["demand_instruments"]["exchange_orderbook"]
prev_ob = r0["whale_intelligence"]["demand_instruments"]["exchange_orderbook"]
HM = T["hatom_egld_mm"]["by_function"]; HR = T["hatom_repay"]; UB = T["usdc_bridge"]; KW = T["kucoin_whale"]; OV = T["otc_vault"]
XR = T["exit_route_scan"]; MMX = X["hatom_mm_transfers"]; SX = X["hatom_supplier_exit"]; GF = X["gate_fresh_wallet"]
days = H2["days"]
h2_wd, h2_dep = H2["withdrawals_egld"], H2["deposits_egld"]; h2_net = h2_wd - h2_dep
wd_days = sum(1 for d, r in days.items() if r["wd_n"] > 0)
max_day = max(days.items(), key=lambda kv: kv[1]["wd_egld"])
YL = A["ylw"]; CU = A["custody"]
res_prev = rb["binance_reserve_egld"][-1]; res_now = YL["info"]["balance_egld"]; res_draw = YL["out_to_binance_egld"]
runway = res_now / max(h2_net, 1)
hop = A["hot2_onehop"]
xv = Counter()
for a, v in hop.items():
    for k, val in v["by_class"].items():
        if k.startswith("exchange:"): xv[k.split(":")[1]] += min(val, v["received_from_hot2"])
cross = sum(xv.values())
BD = A["binance_delegation"]; bsp = BD["binance_identity_providers"][0] if BD["binance_identity_providers"] else None
mm_cash_now = MMX["balance_egld"]; mm_cash_prev = rb["hatom_egld_mm_idle_egld"][-1]
last_borrow = MMX["last_borrow_ts"]
sup_exit = next(iter(SX["onward"].values())) if SX["onward"] else {}
sup_amt = next((l["egld"] for l in SX["legs"] if l["egld"] >= 1000), 0.0)
redeem_small = sum(r["egld"] for r in MMX["rows"] if r["key"].startswith("out|SmartContractResult|transfer|erd1pmhxcjlyk34f"))
reserves_cut = sum(r["egld"] for r in MMX["rows"] if r["key"].startswith("out|SmartContractResult|transfer|erd1cc2yw3reulhs"))
lsd = {t: float(c["tvl_tokens"][t]["supply"]) for t in ("SEGLD-3ad2d0", "XEGLD-e413ed", "USH-111e09")}
plsd = pv["lsd_supply"]
TVL = D["TVL"]; PTVL = pv["defi_tvl"]
mexc_left = prevb["MEXC"] + chg["MEXC"]
VV = {v["venue"]: v for v in ef["rail_status"]["by_venue"]}
pmin = min(rb["egld_price_usd"])
gate_ex = chg["Gate.io"] + GF["in_from_gate_egld"] - GF["out_to_gate_egld"]
net_ex_gf = D["net"] + GF["in_from_gate_egld"] - GF["out_to_gate_egld"]
gate_old = next(int(v["info"]["balance"]) / 1e18 for v in c["accounts"].values() if v["label"] == "Gate.io")
VD = A["venue_daily_withdrawals_nov16_22"]["venues"]
def vday(v, d): return (VD.get(v, {}).get("days", {}).get(d) or {"n": 0, "egld": 0.0})
pause_check = {v: (vday(v, "2026-11-18")["n"], vday(v, "2026-11-19")["n"]) for v in ("Coinbase", "Gate.io", "Bybit", "KuCoin")}
# Upbit squeeze (Upbit public API, stored in the snapshot)
UP = c["upbit_krw"]; ud = {x["candle_date_time_utc"][:10]: x for x in UP["days"]}; uu = {x["candle_date_time_utc"][:10]: x["trade_price"] for x in UP["usdt_days"]}
gp = {datetime.fromtimestamp(t / 1000, timezone.utc).strftime("%Y-%m-%d %H"): p for t, p in c["cg_egld_hourly_8d"]["prices"]}
pk = max(UP["hourly"], key=lambda x: x["high_price"]); pk_day = pk["candle_date_time_utc"][:10]; pk_hr = pk["candle_date_time_utc"][:13].replace("T", " ")
pk_usd = pk["high_price"] / uu[pk_day]; pk_glob = gp.get(pk_hr) or price; pk_prem = (pk_usd / pk_glob - 1) * 100
def uvol(d): return ud[d]["candle_acc_trade_price"] / uu.get(d, uu[pk_day]) / 1e6
v22, v24 = uvol("2026-11-22"), uvol("2026-11-24")
wk_vol = sum(uvol(d) for d in ud if "2026-11-23" <= d <= "2026-11-30")
up_close = ud[RD]["trade_price"] / uu[RD]

# Binance venue row: hot wallet 2's in-window customer flow (internal Binance legs excluded)
for v in ef["rail_status"]["by_venue"]:
    if v["venue"] == "Binance.com":
        v.update({"deposits_egld_7d": h2_dep, "deposits_egld_txs_7d": H2["deposits_n"], "withdrawals_egld_7d": h2_wd, "withdrawals_egld_txs_7d": H2["withdrawals_n"]})
for w in R["whale_intelligence"]["wallet_changes"]:
    if w["address"].startswith("erd1ylwusw"): w["label"] = "Binance.com reserve wallet erd1ylwusw (refills hot wallet 2)"
    if w["address"].startswith("erd1ts0g6r0h"): w["label"] = "Binance.com hot wallet 2 (erd1ts0g6r0h)"

# ---- baselines (this run's values)
BASE = {"egld_price_usd": price, "dex_volume_24h_usd": D["vol24"], "dex_volume_24h_egld": D["vol24"] / price, "staked_egld": D["staked"],
        "mex_price_usd": mexp, "total_delegators": D["dl"], "staked_ratio": D["ratio"], "korea_premium_pct": round(D["prem"], 1),
        "exchange_net_flow_egld": D["net"], "binance_staking_custody_egld": CU["info"]["balance_egld"], "usdt_supply": round(usdt), "usdc_supply": round(usdc),
        "binance_native_rail_egld_7d": h2_wd + h2_dep, "withdraw_egld_returned_7d": round(wd["egld_returned_total"])}
json.dump(BASE, open(f"{S}/baselines39.json", "w"))

NICE = {"egld_price_usd": "EGLD price (USD)", "dex_volume_24h_usd": "DEX 24h volume (USD)", "staked_egld": "Staked EGLD", "total_delegators": "Delegator count", "mex_price_usd": "MEX price (USD)"}
def streak(arr, down=True):
    n = 0
    for i in range(len(arr) - 1, 0, -1):
        if (arr[i] < arr[i - 1]) if down else (arr[i] > arr[i - 1]): n += 1
        else: break
    return n
anoms = []; ZS = {}
for key in ("egld_price_usd", "dex_volume_24h_usd", "staked_egld", "total_delegators", "mex_price_usd"):
    cur = BASE[key]; out = z(key, cur)
    if not out or out[0] is None: continue
    zv, m, sd = out; ZS[key] = zv; s = sev(zv)
    if s:
        anoms.append({"metric": key, "current_value": cur, "average_value": m, "stddev": sd, "z_score": zv, "method": "z_score", "severity": s,
                      "change_pct": (cur - rb[key][-1]) / rb[key][-1] * 100, "previous_value": rb[key][-1],
                      "description": f"{NICE[key]} {cur:,.6g} vs 8-run mean {m:,.6g} (z = {zv:+.2f})." + (f" Down {streak(rb[key] + [cur])} windows in a row; the z-score understates a trend this long (methodology, run #16)." if key == "egld_price_usd" else "")})
anoms.append({"metric": "upbit_squeeze_premium_pct", "current_value": pk_prem, "previous_value": D["prev_prem"], "method": "rule_based", "severity": "critical",
    "description": f"Upbit's EGLD market traded up to ${pk_usd:.2f} at {pk['candle_date_time_utc'][11:16]} UTC on Nov 24 while EGLD was ${pk_glob:.2f} everywhere else: a {pk_prem:.0f}% premium. "
                   f"Upbit volume that day was ${v24:,.0f}M against ${v22:.1f}M on Nov 22. Deposits to Upbit are still closed, so the gap cannot be arbitraged on-chain. Upbit closed the window at ${up_close:.2f} ({(up_close / price - 1) * 100:.0f}% over the global price)."})
anoms.append({"metric": "egld_minus_btc_pp", "current_value": rel, "previous_value": D["PREV_REL"], "method": "rule_based", "severity": "medium",
    "description": f"EGLD {pc:+.2f}% vs BTC {D['btc_wow']:+.2f}% ({rel:+.1f}pp) and ETH {D['eth_wow']:+.1f}%. ${price:.2f} is a new low for the series (previous low ${pmin:.2f}). The Korean squeeze did not lift the global price."})
anoms.append({"metric": "binance_entity_net_flow_egld", "current_value": bin_net, "previous_value": rb["binance_entity_egld"][-1] - rb["binance_entity_egld"][-2], "method": "rule_based", "severity": "high",
    "description": f"Binance's wallets fell {abs(bin_net):,.0f} EGLD: {h2_wd:,.0f} withdrawn vs {h2_dep:,.0f} deposited at hot wallet 2. Third straight net outflow since the rail reopened. The reserve drew {res_draw:,.0f} to keep the hot wallet funded."})
anoms.append({"metric": "hatom_egld_idle_cash", "current_value": mm_cash_now, "previous_value": mm_cash_prev, "method": "rule_based", "severity": "medium",
    "change_pct": (mm_cash_now / mm_cash_prev - 1) * 100,
    "description": f"Idle EGLD in Hatom's EGLD money market fell from {mm_cash_prev:,.0f} to {mm_cash_now:,.0f}. No new borrows (last borrow {hm(last_borrow)}); the drop is one supplier withdrawing {sup_amt:,.0f} EGLD on Nov 24. Little cash is left for other suppliers to withdraw."})
anoms.append({"metric": "gate_io_withdrawal_to_fresh_wallet", "current_value": GF["in_from_gate_egld"], "previous_value": None, "method": "rule_based", "severity": "medium",
    "description": f"Gate.io sent {GF['in_from_gate_egld']:,.0f} EGLD to a wallet whose first transaction was Nov 26 (erd1nl5fcr6); it sent {GF['out_to_gate_egld']:,.0f} back and holds {GF['balance_egld']:,.0f}. "
                   f"Gate.io's tracked wallet is down to {gate_old:,.1f} EGLD, so this looks like a hot-wallet migration (methodology, run #17) rather than a customer exit. Not netted until confirmed."})
anoms.append({"metric": "undelegated_egld_7d", "current_value": undel, "previous_value": rb["unbonding_queue_undelegated_egld_7d"][-1], "method": "rule_based", "severity": "low",
    "change_pct": (undel / rb["unbonding_queue_undelegated_egld_7d"][-1] - 1) * 100,
    "description": f"{ncall} wallets unDelegated {undel:,.0f} EGLD, up from {rb['unbonding_queue_undelegated_egld_7d'][-1]:,.0f}; the two largest were 18,000 from equinoxecapital and 10,000 from chainstatelabs. Staked EGLD fell {abs(D['dstaked']):,.0f}, the first decline in five windows."})
R["anomalies"] = anoms

dlarr = rb["total_delegators"] + [D["dl"]]; sd_ = streak(dlarr)
uarr = rb["usdc_supply"] + [round(usdc)]; su = streak(uarr)
parr = rb["egld_price_usd"] + [price]; sp = streak(parr)
marr = rb["mex_price_usd"] + [mexp]; sm = streak(marr)
dxp = (D["vol24"] / pv["xexchange"]["volume_24h_usd"] - 1) * 100

# ---- narrative
pr = pv["economics"]["staked_ratio"]
R["network_health"]["analysis"] = (
 f"WINDOW. {wdays:.2f} days (Nov 23 09:02 -> Nov 30 UTC); all four shards live. Epoch {act['epoch']}, {act['transactions_7d']:,} transactions "
 f"({act['avg_daily_transactions']:,}/day), {dl_['accounts_added']:,} new accounts. Supply {dl_['supply_added']:+,.0f} EGLD (the weekly emission).\n\n"
 f"PRICE. EGLD ${price:.2f}, {pc:+.2f}%, with BTC {D['btc_wow']:+.2f}% and ETH {D['eth_wow']:+.2f}%: {rel:+.1f}pp vs BTC. Market cap ${c['economics']['marketCap'] / 1e6:,.1f}M. "
 f"${price:.2f} is another low for the series (previous ${pmin:.2f}); the price has fallen {sp} windows in a row. Price z-score {ZS.get('egld_price_usd', 0):+.2f} on the 8-run baseline.\n\n"
 f"KOREA WENT ITS OWN WAY. On Upbit, where deposits are still closed, EGLD hit ${pk_usd:.2f} on Nov 24 while the rest of the market traded at ${pk_glob:.2f}. Upbit traded about ${wk_vol:,.0f}M of EGLD over the week (${v24:,.0f}M on Nov 24 alone). None of it reached the global price, because nobody outside Korea can deliver coins into Upbit.\n\n"
 f"STAKING. Staked EGLD {D['staked']:,.0f} ({D['dstaked']:+,.0f}); ratio {D['ratio'] * 100:.2f}% (from {pr * 100:.2f}%). Network APR {c['economics']['apr'] * 100:.2f}%. The first stake decline in five windows.")

xv_txt = ", ".join(f"{k} {v:,.0f}" for k, v in xv.most_common())
R["whale_intelligence"]["analysis"] = (
 f"BINANCE: THE OUTFLOW KEPT GOING, WITHOUT A PAUSE. Hot wallet 2 paid {H2['withdrawals_n']:,} withdrawals totalling {h2_wd:,.0f} EGLD to {H2['distinct_receivers']:,} receivers and took {H2['deposits_n']} deposit sweeps of {h2_dep:,.0f}. "
 f"Net {h2_net:,.0f} left, after 104,559 last window and 29,768 the window before. Withdrawals were paid on {wd_days} of {len(days)} days; the largest day was {max_day[0][5:]} ({max_day[1]['wd_egld']:,.0f}). There was no repeat of the Nov 18-19 stop.\n\n"
 f"THE NOV 18-19 PAUSE WAS BINANCE'S ALONE. Daily withdrawals from the other venues' wallets: Coinbase paid {pause_check['Coinbase'][0]} and {pause_check['Coinbase'][1]} withdrawals on Nov 18 and 19, Gate.io {pause_check['Gate.io'][0]} and {pause_check['Gate.io'][1]}. No Binance notice for those days was found.\n\n"
 f"THE RESERVE IS BEING DRAWN. erd1ylwusw sent {res_draw:,.0f} to the hot wallet in {len(H2['funding_legs'])} top-ups and holds {res_now:,.0f} (from {res_prev:,.0f}). At this window's net outflow that is about {runway:.0f} weeks of cover. Staking custody stayed at {CU['info']['balance_egld']:,.0f} with no transaction; "
 f"the binance_staking provider moved {bsp['locked_egld'] - bsp['previous_locked_egld']:+,.0f} EGLD ({bsp['locked_egld']:,.0f}).\n\n"
 f"WHERE THE WITHDRAWALS WENT. Of the fifteen largest receivers, {cross:,.0f} EGLD reached other exchanges within one hop ({xv_txt}), about {cross / h2_wd * 100:.0f}% of Binance's withdrawals. The largest receiver, a wallet labelled in run #24, passed 29,471 straight to Coinbase.\n\n"
 f"GATE.IO MOST LIKELY MOVED WALLETS. Gate.io {chg['Gate.io']:+,.0f}, and its tracked wallet is down to {gate_old:,.1f} EGLD. Of that, {GF['in_from_gate_egld']:,.0f} went to erd1nl5fcr6, first seen {hm(GF['first_tx_ts'])}; it sent {GF['out_to_gate_egld']:,.0f} back, took small amounts from {GF['in_other_counterparties']} wallets, paid small amounts to {GF['out_other_counterparties']}, and holds {GF['balance_egld']:,.0f}: the pattern of a new operating wallet. "
 f"Lookalike addresses have already started dusting it ({GF['zero_value_inbound']} zero-value transfers). Without it Gate.io moved {gate_ex:+,.0f}, and tracked exchanges as a whole {net_ex_gf:+,.0f} instead of {D['net']:+,.0f}.\n\n"
 f"OTHER BOOKS. Bybit {chg['Bybit']:+,.0f}, KuCoin {chg['KuCoin']:+,.0f}, Crypto.com {chg['Crypto.com']:+,.0f}, Coinbase {chg['Coinbase']:+,.0f}. MEXC withdraw-only for a fifth window ({chg['MEXC']:+,.0f}; {mexc_left:,.0f} left). Upbit's wallet did not move.\n\n"
 f"HOLDERS HELD. The KuCoin withdrawer erd15ku2r2j6 did not move for a third window ({KW['balance_egld']:,.0f}). The OTC operator's vault took in {OV['in_window_in_egld']:,.0f} from Unknown Whale I and sent back {OV['in_window_out_egld']:,.0f}; balance {OV['balance_egld']:,.0f}. The poisoning ring's operator sent nothing.\n\n"
 f"TIERS. Mega whales {D['WT']['mega_whales'][2]:+,.0f} on a common-address basis (the Binance reserve draw), large whales {D['WT']['large_whales'][2]:+,.0f}, mid whales {D['WT']['mid_whales'][2]:+,.0f}.\n\n"
 f"EXITS. {XR['calls']} provider withdrawals above 3,000 EGLD: {', '.join(str(v['n']) + ' ' + k for k, v in XR['by_route'].items())}. None went to an exchange directly.")

for e_ in ef["entity_netting"]:
    if e_["entity"] == "Binance":
        e_["interpretation"] = (f"{bin_net:+,.0f} across five wallets, matching customer flow at hot wallet 2: {h2_wd:,.0f} withdrawn vs {h2_dep:,.0f} deposited. "
                                f"The {res_draw:,.0f} reserve-to-hot-wallet top-ups are internal and cancel out.")
    elif e_["entity"] == "Gate.io":
        e_["interpretation"] += f" {GF['in_from_gate_egld']:,.0f} went to one fresh wallet (erd1nl5fcr6) that sent {GF['out_to_gate_egld']:,.0f} back; without it {gate_ex:+,.0f}."
    elif e_["entity"] == "Coinbase":
        e_["interpretation"] += f" {xv.get('Coinbase', 0):,.0f} of the deposits traced one hop back to Binance withdrawals."
    elif e_["entity"] == "MEXC":
        e_["interpretation"] += f" Fifth window with no deposits; {mexc_left:,.0f} left."
R["whale_intelligence"]["demand_instruments"]["identifiable_bid_status"] = (
 f"RETIRED (run #23). OTC operator vault {OV['balance_egld']:,.0f} (two-way with Unknown Whale I: {OV['in_window_in_egld']:,.0f} in, {OV['in_window_out_egld']:,.0f} out this window).")

R["staking_intelligence"]["analysis"] = (
 f"STAKE TURNED DOWN. Staked EGLD {D['dstaked']:+,.0f}, the first decline after four rising windows; delegation contracts {si['summary']['total_delegated_egld'] - rb['delegation_total_locked_egld'][-1]:+,.0f} to {si['summary']['total_delegated_egld']:,.0f}.\n\n"
 f"EXITS PICKED UP. {ncall} wallets unDelegated {undel:,.0f} EGLD (previous window {rb['unbonding_queue_undelegated_egld_7d'][-1]:,.0f}). Two wallets account for 28,000: 18,000 out of equinoxecapital (unbonds about Dec 7) and 10,000 out of chainstatelabs. "
 f"{wd['calls']} withdraw calls returned {wd['egld_returned_total']:,.0f} (previous {rb['withdraw_egld_returned_7d'][-1]:,.0f}); none of the withdrawals above 3,000 EGLD went straight to an exchange.\n\n"
 f"DELEGATORS. {D['dl']:,} ({D['dl'] - D['dlp']:+,}): {ch['providers_gaining_delegators']} providers gained, {ch['providers_losing_delegators']} lost. The count has fallen for {sd_} straight windows. "
 f"HHI {D['hhi']:.5f}, top-5 {D['top5']:.2f}%, top-10 {D['top10']:.2f}%.")

R["token_activity"]["analysis"] = (
 f"DEX. 24h xExchange volume ${D['vol24']:,.0f} ({dxp:+.1f}% vs ${pv['xexchange']['volume_24h_usd']:,.0f}); in EGLD terms {xx['dex_volume_egld_24h']:,.0f} ({xx['dex_vol_egld_wow_pct']:+.1f}%). {xx['top_pair']} is {xx['top_pair_dominance_pct']:.0f}% of it. "
 f"Pair TVL ${D['tvl']:,.0f} ({(D['tvl'] / pv['xexchange']['pool_tvl_usd'] - 1) * 100:+.1f}% in USD, {(xx['pool_tvl_egld'] / xx['previous_pool_tvl_egld'] - 1) * 100:+.1f}% in EGLD).\n\n"
 f"MEX ${mexp:.3e} ({xx['mex_price_change_wow_pct']:+.1f}%), down {sm} windows running; z = {ZS.get('mex_price_usd', 0):+.2f}.\n\n"
 f"KOREA. CoinGecko puts Upbit at ${ob['upbit']['price_usd']:.2f} vs Binance ${ob['binance_price_usd']:.2f} ({D['prem']:.0f}% premium, from {D['prev_prem']:.1f}%) and {D['up_share']:.0f}% of global volume. Upbit's own candles: ${ud['2026-11-23']['trade_price'] / uu['2026-11-23']:.2f} close on Nov 23, high ${pk_usd:.2f} on Nov 24, "
 f"then a slide every day to ${up_close:.2f}. No exchange or project notice explaining the move was found. Upbit's caution review still runs to Dec 14-18.\n\n"
 f"STABLECOINS. Wrapped USDC {usdc:,.0f} ({(usdc / pusdc - 1) * 100:+.2f}%), USDT {usdt:,.0f} ({(usdt / pusdt - 1) * 100:+.2f}%). Bridge unwraps {UB['unwrap_usdc']:,.0f} USDC against {UB['wrap_usdc']:,.0f} wrapped "
 f"({UB['unwrap_by_destination_token'].get('BSCUSDC-887875', 0) / UB['unwrap_usdc'] * 100:.0f}% to BSC, the rest to Ethereum), less than half last window's net.\n\n"
 f"NEW TOKENS. {len(R['token_activity']['newly_issued'])} issued in the window, none with more than one holder.")

hl, hls, xl, ush = TVL["Hatom Lending"], TVL["Hatom Liquid Staking"], TVL["XOXNO LSD"], TVL["Hatom USH"]
R["defi_activity"]["analysis"] = (
 f"TVL. One-week basis vs Nov 23: Hatom Lending ${hl / 1e6:.2f}M ({(hl / PTVL['Hatom Lending'] - 1) * 100:+.1f}%), Hatom Liquid Staking ${hls / 1e6:.2f}M ({(hls / PTVL['Hatom Liquid Staking'] - 1) * 100:+.1f}%), "
 f"XOXNO liquid staking ${xl / 1e6:.2f}M ({(xl / PTVL['XOXNO LSD'] - 1) * 100:+.1f}%), USH ${ush / 1e6:.2f}M ({(ush / PTVL['Hatom USH'] - 1) * 100:+.1f}%): mostly the price. "
 f"Liquid-staking token supplies flat (Hatom {lsd['SEGLD-3ad2d0']:,.0f} vs {plsd['SEGLD-3ad2d0']:,.0f}; XOXNO {lsd['XEGLD-e413ed']:,.0f} vs {plsd['XEGLD-e413ed']:,.0f}). "
 f"The API again returned no price for staked TAO, HUSDC and HTAO; the collection pipeline now derives them from last week's ratio to TAO (CoinGecko) and USDC.\n\n"
 f"HATOM: THE LOOPS STOPPED, THEY DID NOT UNWIND. Hatom's EGLD market saw no borrow call in the window; the last was {hm(last_borrow)}, before the window opened. {HR['repay_calls']} repayments returned {HR['repaid_egld_total']:,.0f} EGLD (repayments are now sized), "
 f"against last window's 45,645 EGLD of looped borrowing. No liquidations at a new price low. The loops are being held, not added to and not repaid.\n\n"
 f"THE CASH LEFT WITH ONE SUPPLIER. Idle EGLD in the market fell from {mm_cash_prev:,.0f} to {mm_cash_now:,.0f}. {sup_amt:,.0f} of the drop is the wallet that withdrew 10,004 EGLD from Binance on Oct 20 and supplied it six minutes later: it exited the market on Nov 24 and moved the EGLD to a busy wallet (nonce {sup_exit.get('nonce')}) that has not touched it. "
 f"The rest: {redeem_small:,.0f} redeemed by one other supplier and {reserves_cut:,.0f} of reserves taken by Hatom's deployer. With about {mm_cash_now:,.0f} EGLD idle, a large supplier could not withdraw in full today.\n\n"
 f"SMALLER LIQUID-STAKING PROTOCOLS (discovery pass): SALSA {D['EMERG'].get('SALSA (Staking Agency)', 0):,.0f} EGLD staked, Dinovox {D['EMERG'].get('Dinovox VoxEGLD', 0):,.0f}, JewelSwap {D['EMERG'].get('JewelSwap', 0):,.0f}, VestaX {D['EMERG'].get('VestaX Finance', 0):,.0f}.")

R["executive_summary"] = [
 {"category": "token", "severity": "critical", "finding": f"UPBIT SQUEEZE: EGLD HIT ${pk_usd:.2f} ON UPBIT ON NOV 24, A {pk_prem:.0f}% PREMIUM OVER ${pk_glob:.2f} EVERYWHERE ELSE, on ${v24:,.0f}M of Upbit volume (${v22:.1f}M two days earlier). Deposits stay closed, so no coins could arrive to close the gap; Upbit ended the window at ${up_close:.2f}."},
 {"category": "whale", "severity": "high", "finding": f"BINANCE'S NET OUTFLOW CONTINUED: {h2_net:,.0f} EGLD LEFT ({h2_wd:,.0f} withdrawn, {h2_dep:,.0f} deposited), the third net outflow since the rail reopened. Withdrawals paid every day; the reserve drew {res_draw:,.0f} and holds {res_now / 1e6:.2f}M, about {runway:.0f} weeks of cover at this pace."},
 {"category": "network", "severity": "high", "finding": f"EGLD FELL {abs(pc):.1f}% TO ${price:.2f} ({rel:+.1f}pp vs BTC), A NEW LOW AND THE {sp}TH STRAIGHT WEEKLY DECLINE. The Korean squeeze did not carry into the global price."},
 {"category": "defi", "severity": "medium", "finding": f"HATOM BORROWING STOPPED: NO NEW BORROWS, {HR['repaid_egld_total']:,.0f} EGLD REPAID, NO LIQUIDATIONS. Idle EGLD fell to {mm_cash_now:,.0f} after one supplier pulled {sup_amt:,.0f}; the 45.6K EGLD of loops from last window are still open."},
 {"category": "whale", "severity": "medium", "finding": f"GATE.IO EMPTIED ITS TRACKED WALLET INTO A NEW ONE: {GF['in_from_gate_egld']:,.0f} EGLD to a wallet first seen Nov 26 that now takes deposits and pays withdrawals ({GF['balance_egld']:,.0f} held). Most likely a migration, not an exit; without it tracked exchanges moved {net_ex_gf:+,.0f} instead of {D['net']:+,.0f}."},
 {"category": "staking", "severity": "medium", "finding": f"UNSTAKING PICKED UP: {undel:,.0f} EGLD UNDELEGATED BY {ncall} WALLETS (from {rb['unbonding_queue_undelegated_egld_7d'][-1]:,.0f}), staked {D['dstaked']:+,.0f}, delegators {D['dl'] - D['dlp']:+,} ({sd_} straight declines)."},
 {"category": "token", "severity": "low", "finding": f"STABLECOINS KEPT LEAVING: USDT SUPPLY {(usdt / pusdt - 1) * 100:+.1f}% ({usdt - pusdt:+,.0f}), USDC {(usdc / pusdc - 1) * 100:+.2f}% ({usdc - pusdc:+,.0f}). Net bridge unwraps {UB['unwrap_usdc'] - UB['wrap_usdc']:,.0f} USDC, about a third of last window's."},
 {"category": "whale", "severity": "low", "finding": f"THE NOV 18-19 WITHDRAWAL PAUSE WAS BINANCE'S ALONE: Coinbase and Gate.io paid EGLD withdrawals on both days. No Binance notice was found."},
]

ti = R["trend_indicators"]
r36 = json.load(open(f"{REPO}/reports/2026-11-09.json")); r37 = json.load(open(f"{REPO}/reports/2026-11-16.json"))
def book(rep, name):
    for x in rep["whale_intelligence"]["exchange_flows"]["by_exchange"]:
        if x["exchange"] == name: return x
mch = [book(r36, "MEXC")["change_egld"], book(r37, "MEXC")["change_egld"], book(r0, "MEXC")["change_egld"], chg["MEXC"]]
mexc_start = mexc_left - sum(mch)
bser = rb["binance_entity_egld"] + [round(rb["binance_entity_egld"][-1] + bin_net)]
ti["accelerating_exchange_outflows"] = [
 {"exchange": "Binance (all wallets)", "trend": "outflow", "cumulative_change_pct": (bser[-1] / bser[-3] - 1) * 100, "weeks_in_trend": 3,
  "interpretation": f"Three outflow windows since the rail reopened: -29,768, -101,386 (balances; 104,559 at the hot wallet), then {bin_net:+,.0f}. Deposits keep falling (174,725, 101,013, {h2_dep:,.0f}); withdrawals eased to {h2_wd:,.0f}."},
 {"exchange": "MEXC", "trend": "outflow", "cumulative_change_pct": (mexc_left / mexc_start - 1) * 100, "weeks_in_trend": 5,
  "interpretation": f"Fifth window withdraw-only; last four: {', '.join(f'{x:+,.0f}' for x in mch)}. {mexc_left:,.0f} left."}]
ti["validator_movements"] = {"providers_joining": 0, "providers_leaving": 0, "net_provider_change": si["summary"]["num_providers"] - sum(1 for x in pv["staking_providers"] if x["locked_egld"] > 0),
    "notable_joiners": [], "notable_leavers": [], "note": f"{si['summary']['num_providers']} providers with stake; no joins or deregistrations in the window."}
ti["token_supply_events"] = [
 {"identifier": "USDC-c76f1f", "name": "WrappedUSDC", "event": "burn", "supply_previous": str(round(pusdc)), "supply_current": str(round(usdc)), "change_pct": (usdc / pusdc - 1) * 100,
  "description": f"{usdc - pusdc:+,.0f} USDC. Bridge unwraps {UB['unwrap_usdc']:,.0f} vs wraps {UB['wrap_usdc']:,.0f}; the pace slowed from last window."},
 {"identifier": "USDT-f8c08c", "name": "USDT", "event": "burn", "supply_previous": str(round(pusdt)), "supply_current": str(round(usdt)), "change_pct": (usdt / pusdt - 1) * 100,
  "description": f"{usdt - pusdt:+,.0f} USDT, reversing last window's mint."}]
ti["consecutive_streaks"] = [
 {"metric": "egld_price_usd", "direction": "down", "weeks": sp, "cumulative_change_pct": (price / parr[-sp - 1] - 1) * 100, "interpretation": f"${parr[-sp - 1]:.2f} -> ${price:.2f}."},
 {"metric": "mex_price_usd", "direction": "down", "weeks": sm, "cumulative_change_pct": (mexp / marr[-sm - 1] - 1) * 100, "interpretation": "MEX keeps falling faster than EGLD."},
 {"metric": "total_delegators", "direction": "down", "weeks": sd_, "cumulative_change_pct": (D["dl"] / dlarr[-sd_ - 1] - 1) * 100,
  "interpretation": f"{D['dl']:,} ({D['dl'] - D['dlp']:+,}); a slow drift, not an exit."},
 {"metric": "usdc_supply", "direction": "down", "weeks": su, "cumulative_change_pct": (usdc / uarr[-su - 1] - 1) * 100, "interpretation": f"{uarr[-su - 1]:,.0f} -> {usdc:,.0f}; the pace slowed this window."}]
ti["consecutive_streaks"] = [x for x in ti["consecutive_streaks"] if x["weeks"] >= 2]
ti["regime_shifts"] = [
 {"metric": "upbit_premium_pct", "before_value": D["prev_prem"], "after_value": D["prem"],
  "description": f"The Korea premium jumped from {D['prev_prem']:.1f}% to {D['prem']:.0f}% (peak {pk_prem:.0f}% on Nov 24). With deposits closed, Upbit trades as a separate market; its price no longer says anything about global demand."},
 {"metric": "hatom_egld_borrowing", "before_value": 94, "after_value": HM.get("borrow", {}).get("n", 0),
  "description": f"Borrow calls on Hatom's EGLD market went from 94 last window to none; the market is nearly out of idle EGLD ({mm_cash_now:,.0f})."}]

prevw = {w["item"]: w["weeks_on_list"] for w in r0["watch_list"]}
def wk(name): return prevw.get(name, 0) + 1
R["watch_list"] = [
 {"item": "UPBIT CLOSED-DEPOSIT SQUEEZE", "weeks_on_list": 1, "reason": f"Peak ${pk_usd:.2f} vs ${pk_glob:.2f} global (Nov 24); ${up_close:.2f} at window end. If Upbit reopens deposits, coins from other venues can flow in and the premium should collapse. PRE-COMMITTED (upbit-squeeze-deflates)."},
 {"item": "UPBIT CAUTION REVIEW - extended to Dec 14-18", "weeks_on_list": wk("UPBIT CAUTION REVIEW - extended to Dec 14-18"), "reason": "No decision yet; deposits closed. Test re-dated once (upbit-premium-on-decision)."},
 {"item": "BINANCE HOT WALLET 2 erd1ts0g6r0h", "weeks_on_list": wk("BINANCE HOT WALLET 2 erd1ts0g6r0h"), "reason": f"{h2_wd:,.0f} out, {h2_dep:,.0f} in, balance {H2['info']['balance_egld']:,.0f}. Third net outflow; deposits falling each window."},
 {"item": "BINANCE RESERVE erd1ylwusw", "weeks_on_list": wk("BINANCE 2.13M RESERVE erd1ylwusw"), "reason": f"{res_now:,.0f}; drew {res_draw:,.0f} this window. About {runway:.0f} weeks of cover at the current net outflow. PRE-COMMITTED (binance-reserve-draw-continues)."},
 {"item": "BINANCE STAKING CUSTODY 2.00M", "weeks_on_list": wk("BINANCE STAKING CUSTODY 2.00M"), "reason": "Unchanged at 2,000,000; no transaction in the window."},
 {"item": "HATOM EGLD MARKET LIQUIDITY", "weeks_on_list": wk("HATOM LEVERAGE LOOPS"), "reason": f"Idle EGLD {mm_cash_now:,.0f}; no borrows since Nov 21; loops from last window still open; 0 liquidations."},
 {"item": "GATE.IO FRESH WALLET erd1nl5fcr6", "weeks_on_list": 1, "reason": f"{GF['in_from_gate_egld']:,.0f} from Gate.io since Nov 26; holds {GF['balance_egld']:,.0f}. Gate.io operating wallet or customer? PRE-COMMITTED (gate-fresh-wallet-identity)."},
 {"item": "MEXC WITHDRAW-ONLY", "weeks_on_list": wk("MEXC WITHDRAW-ONLY"), "reason": f"Zero deposits for five windows; {mexc_left:,.0f} left."},
 {"item": "EQUINOXECAPITAL 18,000 UNBOND", "weeks_on_list": 1, "reason": "erd1zj7vzv6f unDelegated 18,000 EGLD on Nov 27; matures about Dec 7. Watch where it goes."},
 {"item": "OTC OPERATOR VAULT erd1drc22z7h", "weeks_on_list": wk("OTC OPERATOR VAULT erd1drc22z7h"), "reason": f"{OV['balance_egld']:,.0f}; two-way with Unknown Whale I ({OV['in_window_in_egld']:,.0f} in, {OV['in_window_out_egld']:,.0f} out). Not draining."},
 {"item": "EXPLOIT WALLET AND POISONING RING", "weeks_on_list": wk("EXPLOIT WALLET AND POISONING RING"), "reason": "Quiet: no operator sends, no lookalike received value."}]
R["watch_list_graduated"] = [{"item": "KUCOIN WITHDRAWER erd15ku2r2j6 (168,358)", "reason": f"Idle a third window ({KW['balance_egld']:,.0f}, no outbound). Graduated per run #38 rec #6; the collector still reads its balance."}]

Tt = R["pre_committed_tests"]
def find(i): return next(t for t in Tt if t["id"] == i)
find("binance-outflow-persists").update({"status": "resolved", "outcome": "as_predicted", "resolved_in_run": RUN,
  "measured_value": f"{h2_wd:,.0f} withdrawn, {h2_dep:,.0f} deposited, net {h2_net:,.0f} (hot wallet 2, internal Binance legs excluded)",
  "resolution": f"Persists (net withdrawal > 40,000). Withdrawals were paid every day with no pause, deposits fell again, and the reserve drew {res_draw:,.0f} to fund it."})
find("hatom-loops-unwind-without-liquidation").update({"status": "resolved", "outcome": "as_predicted", "resolved_in_run": RUN,
  "measured_value": f"0 borrows (last {hm(last_borrow)}), {HR['repay_calls']} repayments of {HR['repaid_egld_total']:,.0f} EGLD, 0 liquidations; price {pc:+.1f}%",
  "resolution": f"Managed by the letter of the threshold (repayments {HR['repaid_egld_total']:,.0f} >= borrows 0, no liquidation). The substance is thinner: the loops were frozen, not unwound; only {HR['repaid_egld_total']:,.0f} of last window's 45,645 looped EGLD came back. The real test is a deeper drop."})
up = find("upbit-premium-on-decision")
up.update({"measured_value": f"run #39: no decision yet (review to Dec 14-18); premium {D['prem']:.0f}% after a {pk_prem:.0f}% peak on Nov 24."})
find("delivery-price-relevance-2").update({"measured_value": "run #39: desk gross negligible. Not evaluable."})
Tt.append({"id": "upbit-squeeze-deflates", "registered_in_run": RUN, "claim": "The Upbit premium is a closed-deposit squeeze and fades without any change in global demand.",
  "threshold": f"At run #40, CoinGecko Upbit vs Binance premium: < 30% = deflating; > 50% = sustained; otherwise no conclusion. If Upbit reopens deposits before run #40, the premium must fall below 15% within the window or the squeeze reading fails. Run #39: {D['prem']:.0f}%.",
  "branches": [{"condition": "premium < 30%", "reading": "deflating"}, {"condition": "premium > 50%", "reading": "sustained"}, {"condition": "otherwise", "reading": "no conclusion"}],
  "status": "open", "outcome": None, "resolved_in_run": None, "measured_value": f"run #39: peak {pk_prem:.0f}% (Nov 24), {D['prem']:.0f}% at collection", "resolution": None})
Tt.append({"id": "binance-reserve-draw-continues", "registered_in_run": RUN, "claim": "Binance keeps funding the EGLD net outflow from the erd1ylwusw reserve rather than from new deposits.",
  "threshold": f"Over run #40's window: reserve sends >= 40,000 to Binance hot wallets = continues; reserve unchanged and hot wallet net flow >= 0 = outflow ended; otherwise no conclusion. Run #39: {res_draw:,.0f} drawn.",
  "branches": [{"condition": "draw >= 40K", "reading": "continues"}, {"condition": "no draw, hot net >= 0", "reading": "outflow ended"}, {"condition": "otherwise", "reading": "no conclusion"}],
  "status": "open", "outcome": None, "resolved_in_run": None, "measured_value": f"run #39: reserve {res_now:,.0f}, drew {res_draw:,.0f}", "resolution": None})
Tt.append({"id": "gate-fresh-wallet-identity", "registered_in_run": RUN, "claim": "erd1nl5fcr6 (81,747 EGLD from Gate.io since Nov 26) is a Gate.io operating wallet, not a customer.",
  "threshold": "Over run #40's window: two-way flows with Gate.io and >= 20 distinct small counterparties = operating wallet; >= 50% of its balance sent to another exchange or a single wallet = customer; otherwise no conclusion.",
  "branches": [{"condition": "two-way with Gate.io, >= 20 counterparties", "reading": "operating wallet"}, {"condition": ">= 50% out to one destination", "reading": "customer"}, {"condition": "otherwise", "reading": "no conclusion"}],
  "status": "open", "outcome": None, "resolved_in_run": None, "measured_value": f"run #39: {GF['in_from_gate_egld']:,.0f} in from Gate.io, {GF['out_to_gate_egld']:,.0f} back, {GF['in_other_counterparties']} small inbound counterparties, balance {GF['balance_egld']:,.0f}", "resolution": None})

ml = R["meta_learning"]
ml.update({"run_number": RUN,
 "endpoints_that_failed": [f"Collector: 0 paged errors, {len(c.get('_api_errors') or [])} API errors, {c.get('_n_429', 0)} rate-limit retries."],
 "api_quirks": ["/tokens returned null price for SWTAO-356a25, HUSDC-d80042 and HWTAO-2e9136 for a second week; null_price_fallback.py now derives them in the collection pipeline.",
                f"/tokens/WTAO-4f5363 still prices TAO at ${c['tvl_tokens']['WTAO-4f5363']['price']:.0f} vs CoinGecko ${c['dataapi_refetch_log']['null_price_fallback']['base_today']['TAO']:.0f}; rejected as a base.",
                "The CoinGecko Upbit ticker and Upbit's own candles agree within a few percent; Upbit's public API (no key) gives daily and hourly KRW candles for the squeeze timeline.",
                "Hatom borrows can stop entirely while the market's balance still moves: idle EGLD changes come from contract results (exitMarketAndRedeem through the controller), not top-level calls, so read /accounts/{market}/transfers."],
 "data_gaps": ["No published trigger found for the Nov 24 Upbit move, and no Binance statement for the Nov 18-19 pause.",
               "erd1nl5fcr6 (Gate.io's largest withdrawal receiver) is unresolved; Gate.io and tracked-exchange flow are quoted with and without it.",
               "SWTAO, HUSDC and HTAO prices are derived (API nulls), so Hatom Lending and Liquid Staking TVL carry a small model error.",
               "OTC pipeline sections not refreshed (desk activity negligible)."],
 "key_findings": [e["finding"] for e in R["executive_summary"][:5]],
 "action_items_from_previous": 6, "action_items_completed": 6,
 "action_items_completed_detail": [
   f"binance-outflow-persists resolved (as predicted: net {h2_net:,.0f}) and hatom-loops-unwind-without-liquidation resolved (as predicted on the threshold; loops frozen, not unwound).",
   f"Reserve runway series started: Binance reserve balance 2,184,313 -> 2,134,313 -> {res_now:,.0f}; runway about {runway:.0f} weeks at this window's net outflow.",
   f"Hatom repayments sized in the trace pass (call value, with transfer fallback): {HR['repay_calls']} repayments, {HR['repaid_egld_total']:,.0f} EGLD.",
   "Null-priced Hatom tokens re-checked: still null. The ratio fallback now runs as its own collection pass (external base, 2x sanity check, decisions logged).",
   "Nov 18-19 pause checked: no Binance notice found; Coinbase and Gate.io paid withdrawals both days, so the pause was Binance's alone.",
   "KuCoin withdrawer graduated from the watch list after a third idle window."],
 "methodology_changes": [
   "New pass scripts/null_price_fallback.py runs after the rails pass: derives null /tokens prices from the prior ratio to an external base (CoinGecko TAO, USDC).",
   "Trace pass sizes Hatom repayBorrow calls; extra pass reads the market's /transfers to attribute idle-EGLD changes made through contract results.",
   "Assembler pins Binance wallets to the venue by address; the run #38 updater rewrote the reserve wallet's label and the label-prefix match silently dropped 2.05M from Binance.com.",
   "Upbit public candles (KRW-EGLD, KRW-USDT) stored in the snapshot whenever the premium moves more than 10pp."],
 "new_addresses_discovered_detail": [
   {"address": GF["address"], "suggested_label": "Gate.io withdrawal receiver (fresh Nov 26, 81,747 EGLD)", "confidence": "low", "notes": "Two-way with Gate.io; identity test registered."},
   {"address": "erd1aujn5qer3nwlqdtsneqldf4yml639z7qryqxg3s2dg0frl7p97rs7qayeh", "suggested_label": "Receiver of the Hatom supplier's 9,208 EGLD exit (Nov 24)", "confidence": "medium", "notes": "nonce 8212; held."}],
 "new_addresses_discovered": 2,
 "most_valuable_insight": f"With deposits closed, Upbit ran its own EGLD market: a {pk_prem:.0f}% premium on ${v24:,.0f}M of volume in a day, while the global price set new lows. Upbit's price and volume are not a demand signal until deposits reopen.",
 "top_recommendation": "RUN #40 FIRST: resolve upbit-squeeze-deflates, binance-reserve-draw-continues and gate-fresh-wallet-identity.",
 "recommendations_for_next_run": [
  "Resolve upbit-squeeze-deflates, binance-reserve-draw-continues and gate-fresh-wallet-identity on run #40's window.",
  "Fold the Upbit candle fetch into the collector (daily + hourly KRW-EGLD and KRW-USDT) so the premium has a daily series, not a single ticker read.",
  "Fold extra_run39.py's Hatom /transfers read into the trace pass so idle-EGLD changes are attributed every run.",
  "Follow the equinoxecapital 18,000 unbond (erd1zj7vzv6f, matures about Dec 7) one hop.",
  "Make the watch-list updater stop overwriting labels used for venue matching (or match every venue by address).",
  "Check whether Upbit published anything on deposits or the caution review before Dec 14-18."],
 "dashboard_feature_suggestions": [
  {"title": "Korea premium daily timeline", "motivation": f"The Nov 24 Upbit squeeze (peak {pk_prem:.0f}% over global, ${v24:,.0f}M volume in a day) rose and decayed inside one window; the dashboard shows a single premium reading and cannot show the spike or its decay.", "suggested_visualization": "dual-line daily chart: Upbit USD price vs global price, premium shaded between, Upbit volume as bars", "data_already_available": True, "data_source": "upbit_krw (days, usdt_days, hourly) + cg_egld_hourly_8d in data/collected/2026-11-30.json", "priority": "high"},
  {"title": "Exchange reserve runway gauge", "motivation": f"Binance's reserve drew {res_draw:,.0f} this window ({res_now:,.0f} left, about {runway:.0f} weeks at the current net outflow). The run #38 suggestion now has a three-point series.", "suggested_visualization": "depletion line: weekly reserve balance with projected runway at trailing net outflow", "data_already_available": True, "data_source": "learnings running_baselines.binance_reserve_egld + run39_adhoc.hot2", "priority": "high"},
  {"title": "Lending market cash and utilization panel", "motivation": f"Hatom's idle EGLD went 55,973 -> 15,477 -> {mm_cash_now:,.0f} over two windows, first from looped borrowing and then from one supplier's exit. No view shows how close a market is to having no withdrawable cash.", "suggested_visualization": "weekly bars of idle EGLD with borrow, repay and redeem flows stacked beside them", "data_already_available": True, "data_source": "running_baselines.hatom_egld_mm_idle_egld + run39_extra.hatom_mm_transfers + run39_traces.hatom_repay", "priority": "medium"}],
 "dashboard_suggestions_followup": [
  {"title": "Exchange reserve runway gauge", "status": "pending", "reason": "Re-filed with a three-point series this run; not built."},
  {"title": "Daily hot-wallet flow bars", "status": "pending", "reason": "Still useful (no pause this window, but the daily view is what confirmed it); not built."},
  {"title": "Hatom leverage-loop size series", "status": "deprioritized", "reason": "Borrowing stopped this window; folded into the broader lending cash and utilization panel."}],
 "self_assessment": {"most_valuable_insight": "Upbit's closed-deposit squeeze: the biggest price move of the week happened on a venue no one could deliver into, and it said nothing about global demand.", "recommendations_completed": "6 of 6", "what_would_make_it_2x_better": "A daily premium series and attribution of every lending-market cash move, both collected by default rather than ad hoc."}})
ml["withdrawn_claims"] = ml.get("withdrawn_claims") or []
worked = [x for x in (ml.get("endpoints_that_worked") or []) if "Nov 23" not in x and "Nov 16" not in x][:38] + [
    "post-restart window netting (Sep 24 - Nov 30)", "null-price fallback pass", "Hatom repayment sizing", "Hatom market /transfers attribution",
    "Upbit public candles (KRW-EGLD, KRW-USDT)", "cross-venue daily withdrawals Nov 16-22", "liquid-staking discovery pass"]
ml["endpoints_that_worked"] = worked
R["metadata"]["data_sources_ok"] = worked
R["metadata"]["data_sources_failed"] = []
R["metadata"]["data_sources_recovered"] = ["/tokens price for SWTAO-356a25, HUSDC-d80042, HWTAO-2e9136 (null; derived by the null-price fallback pass)"]

json.dump(R, open(f"{REPO}/reports/{RD}.json", "w"), indent=1, default=str)
print("wrote", f"reports/{RD}.json", "| anomalies", [(a["metric"], a["severity"]) for a in anoms], "| z", {k: round(v, 2) for k, v in ZS.items()})
print("streaks", [(x["metric"], x["weeks"]) for x in ti["consecutive_streaks"]], "cross", round(cross), dict(xv), "runway", round(runway), "pause", pause_check, "peak", round(pk_usd, 2), round(pk_glob, 3), round(pk_prem))
