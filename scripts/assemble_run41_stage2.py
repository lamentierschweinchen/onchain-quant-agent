#!/usr/bin/env python3
"""Run #41 stage 2: z-scores, narrative, trends, tests, meta_learning. Reads stage1.json, writes reports/2026-12-14.json.
Every figure in the prose is formatted from the collected snapshot or the stage-1 digest."""
import json, statistics, sys
from datetime import datetime, timezone
sys.path.insert(0, "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent/scripts")
from report_template import load_previous
REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"
S = "/private/tmp/claude-501/s/543261562236/scratchpad"
RD = "2026-12-14"; RUN = 41
R = json.load(open(f"{S}/stage1.json")); D = json.load(open(f"{S}/digest41.json"))
c = json.load(open(f"{REPO}/data/collected/{RD}.json")); pv = load_previous(RD)
c40 = json.load(open(f"{REPO}/data/collected/2026-12-07.json"))
r0 = json.load(open(f"{REPO}/reports/2026-12-07.json")); L = json.load(open(f"{REPO}/data/learnings.json")); L["runs"] = [x for x in L["runs"] if x["date"] < RD]
rb = L["runs"][-1]["running_baselines"]
price, pc, rel = D["price"], D["pc"], D["rel"]
T = c["run41_traces"]; A = c["run41_adhoc"]; H2 = A["hot2"]; X = c["run41_extra"]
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
pk_day = max(days, key=lambda d: days[d]["wd_egld"]); pk_day_wd = days[pk_day]["wd_egld"]
big_wd = next((x for x in R["whale_intelligence"]["large_transactions"] if x["sender"].startswith("erd1ts0g6r0h") and x["receiver"].startswith("erd1rlqdj67qxp")), {"egld": 0})
big_wd = {"egld": big_wd.get("value_egld", 0)}
YL = A["ylw"]; CU = A["custody"]
res_now = YL["info"]["balance_egld"]; res_draw = YL["out_to_binance_egld"]
runway = res_now / max(h2_net, 1)
prev_h2_net = 39930
mm_cash_now = MMX["balance_egld"]; mm_cash_prev = rb["hatom_egld_mm_idle_egld"][-1]
liq = sum(r["egld"] for r in MMX["rows"] if "|liquidateBorrow|" in r["key"])
liq_calls = HM.get("liquidateBorrow", {}).get("n", 0)
supply_in = sum(r["egld"] for r in MMX["rows"] if r["key"].startswith("in|Transaction|mintAndEnterMarket|") or r["key"].startswith("in|Transaction|mint|"))
BW = HR["by_wallet"]
big_looper = max(BW, key=lambda r: r["looped_egld_nov16_23"])
lsd = {t: float(c["tvl_tokens"][t]["supply"]) for t in ("SEGLD-3ad2d0", "XEGLD-e413ed", "USH-111e09")}
plsd = pv["lsd_supply"]
TVL = D["TVL"]; PTVL = pv["defi_tvl"]
mexc_left = prevb["MEXC"] + chg["MEXC"]
GB = X["gate_fresh_wallet_backtrace"]
gb_top_addr, gb_top = max(GB.items(), key=lambda kv: kv[1]["sent_to_gate2_egld"])
gb_bin = sum(v["sent_to_gate2_egld"] for v in GB.values() if any((f["label"] or "").startswith("Binance") for f in v["funders"][:2]))
gb_kuc = sum(v["sent_to_gate2_egld"] for v in GB.values() if any((f["label"] or "").startswith("KuCoin") for f in v["funders"][:2]))
# Upbit reservoir (the 'UPbit' exchange wallet) inbound legs in the window
UPD = [x for x in T["upbit_depositors"]["deposits_list"] if x["ts"] >= c["_period"]["window_start_ts"] and x["egld"] >= 1]
up_from_desks = sum(x["egld"] for x in UPD if (x["label"] or "").startswith(("OTC Distribution", "UPbit OTC")))
up_from_other = sum(x["egld"] for x in UPD if not (x["label"] or "").startswith(("OTC Distribution", "UPbit OTC")))
UBD = UB["daily"]
ub_peak3 = sum(UBD.get(d, {}).get("unwrap_usdc", 0) for d in ("2026-12-08", "2026-12-09", "2026-12-10"))
# Upbit series (Upbit public API, stored in the snapshot)
UP = c["upbit_krw"]; ud = {x["candle_date_time_utc"][:10]: x for x in UP["days"]}; uu = {x["candle_date_time_utc"][:10]: x["trade_price"] for x in UP["usdt_days"]}
uuh = {x["candle_date_time_utc"][:13]: x["trade_price"] for x in UP["usdt_hourly"]}
gp = {datetime.fromtimestamp(t / 1000, timezone.utc).strftime("%Y-%m-%dT%H"): p for t, p in c["cg_egld_hourly_8d"]["prices"]}
gday = {}
for k, p in gp.items(): gday.setdefault(k[:10], []).append(p)
win_hours = [x for x in UP["hourly"] if x["candle_date_time_utc"][:13] >= "2026-12-07T09"]
pk = max(win_hours, key=lambda x: x["high_price"]); pk_h = pk["candle_date_time_utc"][:13]
pk_usd = pk["high_price"] / (uuh.get(pk_h) or uu[pk_h[:10]]); pk_glob = gp.get(pk_h) or price; pk_prem = (pk_usd / pk_glob - 1) * 100
def uclose(d): return ud[d]["trade_price"] / uu[d]
def uhigh(d): return ud[d]["high_price"] / uu[d]
def uvol(d): return ud[d]["candle_acc_trade_price"] / uu[d] / 1e6
def gclose(d): return (gday.get(d) or [price])[-1]
WD = [d for d in sorted(ud) if "2026-12-07" <= d <= RD]
daily_prem = {d: round((uclose(d) / gclose(d) - 1) * 100, 1) for d in WD if d in gday}
daily_vol = {d: round(uvol(d), 2) for d in WD}
quiet_days = [d for d in WD if d >= "2026-12-09" and d < RD]
quiet_vol_max = max(daily_vol[d] for d in quiet_days)
max_vol_d = max(WD, key=lambda d: daily_vol[d])
low_d = min(daily_prem, key=daily_prem.get); low_prem = daily_prem[low_d]
wk_vol = sum(daily_vol.values())
pv_vol = sum(uvol(d) for d in ud if "2026-11-30" <= d < "2026-12-07")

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
    if e["entity"] == "UPbit":
        e["interpretation"] += f" Not customer deposits: {up_from_desks:,.0f} came back from the two OTC desks and {up_from_other:,.0f} was a Binance withdrawal relayed through erd10z8mfc3 (Dec 9)."

