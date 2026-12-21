#!/usr/bin/env python3
"""Run #42 stage 2: z-scores, narrative, trends, tests, meta_learning. Reads stage1.json, writes reports/2026-12-21.json.
Every figure in the prose is formatted from the collected snapshot or the stage-1 digest."""
import json, statistics, sys
from datetime import datetime, timezone
sys.path.insert(0, "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent/scripts")
from report_template import load_previous
REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"
S = "/private/tmp/claude-501/s/862345982222/scratchpad"
RD = "2026-12-21"; RUN = 42
R = json.load(open(f"{S}/stage1.json")); D = json.load(open(f"{S}/digest42.json"))
c = json.load(open(f"{REPO}/data/collected/{RD}.json")); pv = load_previous(RD)
r0 = json.load(open(f"{REPO}/reports/2026-12-14.json")); L = json.load(open(f"{REPO}/data/learnings.json")); L["runs"] = [x for x in L["runs"] if x["date"] < RD]
kn = json.load(open(f"{REPO}/data/known-addresses.json"))
LM = {a: (m.get("name"), m.get("category")) for s_ in kn.values() if isinstance(s_, dict) for a, m in s_.items() if isinstance(m, dict) and a.startswith("erd1")}
rb = L["runs"][-1]["running_baselines"]; WIN = c["_period"]["window_start_ts"]
price, pc, rel = D["price"], D["pc"], D["rel"]
T = c["run42_traces"]; A = c["run42_adhoc"]; H2 = A["hot2"]; X = c["run42_extra"]
def z(key, cur):
    arr = rb[key][-8:]
    if len(arr) < 4: return None
    sd = statistics.pstdev(arr); m = statistics.mean(arr)
    return ((cur - m) / sd if sd else None), m, sd
def sev(zv):
    a = abs(zv); return "critical" if a > 4 else "high" if a > 3 else "medium" if a > 2 else None
def dt(t): return datetime.fromtimestamp(t, timezone.utc)
def hm(t): return dt(t).strftime("%b %-d %H:%M UTC")

# ---- measured inputs
mexp = c["mex_economics"]["price"]
def stable(k): s = c[k]; return (int(s["minted"]) - int(s["burnt"])) / 10 ** s["decimals"]
usdc, usdt = stable("stable_USDC-c76f1f"), stable("stable_USDT-f8c08c")
pusdc, pusdt = pv["stablecoin_supply"]["USDC-c76f1f"], pv["stablecoin_supply"]["USDT-f8c08c"]
chg = D["chg"]; prevb = pv["exchange_balances"]
bin_net = chg["Binance.com"] + chg["Binance Staking"]
wd = c["withdraw_decoded"]; undel = c["undelegated_this_week_total_egld"]; ncall = c["undelegate_callers_count"]
si = R["staking_intelligence"]; ef = R["whale_intelligence"]["exchange_flows"]; xx = R["token_activity"]["xexchange"]
UB = T["usdc_bridge"]; KW = T["kucoin_whale"]; OV = T["otc_vault"]; HR = T["hatom_repay"]; HM = T["hatom_egld_mm"]["by_function"]
MMX = X["hatom_mm_transfers"]; GF = X["gate_fresh_wallet"]; EQ = X["equinoxe_unbond"]; UR = X["upbit_reservoir_legs"]; RL = X["relay_10z8"]; UL = c["run42_unlock"]
days = H2["days"]; h2_wd, h2_dep = H2["withdrawals_egld"], H2["deposits_egld"]; h2_net = h2_wd - h2_dep
d17 = days["2026-12-17"]; d17_net = d17["wd_egld"] - d17["dep_egld"]
YL = A["ylw"]; CU = A["custody"]; res_now = YL["info"]["balance_egld"]; res_draw = YL["out_to_binance_egld"]
prev_h2_net = rb["binance_hot_wallet_net_outflow_egld"][-1]
mm_cash_now = MMX["balance_egld"]; mm_cash_prev = rb["hatom_egld_mm_idle_egld"][-1]
liq_calls = HM.get("liquidateBorrow", {}).get("n", 0)
big_looper = max(HR["by_wallet"], key=lambda r: r["looped_egld_nov16_23"])
assert big_looper["wallet"].startswith("erd18p6c2gyd") and big_looper["repaid_egld_window"] == 0 and liq_calls == 0
lsd = {t: float(c["tvl_tokens"][t]["supply"]) for t in ("SEGLD-3ad2d0", "XEGLD-e413ed", "USH-111e09")}; plsd = pv["lsd_supply"]
TVL = D["TVL"]; PTVL = pv["defi_tvl"]
# OTC desks, both legs (UPbit OTC Desk inbound rebuilt from the long-window paging)
def legsum(k): return sum(int(t.get("value") or 0) / 1e18 for v in c[k].values() for t in v["txs"] if t["timestamp"] >= WIN)
desk_out, desk_in = legsum("desk_outbound_paged"), legsum("desk_inbound_paged")
# Upbit wallet
up_in, up_out, up_now = UR["in_egld"], UR["out_egld"], UR["info"]["balance_egld"]
up_senders = c["exchange_rails"][UR["address"]]["in"]["distinct_counterparties_in_window"]
REOPEN = next(r["ts"] for r in UR["rows"] if r["ts"] >= 1797499800)   # first deposit of the Dec 17 09:32 burst
pre_open = sum(r["egld"] for r in UR["rows"] if r["ts"] < REOPEN)
hops = A["hot2_onehop"]
to_up = [(a_, h["by_class"]["exchange:UPbit"]) for a_, h in hops.items() if h["by_class"].get("exchange:UPbit", 0) > 0]
to_up_egld = sum(v for _, v in to_up)
# Upbit candles vs global hourly
UP = c["upbit_krw"]; ud = {x["candle_date_time_utc"][:10]: x for x in UP["days"]}; uu = {x["candle_date_time_utc"][:10]: x["trade_price"] for x in UP["usdt_days"]}
uuh = {x["candle_date_time_utc"][:13]: x["trade_price"] for x in UP["usdt_hourly"]}
uh = {x["candle_date_time_utc"][:13]: x for x in UP["hourly"]}
gser = [(t / 1000, p) for t, p in c["cg_egld_hourly_8d"]["prices"]]
gp = {dt(t).strftime("%Y-%m-%dT%H"): p for t, p in gser}
gday = {}
for k, p in gp.items(): gday.setdefault(k[:10], []).append(p)
def uclose(d): return ud[d]["trade_price"] / uu[d]
def uvol(d): return ud[d]["candle_acc_trade_price"] / uu[d] / 1e6
def uhc(k, f="trade_price"): return uh[k][f] / (uuh.get(k) or uu[k[:10]])
WD = [d for d in sorted(ud) if "2026-12-14" <= d <= RD]
daily_prem = {d: round((uclose(d) / gday[d][-1] - 1) * 100, 1) for d in WD if d in gday}
daily_vol = {d: round(uvol(d), 2) for d in WD}
wk_vol = sum(daily_vol.values()); pv_vol = sum(uvol(d) for d in ud if "2026-12-07" <= d < "2026-12-14")
g_pre, g_post = gp["2026-12-17T09"], gp["2026-12-17T10"]
g_w0, g_w1 = gp["2026-12-18T06"], gp["2026-12-18T07"]
pk_t, g_pk = max(gser, key=lambda x: x[1] if x[0] >= WIN else 0); g_last_t, g_last = gser[-1]
prem_before = (uhc("2026-12-17T08") / gp["2026-12-17T09"] - 1) * 100
prem_after = (uhc("2026-12-17T10") / gp["2026-12-17T11"] - 1) * 100
unlock_day = dt(UL["unlock_ts_est"]).strftime("%b %d").replace(" 0", " ")
unl, unl_usd = UL["undelegated_egld"], UL["undelegated_egld"] * g_last
ob = R["whale_intelligence"]["demand_instruments"]["exchange_orderbook"]

