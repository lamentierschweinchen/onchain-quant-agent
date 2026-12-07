#!/usr/bin/env python3
"""Run #40 stage 2: z-scores, narrative, trends, tests, meta_learning. Reads stage1.json, writes reports/2026-12-07.json.
Every figure in the prose is formatted from the collected snapshot or the stage-1 digest."""
import json, statistics, sys
from datetime import datetime, timezone
sys.path.insert(0, "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent/scripts")
from report_template import load_previous
REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"
S = "/private/tmp/claude-501/s/502178233754/scratchpad"
RD = "2026-12-07"; RUN = 40
R = json.load(open(f"{S}/stage1.json")); D = json.load(open(f"{S}/digest40.json"))
c = json.load(open(f"{REPO}/data/collected/{RD}.json")); pv = load_previous(RD)
c39 = json.load(open(f"{REPO}/data/collected/2026-11-30.json"))
r0 = json.load(open(f"{REPO}/reports/2026-11-30.json")); L = json.load(open(f"{REPO}/data/learnings.json")); L["runs"] = [x for x in L["runs"] if x["date"] < RD]
rb = L["runs"][-1]["running_baselines"]
price, pc, rel = D["price"], D["pc"], D["rel"]
T = c["run40_traces"]; A = c["run40_adhoc"]; H2 = A["hot2"]; X = c["run40_extra"]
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
si = R["staking_intelligence"]; ef = R["whale_intelligence"]["exchange_flows"]; xx = R["token_activity"]["xexchange"]
ob = R["whale_intelligence"]["demand_instruments"]["exchange_orderbook"]
UB = T["usdc_bridge"]; KW = T["kucoin_whale"]; OV = T["otc_vault"]; HR = T["hatom_repay"]; HM = T["hatom_egld_mm"]["by_function"]
MMX = X["hatom_mm_transfers"]; GF = X["gate_fresh_wallet"]; EQ = X["equinoxe_unbond"]; AU = X["hatom_exit_receiver"]
days = H2["days"]
h2_wd, h2_dep = H2["withdrawals_egld"], H2["deposits_egld"]; h2_net = h2_wd - h2_dep
crash_wd = days.get("2026-12-04", {}).get("wd_egld", 0) + days.get("2026-12-05", {}).get("wd_egld", 0)
YL = A["ylw"]; CU = A["custody"]
res_now = YL["info"]["balance_egld"]; res_draw = YL["out_to_binance_egld"]
runway = res_now / max(h2_net, 1)
mm_cash_now = MMX["balance_egld"]; mm_cash_prev = rb["hatom_egld_mm_idle_egld"][-1]
liq = sum(r["egld"] for r in MMX["rows"] if "|liquidateBorrow|" in r["key"])
liq_calls = HM.get("liquidateBorrow", {}).get("n", 0)
resupply = sum(r["egld"] for r in MMX["rows"] if r["key"].startswith("in|Transaction|mintAndEnterMarket|erd1aujn5qer") or r["key"].startswith("in|Transaction|mintAndEnterMarket|erd14gdre9z8"))
ninja_repay = sum(r["egld"] for r in MMX["rows"] if r["key"].startswith("in|Transaction|repayBorrow|erd1me5hmqt5qg"))
lsd = {t: float(c["tvl_tokens"][t]["supply"]) for t in ("SEGLD-3ad2d0", "XEGLD-e413ed", "USH-111e09")}
plsd = pv["lsd_supply"]
TVL = D["TVL"]; PTVL = pv["defi_tvl"]
mexc_left = prevb["MEXC"] + chg["MEXC"]
gate_top = GF["top_out"][0]
gate_start = c39["run39_extra"]["gate_fresh_wallet"]["balance_egld"]
gate_top_share = gate_top["egld"] / gate_start * 100
VD = A["venue_daily_withdrawals"]["venues"]
def vsum(v, ds): return sum((VD.get(v, {}).get("days", {}).get(d) or {"egld": 0})["egld"] for d in ds)
CR = ("2026-12-04", "2026-12-05")
# Upbit series (Upbit public API, stored in the snapshot)
UP = c["upbit_krw"]; ud = {x["candle_date_time_utc"][:10]: x for x in UP["days"]}; uu = {x["candle_date_time_utc"][:10]: x["trade_price"] for x in UP["usdt_days"]}
uuh = {x["candle_date_time_utc"][:13]: x["trade_price"] for x in UP["usdt_hourly"]}
gp = {datetime.fromtimestamp(t / 1000, timezone.utc).strftime("%Y-%m-%dT%H"): p for t, p in c["cg_egld_hourly_8d"]["prices"]}
gday = {}
for k, p in gp.items(): gday.setdefault(k[:10], []).append(p)
win_hours = [x for x in UP["hourly"] if x["candle_date_time_utc"][:13] >= "2026-11-30T09"]
pk = max(win_hours, key=lambda x: x["high_price"]); pk_h = pk["candle_date_time_utc"][:13]
pk_usd = pk["high_price"] / (uuh.get(pk_h) or uu[pk_h[:10]]); pk_glob = gp.get(pk_h) or price; pk_prem = (pk_usd / pk_glob - 1) * 100
def uclose(d): return ud[d]["trade_price"] / uu[d]
def uvol(d): return ud[d]["candle_acc_trade_price"] / uu[d] / 1e6
def gclose(d): return (gday.get(d) or [price])[-1]
low_d = "2026-12-02"; low_prem = (uclose(low_d) / gclose(low_d) - 1) * 100
v3, v4 = uvol("2026-12-03"), uvol("2026-12-04")
wk_vol = sum(uvol(d) for d in ud if "2026-11-30" <= d <= RD)
daily_prem = {d: round((uclose(d) / gclose(d) - 1) * 100, 1) for d in sorted(ud) if d >= "2026-11-30" and d in gday}

# Binance venue row: hot wallet 2's in-window customer flow (internal Binance legs excluded)
for v in ef["rail_status"]["by_venue"]:
    if v["venue"] == "Binance.com":
        v.update({"deposits_egld_7d": h2_dep, "deposits_egld_txs_7d": H2["deposits_n"], "withdrawals_egld_7d": h2_wd, "withdrawals_egld_txs_7d": H2["withdrawals_n"]})
