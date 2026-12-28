#!/usr/bin/env python3
"""Run #43 stage 2: z-scores, narrative, trends, tests, meta_learning. Reads stage1.json, writes reports/2026-12-28.json.
Every figure in the prose is formatted from the collected snapshot or the stage-1 digest."""
import json, statistics, sys
from datetime import datetime, timezone
sys.path.insert(0, "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent/scripts")
from report_template import load_previous
REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"
S = "/private/tmp/claude-501/s/065947074633/scratchpad"
RD = "2026-12-28"; RUN = 43
R = json.load(open(f"{S}/stage1.json")); D = json.load(open(f"{S}/digest43.json"))
c = json.load(open(f"{REPO}/data/collected/{RD}.json")); pv = load_previous(RD)
r0 = json.load(open(f"{REPO}/reports/2026-12-21.json")); L = json.load(open(f"{REPO}/data/learnings.json")); L["runs"] = [x for x in L["runs"] if x["date"] < RD]
kn = json.load(open(f"{REPO}/data/known-addresses.json"))
LM = {a: (m.get("name"), m.get("category")) for s_ in kn.values() if isinstance(s_, dict) for a, m in s_.items() if isinstance(m, dict) and a.startswith("erd1")}
rb = L["runs"][-1]["running_baselines"]; WIN = c["_period"]["window_start_ts"]
price, pc, rel = D["price"], D["pc"], D["rel"]
T = c["run43_traces"]; A = c["run43_adhoc"]; H2 = A["hot2"]; X = c["run43_extra"]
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
MMX = X["hatom_mm_transfers"]; GF = X["gate_fresh_wallet"]; UR = X["upbit_reservoir_legs"]; UL = c["run43_unlock"]; HW = c["run43_hub_dec17_24"]; DEP = c["run43_depositors"]
CAL = c["run43_unlock_calendar"]; HT = c["otc_hub_trace"]["venue_netting"]; HO, HI, HN = HT["outbound_by_venue"], HT["inbound_by_venue"], HT["net_by_venue"]
days = H2["days"]; h2_wd, h2_dep = H2["withdrawals_egld"], H2["deposits_egld"]; h2_net = h2_wd - h2_dep
YL = A["ylw"]; CU = A["custody"]; res_now = YL["info"]["balance_egld"]; res_draw = YL["out_to_binance_egld"]
prev_h2_net = rb["binance_hot_wallet_net_outflow_egld"][-1]
mm_cash_now = MMX["balance_egld"]; mm_cash_prev = rb["hatom_egld_mm_idle_egld"][-1]
liq_calls = HM.get("liquidateBorrow", {}).get("n", 0)
big_looper = max(HR["by_wallet"], key=lambda r: r["looped_egld_nov16_23"])
assert big_looper["wallet"].startswith("erd18p6c2gyd") and big_looper["repaid_egld_window"] == 0 and liq_calls == 0
lsd = {t: float(c["tvl_tokens"][t]["supply"]) for t in ("SEGLD-3ad2d0", "XEGLD-e413ed", "USH-111e09")}; plsd = pv["lsd_supply"]
TVL = D["TVL"]; PTVL = pv["defi_tvl"]
def legsum(k): return sum(int(t.get("value") or 0) / 1e18 for v in c[k].values() for t in v["txs"] if t["timestamp"] >= WIN)
desk_out, desk_in = legsum("desk_outbound_paged"), legsum("desk_inbound_paged")
UDESK = "erd1v6x9egd2j5cmr57cugxukfnn647q2zuy57nu68t0y6qpu6ztaypshcxnk5"
desk_now = sum(int(c["accounts"][a]["info"]["balance"]) / 1e18 for a in c["desk_inbound_paged"]); desk_prev = sum(x["balance_egld"] for x in pv["top_accounts"] if x["address"] in c["desk_inbound_paged"])
# Upbit wallet: every withdrawal went to the UPbit OTC Desk
up_in, up_out, up_now = UR["in_egld"], UR["out_egld"], UR["info"]["balance_egld"]
assert [x["to"] for x in UR["out_by_receiver"]] == [UDESK] and abs(prevb["UPbit"] + up_in - up_out - up_now) < 5
up_senders = c["exchange_rails"][UR["address"]]["in"]["distinct_counterparties_in_window"]
up_big = [t for t in c["run43_large_txs"] if t["sender"] == UR["address"]]
up_after = sum(int(t["value"]) / 1e18 for t in up_big if t["timestamp"] > 1797864240); up_adj = up_now + up_after   # Dec 21 14:44 UTC, as pre-registered
assert abs(sum(int(t["value"]) / 1e18 for t in up_big) - up_out) < 1 and up_adj > 2250000
arb_in = sum(x["egld"] for x in UR["in_by_sender"] if any((f["cat"] == "exchange") for f in (UR["unlabelled_sender_backtrace"].get(x["from"]) or {}).get("funders", [])[:1]))
# Binance depositors fed by the two desks
DK = set(c["desk_inbound_paged"])
dsk_r = {}
for t in c["desk_outbound_paged"][UDESK]["txs"]: dsk_r[t["receiver"]] = dsk_r.get(t["receiver"], 0) + int(t["value"]) / 1e18
desk_fed = {a: sum(x["egld"] for x in r["in"] if x["addr"] in DK) for a, r in DEP.items()}
fed = [a for a, v in desk_fed.items() if v >= 0.5 * sum(x["egld"] for x in DEP[a]["in"]) and v > 0]; fed_dep = sum(x["egld"] for x in H2["top_depositors"] if x["from"] in fed)
WBa = next(a for a, r in DEP.items() if (r["label"] or "").startswith("Unknown Whale B")); wb_out = sum(x["egld"] for x in DEP[WBa]["out"] if x["cat"] == "exchange"); wb_bal = int(DEP[WBa]["info"]["balance"]) / 1e18
rl_out = sum(x["egld"] for x in A["rlq"]["out_window"]); rl_bal = A["rlq"]["info"]["balance_egld"]
# Upbit candles vs global hourly
UP = c["upbit_krw"]; ud = {x["candle_date_time_utc"][:10]: x for x in UP["days"]}; uu = {x["candle_date_time_utc"][:10]: x["trade_price"] for x in UP["usdt_days"]}
gser = [(t / 1000, p) for t, p in c["cg_egld_hourly_8d"]["prices"]]; gday = {}
for t, p_ in gser: gday.setdefault(dt(t).strftime("%Y-%m-%d"), []).append(p_)
def uclose(d): return ud[d]["trade_price"] / uu[d]
def uvol(d): return ud[d]["candle_acc_trade_price"] / uu[d] / 1e6
WD = [d for d in sorted(ud) if "2026-12-21" <= d <= RD]
daily_prem = {d: round((uclose(d) / gday[d][-1] - 1) * 100, 1) for d in WD if d in gday}
daily_vol = {d: round(uvol(d), 2) for d in WD}
wk_vol = sum(uvol(d) for d in WD[:7]); pv_vol = sum(uvol(d) for d in ud if "2026-12-14" <= d < "2026-12-21")
gw = [x for x in gser if x[0] >= WIN]; pk_t, g_pk = max(gw, key=lambda x: x[1]); lo_t, g_lo = min(gw, key=lambda x: x[1]); g_last_t, g_last = gser[-1]
unl, unl_usd = UL["undelegated_egld"], UL["undelegated_egld"] * price
assert UL["unbondable_egld"] == unl and not UL["out_since_dec21"]
ob = R["whale_intelligence"]["demand_instruments"]["exchange_orderbook"]
cal_days = {k: v for k, v in CAL["by_day"].items() if k != "ready"}; cal_max = max(cal_days, key=cal_days.get); cal_tot = sum(cal_days.values())
tot_supply = c["economics"]["totalSupply"]