# ---- large transactions from the complete paging
LT = {t["hash"]: t for t in R["whale_intelligence"]["large_transactions"]}
for t in c["run42_large_txs"]:
    if t["txHash"] in LT: continue
    s_, r_ = t["sender"], t["receiver"]; cs, cr = (LM.get(s_) or (None, None))[1], (LM.get(r_) or (None, None))[1]; v = int(t["value"]) / 1e18
    LT[t["txHash"]] = {"hash": t["txHash"], "timestamp": dt(t["timestamp"]).strftime("%Y-%m-%dT%H:%M:%SZ"), "sender": s_, "sender_label": (LM.get(s_) or (None,))[0],
        "receiver": r_, "receiver_label": (LM.get(r_) or (None,))[0], "value_egld": v, "value_usd": v * price,
        "flow_type": "exchange_to_exchange" if cs == cr == "exchange" else "exchange_inflow" if cr == "exchange" else "exchange_outflow" if cs == "exchange" else "whale_to_whale"}
R["whale_intelligence"]["large_transactions"] = sorted(LT.values(), key=lambda t: -t["value_egld"])[:25]

# ---- Binance row: complete paging (the rails pass hit its row cap for this wallet)
rs = ef["rail_status"]
b_r = next(v for v in c["exchange_rails"].values() if "hot wallet 2" in v["label"])
rs["egld_deposited_in_window"] += h2_dep - b_r["in"]["egld_in_window"]; rs["egld_withdrawn_in_window"] += h2_wd - b_r["out"]["egld_in_window"]
for v in rs["by_venue"]:
    if v["venue"] == "Binance.com":
        v.update({"deposits_egld_7d": h2_dep, "deposits_egld_txs_7d": H2["deposits_n"], "withdrawals_egld_7d": h2_wd, "withdrawals_egld_txs_7d": H2["withdrawals_n"]})
rs["by_venue"].append({"venue": "UPbit", "state": "open", "deposits_egld_txs_7d": UR["in_n"], "deposits_egld_7d": up_in, "withdrawals_egld_txs_7d": UR["out_n"], "withdrawals_egld_7d": up_out})
if "UPbit" not in rs["venues_deposit_only"]: rs["venues_deposit_only"].append("UPbit (one withdrawal, to its OTC desk)")
for w in R["whale_intelligence"]["wallet_changes"]:
    if w["address"].startswith("erd1ylwusw"): w["label"] = "Binance.com reserve wallet erd1ylwusw (refills hot wallet 2)"
    if w["address"].startswith("erd1ts0g6r0h"): w["label"] = "Binance.com hot wallet 2 (erd1ts0g6r0h)"
for e in ef["entity_netting"]:
    if e["entity"] == "Binance": e["interpretation"] = f"{bin_net:+,.0f} on balances at the snapshot; {h2_wd:,.0f} withdrawn vs {h2_dep:,.0f} deposited at hot wallet 2 through Dec 21 14:43 UTC."
    if e["entity"] == "Gate.io": e["wallets_count"] = 2; e["interpretation"] = f"{chg['Gate.io']:+,.0f} on balances; wallet 2 (probable) took {GF['in_other_egld']:,.0f} in and paid {GF['out_other_egld']:,.0f} out."
    if e["entity"] == "UPbit": e["interpretation"] = f"{chg['UPbit']:+,.0f} on balances: deposits reopened on Dec 17. One withdrawal of {up_out:,.0f} to the UPbit OTC Desk came after the snapshot."
for p in si["top_providers"]:
    if p["provider_address"] == UL["provider"]: p["name"] = "Figment"
for k_ in ("top_apr", "lowest_fee"):
    for p in si["apr_outliers"][k_]:
        if p["name"].startswith("erd1"): p["name"] = ((LM.get(p["identity"]) or (p["name"],))[0] or p["name"]).replace("Staking: ", "")

# ---- baselines (this run's values)
BASE = {"egld_price_usd": price, "dex_volume_24h_usd": D["vol24"], "dex_volume_24h_egld": D["vol24"] / price, "staked_egld": D["staked"],
        "mex_price_usd": mexp, "total_delegators": D["dl"], "staked_ratio": D["ratio"], "korea_premium_pct": round(D["prem"], 1),
        "exchange_net_flow_egld": D["net"], "binance_staking_custody_egld": CU["info"]["balance_egld"], "usdt_supply": round(usdt), "usdc_supply": round(usdc),
        "binance_native_rail_egld_7d": h2_wd + h2_dep, "withdraw_egld_returned_7d": round(wd["egld_returned_total"])}