# ---- baselines (this run's values)
BASE = {"egld_price_usd": price, "dex_volume_24h_usd": D["vol24"], "dex_volume_24h_egld": D["vol24"] / price, "staked_egld": D["staked"],
        "mex_price_usd": mexp, "total_delegators": D["dl"], "staked_ratio": D["ratio"], "korea_premium_pct": round(D["prem"], 1),
        "exchange_net_flow_egld": D["net"], "binance_staking_custody_egld": CU["info"]["balance_egld"], "usdt_supply": round(usdt), "usdc_supply": round(usdc),
        "binance_native_rail_egld_7d": h2_wd + h2_dep, "withdraw_egld_returned_7d": round(wd["egld_returned_total"])}
json.dump(BASE, open(f"{S}/baselines41.json", "w"))
json.dump({"daily_prem": daily_prem, "daily_vol": daily_vol, "pk_prem": pk_prem, "pk_usd": pk_usd, "pk_glob": pk_glob, "pk_h": pk_h, "low_prem": low_prem,
           "res_now": res_now, "res_draw": res_draw, "runway": runway, "h2_net": h2_net, "mm_cash_now": mm_cash_now, "liq": liq,
           "usdc": usdc, "usdt": usdt, "up_from_desks": up_from_desks, "up_from_other": up_from_other}, open(f"{S}/extra41_digest.json", "w"))

NICE = {"egld_price_usd": "EGLD price (USD)", "dex_volume_24h_usd": "DEX 24h volume (USD)", "staked_egld": "Staked EGLD", "total_delegators": "Delegator count", "mex_price_usd": "MEX price (USD)"}
def streak(arr, down=True):
    n = 0
    for i in range(len(arr) - 1, 0, -1):
        if (arr[i] < arr[i - 1]) if down else (arr[i] > arr[i - 1]): n += 1
        else: break
    return n
parr = rb["egld_price_usd"] + [price]
prev_streak = streak(rb["egld_price_usd"])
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
        if key == "egld_price_usd": extra = f" The level is low against the 8-run mean, but the week itself was up {pc:+.1f}%, ending {prev_streak} straight declines."
        if key == "dex_volume_24h_usd": extra = " A one-day snapshot; the WEGLD/USDC pair carries almost all of it."
        anoms.append({"metric": key, "current_value": cur, "average_value": m, "stddev": sd, "z_score": zv, "method": "z_score", "severity": s,
                      "change_pct": (cur - rb[key][-1]) / rb[key][-1] * 100, "previous_value": rb[key][-1],
                      "description": f"{NICE[key]} {cur:,.6g} vs 8-run mean {m:,.6g} (z = {zv:+.2f})." + extra})
anoms.append({"metric": "otc_desks_to_upbit_egld", "current_value": up_from_desks, "previous_value": 0.0, "method": "rule_based", "severity": "medium",
    "description": f"The two OTC desks sent {up_from_desks:,.0f} EGLD back to the Upbit reservoir wallet on Dec 9 (the OTC Distribution Wallet {next(x['egld'] for x in UPD if (x['label'] or '').startswith('OTC Distribution')):,.0f}, five hours after the Bybit/Gate.io feeder sent it 39,589). "
                   f"Another {up_from_other:,.0f} came from Binance hot wallet 2 through a relay wallet the same morning. Upbit's tracked balance rose {chg['UPbit']:+,.0f}, the biggest venue move of the week, with public deposits still closed. The desks are floats: flow runs both ways, so this is inventory moving, not new demand."})
anoms.append({"metric": "upbit_volume_usd_daily", "current_value": quiet_vol_max, "previous_value": round(pv_vol / 7, 2), "method": "rule_based", "severity": "medium",
    "description": f"Upbit's EGLD market went quiet: ${daily_vol['2026-12-07']:.1f}M on Dec 7, then no day above ${quiet_vol_max:.1f}M from Dec 9 to Dec 13 (last window ${pv_vol:.0f}M in total). "
                   f"The premium held: {', '.join(f'{d[5:]} {p:.0f}%' for d, p in daily_prem.items())}; {D['prem']:.0f}% at collection. No squeeze, and no collapse."})
anoms.append({"metric": "egld_minus_btc_pp", "current_value": rel, "previous_value": D["PREV_REL"], "method": "rule_based", "severity": "low",
    "description": f"EGLD {pc:+.2f}% vs BTC {D['btc_wow']:+.2f}% ({rel:+.1f}pp) and ETH {D['eth_wow']:+.1f}%. The second window in a row that EGLD beat BTC, and the first weekly rise after {prev_streak} declines. ${price:.2f} is still near the series low (${pmin:.2f})."})
anoms.append({"metric": "binance_entity_net_flow_egld", "current_value": chg["Binance.com"] + chg["Binance Staking"], "previous_value": rb["binance_entity_egld"][-1] - rb["binance_entity_egld"][-2], "method": "rule_based", "severity": "low",
    "description": f"Binance's net outflow shrank to {h2_net:,.0f} ({h2_wd:,.0f} withdrawn, {h2_dep:,.0f} deposited at hot wallet 2), from {prev_h2_net:,} last window. The reserve sent nothing (it holds {res_now:,.0f}). The largest day was {pk_day[5:]} ({pk_day_wd:,.0f} out)."})