# ---- large transactions from the complete paging
LT = {t["hash"]: t for t in R["whale_intelligence"]["large_transactions"]}
for t in c["run43_large_txs"]:
    if t["txHash"] in LT: continue
    s_, r_ = t["sender"], t["receiver"]; cs, cr = (LM.get(s_) or (None, None))[1], (LM.get(r_) or (None, None))[1]; v = int(t["value"]) / 1e18
    LT[t["txHash"]] = {"hash": t["txHash"], "timestamp": dt(t["timestamp"]).strftime("%Y-%m-%dT%H:%M:%SZ"), "sender": s_, "sender_label": (LM.get(s_) or (None,))[0],
        "receiver": r_, "receiver_label": (LM.get(r_) or (None,))[0], "value_egld": v, "value_usd": v * price,
        "flow_type": "exchange_to_exchange" if cs == cr == "exchange" else "exchange_inflow" if cr == "exchange" else "exchange_outflow" if cs == "exchange" else "whale_to_whale"}
R["whale_intelligence"]["large_transactions"] = sorted(LT.values(), key=lambda t: -t["value_egld"])[:25]

# ---- venue rows: rails are complete this run; check them against the ad-hoc hot wallet pass
rs = ef["rail_status"]
b_r = next(v for v in c["exchange_rails"].values() if "hot wallet 2" in v["label"])
assert abs(b_r["in"]["egld_in_window"] - h2_dep) < 5000 and abs(b_r["out"]["egld_in_window"] - h2_wd) < 5000
rs["by_venue"].append({"venue": "UPbit", "state": "deposits, desk withdrawals", "deposits_egld_txs_7d": UR["in_n"], "deposits_egld_7d": up_in, "withdrawals_egld_txs_7d": UR["out_n"], "withdrawals_egld_7d": up_out})
rs["by_venue"][-1]["state"] = "open"
rs["venues_deposit_only"] = [v for v in rs["venues_deposit_only"] if not v.startswith("UPbit")] + ["UPbit (withdrawals go only to its OTC desk)"]
for w in R["whale_intelligence"]["wallet_changes"]:
    if w["address"].startswith("erd1ylwusw"): w["label"] = "Binance.com reserve wallet erd1ylwusw (refills hot wallet 2)"
    if w["address"].startswith("erd1ts0g6r0h"): w["label"] = "Binance.com hot wallet 2 (erd1ts0g6r0h)"
for e in ef["entity_netting"]:
    if e["entity"] == "Binance": e["interpretation"] = f"{bin_net:+,.0f} on balances; {h2_wd:,.0f} withdrawn vs {h2_dep:,.0f} deposited at hot wallet 2. First inflow after six outflow windows."
    if e["entity"] == "Gate.io": e["wallets_count"] = 2; e["interpretation"] = f"{chg['Gate.io']:+,.0f} on balances; wallet 2 (probable) took {GF['in_other_egld']:,.0f} in and paid {GF['out_other_egld']:,.0f} out."
    if e["entity"] == "UPbit": e["interpretation"] = f"{chg['UPbit']:+,.0f} on balances: {up_in:,.0f} in, {up_out:,.0f} out, all of it to the UPbit OTC Desk."
    if e["entity"] == "Coinbase": e["interpretation"] = f"{chg['Coinbase']:+,.0f} on balances, including {wb_out:,.0f} from Unknown Whale B."