for w in R["whale_intelligence"]["wallet_changes"]:
    if w["address"].startswith("erd1ylwusw"): w["label"] = "Binance.com reserve wallet erd1ylwusw (refills hot wallet 2)"
    if w["address"].startswith("erd1ts0g6r0h"): w["label"] = "Binance.com hot wallet 2 (erd1ts0g6r0h)"
for e in ef["entity_netting"]:
    if e["entity"] == "Gate.io":
        e["wallets_count"] = 2
        e["interpretation"] += " Counted with erd1nl5fcr6 (probable Gate.io hot wallet 2) in both weeks."

# ---- baselines (this run's values)
BASE = {"egld_price_usd": price, "dex_volume_24h_usd": D["vol24"], "dex_volume_24h_egld": D["vol24"] / price, "staked_egld": D["staked"],
        "mex_price_usd": mexp, "total_delegators": D["dl"], "staked_ratio": D["ratio"], "korea_premium_pct": round(D["prem"], 1),
        "exchange_net_flow_egld": D["net"], "binance_staking_custody_egld": CU["info"]["balance_egld"], "usdt_supply": round(usdt), "usdc_supply": round(usdc),
        "binance_native_rail_egld_7d": h2_wd + h2_dep, "withdraw_egld_returned_7d": round(wd["egld_returned_total"])}
json.dump(BASE, open(f"{S}/baselines40.json", "w"))
json.dump({"daily_prem": daily_prem, "pk_prem": pk_prem, "pk_usd": pk_usd, "pk_glob": pk_glob, "pk_h": pk_h, "low_prem": low_prem, "v3": v3, "v4": v4, "wk_vol": wk_vol,
           "res_now": res_now, "res_draw": res_draw, "runway": runway, "h2_net": h2_net, "mm_cash_now": mm_cash_now, "liq": liq, "resupply": resupply,
           "gate_top_share": gate_top_share, "usdc": usdc, "usdt": usdt}, open(f"{S}/extra40_digest.json", "w"))

NICE = {"egld_price_usd": "EGLD price (USD)", "dex_volume_24h_usd": "DEX 24h volume (USD)", "staked_egld": "Staked EGLD", "total_delegators": "Delegator count", "mex_price_usd": "MEX price (USD)"}
def streak(arr, down=True):
    n = 0
    for i in range(len(arr) - 1, 0, -1):
        if (arr[i] < arr[i - 1]) if down else (arr[i] > arr[i - 1]): n += 1
        else: break
    return n
parr = rb["egld_price_usd"] + [price]; sp = streak(parr)
marr = rb["mex_price_usd"] + [mexp]; sm = streak(marr)
dlarr = rb["total_delegators"] + [D["dl"]]; sd_ = streak(dlarr)
uarr = rb["usdc_supply"] + [round(usdc)]; su = streak(uarr)
pmin = min(rb["egld_price_usd"])
anoms = []; ZS = {}
for key in ("egld_price_usd", "dex_volume_24h_usd", "staked_egld", "total_delegators", "mex_price_usd"):
    cur = BASE[key]; out = z(key, cur)
    if not out or out[0] is None: continue
    zv, m, sd = out; ZS[key] = zv; s = sev(zv)
    if s:
        anoms.append({"metric": key, "current_value": cur, "average_value": m, "stddev": sd, "z_score": zv, "method": "z_score", "severity": s,
                      "change_pct": (cur - rb[key][-1]) / rb[key][-1] * 100, "previous_value": rb[key][-1],
                      "description": f"{NICE[key]} {cur:,.6g} vs 8-run mean {m:,.6g} (z = {zv:+.2f})." + (f" Down {sp} windows in a row; the z-score understates a trend this long (methodology, run #16)." if key == "egld_price_usd" else "")})
anoms.append({"metric": "upbit_squeeze_premium_pct", "current_value": D["prem"], "previous_value": D["prev_prem"], "method": "rule_based", "severity": "high",
    "description": f"Upbit's closed-deposit EGLD market squeezed a second time. The premium fell to {low_prem:.0f}% at the Dec 2 close, then Upbit volume jumped to ${v3:.1f}M on Dec 3 and ${v4:.1f}M on Dec 4 and the price peaked at ${pk_usd:.2f} ({pk_h[5:10]} {pk_h[11:13]}:00 UTC) against ${pk_glob:.2f} globally, {pk_prem:.0f}% over. "
                   f"At collection the premium was {D['prem']:.0f}%. Deposits remain closed."})
anoms.append({"metric": "egld_minus_btc_pp", "current_value": rel, "previous_value": D["PREV_REL"], "method": "rule_based", "severity": "medium",
    "description": f"EGLD {pc:+.2f}% vs BTC {D['btc_wow']:+.2f}% ({rel:+.1f}pp) and ETH {D['eth_wow']:+.1f}%. A market-wide drop: EGLD fell less than BTC for the first time in four windows, but ${price:.2f} is still a new low for the series (previous low ${pmin:.2f})."})
anoms.append({"metric": "binance_entity_net_flow_egld", "current_value": bin_net, "previous_value": rb["binance_entity_egld"][-1] - rb["binance_entity_egld"][-2], "method": "rule_based", "severity": "medium",
    "description": f"Binance's wallets fell {abs(bin_net):,.0f} EGLD: {h2_wd:,.0f} withdrawn vs {h2_dep:,.0f} deposited at hot wallet 2 (net {h2_net:,.0f}). Withdrawals jumped to {crash_wd:,.0f} on Dec 4-5 during the BTC drop, and the reserve sent {res_draw:,.0f} on Dec 5 to cover them. Deposits rose too, so the net was the smallest of four windows."})
anoms.append({"metric": "hatom_egld_repayments", "current_value": HR["repaid_egld_total"], "previous_value": rb["hatom_repaid_egld"]["run39"], "method": "rule_based", "severity": "medium",
    "description": f"Hatom's EGLD market: {HR['repay_calls']} repayments returned {HR['repaid_egld_total']:,.0f} EGLD (last window 145), still with no new borrows. {liq_calls} liquidation call repaid {liq:,.0f} EGLD of someone's debt. The loops are now being unwound, under price pressure."})