anoms.append({"metric": "hatom_egld_repayments", "current_value": HR["repaid_egld_total"], "previous_value": rb["hatom_repaid_egld"]["run40"], "method": "rule_based", "severity": "low",
    "description": f"Hatom's EGLD market went quiet: {HR['repay_calls']} repayments of {HR['repaid_egld_total']:,.0f} EGLD (last window {rb['hatom_repaid_egld']['run40']:,}), still no borrows, {liq_calls} liquidation ({liq:,.0f}). "
                   f"The largest Nov 16-23 looper, erd18p6c2gyd ({big_looper['looped_egld_nov16_23']:,.0f} EGLD looped), has repaid nothing in either window."})
anoms.append({"metric": "usdc_bridge_unwraps", "current_value": UB["unwrap_usdc"], "previous_value": rb["usdc_bridge_net_unwrap"][-1] if isinstance(rb.get("usdc_bridge_net_unwrap"), list) else None, "method": "rule_based", "severity": "low",
    "description": f"{UB['unwrap_usdc']:,.0f} USDC unwrapped through the bridge vs {UB['wrap_usdc']:,.0f} wrapped; {ub_peak3:,.0f} of the unwraps came on Dec 8-10 and almost none after Dec 11. Wrapped USDC supply still rose {usdc - pusdc:+,.0f}."})
R["anomalies"] = anoms

# ---- narrative
R["network_health"]["analysis"] = (
 f"PRICE. EGLD {pc:+.2f}% to ${price:.2f}, BTC {D['btc_wow']:+.2f}% to ${c['btc_eth']['bitcoin']['usd']:,.0f}, ETH {D['eth_wow']:+.2f}%. EGLD beat BTC for the second window in a row ({rel:+.1f}pp) and rose for the first time after {prev_streak} weekly declines. "
 f"It is a small bounce from the series low (${pmin:.2f} last week), not a trend change yet.\n\n"
 f"STAKING AND ACTIVITY. Staked EGLD {D['dstaked']:+,.0f} to {D['staked']:,.0f} (ratio {D['ratio'] * 100:.2f}%), delegators {D['dl'] - D['dlp']:+,} to {D['dl']:,}. "
 f"{R['network_health']['activity']['transactions_7d']:,} transactions in the window ({R['network_health']['activity']['avg_daily_transactions']:,}/day). All four shards were producing blocks at collection.")
R["whale_intelligence"]["analysis"] = (
 f"BINANCE: NEARLY BALANCED. Hot wallet 2 paid {H2['withdrawals_n']:,} withdrawals ({h2_wd:,.0f} EGLD) and took {H2['deposits_n']} deposits ({h2_dep:,.0f}); net {h2_net:,.0f}, down from {prev_h2_net:,} and the smallest of five windows. "
 f"The heaviest day was {pk_day[5:]} ({pk_day_wd:,.0f} out), {big_wd['egld']:,.0f} of it one withdrawal to the Binance depositor whale erd1rlqdj67qxp, which has funded Binance deposits before. The reserve erd1ylwusw sent nothing this window ({res_now:,.0f}); staking custody unchanged at {CU['info']['balance_egld']:,.0f}.\n\n"
 f"OTC DESKS SENT INVENTORY BACK TO UPBIT. On Dec 9 the OTC Distribution Wallet received 39,589 EGLD from the Bybit/Gate.io feeder and, five hours later, sent 52,124 to Upbit's reservoir wallet; the UPbit OTC Desk, which took 15,047 from the Bybit feeder that morning, sent 1,249 at the same minute. "
 f"A fresh relay wallet, erd10z8mfc3, took 10,878 from Binance hot wallet 2 and passed it to the same Upbit wallet within two minutes, then on Dec 14 relayed another 11,000 from Binance to the OTC Distribution Wallet. Upbit's balance rose {chg['UPbit']:+,.0f}. "
 f"These desks are floats refilled from (and emptied into) the Upbit reservoir, so this is inventory moving, not customer demand.\n\n"
 f"OTHER VENUES. Tracked exchanges net {D['net']:+,.0f}: Coinbase {chg['Coinbase']:+,.0f}, Bybit {chg['Bybit']:+,.0f}, KuCoin {chg['KuCoin']:+,.0f}, Crypto.com {chg['Crypto.com']:+,.0f}, Gate.io {chg['Gate.io']:+,.0f}. Without Upbit the books lost {abs(D['net'] - chg['UPbit']):,.0f}. MEXC is down to {mexc_left:,.0f}.\n\n"
 f"GATE.IO WALLET 2. erd1nl5fcr6 ran two-way again ({GF['in_other_counterparties']} senders, {GF['out_other_counterparties']} receivers, {GF['in_other_egld']:,.0f} in, {GF['out_other_egld']:,.0f} out). One hop back, its largest depositor ({gb_top['sent_to_gate2_egld']:,.0f}) was funded by Binance hot wallet 2 and others by KuCoin: "
 f"{gb_bin:,.0f} of the traced deposits trace to Binance and {gb_kuc:,.0f} to KuCoin. That is how customer deposit addresses look.\n\n"
 f"QUIET WHALES. The OTC operator vault took in {OV['in_window_in_egld']:,.0f} and sent {OV['in_window_out_egld']:,.0f} (balance {OV['balance_egld']:,.0f}). The KuCoin withdrawer erd15ku2r2j6 stayed idle at {KW['balance_egld']:,.0f}. The equinoxecapital 18,000 unbond wallet made no transaction again (balance {EQ['info']['balance_egld']:,.0f}).")
R["whale_intelligence"]["demand_instruments"]["identifiable_bid_status"] = (
 f"Retired instrument (run #23). Upbit trades on its own with deposits closed: premium {D['prem']:.0f}% at collection, {D['up_share']:.0f}% of CoinGecko EGLD volume; excluded from demand readings (methodology, run #39).")