for w in R["whale_intelligence"]["wallet_changes"]:
    if w["address"] == UR["address"]: w["label"] = "UPbit hot wallet"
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
json.dump(BASE, open(f"{S}/baselines43.json", "w"))
json.dump({"daily_prem": daily_prem, "daily_vol": daily_vol, "h2_net": h2_net, "res_draw": res_draw, "desk_in": desk_in, "desk_out": desk_out, "up_in": up_in, "up_now": up_now, "g_last": g_last}, open(f"{S}/extra43_digest.json", "w"))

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
def an(m, cur, prv, sevv, desc): anoms.append({"metric": m, "current_value": cur, "previous_value": prv, "method": "rule_based", "severity": sevv, "description": desc})
an("upbit_to_otc_desk_egld", up_out, 73000.0, "high", f"Upbit sent {up_out:,.0f} EGLD to the UPbit OTC Desk in {UR['out_n']} transfers. The first, 73,000 on Dec 21, was already in last week's report. Upbit's wallet has paid nobody else since it reopened.")
an("egld_minus_btc_pp", rel, D["PREV_REL"], "high", f"EGLD {pc:+.1f}% vs BTC {D['btc_wow']:+.1f}% ({rel:+.1f}pp) between the two snapshots, after {D['PREV_REL']:+.1f}pp last week. Part of this is the starting point: last week's $2.54 was read during the slide from the Dec 20 peak.")
an("matured_unclaimed_unbond_egld", unl, 0.0, "high", f"The {unl:,.0f} EGLD that erd1s0p8hjnh unstaked from Figment can now be withdrawn. As of {hm(UL['checked_ts'])} the wallet had not claimed it and had made no transaction since Dec 16.")
an("binance_entity_flow_egld", bin_net, float(rb["binance_entity_egld"][-1] - rb["binance_entity_egld"][-2]), "medium", f"Binance's wallets gained {bin_net:,.0f} EGLD, the first inflow after six outflow windows. The reserve wallet did not move.")
an("whale_b_exchange_deposit_egld", wb_out, 0.0, "medium", f"Unknown Whale B sent {wb_out:,.0f} EGLD to Coinbase on Dec 26 and keeps {wb_bal:,.0f}.")
R["anomalies"] = anoms

R["network_health"]["analysis"] = (
 f"PRICE. EGLD is ${price:.2f}, {abs(pc):.1f}% below last week's snapshot, while BTC rose {D['btc_wow']:.1f}%. Most of the drop came early: EGLD bottomed at ${g_lo:.2f} on {hm(lo_t)}, recovered to ${g_pk:.2f} on {hm(pk_t)}, and slipped again to ${g_last:.2f} by {hm(g_last_t)}. "
 f"It still trades well above the $1.84 it cost before Upbit reopened on Dec 17.\n\n"
 f"ACTIVITY. {R['network_health']['activity']['transactions_7d']:,} transactions in the window ({R['network_health']['activity']['avg_daily_transactions']:,} a day), {R['network_health']['deltas']['accounts_added']:,} new accounts. All four shards were producing blocks at collection.")
R["whale_intelligence"]["analysis"] = (
 f"UPBIT NOW SUPPLIES THE OTC DESKS. Upbit's wallet sent {up_out:,.0f} EGLD to the UPbit OTC Desk between Dec 21 and Dec 26, and nothing to anyone else. Over the same days {up_senders} addresses sent it {up_in:,.0f}, so its balance slipped by only {abs(chg['UPbit']):,.0f} to {up_now:,.0f}. That is {up_now / tot_supply * 100:.1f}% of all EGLD.\n\n"
 f"THE LOOP. The desk shared Upbit's EGLD with the OTC Distribution Wallet, and the two sent it on, mainly to Binance ({HO['Binance.com']:,.0f}) and Bybit ({HO['Bybit']:,.0f}). At the same time wallets funded by Binance and Bybit carried EGLD back to the desks and to Upbit: the six largest senders into Upbit delivered {arb_in:,.0f}, and each got most of its EGLD from those two exchanges. "
 f"Net of what came back, the desks delivered {HN['Binance.com']:,.0f} to Binance and {HN['Bybit']:,.0f} to Bybit; another {HT['unresolved_out']:,.0f} went to wallets we could not tie to an exchange. The desks hold {desk_now:,.0f} between them, up from {desk_prev:,.0f}, but that is a working float: Upbit's {up_now / 1e6:.2f}M behind it is the real supply.\n\n"
 f"BINANCE TURNED TO INFLOW. Hot wallet 2 took in {h2_dep:,.0f} and paid out {h2_wd:,.0f}, a net gain of {-h2_net:,.0f} after last week's {prev_h2_net:,} outflow. {len(fed)} of its largest depositors were funded mainly by the OTC desks and account for {fed_dep:,.0f} of the deposits. The reserve ({res_now:,.0f}) and staking custody did not move.\n\n"
 f"LARGE HOLDERS SENT EGLD TO EXCHANGES. Unknown Whale B put {wb_out:,.0f} into Coinbase on Dec 26. Last week we read its 126,386 EGLD from Coinbase as a transfer between holders; sending 42% of that amount back within two weeks makes that reading less certain. Separately, the Binance depositor whale erd1rlqdj67qxp sent {rl_out:,.0f} to Binance through a one-use wallet on Dec 23 and keeps {rl_bal:,.0f}. The KuCoin whale did not move.\n\n"
 f"OTHER VENUES. Tracked exchanges lost {abs(D['net']):,.0f} in total: Coinbase {chg['Coinbase']:+,.0f}, Bybit {chg['Bybit']:+,.0f}, Crypto.com {chg['Crypto.com']:+,.0f}, Gate.io {chg['Gate.io']:+,.0f}, KuCoin {chg['KuCoin']:+,.0f}.")