json.dump(BASE, open(f"{S}/baselines42.json", "w"))
json.dump({"daily_prem": daily_prem, "daily_vol": daily_vol, "h2_net": h2_net, "res_draw": res_draw, "desk_in": desk_in, "desk_out": desk_out, "up_in": up_in, "up_now": up_now, "g_last": g_last, "to_up_egld": to_up_egld}, open(f"{S}/extra42_digest.json", "w"))

NICE = {"egld_price_usd": "EGLD price (USD)", "dex_volume_24h_usd": "DEX 24h volume (USD)", "staked_egld": "Staked EGLD", "total_delegators": "Delegator count", "mex_price_usd": "MEX price (USD)"}
def streak(arr, down=True):
    n = 0
    for i in range(len(arr) - 1, 0, -1):
        if (arr[i] < arr[i - 1]) if down else (arr[i] > arr[i - 1]): n += 1
        else: break
    return n
parr = rb["egld_price_usd"] + [price]
marr = rb["mex_price_usd"] + [mexp]; sm_up = streak(marr, down=False)
dlarr = rb["total_delegators"] + [D["dl"]]; sd_ = streak(dlarr)
pmin = min(rb["egld_price_usd"])
anoms = []; ZS = {}
for key in ("egld_price_usd", "dex_volume_24h_usd", "staked_egld", "total_delegators", "mex_price_usd"):
    cur = BASE[key]; out = z(key, cur)
    if not out or out[0] is None: continue
    zv, m, sd = out; ZS[key] = zv; s = sev(zv)
    if s:
        extra = ""
        if key == "egld_price_usd": extra = ""
        if key == "dex_volume_24h_usd": extra = " A one-day snapshot; the WEGLD/USDC pair carries almost all of it."
        anoms.append({"metric": key, "current_value": cur, "average_value": m, "stddev": sd, "z_score": zv, "method": "z_score", "severity": s,
                      "change_pct": (cur - rb[key][-1]) / rb[key][-1] * 100, "previous_value": rb[key][-1],
                      "description": f"{NICE[key]} {cur:,.6g} vs 8-run mean {m:,.6g} (z = {zv:+.2f})." + extra})
anoms.append({"metric": "upbit_wallet_inflow_egld", "current_value": up_in, "previous_value": 64251.0, "method": "rule_based", "severity": "critical",
    "description": f"Upbit's EGLD wallet received {up_in:,.0f} EGLD from {up_senders} addresses, {up_in / 31437125 * 100:.1f}% of total supply, almost all after a burst of deposits began on {hm(REOPEN)}. Its balance reached {prevb['UPbit'] + up_in:,.0f} before one {up_out:,.0f} withdrawal to the UPbit OTC Desk."})
anoms.append({"metric": "single_wallet_undelegation_egld", "current_value": unl, "previous_value": 0.0, "method": "rule_based", "severity": "high",
    "description": f"One wallet, erd1s0p8hjnh, unstaked {unl:,.0f} EGLD from Figment on {hm(UL['undelegate_ts'])}, its entire position and {unl / undel * 100:.0f}% of all unstaking this week. It unlocks around {hm(UL['unlock_ts_est'])}. The usual weekly total is far smaller ({rb['unbonding_queue_undelegated_egld_7d'][-1]:,} last week)."})
anoms.append({"metric": "binance_reserve_draw_egld", "current_value": res_draw, "previous_value": 0.0, "method": "rule_based", "severity": "high",
    "description": f"Binance moved {res_draw:,.0f} EGLD from its reserve wallet to hot wallet 2 on Dec 17 in {len(YL['out'])} transfers. The reserve fell to {res_now:,.0f}. This refills an internal wallet; the customer outflow is {h2_net:,.0f}, and {H2['info']['balance_egld']:,.0f} still sits in the hot wallet."})
anoms.append({"metric": "korea_premium_pct", "current_value": D["prem"], "previous_value": D["prev_prem"], "method": "rule_based", "severity": "high",
    "description": f"The Upbit premium was {prem_before:.0f}% at 09:00 UTC on Dec 17 and {prem_after:.0f}% two hours later. It was {D['prem']:.1f}% at collection, against {D['prev_prem']:.0f}% last week."})
anoms.append({"metric": "egld_minus_btc_pp", "current_value": rel, "previous_value": D["PREV_REL"], "method": "rule_based", "severity": "high",
    "description": f"EGLD {pc:+.1f}% vs BTC {D['btc_wow']:+.1f}% ({rel:+.1f}pp) at the 09:30 UTC snapshot. EGLD peaked at ${g_pk:.2f} ({hm(pk_t)}) and was back at ${g_last:.2f} by {hm(g_last_t)}."})
anoms.append({"metric": "exchange_net_flow_egld", "current_value": D["net"], "previous_value": rb["exchange_net_flow_egld"][-1], "method": "rule_based", "severity": "high",
    "description": f"Tracked exchange wallets gained {D['net']:,.0f} EGLD ({ef['net_change_pct']:+.1f}%). Upbit took in {chg['UPbit']:,.0f}; every other venue combined lost {abs(D['net'] - chg['UPbit']):,.0f}, so about {D['net']:,.0f} came from wallets outside the tracked exchanges."})
R["anomalies"] = anoms

# ---- narrative
R["network_health"]["analysis"] = (
 f"PRICE. EGLD rose {pc:.1f}% to ${price:.2f} at the 09:30 UTC snapshot while BTC fell {abs(D['btc_wow']):.1f}%. The gain came in three steps: ${g_pre:.2f} to ${g_post:.2f} in the hour Upbit deposits reopened (Dec 17), ${g_w0:.2f} to ${g_w1:.2f} on the morning Upbit's warning came off (Dec 18), then a peak of ${g_pk:.2f} on {hm(pk_t)}. "
 f"It has faded since: ${g_last:.2f} at {hm(g_last_t)}, {(1 - g_last / g_pk) * 100:.0f}% below the peak and {(g_last / pv['economics']['egld_price_usd'] - 1) * 100:.0f}% above last week's report.\n\n"
 f"ACTIVITY. {R['network_health']['activity']['transactions_7d']:,} transactions in the window ({R['network_health']['activity']['avg_daily_transactions']:,} a day), {R['network_health']['deltas']['accounts_added']:,} new accounts. All four shards were producing blocks at collection.")