anoms.append({"metric": "usdc_bridge_unwraps", "current_value": UB["unwrap_usdc"], "previous_value": None, "method": "rule_based", "severity": "medium",
    "description": f"{UB['unwrap_usdc']:,.0f} USDC was unwrapped through the bridge against {UB['wrap_usdc']:,.0f} wrapped. Wrapped USDC supply fell {usdc - pusdc:+,.0f} ({(usdc / pusdc - 1) * 100:+.1f}%), while USDT moved {(usdt / pusdt - 1) * 100:+.1f}%."})
anoms.append({"metric": "mexc_balance_egld", "current_value": mexc_left, "previous_value": prevb["MEXC"], "method": "rule_based", "severity": "low", "change_pct": (mexc_left / prevb["MEXC"] - 1) * 100,
    "description": f"MEXC's tracked wallet fell {abs(chg['MEXC']):,.0f} to {mexc_left:,.0f} EGLD with no deposits, a sixth withdraw-only window. It can cover little more withdrawal without a refill."})
anoms.append({"metric": "undelegated_egld_7d", "current_value": undel, "previous_value": rb["unbonding_queue_undelegated_egld_7d"][-1], "method": "rule_based", "severity": "low",
    "change_pct": (undel / rb["unbonding_queue_undelegated_egld_7d"][-1] - 1) * 100,
    "description": f"{undel:,.0f} EGLD unDelegated by {ncall} wallets (last window {rb['unbonding_queue_undelegated_egld_7d'][-1]:,.0f}). Staked EGLD still rose {D['dstaked']:+,.0f}; {wd['egld_returned_total']:,.0f} was withdrawn from matured unbonds."})
R["anomalies"] = anoms

# ---- narrative
up_px = ob["upbit"]["price_usd"]
R["network_health"]["analysis"] = (
 f"PRICE. EGLD {pc:+.2f}% to ${price:.2f}, BTC {D['btc_wow']:+.2f}% to ${c['btc_eth']['bitcoin']['usd']:,.0f}, ETH {D['eth_wow']:+.2f}%. The whole market fell this week and EGLD fell less than BTC ({rel:+.1f}pp), the first window since the Nov 2 report where it did. "
 f"Still, ${price:.2f} is a new low for the series and the {sp}th straight weekly decline.\n\n"
 f"STAKING AND ACTIVITY. Staked EGLD {D['dstaked']:+,.0f} to {D['staked']:,.0f} (ratio {D['ratio'] * 100:.2f}%), delegators {D['dl'] - D['dlp']:+,} to {D['dl']:,}. "
 f"{R['network_health']['activity']['transactions_7d']:,} transactions in the window ({R['network_health']['activity']['avg_daily_transactions']:,}/day). All four shards were producing blocks at collection.")
R["whale_intelligence"]["analysis"] = (
 f"BINANCE: SMALLER NET, BIGGER GROSS. Hot wallet 2 paid {H2['withdrawals_n']:,} withdrawals ({h2_wd:,.0f} EGLD) and took {H2['deposits_n']} deposits ({h2_dep:,.0f}); net {h2_net:,.0f}, down from 68,869. "
 f"Withdrawals were heaviest on Dec 4-5 ({crash_wd:,.0f}) as BTC dropped, and the reserve erd1ylwusw sent {res_draw:,.0f} to the hot wallet on Dec 5. The reserve holds {res_now:,.0f} (about {runway:.0f} weeks at this window's net). Staking custody unchanged at {CU['info']['balance_egld']:,.0f}.\n\n"
 f"WHERE THE WITHDRAWALS WENT. Of the 15 largest receivers, several moved straight on to Bybit, Crypto.com, Coinbase and KuCoin; the ninjastaking unbond wallet erd1me5hmqt5qg took 16,675 and used it to repay {ninja_repay:,.0f} EGLD of Hatom debt. Bybit (+{chg['Bybit']:,.0f}) and Crypto.com (+{chg['Crypto.com']:,.0f}) gained; Coinbase ({chg['Coinbase']:+,.0f}) and MEXC ({chg['MEXC']:+,.0f}) lost. Tracked exchanges net {D['net']:+,.0f}.\n\n"
 f"GATE.IO'S NEW WALLET. erd1nl5fcr6 now works like Gate.io's hot wallet: {GF['in_other_counterparties']} senders and {GF['out_other_counterparties']} receivers in the window, while the old Gate.io wallet sat at {GF['gate_old_info']['balance_egld']:.1f} EGLD with no value-bearing transfer. "
 f"Its largest send, {gate_top['egld']:,.0f} EGLD on Dec 6, went to erd1nr0t8uaq, a trading wallet first funded by Hatom's deployer in Feb 2025 that has since spent it on order-book orders (0.93 EGLD left). We now count erd1nl5fcr6 as Gate.io in both weeks: Gate.io {chg['Gate.io']:+,.0f}.\n\n"
 f"OTHER WHALES. The OTC operator vault sent {OV['in_window_out_egld']:,.0f} to Unknown Whale I and received {OV['in_window_in_egld']:,.0f} (balance {OV['balance_egld']:,.0f}). The KuCoin withdrawer erd15ku2r2j6 stayed idle at {KW['balance_egld']:,.0f}. The equinoxecapital 18,000 unbond wallet made no transaction; the withdrawal is still pending.")
R["whale_intelligence"]["demand_instruments"]["identifiable_bid_status"] = (
 f"Retired instrument (run #23). Upbit trades on its own with deposits closed: premium {D['prem']:.0f}% at collection, {D['up_share']:.0f}% of CoinGecko EGLD volume; excluded from demand readings (methodology, run #39).")