R["whale_intelligence"]["demand_instruments"]["identifiable_bid_status"] = f"No single large buyer is visible. Upbit trades at the global price (premium {D['prem']:.1f}%) and carries {D['up_share']:.0f}% of the EGLD volume CoinGecko tracks."
nprov = si["summary"]["num_providers"]; pprovn = sum(1 for x in pv["staking_providers"] if x["locked_egld"] > 0)
ddel = si["summary"]["total_delegated_egld"] - pv["staking_concentration"]["total_locked_egld"]
mv = sorted(c["provider_movers"], key=lambda m: -abs(m["delta_egld"])); mvt = ", ".join(f"{m['identity']} {m['delta_egld']:+,.0f}" for m in mv[:3])
R["staking_intelligence"]["analysis"] = (
 f"THE 469K UNLOCK HAS MATURED AND NOBODY HAS TOUCHED IT. erd1s0p8hjnh can withdraw {unl:,.0f} EGLD (about ${unl_usd / 1e6:.2f}M) from Figment at any moment. Its last transaction was the unstake on Dec 16. Unstaked EGLD earns nothing, so there is no yield reason to leave it there. We don't know why it has not been claimed.\n\n"
 f"EVERYONE ELSE IS CALM. {ncall} wallets unstaked {undel:,.0f} EGLD, back to a normal week after {rb['unbonding_queue_undelegated_egld_7d'][-1]:,}. {wd['egld_returned_total']:,.0f} was withdrawn from finished unbonds. Among the wallets we checked, {cal_tot:,.0f} EGLD unlocks over the next ten days, at most {cal_days[cal_max]:,.0f} on one day, so the Figment position is still the only unlock that matters for price. "
 f"Delegated stake {ddel:+,.0f} to {si['summary']['total_delegated_egld']:,.0f}. The largest provider moves were {mvt}.\n\n"
 f"STRUCTURE. {nprov} providers with stake; HHI {D['hhi']:.5f}, top-5 {D['top5']:.2f}%, top-10 {D['top10']:.2f}%. Weighted APR {si['summary']['apr_weighted_avg']:.2f}%. Delegators {D['dl'] - D['dlp']:+,} to {D['dl']:,}.")
R["token_activity"]["analysis"] = (
 f"KOREA COOLED. Upbit traded ${wk_vol:.0f}M of EGLD from Dec 21 to Dec 27, down from ${pv_vol:.0f}M the week before, and only ${daily_vol['2026-12-27']:.1f}M on Dec 27. It is still the largest EGLD market we track, at {D['up_share']:.0f}% of volume. Its price has stayed close to the global one: daily closes ran between {min(daily_prem.values()):+.1f}% and {max(daily_prem.values()):+.1f}%, and no Upbit warning or caution flag is set.\n\n"
 f"STABLECOINS LEFT. {UB['unwrap_usdc']:,.0f} USDC was bridged out and {UB['wrap_usdc']:,.0f} in. Wrapped USDC supply {usdc - pusdc:+,.0f} to {usdc:,.0f}; USDT {usdt - pusdt:+,.0f} to {usdt:,.0f}.\n\n"
 f"XEXCHANGE. 24h volume ${D['vol24']:,.0f} (last week's one-day reading ${pv['xexchange']['volume_24h_usd']:,.0f}), {xx['top_pair_dominance_pct']:.0f}% of it {xx['top_pair']}. Pool value ${D['tvl']:,.0f}, {(D['tvl'] / pv['xexchange']['pool_tvl_usd'] - 1) * 100:+.1f}% in dollars and {((D['tvl'] / price) / pv['xexchange']['pool_tvl_egld'] - 1) * 100:+.1f}% in EGLD. MEX {(mexp / pv['xexchange']['mex_price_usd'] - 1) * 100:+.1f}%, more than EGLD's {pc:+.1f}%.")