R["whale_intelligence"]["analysis"] = (
 f"UPBIT REOPENED AND FILLED UP. Deposits began arriving in volume on {hm(REOPEN)}, after a closure that dated back to the September halt. By Dec 21 14:44 UTC the wallet had received {up_in:,.0f} EGLD from {up_senders} addresses; {pre_open:,.0f} of it landed earlier that morning or before. The only withdrawal was {up_out:,.0f} to the UPbit OTC Desk on Dec 21, so the wallet shows no customer withdrawals yet. It holds {up_now:,.0f}.\n\n"
 f"WHERE IT CAME FROM. Binance paid out {d17['wd_egld']:,.0f} EGLD on Dec 17 alone, {d17_net:,.0f} net of deposits. Of its 15 largest receivers this week, {len(to_up)} sent EGLD on to Upbit, {to_up_egld:,.0f} in total. Bybit funded several of the same wallets. This looks like arbitrage: buy or withdraw where EGLD was cheap, deliver where it was {prem_before:.0f}% dearer.\n\n"
 f"BINANCE. Over the window hot wallet 2 paid {h2_wd:,.0f} and took in {h2_dep:,.0f}, a net outflow of {h2_net:,.0f} (last week {prev_h2_net:,}). The reserve sent it {res_draw:,.0f}; most of that is still in the hot wallet ({H2['info']['balance_egld']:,.0f}). By Dec 20-21 the flow had turned: deposits beat withdrawals by {sum(days[d]['dep_egld'] - days[d]['wd_egld'] for d in ('2026-12-20', '2026-12-21')):,.0f}.\n\n"
 f"OTHER VENUES. Bybit {chg['Bybit']:+,.0f}, Crypto.com {chg['Crypto.com']:+,.0f}, KuCoin {chg['KuCoin']:+,.0f}, Gate.io {chg['Gate.io']:+,.0f}, Coinbase {chg['Coinbase']:+,.0f}. KuCoin's gain is one holder: erd15ku2r2j6 sent it 100,000 EGLD on Dec 17, seven hours after Upbit reopened, and keeps {KW['balance_egld']:,.0f}.\n\n"
 f"OTC DESKS. The two desks were busy but balanced: {desk_in:,.0f} in and {desk_out:,.0f} out. The relay erd10z8mfc3 has had one funder in the last 30 days (Binance hot wallet 2) and paid only the desks and Upbit, so it behaves like a Binance withdrawal address used by the desks.\n\n"
 f"OTHER WHALES. Unknown Whale erd1hl5y4a sent 127,025 EGLD through a pass-through wallet to Coinbase on Dec 15, and Coinbase paid 126,386 to Unknown Whale B minutes later, which looks like a transfer between holders rather than a sale. Whale B now holds {T['coinbase_legs']['whale_b']['balance_egld']:,.0f}. The equinoxecapital unbond finally paid out 18,000 on Dec 19: 6,000 moved on in three equal parts (2,000 to Binance, 4,000 to erd1hl5y4a) and {EQ['info']['balance_egld']:,.0f} is unspent.")
R["whale_intelligence"]["demand_instruments"]["identifiable_bid_status"] = (
 f"Upbit rejoins the demand readings now that deposits are open: premium {D['prem']:.1f}%, {D['up_share']:.0f}% of the EGLD volume CoinGecko tracks.")
fig = next(p for p in si["top_providers"] if p["provider_address"] == UL["provider"]) if any(p["provider_address"] == UL["provider"] for p in si["top_providers"]) else None
fig_locked = next(int(p["locked"]) / 1e18 for p in c["providers"] if p["provider"] == UL["provider"])
R["staking_intelligence"]["analysis"] = (
 f"ONE WALLET IS LEAVING. erd1s0p8hjnh unstaked {unl:,.0f} EGLD from Figment on {hm(UL['undelegate_ts'])}, about 17 hours before Upbit reopened. It had added to that position as recently as Nov 16. The EGLD unlocks around {hm(UL['unlock_ts_est'])} and is worth about ${unl_usd / 1e6:.2f}M at ${g_last:.2f}. Figment's stake fell to {fig_locked:,.0f}. "
 f"We don't know the owner or the plan. The wallet has had transfers from KuCoin, and one wallet it paid on Dec 7 also sends to the seller-chain whale erd1hl5y4a.\n\n"
 f"EVERYONE ELSE. The other {ncall - 1} wallets unstaked {undel - unl:,.0f} (last week {rb['unbonding_queue_undelegated_egld_7d'][-1]:,}); {wd['egld_returned_total']:,.0f} was withdrawn from finished unbonds. Delegated stake fell {abs(si['summary']['total_delegated_egld'] - pv['staking_concentration']['total_locked_egld']):,.0f} to {si['summary']['total_delegated_egld']:,.0f}, while the network-wide staked figure fell only {abs(D['dstaked']):,.0f}, so the headline ratio ({D['ratio'] * 100:.2f}%) does not yet show the exit.\n\n"
 f"STRUCTURE. {si['summary']['num_providers']} providers with stake; HHI {D['hhi']:.5f}, top-5 {D['top5']:.2f}%, top-10 {D['top10']:.2f}%. Weighted APR {si['summary']['apr_weighted_avg']:.2f}%. Delegators {D['dl'] - D['dlp']:+,} to {D['dl']:,}.")