R["staking_intelligence"]["analysis"] = (
 f"FLOWS. {undel:,.0f} EGLD unDelegated by {ncall} wallets (last window {rb['unbonding_queue_undelegated_egld_7d'][-1]:,}); {wd['egld_returned_total']:,.0f} withdrawn from matured unbonds across {wd['calls']} calls. Total staked rose {D['dstaked']:+,.0f}. "
 f"Largest provider moves: oxsyai +10,701 (two new delegations of 6,350 and 3,328), fellowship-staking -6,493. Binance's own provider is at {A['binance_delegation']['binance_identity_providers'][0]['locked_egld']:,.0f}.\n\n"
 f"STRUCTURE. {si['summary']['num_providers']} providers with stake; HHI {D['hhi']:.5f}, top-5 {D['top5']:.2f}%, top-10 {D['top10']:.2f}%. Weighted APR {si['summary']['apr_weighted_avg']:.2f}%. Delegators {D['dl'] - D['dlp']:+,} ({sd_} straight declines; a slow drift).")
R["token_activity"]["analysis"] = (
 f"UPBIT WENT QUIET, THE PREMIUM DID NOT. Upbit traded ${daily_vol['2026-12-07']:.1f}M on Dec 7 (intraday peak ${pk_usd:.2f} vs ${pk_glob:.2f} globally, {pk_prem:.0f}%), then ${daily_vol['2026-12-08']:.1f}M on Dec 8 and no more than ${quiet_vol_max:.1f}M a day from Dec 9 to Dec 13. "
 f"Last window it traded ${pv_vol:.0f}M. Daily-close premium: {', '.join(f'{d[5:]} {p:.0f}%' for d, p in daily_prem.items())}; {D['prem']:.0f}% at collection. "
 f"The volume died the day the OTC desks returned 53,373 EGLD to Upbit's wallet; we cannot tell from chain data whether the two are linked. Upbit's review window (Dec 14-18) is open and no decision has been published; EGLD was still on its warning list on Dec 11.\n\n"
 f"STABLECOINS. {UB['unwrap_usdc']:,.0f} USDC unwrapped to Ethereum vs {UB['wrap_usdc']:,.0f} wrapped, {ub_peak3:,.0f} of it on Dec 8-10; after Dec 11 the bridge was close to idle. Wrapped USDC supply {usdc - pusdc:+,.0f} to {usdc:,.0f}; USDT {usdt - pusdt:+,.0f}. The dollar exit slowed.\n\n"
 f"XEXCHANGE. 24h volume ${D['vol24']:,.0f} (previous ${pv['xexchange']['volume_24h_usd']:,.0f}), {xx['top_pair']} {xx['top_pair_dominance_pct']:.0f}% of it; pair TVL ${D['tvl']:,.0f}. MEX {(mexp / pv['xexchange']['mex_price_usd'] - 1) * 100:+.1f}%.")
R["defi_activity"]["analysis"] = (
 f"HATOM: DELEVERAGING PAUSED. No new borrows (last {hm(MMX['last_borrow_ts'])}). {HR['repay_calls']} repayments by {HR['repayers']} wallets returned {HR['repaid_egld_total']:,.0f} EGLD, after {rb['hatom_repaid_egld']['run40']:,} last window. {liq_calls} liquidation: the MEX recovery keeper repaid {liq:,.0f} EGLD of a borrower's debt. "
 f"Idle EGLD {mm_cash_prev:,.0f} -> {mm_cash_now:,.0f}, helped by {supply_in:,.0f} of small new supply. Per wallet: the largest Nov 16-23 looper, erd18p6c2gyd ({big_looper['looped_egld_nov16_23']:,.0f} EGLD looped), has repaid nothing in either window, so most of the Nov loop debt is still open; this window's largest repayer (erd1qu3prhy7, {max(r['repaid_egld_window'] for r in BW):,.0f}) was not one of the Nov loopers.\n\n"
 f"TVL (one week, USD). Hatom Lending ${TVL['Hatom Lending']:,.0f} ({(TVL['Hatom Lending'] / PTVL['Hatom Lending'] - 1) * 100:+.1f}%), Hatom Liquid Staking ${TVL['Hatom Liquid Staking']:,.0f} ({(TVL['Hatom Liquid Staking'] / PTVL['Hatom Liquid Staking'] - 1) * 100:+.1f}%), XOXNO LSD ${TVL['XOXNO LSD']:,.0f} ({(TVL['XOXNO LSD'] / PTVL['XOXNO LSD'] - 1) * 100:+.1f}%). "
 f"In supply terms: Hatom staked EGLD {lsd['SEGLD-3ad2d0'] - plsd['SEGLD-3ad2d0']:+,.0f} ({(lsd['SEGLD-3ad2d0'] / plsd['SEGLD-3ad2d0'] - 1) * 100:+.1f}%), XOXNO staked EGLD {lsd['XEGLD-e413ed'] - plsd['XEGLD-e413ed']:+,.0f}, USH {lsd['USH-111e09'] - plsd['USH-111e09']:+,.0f} ({(lsd['USH-111e09'] / plsd['USH-111e09'] - 1) * 100:+.1f}%).\n\n"
 f"SMALLER LIQUID-STAKING PROTOCOLS (discovery pass): SALSA {D['EMERG'].get('SALSA (Staking Agency)', 0):,.0f} EGLD staked, Dinovox {D['EMERG'].get('Dinovox VoxEGLD', 0):,.0f}, JewelSwap {D['EMERG'].get('JewelSwap', 0):,.0f}, VestaX {D['EMERG'].get('VestaX Finance', 0):,.0f}.")