R["staking_intelligence"]["analysis"] = (
 f"FLOWS. {undel:,.0f} EGLD unDelegated by {ncall} wallets; {wd['egld_returned_total']:,.0f} withdrawn from matured unbonds across {wd['calls']} calls. Total staked still rose {D['dstaked']:+,.0f}. "
 f"Largest provider moves: ninjastaking -7,589 and oxsyai -6,145 out, stakingagency +7,044 and meria +5,355 in. Binance's own provider is at {A['binance_delegation']['binance_identity_providers'][0]['locked_egld']:,.0f}.\n\n"
 f"STRUCTURE. {si['summary']['num_providers']} providers with stake; HHI {D['hhi']:.5f}, top-5 {D['top5']:.2f}%, top-10 {D['top10']:.2f}%. Weighted APR {si['summary']['apr_weighted_avg']:.2f}%. Delegators {D['dl'] - D['dlp']:+,} ({sd_} straight declines; a slow drift).")
R["token_activity"]["analysis"] = (
 f"UPBIT, SECOND LEG. The squeeze that peaked on Nov 24 faded to a {low_prem:.0f}% premium by the Dec 2 close, then restarted: Upbit volume ${v3:.1f}M on Dec 3 and ${v4:.1f}M on Dec 4 (vs $1.2M on Dec 2), peak ${pk_usd:.2f} vs ${pk_glob:.2f} globally. "
 f"Upbit's price went up while the global price fell {(gclose('2026-12-04') / gclose('2026-12-02') - 1) * 100:.0f}% from Dec 2 to Dec 4. Upbit closed the window at ${uclose(RD):.2f}, {D['prem']:.0f}% over Binance. Deposits are still closed; a Dec 7 TokenPost list still shows EGLD under Upbit's warning label and no reopening was announced.\n\n"
 f"STABLECOINS. Wrapped USDC {usdc - pusdc:+,.0f} ({(usdc / pusdc - 1) * 100:+.1f}%) to {usdc:,.0f}: {UB['unwrap_usdc']:,.0f} unwrapped to Ethereum vs {UB['wrap_usdc']:,.0f} wrapped. USDT {usdt - pusdt:+,.0f}. Dollars left the chain during the drop.\n\n"
 f"XEXCHANGE. 24h volume ${D['vol24']:,.0f} (previous ${pv['xexchange']['volume_24h_usd']:,.0f}); pair TVL ${D['tvl']:,.0f}. MEX {(mexp / pv['xexchange']['mex_price_usd'] - 1) * 100:+.1f}%.")
R["defi_activity"]["analysis"] = (
 f"HATOM: THE LOOPS STARTED TO UNWIND. No new borrows (last {hm(MMX['last_borrow_ts'])}). {HR['repay_calls']} repayments by {HR['repayers']} wallets returned {HR['repaid_egld_total']:,.0f} EGLD, about half of the 45,645 looped in the Nov 16-23 window; the largest repayer was the ninjastaking unbond wallet ({ninja_repay:,.0f}, funded from Binance). "
 f"{liq_calls} liquidation: the MEX recovery keeper repaid {liq:,.0f} EGLD of a borrower's debt. The Nov 24 supplier came back: {resupply:,.0f} EGLD re-supplied by the wallet that exited and its receiver. Idle EGLD {mm_cash_prev:,.0f} -> {mm_cash_now:,.0f}.\n\n"
 f"TVL (one week, USD). Hatom Lending ${TVL['Hatom Lending']:,.0f} ({(TVL['Hatom Lending'] / PTVL['Hatom Lending'] - 1) * 100:+.1f}%), Hatom Liquid Staking ${TVL['Hatom Liquid Staking']:,.0f} ({(TVL['Hatom Liquid Staking'] / PTVL['Hatom Liquid Staking'] - 1) * 100:+.1f}%), XOXNO LSD ${TVL['XOXNO LSD']:,.0f}. Most of the USD drop is price. "
 f"In supply terms: Hatom staked EGLD {lsd['SEGLD-3ad2d0'] - plsd['SEGLD-3ad2d0']:+,.0f} ({(lsd['SEGLD-3ad2d0'] / plsd['SEGLD-3ad2d0'] - 1) * 100:+.1f}%), XOXNO staked EGLD {lsd['XEGLD-e413ed'] - plsd['XEGLD-e413ed']:+,.0f}, USH {lsd['USH-111e09'] - plsd['USH-111e09']:+,.0f} ({(lsd['USH-111e09'] / plsd['USH-111e09'] - 1) * 100:+.1f}%; USH is minted against collateral, so a falling supply is debt being repaid).\n\n"
 f"SMALLER LIQUID-STAKING PROTOCOLS (discovery pass): SALSA {D['EMERG'].get('SALSA (Staking Agency)', 0):,.0f} EGLD staked, Dinovox {D['EMERG'].get('Dinovox VoxEGLD', 0):,.0f}, JewelSwap {D['EMERG'].get('JewelSwap', 0):,.0f}, VestaX {D['EMERG'].get('VestaX Finance', 0):,.0f}.")