def tv(k): return f"${TVL[k]:,.0f} ({(TVL[k] / PTVL[k] - 1) * 100:+.1f}%)"
def te(k): return f"{lsd[k] - plsd[k]:+,.0f} ({(lsd[k] / plsd[k] - 1) * 100:+.1f}%)"
EM = D["EMERG"]
R["defi_activity"]["analysis"] = (
 f"LIQUID STAKING KEEPS SHRINKING. Hatom's staked-EGLD token supply changed by {te('SEGLD-3ad2d0')} and XOXNO's by {te('XEGLD-e413ed')}, the second week of redemptions for both, now with a falling price. In dollars Hatom Lending is at {tv('Hatom Lending')}, Hatom Liquid Staking {tv('Hatom Liquid Staking')} and XOXNO liquid staking {tv('XOXNO LSD')}. USH supply {lsd['USH-111e09'] - plsd['USH-111e09']:+,.0f}.\n\n"
 f"HATOM BORROWERS STILL WAITING. {HR['repay_calls']} repayments returned {HR['repaid_egld_total']:,.0f} EGLD, one of them for 1,012. No new EGLD borrows (last {hm(MMX['last_borrow_ts'])}) and no liquidations. The largest Nov 16-23 looper, erd18p6c2gyd ({big_looper['looped_egld_nov16_23']:,.0f} EGLD looped), has repaid nothing for a fourth window. Idle EGLD in the market went from {mm_cash_prev:,.0f} to {mm_cash_now:,.0f}.\n\n"
 f"SMALLER LIQUID-STAKING PROTOCOLS. SALSA {EM['SALSA (Staking Agency)']:,.0f} EGLD staked, Dinovox {EM['Dinovox VoxEGLD']:,.0f}, JewelSwap {EM['JewelSwap']:,.0f}, VestaX {EM['VestaX Finance']:,.0f}: all within 1% of last week.")
R["executive_summary"] = [
 {"category": "whale", "severity": "high", "finding": f"UPBIT NOW SUPPLIES THE OTC DESKS: {up_out:,.0f} EGLD to the UPbit OTC Desk in six days, and nothing to anyone else. The desks passed EGLD on, mainly to Binance and Bybit, while other wallets carried {up_in:,.0f} into Upbit."},
 {"category": "staking", "severity": "high", "finding": f"THE {unl:,.0f} EGLD FIGMENT UNLOCK IS READY BUT UNCLAIMED. About ${unl_usd / 1e6:.2f}M can move at any moment; the wallet has done nothing since Dec 16."},
 {"category": "network", "severity": "high", "finding": f"EGLD {pc:+.1f}% TO ${price:.2f} WHILE BTC ROSE {D['btc_wow']:.1f}%. It gave back part of the Upbit rally but is well above the $1.84 it traded at before."},
 {"category": "whale", "severity": "medium", "finding": f"BINANCE TOOK IN EGLD FOR THE FIRST TIME IN SEVEN WINDOWS: {bin_net:+,.0f}. More than half of all deposits came from wallets fed by the OTC desks."},
 {"category": "whale", "severity": "medium", "finding": f"TWO LARGE HOLDERS SENT EGLD TO EXCHANGES: Unknown Whale B {wb_out:,.0f} to Coinbase (keeps {wb_bal:,.0f}) and erd1rlqdj67qxp {rl_out:,.0f} to Binance (keeps {rl_bal:,.0f})."},
 {"category": "token", "severity": "medium", "finding": f"UPBIT TRADING FELL TO ${wk_vol:.0f}M FROM ${pv_vol:.0f}M in a week, with no premium left ({D['prem']:.1f}%). ${UB['unwrap_usdc'] - UB['wrap_usdc']:,.0f} of USDC, net, left over the bridge."},
 {"category": "defi", "severity": "low", "finding": f"LIQUID STAKING SHRANK AGAIN: Hatom {te('SEGLD-3ad2d0')}, XOXNO {te('XEGLD-e413ed')} in token supply. Hatom's largest looper has still not repaid."}]
assert fed_dep > h2_dep / 2, (fed_dep, h2_dep)

ti = R["trend_indicators"]
ti["accelerating_exchange_outflows"] = [
 {"exchange": "Bybit", "trend": "outflow", "cumulative_change_pct": None, "weeks_in_trend": 3, "interpretation": f"{chg['Bybit']:+,.0f} after -158,515 and -15,528: still falling, but far more slowly."},
 {"exchange": "Crypto.com", "trend": "outflow", "cumulative_change_pct": None, "weeks_in_trend": 2, "interpretation": f"{chg['Crypto.com']:+,.0f} after -70,054."}]
ti["validator_movements"] = {"providers_joining": max(nprov - pprovn, 0), "providers_leaving": max(pprovn - nprov, 0), "net_provider_change": nprov - pprovn, "notable_joiners": [], "notable_leavers": [],
 "note": f"{nprov} providers with stake ({pprovn} on Dec 21). Largest moves: {mvt}. None came near last week's Figment exit."}
ti["token_supply_events"] = [x for x in [
 {"identifier": i, "name": n, "event": "mint" if cu > pr else "burn", "supply_previous": str(round(pr)), "supply_current": str(round(cu)), "change_pct": (cu / pr - 1) * 100, "description": f"{cu - pr:+,.0f} {n}. {d}"}
 for i, n, cu, pr, d in (("USDC-c76f1f", "WrappedUSDC", usdc, pusdc, f"Bridge: {UB['wrap_usdc']:,.0f} in, {UB['unwrap_usdc']:,.0f} out."), ("USDT-f8c08c", "WrappedUSDT", usdt, pusdt, "Net change over the week."),
   ("SEGLD-3ad2d0", "Hatom staked EGLD", lsd["SEGLD-3ad2d0"], plsd["SEGLD-3ad2d0"], "Second week of net redemptions."), ("XEGLD-e413ed", "XOXNO staked EGLD", lsd["XEGLD-e413ed"], plsd["XEGLD-e413ed"], "Second week of net redemptions."))] if abs(x["change_pct"]) >= 0.1]