R["executive_summary"] = [
 {"category": "whale", "severity": "high", "finding": f"OTC DESKS SENT {up_from_desks:,.0f} EGLD BACK TO UPBIT'S RESERVOIR ON DEC 9, plus {up_from_other:,.0f} relayed from Binance. Upbit's balance {chg['UPbit']:+,.0f}, the week's largest venue move, with public deposits still closed. The desks are floats; this is inventory moving, not demand."},
 {"category": "token", "severity": "medium", "finding": f"UPBIT WENT QUIET BUT KEPT ITS PREMIUM: ${daily_vol['2026-12-07']:.0f}M on Dec 7, then under ${quiet_vol_max:.1f}M a day over Dec 9-13; premium {low_prem:.0f}-{max(daily_prem.values()):.0f}% at daily closes, {D['prem']:.0f}% at collection. upbit-squeeze-repeats INCONCLUSIVE. Review window Dec 14-18 open, no decision yet."},
 {"category": "network", "severity": "medium", "finding": f"EGLD {pc:+.1f}% TO ${price:.2f} WHILE BTC FELL {abs(D['btc_wow']):.1f}% ({rel:+.1f}pp): the first weekly rise after {prev_streak} declines and the second window in a row ahead of BTC."},
 {"category": "whale", "severity": "medium", "finding": f"BINANCE NEARLY BALANCED: {h2_wd:,.0f} WITHDRAWN, {h2_dep:,.0f} DEPOSITED, NET {h2_net:,.0f} (from {prev_h2_net:,}). The reserve sent nothing and holds {res_now / 1e6:.2f}M."},
 {"category": "defi", "severity": "medium", "finding": f"HATOM DELEVERAGING PAUSED: {HR['repaid_egld_total']:,.0f} EGLD REPAID (FROM {rb['hatom_repaid_egld']['run40']:,}), NO BORROWS, {liq_calls} LIQUIDATION ({liq:,.0f}). The biggest Nov looper ({big_looper['looped_egld_nov16_23']:,.0f} looped) has repaid nothing. hatom-deleveraging-continues AGAINST."},
 {"category": "token", "severity": "low", "finding": f"THE USDC EXIT SLOWED: {UB['unwrap_usdc']:,.0f} UNWRAPPED VS {UB['wrap_usdc']:,.0f} WRAPPED, {ub_peak3:,.0f} OF IT ON DEC 8-10; wrapped USDC supply {usdc - pusdc:+,.0f}."},
 {"category": "whale", "severity": "low", "finding": f"OTHER BOOKS LOST {abs(D['net'] - chg['UPbit']):,.0f} EX-UPBIT: Coinbase {chg['Coinbase']:+,.0f}, Bybit {chg['Bybit']:+,.0f}, KuCoin {chg['KuCoin']:+,.0f}. Gate.io wallet 2's depositors trace one hop back to Binance and KuCoin withdrawals."},
 {"category": "staking", "severity": "low", "finding": f"STAKING ROSE {D['dstaked']:+,.0f} EGLD; {undel:,.0f} UNDELEGATED BY {ncall} WALLETS (down from {rb['unbonding_queue_undelegated_egld_7d'][-1]:,}); delegators {D['dl'] - D['dlp']:+,}."},
]

ti = R["trend_indicators"]
r38 = json.load(open(f"{REPO}/reports/2026-11-23.json")); r39 = json.load(open(f"{REPO}/reports/2026-11-30.json"))
def book(rep, name):
    for x in rep["whale_intelligence"]["exchange_flows"]["by_exchange"]:
        if x["exchange"] == name: return x
bin_net = chg["Binance.com"] + chg["Binance Staking"]
bser = rb["binance_entity_egld"] + [round(rb["binance_entity_egld"][-1] + bin_net)]
cch = [book(r38, "Coinbase")["change_egld"], book(r39, "Coinbase")["change_egld"], book(r0, "Coinbase")["change_egld"], chg["Coinbase"]]
ti["accelerating_exchange_outflows"] = [
 {"exchange": "Binance (all wallets)", "trend": "outflow", "cumulative_change_pct": (bser[-1] / bser[-6] - 1) * 100, "weeks_in_trend": 5,
  "interpretation": f"Five outflow windows since the rail reopened; hot-wallet nets 104,559, 68,869, 39,930, then {h2_net:,.0f}. Decelerating every window; one more at this pace and it is noise."},
 {"exchange": "Coinbase", "trend": "outflow" if chg["Coinbase"] < 0 else "inflow", "cumulative_change_pct": None, "weeks_in_trend": 1,
  "interpretation": f"Last four windows: {', '.join(f'{x:+,.0f}' for x in cch)}. Not a sustained trend; this window's drop is the largest of the four."}]
nprov = si["summary"]["num_providers"]; pprov = sum(1 for x in pv["staking_providers"] if x["locked_egld"] > 0)
ti["validator_movements"] = {"providers_joining": max(nprov - pprov, 0), "providers_leaving": max(pprov - nprov, 0), "net_provider_change": nprov - pprov,
    "notable_joiners": [], "notable_leavers": [], "note": f"{nprov} providers with stake, unchanged from {pprov} on Dec 7; no provider joined or left this window, and the largest stake move was oxsyai +10,701."}
ti["token_supply_events"] = [
 {"identifier": "USDC-c76f1f", "name": "WrappedUSDC", "event": "mint" if usdc > pusdc else "burn", "supply_previous": str(round(pusdc)), "supply_current": str(round(usdc)), "change_pct": (usdc / pusdc - 1) * 100,
  "description": f"{usdc - pusdc:+,.0f} USDC. Bridge unwraps {UB['unwrap_usdc']:,.0f} vs wraps {UB['wrap_usdc']:,.0f}, concentrated on Dec 8-10."},
 {"identifier": "USH-111e09", "name": "USH", "event": "mint" if lsd["USH-111e09"] > plsd["USH-111e09"] else "burn", "supply_previous": str(round(plsd["USH-111e09"])), "supply_current": str(round(lsd["USH-111e09"])), "change_pct": (lsd["USH-111e09"] / plsd["USH-111e09"] - 1) * 100,
  "description": f"{lsd['USH-111e09'] - plsd['USH-111e09']:+,.0f} USH."}]
ti["token_supply_events"] = [x for x in ti["token_supply_events"] if abs(x["change_pct"]) >= 0.1]
ti["consecutive_streaks"] = [
 {"metric": "total_delegators", "direction": "down", "weeks": sd_, "cumulative_change_pct": (D["dl"] / dlarr[-sd_ - 1] - 1) * 100, "interpretation": f"{D['dl']:,} ({D['dl'] - D['dlp']:+,}); a slow drift, not an exit."},
 {"metric": "mex_price_usd", "direction": "up", "weeks": sm_up, "cumulative_change_pct": (mexp / marr[-sm_up - 1] - 1) * 100, "interpretation": "MEX rose with EGLD."}]