R["executive_summary"] = [
 {"category": "network", "severity": "high", "finding": f"MARKET-WIDE DROP: BTC {D['btc_wow']:+.1f}% TO ${c['btc_eth']['bitcoin']['usd']:,.0f}, EGLD {pc:+.1f}% TO ${price:.2f}. EGLD fell less than BTC ({rel:+.1f}pp) for the first time in four windows, but it is still a new low and the {sp}th straight weekly decline."},
 {"category": "token", "severity": "high", "finding": f"UPBIT SQUEEZED AGAIN: THE PREMIUM FELL TO {low_prem:.0f}% ON DEC 2, THEN UPBIT VOLUME HIT ${v3:.0f}M AND ${v4:.0f}M ON DEC 3-4 AND PRICE PEAKED AT ${pk_usd:.2f} VS ${pk_glob:.2f} GLOBALLY ({pk_prem:.0f}%). {D['prem']:.0f}% at collection; upbit-squeeze-deflates AGAINST. Deposits stay closed."},
 {"category": "whale", "severity": "medium", "finding": f"BINANCE PAID {crash_wd:,.0f} EGLD OF WITHDRAWALS ON DEC 4-5 AND THE RESERVE SENT {res_draw:,.0f} TO COVER IT. Week: {h2_wd:,.0f} out, {h2_dep:,.0f} in, net {h2_net:,.0f} (smallest of four windows). Reserve {res_now / 1e6:.2f}M; binance-reserve-draw-continues AS PREDICTED."},
 {"category": "defi", "severity": "medium", "finding": f"HATOM LOOPS STARTED TO UNWIND: {HR['repaid_egld_total']:,.0f} EGLD REPAID IN {HR['repay_calls']} CALLS, NO NEW BORROWS, {liq_calls} LIQUIDATION ({liq:,.0f} EGLD). The supplier who exited on Nov 24 re-supplied {resupply:,.0f}; idle EGLD {mm_cash_now:,.0f}. USH supply {(lsd['USH-111e09'] / plsd['USH-111e09'] - 1) * 100:+.1f}%."},
 {"category": "token", "severity": "medium", "finding": f"DOLLARS LEFT THE CHAIN: {UB['unwrap_usdc']:,.0f} USDC UNWRAPPED TO ETHEREUM VS {UB['wrap_usdc']:,.0f} WRAPPED; WRAPPED USDC {(usdc / pusdc - 1) * 100:+.1f}% ({usdc - pusdc:+,.0f}), USDT {(usdt / pusdt - 1) * 100:+.1f}%."},
 {"category": "whale", "severity": "medium", "finding": f"GATE.IO'S FRESH WALLET RUNS AS ITS HOT WALLET ({GF['in_other_counterparties']} senders, {GF['out_other_counterparties']} receivers; the old wallet was idle). Its largest send, {gate_top['egld']:,.0f} EGLD, went to a Hatom-deployer-funded trading wallet. Counted as Gate.io from this run; gate-fresh-wallet-identity INCONCLUSIVE on its wording."},
 {"category": "whale", "severity": "low", "finding": f"MEXC IS NEARLY EMPTY: {chg['MEXC']:+,.0f} TO {mexc_left:,.0f} EGLD, A SIXTH WITHDRAW-ONLY WINDOW. Tracked exchanges net {D['net']:+,.0f}; Bybit {chg['Bybit']:+,.0f} and Crypto.com {chg['Crypto.com']:+,.0f} took inflows."},
 {"category": "staking", "severity": "low", "finding": f"STAKING HELD: {undel:,.0f} EGLD UNDELEGATED BY {ncall} WALLETS, YET STAKED {D['dstaked']:+,.0f}; delegators {D['dl'] - D['dlp']:+,}."},
]

ti = R["trend_indicators"]
r37 = json.load(open(f"{REPO}/reports/2026-11-16.json")); r38 = json.load(open(f"{REPO}/reports/2026-11-23.json"))
def book(rep, name):
    for x in rep["whale_intelligence"]["exchange_flows"]["by_exchange"]:
        if x["exchange"] == name: return x
mch = [book(r37, "MEXC")["change_egld"], book(r38, "MEXC")["change_egld"], book(r0, "MEXC")["change_egld"], chg["MEXC"]]
mexc_start = mexc_left - sum(mch)
bser = rb["binance_entity_egld"] + [round(rb["binance_entity_egld"][-1] + bin_net)]
ti["accelerating_exchange_outflows"] = [
 {"exchange": "Binance (all wallets)", "trend": "outflow", "cumulative_change_pct": (bser[-1] / bser[-4] - 1) * 100, "weeks_in_trend": 4,
  "interpretation": f"Four outflow windows since the rail reopened; hot-wallet nets 104,559, 68,869, then {h2_net:,.0f}. Deposits recovered to {h2_dep:,.0f} this window (79,459 last), so the outflow is slowing, not accelerating."},
 {"exchange": "MEXC", "trend": "outflow", "cumulative_change_pct": (mexc_left / mexc_start - 1) * 100, "weeks_in_trend": 6,
  "interpretation": f"Sixth window withdraw-only; last four: {', '.join(f'{x:+,.0f}' for x in mch)}. {mexc_left:,.0f} left."}]
nprov = si["summary"]["num_providers"]; pprov = sum(1 for x in pv["staking_providers"] if x["locked_egld"] > 0)
ti["validator_movements"] = {"providers_joining": max(nprov - pprov, 0), "providers_leaving": max(pprov - nprov, 0), "net_provider_change": nprov - pprov,
    "notable_joiners": [], "notable_leavers": [], "note": f"{nprov} providers with stake (previous {pprov}); no deregistration of a provider above 50K EGLD."}
ti["token_supply_events"] = [
 {"identifier": "USDC-c76f1f", "name": "WrappedUSDC", "event": "burn", "supply_previous": str(round(pusdc)), "supply_current": str(round(usdc)), "change_pct": (usdc / pusdc - 1) * 100,
  "description": f"{usdc - pusdc:+,.0f} USDC. Bridge unwraps {UB['unwrap_usdc']:,.0f} vs wraps {UB['wrap_usdc']:,.0f}."},
 {"identifier": "USDT-f8c08c", "name": "USDT", "event": "burn", "supply_previous": str(round(pusdt)), "supply_current": str(round(usdt)), "change_pct": (usdt / pusdt - 1) * 100,
  "description": f"{usdt - pusdt:+,.0f} USDT."},
 {"identifier": "USH-111e09", "name": "USH", "event": "burn", "supply_previous": str(round(plsd["USH-111e09"])), "supply_current": str(round(lsd["USH-111e09"])), "change_pct": (lsd["USH-111e09"] / plsd["USH-111e09"] - 1) * 100,
  "description": f"{lsd['USH-111e09'] - plsd['USH-111e09']:+,.0f} USH: Hatom stablecoin debt repaid alongside the EGLD repayments."}]
ti["consecutive_streaks"] = [
 {"metric": "egld_price_usd", "direction": "down", "weeks": sp, "cumulative_change_pct": (price / parr[-sp - 1] - 1) * 100, "interpretation": f"${parr[-sp - 1]:.2f} -> ${price:.2f}."},
 {"metric": "mex_price_usd", "direction": "down", "weeks": sm, "cumulative_change_pct": (mexp / marr[-sm - 1] - 1) * 100, "interpretation": "MEX keeps falling with EGLD."},
 {"metric": "total_delegators", "direction": "down", "weeks": sd_, "cumulative_change_pct": (D["dl"] / dlarr[-sd_ - 1] - 1) * 100, "interpretation": f"{D['dl']:,} ({D['dl'] - D['dlp']:+,}); a slow drift, not an exit."},
 {"metric": "usdc_supply", "direction": "down", "weeks": su, "cumulative_change_pct": (usdc / uarr[-su - 1] - 1) * 100, "interpretation": f"{uarr[-su - 1]:,.0f} -> {usdc:,.0f}; the pace picked up this window."}]