ti["consecutive_streaks"] = [x for x in [
 {"metric": "total_delegators", "direction": "down", "weeks": sd_, "cumulative_change_pct": (D["dl"] / dlarr[-sd_ - 1] - 1) * 100, "interpretation": f"{D['dl']:,} ({D['dl'] - D['dlp']:+,}). The same slow drift through rallies and declines."}] if x["weeks"] >= 2]
ti["regime_shifts"] = [{"metric": "upbit_outbound_egld", "before_value": 14000, "after_value": round(up_out), "description": "Between the September restart and Dec 21 Upbit sent its OTC desk one transfer, 14,000 EGLD on Oct 8. It is now the main source of new EGLD for the desks. One week of data; next week shows whether it lasts."}]

prevw = {w["item"]: w["weeks_on_list"] for w in r0["watch_list"]}
def wk(n): return prevw.get(n, 0) + 1
R["watch_list"] = [
 {"item": "469K UNLOCK erd1s0p8hjnh", "weeks_on_list": wk("469K UNLOCK erd1s0p8hjnh"), "reason": f"{unl:,.0f} EGLD ready to withdraw, unclaimed. A withdraw call is the first signal, an exchange transfer the second. Test re-dated to run #44 (figment-unlock-sells)."},
 {"item": "UPBIT WALLET", "weeks_on_list": wk("UPBIT WALLET"), "reason": f"{up_now:,.0f} EGLD. Watch the flow to its OTC desk ({up_out:,.0f} this week). PRE-COMMITTED (upbit-feeds-desks)."},
 {"item": "OTC DESKS AND UPBIT RESERVOIR", "weeks_on_list": wk("OTC DESKS AND UPBIT RESERVOIR"), "reason": f"{desk_in:,.0f} in and {desk_out:,.0f} out, counting {HT['gross_in'] and sum(int(t['value']) / 1e18 for t in c['desk_outbound_paged'][UDESK]['txs'] if t['receiver'] in DK):,.0f} passed between the two desks. They hold {desk_now:,.0f}."},
 {"item": "BINANCE HOT WALLET 2 erd1ts0g6r0h", "weeks_on_list": wk("BINANCE HOT WALLET 2 erd1ts0g6r0h"), "reason": f"Net {-h2_net:,.0f} in; holds {H2['info']['balance_egld']:,.0f}. PRE-COMMITTED (binance-inflow-continues)."},
 {"item": "UNKNOWN WHALE B erd1at3jm3xv", "weeks_on_list": 1, "reason": f"{wb_out:,.0f} to Coinbase on Dec 26, {wb_bal:,.0f} left. PRE-COMMITTED (whale-b-keeps-selling)."},
 {"item": "EGLD REPRICING", "weeks_on_list": wk("EGLD REPRICING"), "reason": f"${price:.2f}: between the $2.13 and $2.42 marks set last week."},
 {"item": "BINANCE RESERVE erd1ylwusw", "weeks_on_list": wk("BINANCE RESERVE erd1ylwusw"), "reason": f"{res_now:,.0f}, no movement. The 1.33M moved out on Dec 17 has not gone back."},
 {"item": "BINANCE DEPOSITOR WHALE erd1rlqdj67qxp", "weeks_on_list": 1, "reason": f"Sent {rl_out:,.0f} to Binance on Dec 23; {rl_bal:,.0f} left."},
 {"item": "KUCOIN WHALE erd15ku2r2j6", "weeks_on_list": wk("KUCOIN WHALE erd15ku2r2j6"), "reason": f"No transfers this week; {KW['balance_egld']:,.0f} left."},
 {"item": "HATOM EGLD MARKET LIQUIDITY", "weeks_on_list": wk("HATOM EGLD MARKET LIQUIDITY"), "reason": f"Idle EGLD {mm_cash_now:,.0f}; {HR['repaid_egld_total']:,.0f} repaid, no borrows, no liquidations."},
 {"item": "BINANCE STAKING CUSTODY 2.00M", "weeks_on_list": wk("BINANCE STAKING CUSTODY 2.00M"), "reason": f"Still {CU['info']['balance_egld']:,.0f}."},
 {"item": "GATE.IO HOT WALLET 2 erd1nl5fcr6", "weeks_on_list": wk("GATE.IO HOT WALLET 2 erd1nl5fcr6"), "reason": f"{GF['in_other_counterparties']} senders, {GF['out_other_counterparties']} receivers; down {abs(chg['Gate.io']):,.0f} to {GF['info']['balance_egld']:,.0f}."},
 {"item": "EXPLOIT WALLET AND POISONING RING", "weeks_on_list": wk("EXPLOIT WALLET AND POISONING RING"), "reason": f"The two desk lookalikes sent dust to {sum(v['distinct_targets_30d'] for v in c['address_poisoning'].values())} targets in 30 days; neither received any value."}]
R["watch_list_graduated"] = []

Tt = R["pre_committed_tests"]
def find(i): return next(t for t in Tt if t["id"] == i)
N = HW["venue_netting"]
assert N["net_one_way"] <= 300000 and 2.13 < price < 2.42
find("delivery-price-relevance-2").update({"status": "resolved", "outcome": "inconclusive", "resolved_in_run": RUN, "measured_value": f"Dec 17 09:32 to Dec 24 09:32 UTC: {N['net_one_way']:,.0f} net one-way ({N['gross_out']:,.0f} gross out); EGLD {HW['price']['elrond-erd-2']['change_pct']:+.1f}%, BTC {HW['price']['bitcoin']['change_pct']:+.1f}%",
 "resolution": f"Not evaluable, as pre-registered: delivery of {N['net_one_way']:,.0f} is below the 300,000 the test needs. EGLD beat BTC by {HW['egld_minus_btc_pp']:.1f} points in that week."})