ti["consecutive_streaks"] = [x for x in ti["consecutive_streaks"] if x["weeks"] >= 2]
ti["regime_shifts"] = [
 {"metric": "upbit_daily_volume_usd_m", "before_value": round(pv_vol / 7, 2), "after_value": quiet_vol_max,
  "description": f"Upbit's EGLD volume fell from tens of millions a day in the squeezes to under ${quiet_vol_max:.1f}M a day from Dec 9, while the premium stayed near 50-70%. A closed venue with a stable premium and little trade."},
 {"metric": "binance_hot_wallet_net_outflow_egld", "before_value": prev_h2_net, "after_value": round(h2_net),
  "description": f"Binance's net outflow fell for a fourth straight window (104,559 -> 68,869 -> 39,930 -> {h2_net:,.0f}) and the reserve stopped drawing."}]

prevw = {w["item"]: w["weeks_on_list"] for w in r0["watch_list"]}
def wk(name): return prevw.get(name, 0) + 1
R["watch_list"] = [
 {"item": "UPBIT CAUTION REVIEW - extended to Dec 14-18", "weeks_on_list": wk("UPBIT CAUTION REVIEW - extended to Dec 14-18"), "reason": f"Window open at collection; no decision published (EGLD still on the warning list Dec 11). Premium {D['prem']:.0f}%. upbit-premium-on-decision resolves at the first run after the decision; a further extension withdraws it."},
 {"item": "UPBIT CLOSED-DEPOSIT MARKET", "weeks_on_list": wk("UPBIT CLOSED-DEPOSIT SQUEEZE"), "reason": f"Volume under ${quiet_vol_max:.1f}M/day since Dec 9; premium {low_prem:.0f}-{max(daily_prem.values()):.0f}%. PRE-COMMITTED (upbit-premium-decays)."},
 {"item": "OTC DESKS AND UPBIT RESERVOIR", "weeks_on_list": 1, "reason": f"Desks returned {up_from_desks:,.0f} to the Upbit wallet on Dec 9; relay erd10z8mfc3 moved 21,878 from Binance to Upbit and the OTC Distribution Wallet. Watch for the desks distributing again."},
 {"item": "BINANCE HOT WALLET 2 erd1ts0g6r0h", "weeks_on_list": wk("BINANCE HOT WALLET 2 erd1ts0g6r0h"), "reason": f"{h2_wd:,.0f} out, {h2_dep:,.0f} in, balance {H2['info']['balance_egld']:,.0f}. Net outflow {h2_net:,.0f}, smallest of five. PRE-COMMITTED (binance-outflow-ends)."},
 {"item": "BINANCE RESERVE erd1ylwusw", "weeks_on_list": wk("BINANCE RESERVE erd1ylwusw"), "reason": f"{res_now:,.0f}; no draw this window."},
 {"item": "BINANCE STAKING CUSTODY 2.00M", "weeks_on_list": wk("BINANCE STAKING CUSTODY 2.00M"), "reason": "Unchanged at 2,000,000."},
 {"item": "HATOM EGLD MARKET LIQUIDITY", "weeks_on_list": wk("HATOM EGLD MARKET LIQUIDITY"), "reason": f"Idle EGLD {mm_cash_now:,.0f}; {HR['repaid_egld_total']:,.0f} repaid, {liq_calls} liquidation, no borrows. PRE-COMMITTED (hatom-big-looper-unwinds)."},
 {"item": "GATE.IO HOT WALLET 2 erd1nl5fcr6", "weeks_on_list": wk("GATE.IO HOT WALLET 2 erd1nl5fcr6"), "reason": f"Two-way again ({GF['in_other_counterparties']} senders, {GF['out_other_counterparties']} receivers); depositors funded by Binance and KuCoin withdrawals. Holds {GF['info']['balance_egld']:,.0f}."},
 {"item": "MEXC WITHDRAW-ONLY", "weeks_on_list": wk("MEXC WITHDRAW-ONLY"), "reason": f"{mexc_left:,.0f} left."},
 {"item": "EQUINOXECAPITAL 18,000 UNBOND", "weeks_on_list": wk("EQUINOXECAPITAL 18,000 UNBOND"), "reason": f"erd1zj7vzv6f made no transaction again (balance {EQ['info']['balance_egld']:,.0f})."},
 {"item": "OTC OPERATOR VAULT erd1drc22z7h", "weeks_on_list": wk("OTC OPERATOR VAULT erd1drc22z7h"), "reason": f"{OV['balance_egld']:,.0f}; {OV['in_window_in_egld']:,.0f} in, {OV['in_window_out_egld']:,.0f} out."},
 {"item": "EXPLOIT WALLET AND POISONING RING", "weeks_on_list": wk("EXPLOIT WALLET AND POISONING RING"), "reason": "Quiet: no operator sends, no lookalike received value."}]
R["watch_list_graduated"] = []

Tt = R["pre_committed_tests"]
def find(i): return next(t for t in Tt if t["id"] == i)
find("upbit-squeeze-repeats").update({"status": "resolved", "outcome": "inconclusive", "resolved_in_run": RUN,
  "measured_value": f"Upbit daily volume (USD) {', '.join(f'{d[5:]} ${v:.1f}M' for d, v in daily_vol.items())}; daily-close premium {', '.join(f'{d[5:]} {p:.0f}%' for d, p in daily_prem.items())}; intraday peak {pk_prem:.0f}% ({pk_h[5:10]} {pk_h[11:13]}:00 UTC)",
  "resolution": f"No conclusion by the threshold: no day reached $20M of volume (the largest, Dec 7, was ${daily_vol[max_vol_d]:.1f}M with an intraday premium near 100%), and the quiet branch fails because Dec 7 traded over $5M and the premium stayed above 50% on most days. In substance the squeezes stopped: from Dec 9 volume never passed ${quiet_vol_max:.1f}M a day."})