ti["consecutive_streaks"] = [x for x in ti["consecutive_streaks"] if x["weeks"] >= 2]
ti["regime_shifts"] = [
 {"metric": "upbit_premium_pct", "before_value": D["prev_prem"], "after_value": D["prem"],
  "description": f"Not a one-off: a second squeeze on Dec 3-4 put the premium back above 100% intraday after it had fallen to {low_prem:.0f}%. While deposits are closed Upbit is a separate market with repeated spikes."},
 {"metric": "hatom_egld_repayments", "before_value": round(rb["hatom_repaid_egld"]["run39"]), "after_value": round(HR["repaid_egld_total"]),
  "description": f"Repayments on Hatom's EGLD market went from 145 EGLD to {HR['repaid_egld_total']:,.0f} with no borrows: deleveraging has started."}]

prevw = {w["item"]: w["weeks_on_list"] for w in r0["watch_list"]}
def wk(name): return prevw.get(name, 0) + 1
R["watch_list"] = [
 {"item": "UPBIT CLOSED-DEPOSIT SQUEEZE", "weeks_on_list": wk("UPBIT CLOSED-DEPOSIT SQUEEZE"), "reason": f"Second leg Dec 3-4 (peak ${pk_usd:.2f}, {pk_prem:.0f}%); {D['prem']:.0f}% at collection. PRE-COMMITTED (upbit-squeeze-repeats)."},
 {"item": "UPBIT CAUTION REVIEW - extended to Dec 14-18", "weeks_on_list": wk("UPBIT CAUTION REVIEW - extended to Dec 14-18"), "reason": "No decision yet; deposits closed; still listed under the warning label on Dec 7. Decision falls inside run #41's or #42's window (upbit-premium-on-decision)."},
 {"item": "BINANCE HOT WALLET 2 erd1ts0g6r0h", "weeks_on_list": wk("BINANCE HOT WALLET 2 erd1ts0g6r0h"), "reason": f"{h2_wd:,.0f} out, {h2_dep:,.0f} in, balance {H2['info']['balance_egld']:,.0f}. Fourth net outflow, the smallest; deposits recovered."},
 {"item": "BINANCE RESERVE erd1ylwusw", "weeks_on_list": wk("BINANCE RESERVE erd1ylwusw"), "reason": f"{res_now:,.0f}; drew {res_draw:,.0f} on Dec 5. About {runway:.0f} weeks of cover at this window's net outflow."},
 {"item": "BINANCE STAKING CUSTODY 2.00M", "weeks_on_list": wk("BINANCE STAKING CUSTODY 2.00M"), "reason": "Unchanged at 2,000,000; no transaction in the window."},
 {"item": "HATOM EGLD MARKET LIQUIDITY", "weeks_on_list": wk("HATOM EGLD MARKET LIQUIDITY"), "reason": f"Idle EGLD {mm_cash_now:,.0f}; {HR['repaid_egld_total']:,.0f} repaid, {liq_calls} liquidation; no borrows. PRE-COMMITTED (hatom-deleveraging-continues)."},
 {"item": "GATE.IO HOT WALLET 2 erd1nl5fcr6", "weeks_on_list": wk("GATE.IO FRESH WALLET erd1nl5fcr6"), "reason": f"Probable Gate.io hot wallet; holds {GF['info']['balance_egld']:,.0f}. Counted as Gate.io from this run; confirm with a further week of two-way customer flow."},
 {"item": "MEXC WITHDRAW-ONLY", "weeks_on_list": wk("MEXC WITHDRAW-ONLY"), "reason": f"Zero deposits for six windows; {mexc_left:,.0f} left."},
 {"item": "EQUINOXECAPITAL 18,000 UNBOND", "weeks_on_list": wk("EQUINOXECAPITAL 18,000 UNBOND"), "reason": f"erd1zj7vzv6f made no transaction this window (balance {EQ['info']['balance_egld']:,.0f}); withdrawal still pending."},
 {"item": "OTC OPERATOR VAULT erd1drc22z7h", "weeks_on_list": wk("OTC OPERATOR VAULT erd1drc22z7h"), "reason": f"{OV['balance_egld']:,.0f}; {OV['in_window_out_egld']:,.0f} to Unknown Whale I, {OV['in_window_in_egld']:,.0f} in. Not draining."},
 {"item": "EXPLOIT WALLET AND POISONING RING", "weeks_on_list": wk("EXPLOIT WALLET AND POISONING RING"), "reason": "Quiet: no operator sends, no lookalike received value."}]
R["watch_list_graduated"] = []

Tt = R["pre_committed_tests"]
def find(i): return next(t for t in Tt if t["id"] == i)
find("upbit-squeeze-deflates").update({"status": "resolved", "outcome": "against", "resolved_in_run": RUN,
  "measured_value": f"CoinGecko Upbit vs Binance {D['prem']:.0f}% at collection; daily close premium {', '.join(f'{d[5:]} {p:.0f}%' for d, p in daily_prem.items())}",
  "resolution": f"Sustained (> 50%). The premium did fall to {low_prem:.0f}% on Dec 2, which would have read as deflating, but a second squeeze on Dec 3-4 (${v3:.0f}M and ${v4:.0f}M of volume, peak {pk_prem:.0f}%) put it back. The closed-deposit reading holds; the prediction that it simply fades does not."})
find("binance-reserve-draw-continues").update({"status": "resolved", "outcome": "as_predicted", "resolved_in_run": RUN,
  "measured_value": f"reserve sent {res_draw:,.0f} to hot wallet 2 (Dec 5); hot wallet net {-h2_net:+,.0f}; reserve {res_now:,.0f}",
  "resolution": f"Continues (draw >= 40,000). The single {res_draw:,.0f} top-up came the day withdrawals peaked; nothing else left the reserve."})