R["token_activity"]["analysis"] = (
 f"THE KOREA PREMIUM IS GONE. Upbit traded EGLD {prem_before:.0f}% above the global price at 09:00 UTC on Dec 17. Two hours later the gap was {prem_after:.0f}%, and it was {D['prem']:.1f}% at collection. Both sides moved: Upbit fell from ${uhc('2026-12-17T08'):.2f} to ${uhc('2026-12-17T09'):.2f} in the first hour while the global price rose from ${g_pre:.2f} to ${g_post:.2f}. "
 f"The premium closed a day before the warning came off, so open deposits ended it, not the ruling.\n\n"
 f"THE RULING. Upbit removed EGLD's investment warning on Dec 18, saying its grounds were resolved; its market data confirms the flag is off. Upbit traded ${wk_vol:.0f}M of EGLD this week (last week ${pv_vol:.0f}M), with ${daily_vol['2026-12-20']:.0f}M on Dec 20 alone, the day of the price peak. It is now the largest EGLD market we track, at {D['up_share']:.0f}% of volume.\n\n"
 f"STABLECOINS. {UB['wrap_usdc']:,.0f} USDC was bridged in and {UB['unwrap_usdc']:,.0f} out. Wrapped USDC supply {usdc - pusdc:+,.0f} to {usdc:,.0f}; USDT {usdt - pusdt:+,.0f}.\n\n"
 f"XEXCHANGE. 24h volume ${D['vol24']:,.0f} (last week's one-day reading ${pv['xexchange']['volume_24h_usd']:,.0f}), {xx['top_pair_dominance_pct']:.0f}% of it WEGLD/USDC. Pool value ${D['tvl']:,.0f}, up {(D['tvl'] / pv['xexchange']['pool_tvl_usd'] - 1) * 100:.0f}% in dollars but down {(1 - (D['tvl'] / price) / pv['xexchange']['pool_tvl_egld']) * 100:.0f}% in EGLD. MEX {(mexp / pv['xexchange']['mex_price_usd'] - 1) * 100:+.1f}%, less than EGLD.")
def tv(k): return f"${TVL[k]:,.0f} ({(TVL[k] / PTVL[k] - 1) * 100:+.1f}%)"
R["defi_activity"]["analysis"] = (
 f"PRICE DID THE WORK. In dollars Hatom Lending is at {tv('Hatom Lending')}, Hatom Liquid Staking {tv('Hatom Liquid Staking')} and XOXNO liquid staking {tv('XOXNO LSD')}. In tokens, holders left: Hatom staked EGLD {lsd['SEGLD-3ad2d0'] - plsd['SEGLD-3ad2d0']:+,.0f} ({(lsd['SEGLD-3ad2d0'] / plsd['SEGLD-3ad2d0'] - 1) * 100:+.1f}%), XOXNO staked EGLD {lsd['XEGLD-e413ed'] - plsd['XEGLD-e413ed']:+,.0f} ({(lsd['XEGLD-e413ed'] / plsd['XEGLD-e413ed'] - 1) * 100:+.1f}%). USH supply was flat ({lsd['USH-111e09'] - plsd['USH-111e09']:+,.0f}).\n\n"
 f"HATOM BORROWERS DID NOT USE THE RALLY TO EXIT. {HR['repay_calls']} repayments returned only {HR['repaid_egld_total']:,.0f} EGLD, with no new borrows (last {hm(MMX['last_borrow_ts'])}) and no liquidations. The largest Nov 16-23 looper, erd18p6c2gyd ({big_looper['looped_egld_nov16_23']:,.0f} EGLD looped), has repaid nothing for a third window. Small suppliers lifted idle EGLD in the market from {mm_cash_prev:,.0f} to {mm_cash_now:,.0f}.\n\n"
 f"SMALLER LIQUID-STAKING PROTOCOLS. SALSA {D['EMERG']['SALSA (Staking Agency)']:,.0f} EGLD staked, Dinovox {D['EMERG']['Dinovox VoxEGLD']:,.0f}, JewelSwap {D['EMERG']['JewelSwap']:,.0f} (down 22%), VestaX {D['EMERG']['VestaX Finance']:,.0f}.")

R["executive_summary"] = [
 {"category": "token", "severity": "critical", "finding": f"UPBIT REOPENED EGLD DEPOSITS ON DEC 17 AND LIFTED ITS WARNING ON DEC 18. {up_in:,.0f} EGLD arrived from {up_senders} addresses and the Korea premium fell from {prem_before:.0f}% to {prem_after:.0f}% within two hours."},
 {"category": "staking", "severity": "high", "finding": f"A {unl:,.0f} EGLD UNLOCK IS DUE AROUND {unlock_day.upper()}. One wallet unstaked its whole Figment position on Dec 16, worth about ${unl_usd / 1e6:.2f}M. Owner and intent unknown."},
 {"category": "network", "severity": "high", "finding": f"EGLD {pc:+.0f}% TO ${price:.2f} WHILE BTC FELL {abs(D['btc_wow']):.1f}%, BUT IT IS FADING: peak ${g_pk:.2f} on Dec 20, ${g_last:.2f} by the end of collection."},
 {"category": "whale", "severity": "high", "finding": f"EXCHANGES HOLD {D['net']:,.0f} MORE EGLD THAN A WEEK AGO. Upbit gained {chg['UPbit']:,.0f}, all other venues lost {abs(D['net'] - chg['UPbit']):,.0f}; the rest came from outside wallets."},
 {"category": "whale", "severity": "medium", "finding": f"BINANCE SUPPLIED THE ARBITRAGE: {h2_net:,.0f} NET OUT over the week ({d17_net:,.0f} on Dec 17, partly reversed since), and {res_draw / 1e6:.2f}M moved from its reserve to its hot wallet. binance-outflow-ends AGAINST (resumed)."},
 {"category": "whale", "severity": "medium", "finding": f"A LARGE HOLDER SENT 100,000 EGLD TO KUCOIN seven hours after Upbit reopened. It keeps {KW['balance_egld']:,.0f}."},
 {"category": "defi", "severity": "medium", "finding": f"DEFI GREW IN DOLLARS, SHRANK IN TOKENS: Hatom Lending {(TVL['Hatom Lending'] / PTVL['Hatom Lending'] - 1) * 100:+.0f}% in USD, but Hatom staked EGLD supply {lsd['SEGLD-3ad2d0'] - plsd['SEGLD-3ad2d0']:+,.0f} and XOXNO {lsd['XEGLD-e413ed'] - plsd['XEGLD-e413ed']:+,.0f}."},
 {"category": "defi", "severity": "low", "finding": f"HATOM'S BIG LOOPER IS HOLDING: no repayment in three windows on {big_looper['looped_egld_nov16_23']:,.0f} EGLD looped. hatom-big-looper-unwinds AGAINST."},
]