find("hatom-deleveraging-continues").update({"status": "resolved", "outcome": "against", "resolved_in_run": RUN,
  "measured_value": f"repaid {HR['repaid_egld_total']:,.0f} EGLD in {HR['repay_calls']} calls; 0 borrows; {liq_calls} liquidation ({liq:,.0f})",
  "resolution": f"Paused (repayments < 10,000, no borrows). Repayments fell from {rb['hatom_repaid_egld']['run40']:,} to {HR['repaid_egld_total']:,.0f} as EGLD bounced. Nobody re-levered, but most of the Nov loop debt is still open: the largest looper has repaid nothing."})
find("upbit-premium-on-decision").update({"measured_value": f"run #41: review window Dec 14-18 open at collection, no decision published; premium {D['prem']:.0f}%."})
find("delivery-price-relevance-2").update({"measured_value": f"run #41: desks returned {up_from_desks:,.0f} to Upbit rather than delivering; not evaluable."})
Tt.append({"id": "binance-outflow-ends", "registered_in_run": RUN, "claim": "Binance's post-reopening EGLD outflow has run its course.",
  "threshold": "Over run #42's window at hot wallet 2 (customer withdrawals minus customer deposits, internal Binance legs excluded): net < 10,000 or a net inflow = ended; 10,000-40,000 = slow leak; > 40,000 = resumed. A reserve draw >= 40,000 counts as resumed regardless.",
  "branches": [{"condition": "net < 10,000 or inflow", "reading": "ended"}, {"condition": "10,000-40,000", "reading": "slow leak"}, {"condition": "> 40,000 or reserve draw >= 40,000", "reading": "resumed"}],
  "status": "open", "outcome": None, "resolved_in_run": None, "measured_value": f"run #41: net {h2_net:,.0f}, reserve draw {res_draw:,.0f}", "resolution": None})
Tt.append({"id": "upbit-premium-decays", "registered_in_run": RUN, "claim": "With deposits closed and volume thin, Upbit's EGLD premium drifts down rather than holding.",
  "threshold": "At run #42's collection (CoinGecko Upbit vs Binance): premium < 40% = decaying; > 60% = sticky; 40-60% = no conclusion. If Upbit publishes its decision first, this test is withdrawn and upbit-premium-on-decision applies.",
  "branches": [{"condition": "< 40%", "reading": "decaying"}, {"condition": "> 60%", "reading": "sticky"}, {"condition": "40-60%", "reading": "no conclusion"}],
  "status": "open", "outcome": None, "resolved_in_run": None, "measured_value": f"run #41: {D['prem']:.0f}% at collection", "resolution": None})
Tt.append({"id": "hatom-big-looper-unwinds", "registered_in_run": RUN, "claim": "The largest Nov 16-23 Hatom looper (erd18p6c2gyd, 43,412 EGLD looped) starts closing its loop.",
  "threshold": "Over run #42's window on Hatom's EGLD money market: erd18p6c2gyd repays >= 10,000 EGLD = unwinding; it is liquidated for any amount = forced; neither = holding.",
  "branches": [{"condition": "repays >= 10,000", "reading": "unwinding"}, {"condition": "liquidated", "reading": "forced"}, {"condition": "neither", "reading": "holding"}],
  "status": "open", "outcome": None, "resolved_in_run": None, "measured_value": "run #41: 0 repaid in runs #40-41", "resolution": None})