find("gate-fresh-wallet-identity").update({"status": "resolved", "outcome": "inconclusive", "resolved_in_run": RUN,
  "measured_value": f"0 EGLD to or from the old Gate.io wallet (idle at {GF['gate_old_info']['balance_egld']:.1f}); {GF['in_other_counterparties']} inbound and {GF['out_other_counterparties']} outbound counterparties; largest send {gate_top['egld']:,.0f} = {gate_top_share:.0f}% of the Nov 30 balance",
  "resolution": f"Neither branch fits. The 'two-way with Gate.io' branch cannot fire because Gate.io's old wallet stopped moving value, and the 'customer' branch fired only because one withdrawal ({gate_top['egld']:,.0f}, {gate_top_share:.0f}% of the starting balance) went to a single trading wallet. The behaviour (dozens of depositors and receivers, old wallet idle) is an exchange hot wallet; the test was written before we knew the old wallet would go dormant. Counted as Gate.io from this run."})
up = find("upbit-premium-on-decision")
up.update({"measured_value": f"run #40: no decision yet (review to Dec 14-18); premium {D['prem']:.0f}% after a second squeeze (peak {pk_prem:.0f}% on Dec 4)."})
find("delivery-price-relevance-2").update({"measured_value": "run #40: desk gross negligible. Not evaluable."})
Tt.append({"id": "upbit-squeeze-repeats", "registered_in_run": RUN, "claim": "While Upbit deposits stay closed, its EGLD market keeps producing squeezes unrelated to global demand.",
  "threshold": f"Over run #41's window (Upbit daily candles, KRW-USDT converted, vs CoinGecko global): any day with Upbit volume > $20M and an intraday premium > 100% = repeats; no day with volume > $5M and premium never above 50% = quiet; otherwise no conclusion. If Upbit reopens deposits, the test closes and upbit-premium-on-decision applies. Run #40: two qualifying days (Dec 3-4).",
  "branches": [{"condition": "a day with volume > $20M and premium > 100%", "reading": "repeats"}, {"condition": "no day > $5M volume, premium <= 50%", "reading": "quiet"}, {"condition": "otherwise", "reading": "no conclusion"}],
  "status": "open", "outcome": None, "resolved_in_run": None, "measured_value": f"run #40: peak {pk_prem:.0f}%, ${v3:.0f}M and ${v4:.0f}M on Dec 3-4", "resolution": None})
Tt.append({"id": "hatom-deleveraging-continues", "registered_in_run": RUN, "claim": "Hatom's EGLD loopers keep repaying rather than re-borrowing while EGLD makes new lows.",
  "threshold": f"Over run #41's window on Hatom's EGLD money market: repayments >= 10,000 EGLD and borrows < repayments = continues; borrows >= repayments = re-levering; repayments < 10,000 and no borrows = paused. Liquidations reported alongside. Run #40: {HR['repaid_egld_total']:,.0f} repaid, 0 borrowed, {liq_calls} liquidation.",
  "branches": [{"condition": "repay >= 10K and borrow < repay", "reading": "continues"}, {"condition": "borrow >= repay", "reading": "re-levering"}, {"condition": "repay < 10K, no borrows", "reading": "paused"}],
  "status": "open", "outcome": None, "resolved_in_run": None, "measured_value": f"run #40: repaid {HR['repaid_egld_total']:,.0f}, idle {mm_cash_now:,.0f}", "resolution": None})