find("upbit-inventory-stays").update({"status": "resolved", "outcome": "inconclusive", "resolved_in_run": RUN, "measured_value": f"{up_now:,.0f} in the wallet; {up_adj:,.0f} after adding back {up_after:,.0f} sent to the UPbit OTC Desk",
 "resolution": f"The registered figure ({up_adj:,.0f}) lands in the 'still filling' branch, but the rule was badly built. It adds back EGLD that went to the desks, and part of that EGLD returned to Upbit through Binance and Bybit, so it is counted twice. The wallet itself fell by {abs(chg['UPbit']):,.0f}. We draw no conclusion and replace the test with one on the flow to the desks."})
find("repricing-holds").update({"status": "resolved", "outcome": "inconclusive", "resolved_in_run": RUN, "measured_value": f"${price:.2f} at the snapshot, ${g_last:.2f} at {hm(g_last_t)}",
 "resolution": f"${price:.2f} is between the two marks ($2.13 and $2.42). EGLD kept more than half of the reopening gain but not the level it had when the test was set."})
find("figment-unlock-sells").update({"measured_value": f"run #43: matured, not withdrawn as of {hm(UL['checked_ts'])}",
 "threshold": "Re-dated once, from run #43 to run #44 (the 'not withdrawn' branch fired). At run #44's collection, following erd1s0p8hjnh and up to two hops: >= 100,000 EGLD reaches an exchange or OTC desk wallet = selling; withdrawn but < 100,000 reaches one = holding or moving; still not withdrawn = close as inconclusive."})
def new(id_, claim, thr, br, mv_): Tt.append({"id": id_, "registered_in_run": RUN, "claim": claim, "threshold": thr, "branches": [{"condition": a_, "reading": b_} for a_, b_ in br], "status": "open", "outcome": None, "resolved_in_run": None, "measured_value": mv_, "resolution": None})
new("upbit-feeds-desks", "Upbit keeps supplying the OTC desks.", "EGLD sent from Upbit's wallet to the two OTC desks in run #44's window: >= 150,000 = standing supply; < 50,000 = it was a one-off; between = no conclusion.",
 [(">= 150,000", "standing supply"), ("< 50,000", "one-off"), ("50,000-150,000", "no conclusion")], f"run #43: {up_out:,.0f}")
new("binance-inflow-continues", "Binance stays a net receiver of EGLD.", "Deposits minus withdrawals at Binance hot wallet 2 in run #44's window, Binance's own wallets excluded: >= +20,000 = inflow continues; <= -20,000 = back to outflow; between = balanced, no conclusion.",
 [(">= +20,000", "inflow continues"), ("<= -20,000", "back to outflow"), ("between", "no conclusion")], f"run #43: {-h2_net:+,.0f}")
new("whale-b-keeps-selling", "Unknown Whale B is selling down its position.", "EGLD from erd1at3jm3xv to an exchange, directly or one hop away, in run #44's window: >= 25,000 = selling down; none = paused; between = no conclusion.",
 [(">= 25,000", "selling down"), ("none", "paused"), ("0-25,000", "no conclusion")], f"run #43: {wb_out:,.0f} to Coinbase on Dec 26")