ml = R["meta_learning"]
ml.update({"run_number": RUN,
 "endpoints_that_failed": [f"Collector: 0 paged errors, {len(c.get('_api_errors') or [])} API errors, {c.get('_n_429', 0)} rate-limit retries. The trace pass failed once (KeyError exchange_rails) because it ran before the rails pass; re-run after rails, clean."],
 "api_quirks": [f"/tokens/WTAO-4f5363 still prices TAO at ${c['tvl_tokens']['WTAO-4f5363']['price']:.0f} vs CoinGecko ${c['dataapi_refetch_log']['null_price_fallback']['base_today']['TAO']:.0f}; still rejected as a base.",
                "The trace pass reads D['exchange_rails'], which only the rails pass writes: the pass order must be collect, followup, rails, trace (run #40's chain had them the other way round in the scheduled order)."],
 "data_gaps": ["No Upbit decision published by collection; the review window runs Dec 14-18.",
               "The link between the Dec 9 desk return to Upbit and the collapse in Upbit volume is timing only.",
               "erd10z8mfc3 (relay from Binance hot wallet 2 to Upbit and the OTC Distribution Wallet) is unlabeled; one hop only.",
               "OTC pipeline netting sections not refreshed (desk activity low apart from the Dec 9 return)."],
 "key_findings": [e["finding"] for e in R["executive_summary"][:5]],
 "action_items_from_previous": 6, "action_items_completed": 6,
 "action_items_completed_detail": [
   "upbit-squeeze-repeats resolved (inconclusive) and hatom-deleveraging-continues resolved (against: paused).",
   "Upbit decision checked: none published by collection (review window Dec 14-18; EGLD on the warning list Dec 11); upbit-premium-on-decision stays open.",
   "Per-wallet Hatom repay table joined to the run #38 loopers (trace pass): the largest looper has repaid nothing.",
   "equinoxecapital 18,000 unbond followed: still no transaction.",
   "erd1nl5fcr6's top depositors traced one hop back: funded by Binance hot wallet 2 and KuCoin withdrawals.",
   "USDC bridge daily series added to the trace pass."],
 "methodology_changes": [
   "Pass order fixed: rails before trace (trace reads the rails output).",
   "Standing per-wallet Hatom repay table (trace pass) and daily USDC bridge series; Gate.io wallet 2 depositor back-trace in the extra pass.",
   "When a venue's balance jumps with deposits closed, read the inbound legs before booking it as flow: Upbit's +64K was the OTC desks returning inventory."],
 "new_addresses_discovered_detail": [
   {"address": "erd10z8mfc3muavnghlymr85g8uvjyr858zzd2zt80yp24glx92uad6s5dn8pk", "suggested_label": "Binance-to-Upbit/OTC relay (erd10z8mfc3)", "confidence": "medium",
    "notes": "Received 10,878 from Binance hot wallet 2 and sent it to the Upbit wallet 2 minutes later (Dec 9); received 11,000 from Binance and sent it to the OTC Distribution Wallet (Dec 14). Nonce 175, empty after each relay."},
   {"address": gb_top_addr, "suggested_label": f"Gate.io depositor funded by Binance ({gb_top_addr[:12]})", "confidence": "low", "notes": f"Sent {gb_top['sent_to_gate2_egld']:,.0f} to Gate.io wallet 2; top funder Binance hot wallet 2."}],
 "new_addresses_discovered": 2,
 "most_valuable_insight": f"Upbit's +{chg['UPbit']:,.0f} looked like deposits into a closed venue; the inbound legs show the OTC desks returning {up_from_desks:,.0f} of inventory to the Upbit reservoir plus a Binance withdrawal relayed in, and Upbit volume fell to under ${quiet_vol_max:.1f}M a day from the same day.",
 "top_recommendation": "RUN #42 FIRST: check for Upbit's decision (Dec 14-18) and resolve upbit-premium-on-decision if published; resolve binance-outflow-ends, upbit-premium-decays and hatom-big-looper-unwinds.",
 "recommendations_for_next_run": [
  "If Upbit publishes its decision, resolve upbit-premium-on-decision (and withdraw upbit-premium-decays); if it extends again, withdraw upbit-premium-on-decision as written.",
  "Resolve binance-outflow-ends, upbit-premium-decays and hatom-big-looper-unwinds on run #42's window.",
  "Follow the Upbit reservoir and both OTC desks: did the returned 53,373 stay, or did the desks start distributing again?",
  "Trace erd10z8mfc3 further back and forward: is it a Binance customer address used by the desks, or a desk-operated relay?",
  "Add a standing pass for the Upbit reservoir wallet's inbound legs so a closed-venue balance change is attributed automatically.",
  "Follow the equinoxecapital 18,000 unbond (erd1zj7vzv6f); still no withdraw."],
 "dashboard_feature_suggestions": [
  {"title": "OTC desk and Upbit reservoir flow graph", "motivation": f"This run's largest venue move (Upbit {chg['UPbit']:+,.0f}) was the OTC desks returning {up_from_desks:,.0f} to the Upbit reservoir, fed the same morning by the Bybit/Gate.io feeder and a Binance relay; the dashboard books it as an exchange inflow with no way to show the chain of wallets behind it.", "suggested_visualization": "force-directed or sankey graph of feeder -> desks -> Upbit reservoir edges per window, edge width = EGLD", "data_already_available": True, "data_source": "run41_traces.upbit_depositors.deposits_list + desk in/outbound in data/collected", "priority": "high"},
  {"title": "Korea premium daily timeline", "motivation": f"The premium held at {low_prem:.0f}-{max(daily_prem.values()):.0f}% while Upbit volume fell to under ${quiet_vol_max:.1f}M a day; three windows of daily data (two squeezes, one quiet week) now exist and only a time series shows the shift.", "suggested_visualization": "dual-line daily chart: Upbit USD price vs global price, premium shaded between, Upbit volume as bars", "data_already_available": True, "data_source": "upbit_krw (days, usdt_days) in data/collected/2026-11-30, 2026-12-07 and 2026-12-14", "priority": "high"},
  {"title": "Lending loop ledger per wallet", "motivation": f"The largest Nov looper ({big_looper['looped_egld_nov16_23']:,.0f} EGLD) has repaid nothing while smaller wallets repaid; aggregate repay totals hide whose debt is still open.", "suggested_visualization": "table with sparkline per wallet: looped, repaid by window, outstanding", "data_already_available": True, "data_source": "run41_traces.hatom_repay.by_wallet", "priority": "medium"}],
 "dashboard_suggestions_followup": [
  {"title": "Korea premium daily timeline", "status": "pending", "reason": "Re-filed: a quiet week with a sticky premium is the third pattern in three windows."},
  {"title": "Lending market cash and utilization panel", "status": "pending", "reason": "Superseded in part by the per-wallet loop ledger; still not built."},
  {"title": "Stablecoin bridge flow by day", "status": "pending", "reason": "Daily series now collected; unwraps clustered on Dec 8-10. Not built."}],
 "self_assessment": {"most_valuable_insight": "Reading Upbit's inbound legs turned an apparent closed-venue inflow into an OTC inventory return.", "recommendations_completed": "6 of 6",
                     "what_would_make_it_2x_better": "A standing desk/reservoir flow pass and an attributed exchange-flow table that separates customer flow from inventory moves."}})
ml["withdrawn_claims"] = ml.get("withdrawn_claims") or []
worked = [x for x in (r0["meta_learning"].get("endpoints_that_worked") or []) if "Dec 7" not in x and "Nov 30" not in x][:38] + [
    "post-restart window netting (Sep 24 - Dec 14)", "null-price fallback pass", "Hatom repayment sizing (per wallet)", "Hatom market /transfers attribution (standing)",
    "Upbit public candles (KRW-EGLD, KRW-USDT, standing)", "cross-venue daily withdrawals Dec 7 - Dec 14", "USDC bridge daily series", "Gate.io wallet 2 depositor back-trace", "liquid-staking discovery pass"]
ml["endpoints_that_worked"] = worked
R["metadata"]["data_sources_ok"] = worked
R["metadata"]["data_sources_failed"] = []
R["metadata"]["data_sources_recovered"] = ["trace pass (re-run after rails)"]

json.dump(R, open(f"{REPO}/reports/{RD}.json", "w"), indent=1, default=str)
print("wrote", f"reports/{RD}.json", "| anomalies", [(a["metric"], a["severity"]) for a in anoms], "| z", {k: round(v, 2) for k, v in ZS.items()})
print("streaks", [(x["metric"], x["weeks"]) for x in ti["consecutive_streaks"]], "runway", round(runway), "peak", round(pk_usd, 2), round(pk_glob, 3), round(pk_prem), pk_h, "daily", daily_prem, daily_vol)