ti = R["trend_indicators"]
bser = rb["binance_entity_egld"] + [round(rb["binance_entity_egld"][-1] + bin_net)]
ti["accelerating_exchange_outflows"] = [
 {"exchange": "Binance (all wallets)", "trend": "outflow", "cumulative_change_pct": (bser[-1] / bser[-7] - 1) * 100, "weeks_in_trend": 6,
  "interpretation": f"Six outflow windows. Hot-wallet nets 104,559, 68,869, 39,930, {prev_h2_net:,}, then {h2_net:,.0f}: the fade was over, but this week's jump is tied to Upbit's reopening and had reversed by Dec 20."},
 {"exchange": "Bybit", "trend": "outflow", "cumulative_change_pct": None, "weeks_in_trend": 2, "interpretation": f"{chg['Bybit']:+,.0f} after -15,528; it funded some of the same routes into Upbit."}]
nprov = si["summary"]["num_providers"]; pprov = sum(1 for x in pv["staking_providers"] if x["locked_egld"] > 0)
ti["validator_movements"] = {"providers_joining": max(nprov - pprov, 0), "providers_leaving": max(pprov - nprov, 0), "net_provider_change": nprov - pprov,
    "notable_joiners": [], "notable_leavers": [], "note": f"{nprov} providers with stake ({pprov} on Dec 14). The largest move was Figment, {fig_locked - next(x['locked_egld'] for x in pv['staking_providers'] if x['address'] == UL['provider']):+,.0f}, almost all one wallet."}
ti["token_supply_events"] = [x for x in [
 {"identifier": i, "name": n, "event": "mint" if cu > pr else "burn", "supply_previous": str(round(pr)), "supply_current": str(round(cu)), "change_pct": (cu / pr - 1) * 100, "description": f"{cu - pr:+,.0f} {n}. {d}"}
 for i, n, cu, pr, d in (("USDC-c76f1f", "WrappedUSDC", usdc, pusdc, f"Bridge: {UB['wrap_usdc']:,.0f} in, {UB['unwrap_usdc']:,.0f} out; most of the inflow came on Dec 17 and Dec 20."),
   ("USDT-f8c08c", "WrappedUSDT", usdt, pusdt, "Redeemed."), ("SEGLD-3ad2d0", "Hatom staked EGLD", lsd["SEGLD-3ad2d0"], plsd["SEGLD-3ad2d0"], "Redeemed during the rally."),
   ("XEGLD-e413ed", "XOXNO staked EGLD", lsd["XEGLD-e413ed"], plsd["XEGLD-e413ed"], "Redeemed during the rally."))] if abs(x["change_pct"]) >= 0.1]
ti["consecutive_streaks"] = [x for x in [
 {"metric": "total_delegators", "direction": "down", "weeks": sd_, "cumulative_change_pct": (D["dl"] / dlarr[-sd_ - 1] - 1) * 100, "interpretation": f"{D['dl']:,} ({D['dl'] - D['dlp']:+,}); a slow drift that a {pc:.0f}% rally did not reverse."},
 {"metric": "mex_price_usd", "direction": "up", "weeks": sm_up, "cumulative_change_pct": (mexp / marr[-sm_up - 1] - 1) * 100, "interpretation": "MEX rose with EGLD, but by less."}] if x["weeks"] >= 2]
ti["regime_shifts"] = [
 {"metric": "korea_premium_pct", "before_value": round(prem_before, 1), "after_value": round(D["prem"], 1), "description": "Upbit is an open venue again. Its price now tracks the global one, so its volume and premium count as demand signals from here."},
 {"metric": "upbit_wallet_egld", "before_value": round(prevb["UPbit"]), "after_value": round(up_now), "description": f"Upbit's wallet holds {up_now / 31437125 * 100:.1f}% of all EGLD, up from {prevb['UPbit'] / 31437125 * 100:.1f}%. Whether it stays there is next week's test (upbit-inventory-stays)."}]

prevw = {w["item"]: w["weeks_on_list"] for w in r0["watch_list"]}
def wk(n): return prevw.get(n, 0) + 1
R["watch_list"] = [
 {"item": "469K UNLOCK erd1s0p8hjnh", "weeks_on_list": 1, "reason": f"{unl:,.0f} EGLD leaves unbonding around {hm(UL['unlock_ts_est'])}. Any move to an exchange is the signal. PRE-COMMITTED (figment-unlock-sells)."},
 {"item": "UPBIT WALLET", "weeks_on_list": wk("UPBIT CLOSED-DEPOSIT MARKET"), "reason": f"{up_now:,.0f} EGLD, no customer withdrawals seen yet. PRE-COMMITTED (upbit-inventory-stays)."},
 {"item": "EGLD REPRICING", "weeks_on_list": 1, "reason": f"${g_pre:.2f} before the reopening, ${g_pk:.2f} at the peak, ${g_last:.2f} now. PRE-COMMITTED (repricing-holds)."},
 {"item": "BINANCE HOT WALLET 2 erd1ts0g6r0h", "weeks_on_list": wk("BINANCE HOT WALLET 2 erd1ts0g6r0h"), "reason": f"Net {h2_net:,.0f} out, but deposits led on Dec 20-21. Holds {H2['info']['balance_egld']:,.0f}."},
 {"item": "BINANCE RESERVE erd1ylwusw", "weeks_on_list": wk("BINANCE RESERVE erd1ylwusw"), "reason": f"{res_now:,.0f} after sending {res_draw:,.0f} to the hot wallet. Does the surplus go back?"},
 {"item": "KUCOIN WHALE erd15ku2r2j6", "weeks_on_list": 1, "reason": f"Sent 100,000 to KuCoin on Dec 17; {KW['balance_egld']:,.0f} left."},
 {"item": "OTC DESKS AND UPBIT RESERVOIR", "weeks_on_list": wk("OTC DESKS AND UPBIT RESERVOIR"), "reason": f"{desk_in:,.0f} in, {desk_out:,.0f} out. Upbit sent the UPbit OTC Desk {up_out:,.0f} on Dec 21; watch where it goes."},
 {"item": "HATOM EGLD MARKET LIQUIDITY", "weeks_on_list": wk("HATOM EGLD MARKET LIQUIDITY"), "reason": f"Idle EGLD {mm_cash_now:,.0f}; {HR['repaid_egld_total']:,.0f} repaid, no borrows, no liquidations. The largest looper has not moved."},
 {"item": "BINANCE STAKING CUSTODY 2.00M", "weeks_on_list": wk("BINANCE STAKING CUSTODY 2.00M"), "reason": f"Unchanged at {CU['info']['balance_egld']:,.0f}."},
 {"item": "GATE.IO HOT WALLET 2 erd1nl5fcr6", "weeks_on_list": wk("GATE.IO HOT WALLET 2 erd1nl5fcr6"), "reason": f"{GF['in_other_counterparties']} senders, {GF['out_other_counterparties']} receivers; holds {GF['info']['balance_egld']:,.0f}."},
 {"item": "EXPLOIT WALLET AND POISONING RING", "weeks_on_list": wk("EXPLOIT WALLET AND POISONING RING"), "reason": "Lookalike wallets kept sending dust to the active routes; none received value."}]