ml = R["meta_learning"]
ml.update({"run_number": RUN,
 "endpoints_that_failed": ["Collector: 2 provider scans hit the rate limit (HTTP 429); both re-paged in full and the unstaking totals recomputed (+160 EGLD unstaked, +159 withdrawn).", "Liquid-staking discovery missed Dinovox; its stake was read directly from the delegation endpoint."],
 "api_quirks": ["Two request streams at once are enough to trigger HTTP 429 in the collector's provider scan. Errors were logged, not silent, and were repaired.",
  "Last week's five-hour collector run was the Mac sleeping, not the API: kept awake, the full collection took under an hour.",
  "A matured unbond stays in userUndelegatedList with seconds = 0 and shows as userUnBondable until the wallet calls withdraw."],
 "data_gaps": ["We do not know who owns erd1s0p8hjnh.",
  "DeFi token prices and the EGLD price are read at different times, so dollar changes for liquid staking are approximate; token supply is the firmer measure.",
  f"We can't rule out that the UPbit OTC Desk serves some Upbit withdrawals, but it does not look like retail: it paid {len(dsk_r)} addresses this week and only {sum(1 for v in dsk_r.values() if v < 100)} got less than 100 EGLD.",
  "Last week's flow totals ran to Dec 21 14:43 UTC and this week's start at 09:29, so about five hours of transfers, including Upbit's 73,000, are in both reports. Balance changes do not overlap.",
  f"{HT['unresolved_out']:,.0f} EGLD of desk deliveries went to wallets we could not tie to an exchange.",
  "Balances were read around 09:10 UTC and flows run to about 09:15 UTC on Dec 28, so the two agree closely; traces ran until 10:20 UTC."],
 "key_findings": [e["finding"] for e in R["executive_summary"][:5]], "action_items_from_previous": 6, "action_items_completed": 6,
 "action_items_completed_detail": ["figment-unlock-sells: the unbond matured but was not withdrawn; re-dated once to run #44.",
  "upbit-inventory-stays, repricing-holds and delivery-price-relevance-2 resolved, all inconclusive.",
  "Rails pass confirmed: no wallet reported an error, and Upbit and Binance flows match their balance changes.",
  "Desk write-back fix kept; no desk query failed this week, so the recovery path was not exercised.",
  "Large transactions now come from the rails pass, which pages every tracked exchange wallet in full.",
  "The 73,000 EGLD was followed: it was the first of six Upbit transfers to its OTC desk. No customer withdrawal from Upbit's wallet yet."],
 "methodology_changes": ["Large transactions are taken from the rails pass instead of a separate script.", "Rails and balances now share one start time, so flows can be checked against balance changes.",
  "Provider scans that fail are repaired and every total built on them is recomputed.", "Do not add back a flow that can return by another route: it double-counts (upbit-inventory-stays)."],
 "new_addresses_discovered_detail": [{"address": a_, "suggested_label": f"OTC desk to Binance router ({a_[:12]})", "confidence": "high", "notes": f"Received {desk_fed[a_]:,.0f} EGLD from the two OTC desks this window and sent {sum(x['egld'] for x in DEP[a_]['out'] if x['cat'] == 'exchange'):,.0f} to Binance hot wallet 2; empty after use."} for a_ in fed if not DEP[a_]["label"]],
 "most_valuable_insight": f"Upbit's wallet pays only its OTC desk ({up_out:,.0f} EGLD this week), which makes Upbit's {up_now / 1e6:.2f}M the supply behind the desks.",
 "top_recommendation": f"RUN #44 FIRST: has erd1s0p8hjnh withdrawn its {unl:,.0f} EGLD, and where did it go?",
 "recommendations_for_next_run": ["Resolve figment-unlock-sells (final date) by following erd1s0p8hjnh two hops.", "Resolve upbit-feeds-desks, binance-inflow-continues and whale-b-keeps-selling.",
  "End every flow pass at the balance snapshot time, so two weekly reports never count the same transfer.",
  "Run long passes under caffeinate, and give the provider scan the API to itself: start the parallel passes only after it finishes.", "Seed the liquid-staking discovery with every contract found last week so none can drop out.",
  "Trace where the desk deliveries we could not attribute ended up."],
 "dashboard_feature_suggestions": [
  {"title": "Upbit reservoir and desk float panel", "motivation": f"Upbit's wallet fell by {abs(chg['UPbit']):,.0f} while {up_out:,.0f} left for its desk and {up_in:,.0f} came back in. The balance alone hides almost all of that.", "suggested_visualization": "daily bars for Upbit in and out, with lines for the Upbit wallet and the two desk balances", "data_already_available": True, "data_source": "run43_extra.upbit_reservoir_legs, desk_inbound_paged and desk_outbound_paged in data/collected", "priority": "high"},
  {"title": "Large holder deposit log", "motivation": f"Whale B and erd1rlqdj67qxp sent {wb_out + rl_out:,.0f} EGLD to exchanges this week. Nothing on the dashboard shows whether a holder is selling in steps over several weeks.", "suggested_visualization": "one row per tracked holder: balance line with exchange deposits marked on it", "data_already_available": True, "data_source": "whale_intelligence.wallet_changes across past reports plus run43_large_txs", "priority": "medium"}],
 "dashboard_suggestions_followup": [
  {"title": "Unlock calendar", "status": "pending", "reason": "Not built, but the data now exists: run43_unlock_calendar holds unbonding EGLD by unlock day."},
  {"title": "Upbit reopening event view", "status": "deprioritized", "reason": "The event is over and the premium is gone; the reservoir panel is more useful now."},
  {"title": "OTC desk and Upbit reservoir flow graph", "status": "pending", "reason": "Not built. This week's loop between Upbit, the desks, Binance and Bybit is the strongest case for it so far."},
  {"title": "Lending loop ledger per wallet", "status": "deprioritized", "reason": "The largest looper has not moved in four windows."}],
 "self_assessment": {"most_valuable_insight": "Attributing every Upbit withdrawal showed one receiver, which a balance change would have hidden.", "recommendations_completed": "6 of 6", "what_would_make_it_2x_better": "Attributing the desk deliveries that still end at unknown wallets, and flow windows that never overlap."}})
ml["withdrawn_claims"] = ml.get("withdrawn_claims") or []
worked = [x for x in (r0["meta_learning"].get("endpoints_that_worked") or []) if not any(k in x for k in ("Dec 7", "Dec 14", "Dec 21", "five busiest"))][:38] + ["post-restart window netting (Sep 24 - Dec 28)", "full paging of every tracked exchange wallet", "OTC desk netting for Dec 17 - Dec 24", "cross-venue daily withdrawals Dec 21 - Dec 28"]
ml["endpoints_that_worked"] = worked
R["metadata"]["data_sources_ok"] = worked; R["metadata"]["data_sources_failed"] = []
R["metadata"]["data_sources_recovered"] = ["2 staking-provider scans (re-paged after HTTP 429)", "Dinovox stake (read directly)"]
json.dump(R, open(f"{REPO}/reports/{RD}.json", "w"), indent=1, default=str)
print("wrote | anomalies", [(a["metric"], a["severity"]) for a in anoms], "| z", {k: round(v, 2) for k, v in ZS.items()}, [(x["metric"], x["weeks"]) for x in ti["consecutive_streaks"]])