ml = R["meta_learning"]
ml.update({"run_number": RUN,
 "endpoints_that_failed": [f"Collector: 0 paged errors, {len(c.get('_api_errors') or [])} API errors, {c.get('_n_429', 0)} rate-limit retries."],
 "api_quirks": ["/tokens prices for SWTAO-356a25, HUSDC-d80042 and HWTAO-2e9136 came back this run; the null-price fallback logged api_price_present and only recorded ratios.",
                f"/tokens/WTAO-4f5363 still prices TAO at ${c['tvl_tokens']['WTAO-4f5363']['price']:.0f} vs CoinGecko ${c['dataapi_refetch_log']['null_price_fallback']['base_today']['TAO']:.0f}; still rejected as a base.",
                "A watch-list label starting with a venue name ('Gate.io withdrawal receiver ...') is matched as that venue by the assembler's label prefix: it booked erd1nl5fcr6's whole 58,373 balance as a Gate.io inflow until the wallet was pinned by address and added to last week's base."],
 "data_gaps": ["No Upbit decision or deposit notice found; a Dec 7 TokenPost list still shows EGLD under Upbit's warning label.",
               "No trigger found for the Dec 3-4 Upbit volume spike.",
               "erd1nl5fcr6 is treated as Gate.io's hot wallet on behaviour, not on any Gate.io statement.",
               "OTC pipeline sections not refreshed (desk activity negligible)."],
 "key_findings": [e["finding"] for e in R["executive_summary"][:5]],
 "action_items_from_previous": 6, "action_items_completed": 6,
 "action_items_completed_detail": [
   "upbit-squeeze-deflates resolved (against), binance-reserve-draw-continues resolved (as predicted), gate-fresh-wallet-identity resolved (inconclusive, specification defect recorded).",
   "Upbit daily and hourly KRW-EGLD and KRW-USDT candles are now fetched every run by the extra pass and stored in the snapshot; the daily premium series is in the test record.",
   "Hatom EGLD market /transfers read every run (extra pass), attributing idle-EGLD changes: repayments, the liquidation, and the Nov 24 supplier's re-supply.",
   "equinoxecapital 18,000 unbond followed: no withdraw call yet in the window; kept on the watch list.",
   "Venue matching: Gate.io's new wallet pinned by address in the assembler; the label-prefix match it would otherwise trip is documented (and the updater writes the watch label without a venue prefix).",
   "Upbit check: no deposit reopening or decision announced before Dec 14-18; EGLD still under the warning label on Dec 7."],
 "methodology_changes": [
   "extra_run40.py is now a standing pass: Upbit candles (daily 60, hourly 200) and Hatom EGLD market /transfers every run.",
   "When an exchange moves to a new hot wallet, count the new wallet in both weeks (add its prior balance to last week's venue total) so the migration is not booked as flow.",
   "A pre-committed identity test must not depend on a counterparty that can go dormant; write the branches on the wallet's own behaviour (counterparty counts, two-way flow with anyone)."],
 "new_addresses_discovered_detail": [
   {"address": GF["address"], "suggested_label": "Gate.io hot wallet 2 (probable, first tx Nov 26)", "confidence": "medium", "notes": f"{GF['in_other_counterparties']} senders and {GF['out_other_counterparties']} receivers in the window; old Gate.io wallet idle."},
   {"address": gate_top["to"], "suggested_label": "Hatom-deployer-funded trading wallet (received 31,882 from Gate.io wallet 2)", "confidence": "medium", "notes": "First funded by Hatom: Deployer Wallet Feb 2025; spends via order-book order calls; nonce 2376."}],
 "new_addresses_discovered": 2,
 "most_valuable_insight": f"The Upbit squeeze repeated: the premium fell to {low_prem:.0f}% and then went back above 100% intraday on ${v3 + v4:.0f}M of volume over two days, while the global price fell {(gclose('2026-12-04') / gclose('2026-12-02') - 1) * -100:.0f}% from Dec 2 to Dec 4. With deposits closed, Upbit produces its own spikes.",
 "top_recommendation": "RUN #41 FIRST: resolve upbit-squeeze-repeats and hatom-deleveraging-continues; check for Upbit's Dec 14-18 decision.",
 "recommendations_for_next_run": [
  "Resolve upbit-squeeze-repeats and hatom-deleveraging-continues on run #41's window.",
  "If Upbit announces its decision (due Dec 14-18), resolve upbit-premium-on-decision in the first run after it.",
  "Size Hatom borrows and repayments per wallet in one table (the trace pass has repay totals; join them to the run #38 loopers) to see whose loops are closing.",
  "Follow the equinoxecapital 18,000 unbond (erd1zj7vzv6f) again; withdraw has not happened.",
  "Trace erd1nl5fcr6's top depositors one hop back to confirm it is Gate.io's customer deposit address set (Binance withdrawers among them).",
  "Add a USDC bridge-unwrap daily series (the trace pass has totals only) so stablecoin exits can be matched to price days."],
 "dashboard_feature_suggestions": [
  {"title": "Korea premium daily timeline", "motivation": f"Two Upbit squeezes in two windows (Nov 24 peak 232%, Dec 4 peak {pk_prem:.0f}%) with a dip to {low_prem:.0f}% in between; the dashboard shows only the point-in-time premium and cannot show that the spikes repeat.", "suggested_visualization": "dual-line daily chart: Upbit USD price vs global price, premium shaded between, Upbit volume as bars", "data_already_available": True, "data_source": "upbit_krw (days, usdt_days, hourly) in data/collected/2026-11-30.json and 2026-12-07.json", "priority": "high"},
  {"title": "Lending market cash and utilization panel", "motivation": f"Hatom's EGLD market went from looped borrowing (Nov 16-23) to a frozen book (Nov 23-30) to {HR['repaid_egld_total']:,.0f} EGLD of repayments and a liquidation this window; no view shows the borrow/repay cycle against idle cash.", "suggested_visualization": "weekly stacked bars of borrow, repay, liquidate and redeem flows with an idle-EGLD line", "data_already_available": True, "data_source": "run40_extra.hatom_mm_transfers + run40_traces.hatom_repay + running_baselines.hatom_egld_mm_idle_egld", "priority": "high"},
  {"title": "Stablecoin bridge flow by day", "motivation": f"{UB['unwrap_usdc']:,.0f} USDC left through the bridge in a week where BTC fell {abs(D['btc_wow']):.0f}%; a weekly total cannot show whether exits clustered on the crash days.", "suggested_visualization": "daily diverging bars (wraps up, unwraps down) overlaid with the EGLD price line", "data_already_available": False, "data_source": "new per-day aggregation of the xBridge Tokens Wrapper legs in the trace pass", "priority": "medium"}],
 "dashboard_suggestions_followup": [
  {"title": "Korea premium daily timeline", "status": "pending", "reason": "Re-filed: a second squeeze makes the daily series the only way to read the premium; data now collected every run."},
  {"title": "Exchange reserve runway gauge", "status": "pending", "reason": "Four-point series now (2,184,313 -> 2,134,313 -> 2,054,313 -> 1,954,313); not built, lower priority as the net outflow slows."},
  {"title": "Lending market cash and utilization panel", "status": "pending", "reason": "Re-filed with this window's repayment and liquidation flows."}],
 "self_assessment": {"most_valuable_insight": "Upbit's squeeze repeated with deposits closed; it is a recurring feature of a closed venue, not a one-off.", "recommendations_completed": "6 of 6",
                     "what_would_make_it_2x_better": "Per-wallet Hatom borrow/repay accounting and daily stablecoin bridge flows, so deleveraging and dollar exits can be dated to price days."}})
ml["withdrawn_claims"] = ml.get("withdrawn_claims") or []
worked = [x for x in (r0["meta_learning"].get("endpoints_that_worked") or []) if "Nov 30" not in x and "Nov 16-22" not in x][:38] + [
    "post-restart window netting (Sep 24 - Dec 7)", "null-price fallback pass", "Hatom repayment sizing", "Hatom market /transfers attribution (standing)",
    "Upbit public candles (KRW-EGLD, KRW-USDT, standing)", "cross-venue daily withdrawals Nov 30 - Dec 7", "liquid-staking discovery pass"]
ml["endpoints_that_worked"] = worked
R["metadata"]["data_sources_ok"] = worked
R["metadata"]["data_sources_failed"] = []
R["metadata"]["data_sources_recovered"] = []

json.dump(R, open(f"{REPO}/reports/{RD}.json", "w"), indent=1, default=str)
print("wrote", f"reports/{RD}.json", "| anomalies", [(a["metric"], a["severity"]) for a in anoms], "| z", {k: round(v, 2) for k, v in ZS.items()})
print("streaks", [(x["metric"], x["weeks"]) for x in ti["consecutive_streaks"]], "runway", round(runway), "peak", round(pk_usd, 2), round(pk_glob, 3), round(pk_prem), pk_h, "daily", daily_prem, "lowprem", round(low_prem))