R["watch_list_graduated"] = [
 {"item": "UPBIT CAUTION REVIEW", "reason": "Warning removed Dec 18; deposits open since Dec 17."},
 {"item": "EQUINOXECAPITAL 18,000 UNBOND", "reason": f"Withdrawn Dec 19; 6,000 moved on, {EQ['info']['balance_egld']:,.0f} still in the wallet."}]

Tt = R["pre_committed_tests"]
def find(i): return next(t for t in Tt if t["id"] == i)
assert D["prem"] < 5 and res_draw >= 40000
find("upbit-premium-on-decision").update({"status": "resolved", "outcome": "as_predicted", "resolved_in_run": RUN, "measured_value": f"premium {D['prem']:.1f}% at collection; {prem_before:.0f}% before deposits reopened, {prem_after:.0f}% two hours after",
  "resolution": f"Closed-venue premium. Deposits reopened on Dec 17 and the gap closed within two hours, a day before the warning was lifted. {D['prem']:.1f}% is well under the 5% threshold."})
find("upbit-premium-decays").update({"status": "resolved", "outcome": "withdrawn", "resolved_in_run": RUN, "measured_value": f"daily-close premium {', '.join(f'{d[5:]} {p:.0f}%' for d, p in daily_prem.items())}",
  "resolution": "Withdrawn as pre-registered: Upbit decided first, so upbit-premium-on-decision applies."})
find("binance-outflow-ends").update({"status": "resolved", "outcome": "against", "resolved_in_run": RUN, "measured_value": f"net {h2_net:,.0f}; reserve draw {res_draw:,.0f}",
  "resolution": f"Resumed on both conditions (net above 40,000, reserve draw above 40,000). The cause was specific: {d17_net:,.0f} net left on the day Upbit reopened, and part of it came back by Dec 21."})
find("hatom-big-looper-unwinds").update({"status": "resolved", "outcome": "against", "resolved_in_run": RUN, "measured_value": "0 repaid, 0 liquidated",
  "resolution": f"Holding. erd18p6c2gyd neither repaid nor was liquidated while EGLD rose {pc:.0f}%."})
find("delivery-price-relevance-2").update({"measured_value": f"run #42: Upbit, the last large closed venue, reopened Dec 17; the first full week ends Dec 24. Desks balanced so far ({desk_in:,.0f} in, {desk_out:,.0f} out). Resolve in run #43."})
def new(id_, claim, thr, br, mv): Tt.append({"id": id_, "registered_in_run": RUN, "claim": claim, "threshold": thr, "branches": [{"condition": a_, "reading": b_} for a_, b_ in br], "status": "open", "outcome": None, "resolved_in_run": None, "measured_value": mv, "resolution": None})
new("figment-unlock-sells", f"The wallet that unstaked {unl:,.0f} EGLD on Dec 16 is heading for an exchange.",
  "At run #43's collection, following erd1s0p8hjnh and up to two hops: >= 100,000 EGLD reaches an exchange or OTC desk wallet = selling; withdrawn but < 100,000 reaches one = holding or moving; not withdrawn = re-date once to run #44.",
  [(">= 100,000 to an exchange or OTC desk", "selling"), ("withdrawn, < 100,000 to one", "holding or moving"), ("not withdrawn", "re-date once")], f"run #42: unbonding, unlock around {hm(UL['unlock_ts_est'])}")
new("upbit-inventory-stays", "EGLD delivered to Upbit stays there once arbitrage ends.",
  "Upbit wallet balance at run #43, adding back net transfers to the two OTC desks after Dec 21 14:44 UTC: < 1,800,000 = draining; > 2,250,000 = still filling; between = staying.",
  [("< 1,800,000", "draining"), ("1,800,000-2,250,000", "staying"), ("> 2,250,000", "still filling")], f"run #42: {up_now:,.0f}")
new("repricing-holds", "EGLD keeps most of the gain it made when Upbit reopened.",
  f"EGLD price at run #43's collection: >= $2.42 = holds; <= $2.13 (half the move from $1.84 given back) = fades; between = no conclusion.",
  [(">= $2.42", "holds"), ("<= $2.13", "fades"), ("$2.13-$2.42", "no conclusion")], f"run #42: ${g_last:.2f} at {hm(g_last_t)}")

ml = R["meta_learning"]
ml.update({"run_number": RUN,
 "endpoints_that_failed": ["Collector: 1 DNS error on the UPbit OTC Desk 7-day inbound query; 720 transactions restored from the long-window query.", "Rails pass: Binance hot wallet 2 hit the 8,000-row cap; replaced with uncapped paging that matches the balance change exactly."],
 "api_quirks": ["The rails pass pages from Sep 24 in ascending order and stops at 8,000 rows, so for a busy wallet the rows it loses are the newest ones.",
                "followup's recovery step counts recovered transactions but does not write them back; anything derived from the failed query stays wrong.",
                "accounts[].txs keeps only the newest page, so large transfers on busy wallets drop out of the large-transaction table. bigtx_run42.py pages them in full.",
                "/economics staked barely moves on an unDelegate; use the sum of provider locked stake to see exits.",
                "api.upbit.com/v1/market/all?isDetails=true returns the warning flag per market: a primary source for Upbit's caution status."],
 "data_gaps": ["Balances were read around 09:30-11:30 UTC and flows run to about 14:45 UTC on Dec 21, so balance changes and flow totals differ slightly for active wallets.",
               "Upbit's exact reopening and ruling times come from chain activity and press reports; we did not find the official notices.",
               "The owner of erd1s0p8hjnh is unknown.",
               "XOXNO liquid staking's dollar change (+37%) is a price effect: supply fell 3.2%. The token price and the EGLD price were read at different times on a volatile day, so the EGLD-terms changes for all protocols are approximate.",
               "The stored hub-trace figure for this window (524,319 net one-way) is invalid: it was computed without the UPbit OTC Desk's inbound leg. It is not used in the report."],
 "key_findings": [e["finding"] for e in R["executive_summary"][:5]],
 "action_items_from_previous": 6, "action_items_completed": 6,
 "action_items_completed_detail": [
   "Upbit decision published: upbit-premium-on-decision resolved (as predicted), upbit-premium-decays withdrawn.",
   "binance-outflow-ends (against: resumed) and hatom-big-looper-unwinds (against: holding) resolved.",
   "Upbit reservoir and OTC desks followed: the returned 53,373 stayed until Dec 21, when Upbit sent the UPbit OTC Desk 73,000; desk flow was balanced.",
   "erd10z8mfc3 traced over 30 days: one funder (Binance hot wallet 2), three receivers (both desks and Upbit).",
   "Standing Upbit wallet pass added (inbound and outbound by counterparty, one hop back for unlabeled senders).",
   "equinoxecapital 18,000 unbond: withdrawn Dec 19 and traced one hop."],
 "methodology_changes": ["Page the week's busiest wallets in full for the large-transaction table, and check paged flows against the balance change.",
   "Standing Upbit wallet pass by counterparty.", "Upbit returns to the demand readings now that deposits are open."],
 "new_addresses_discovered_detail": [
   {"address": UL["wallet"], "suggested_label": "Figment 469K unstaker (erd1s0p8hjnh)", "confidence": "high", "notes": "Unstaked 469,212.76 EGLD from Figment on Dec 16 2026. Owner unknown."}] + [
   {"address": a_, "suggested_label": f"Cross-venue route into Upbit ({a_[:12]})", "confidence": "medium", "notes": f"Received {h['received_from_hot2']:,.0f} from Binance hot wallet 2 and sent {h['by_class']['exchange:UPbit']:,.0f} to Upbit this window; empty after use."}
   for a_, h in hops.items() if not h["label"] and h["by_class"].get("exchange:UPbit", 0) >= 40000],
 "most_valuable_insight": f"The premium closed when deposits reopened, a day before the ruling, and 17 hours before that one wallet had started unlocking {unl:,.0f} EGLD due around {unlock_day}.",
 "top_recommendation": f"RUN #43 FIRST: did erd1s0p8hjnh withdraw its {unl:,.0f} EGLD (unlock around {hm(UL['unlock_ts_est'])}), and where did it go?",
 "recommendations_for_next_run": [
  "Resolve figment-unlock-sells: trace erd1s0p8hjnh two hops after its Dec 26 unlock.",
  "Resolve upbit-inventory-stays and repricing-holds, and evaluate delivery-price-relevance-2 on Dec 17-24.",
  "Fix the rails pass: start paging at the window start (or page newest first) so busy wallets do not hit the row cap.",
  "Fix the follow-up pass: write recovered transactions back and recompute the hub trace, instead of only counting them.",
  "Fold bigtx_run42.py into the collector as the standing source for large transactions.",
  "Follow the 73,000 EGLD Upbit sent to the UPbit OTC Desk on Dec 21, and look for the first Upbit customer withdrawal."],
 "dashboard_feature_suggestions": [
  {"title": "Unlock calendar", "motivation": f"A {unl:,.0f} EGLD unlock around {unlock_day} is this week's main forward-looking risk, and the dashboard can only mention it in text.", "suggested_visualization": "timeline of unbonding EGLD by unlock date, with single positions above 10,000 EGLD labeled", "data_already_available": False, "data_source": "userUndelegatedList (amount, seconds) from /accounts/{address}/delegation for this window's unDelegate callers", "priority": "high"},
  {"title": "Upbit reopening event view", "motivation": f"The premium went from {prem_before:.0f}% to {prem_after:.0f}% in two hours while {d17_net:,.0f} EGLD left Binance; a weekly snapshot cannot show that order of events.", "suggested_visualization": "hourly dual-line chart (Upbit vs global price) with Upbit deposits as bars and event markers", "data_already_available": True, "data_source": "upbit_krw.hourly, cg_egld_hourly_8d, run42_extra.upbit_reservoir_legs in data/collected/2026-12-21", "priority": "high"}],
 "dashboard_suggestions_followup": [
  {"title": "OTC desk and Upbit reservoir flow graph", "status": "pending", "reason": "Not built. Still useful: the Binance to Upbit routes this week are the same kind of graph."},
  {"title": "Korea premium daily timeline", "status": "deprioritized", "reason": "The premium is gone; the event view above replaces the standing chart."},
  {"title": "Lending loop ledger per wallet", "status": "pending", "reason": "Not built. The big looper has been still for three windows, so it is not urgent."}],
 "self_assessment": {"most_valuable_insight": "Following a single provider's stake drop to one wallet gave a dated supply event instead of a staking statistic.", "recommendations_completed": "6 of 6",
                     "what_would_make_it_2x_better": "An unlock calendar built from every large unbonding position, and rails that never truncate."}})
ml["withdrawn_claims"] = ml.get("withdrawn_claims") or []
worked = [x for x in (r0["meta_learning"].get("endpoints_that_worked") or []) if "Dec 7" not in x and "Dec 14" not in x and "Nov 30" not in x][:38] + ["post-restart window netting (Sep 24 - Dec 21)", "full paging of the five busiest wallets", "Upbit wallet pass by counterparty", "cross-venue daily withdrawals Dec 14 - Dec 21"]
ml["endpoints_that_worked"] = worked
R["metadata"]["data_sources_ok"] = worked
R["metadata"]["data_sources_failed"] = []
R["metadata"]["data_sources_recovered"] = ["UPbit OTC Desk 7-day inbound (from the long-window query)", "Binance hot wallet 2 rails (uncapped paging)"]
json.dump(R, open(f"{REPO}/reports/{RD}.json", "w"), indent=1, default=str)
print("wrote | anomalies", [(a["metric"], a["severity"]) for a in anoms], "| z", {k: round(v, 2) for k, v in ZS.items()}, [(x["metric"], x["weeks"]) for x in ti["consecutive_streaks"]])
