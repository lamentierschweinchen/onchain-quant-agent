#!/usr/bin/env python3
"""Run #40 (from run #39): refresh previous.json, methodology (new rules + Evolution Log row) and append the learnings entry.
known-addresses.json was updated before assembly (hot wallet 2, depositor whale, two lookalikes). Idempotent: re-running
replaces this run's learnings entry and methodology block instead of appending twice."""
import json, copy, sys
sys.path.insert(0, "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent/scripts")
from report_template import archive_previous, load_previous
REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"; RD = "2026-12-07"; RUN = 40
S = "/private/tmp/claude-501/s/502178233754/scratchpad"
c = json.load(open(f"{REPO}/data/collected/{RD}.json")); R = json.load(open(f"{REPO}/reports/{RD}.json"))
cur_prev = json.load(open(f"{REPO}/data/previous.json"))
if cur_prev["snapshot_date"] < RD: archive_previous(cur_prev)   # keep the pre-run snapshot so assemblers can be re-run safely
pv = load_previous(RD)
kn = json.load(open(f"{REPO}/data/known-addresses.json")); L = json.load(open(f"{REPO}/data/learnings.json"))
D = json.load(open(f"{S}/digest40.json")); B = json.load(open(f"{S}/baselines40.json"))
A = c["run40_adhoc"]; H2 = A["hot2"]; T = c["run40_traces"]; X = c["run40_extra"]
LM = {}
for s, e in kn.items():
    if isinstance(e, dict):
        for a, m in e.items():
            if isinstance(m, dict) and a.startswith("erd1"): LM[a] = m.get("name")
eco = c["economics"]; st = c["stats"]; E = 1e18
P = copy.deepcopy(pv); P.pop("_run38_note", None); P.pop("_run39_note", None)
P["snapshot_date"] = RD
P["economics"] = {"egld_price_usd": eco["price"], "market_cap_usd": eco["marketCap"], "total_supply": eco["totalSupply"], "circulating_supply": eco["circulatingSupply"],
  "staked_egld": eco["staked"], "staked_ratio": eco["staked"] / eco["circulatingSupply"], "staking_apr": eco["apr"], "base_apr": eco["baseApr"], "topup_apr": eco["topUpApr"],
  "token_market_cap_usd": eco["tokenMarketCap"], "btc_price_usd": c["btc_eth"]["bitcoin"]["usd"], "eth_price_usd": c["btc_eth"]["ethereum"]["usd"]}
P["activity"] = {"total_accounts": st["accounts"], "total_transactions": st["transactions"], "epoch": st["epoch"], "blocks": st["blocks"], "shards": 3}
P["top_accounts"] = [{"address": x["address"], "balance_egld": int(x["balance"]) / E, "label": LM.get(x["address"], "Unknown")} for x in c["top_accounts"][:100]]
P["top_tokens_by_holders"] = [{"identifier": t["identifier"], "name": t.get("name"), "holders": t["accounts"], "price_usd": t.get("price"), "supply_raw": t.get("supply"), "decimals": t.get("decimals")} for t in c["tokens_holders"][:25]]
P["top_tokens_by_volume"] = [{"identifier": t["identifier"], "name": t.get("name"), "transactions": t.get("transactions"), "holders": t.get("accounts")} for t in c["tokens_txs"][:25]]
P["newly_issued_tokens"] = R["token_activity"]["newly_issued"]
P["staking_providers"] = [{"provider": p.get("identity") or p["provider"], "name": p.get("identity") or p["provider"], "address": p["provider"], "locked_egld": float(p.get("locked", 0) or 0) / E,
  "num_delegators": p.get("numUsers"), "apr": p.get("apr"), "fee": p.get("serviceFee"), "num_nodes": p.get("numNodes")} for p in c["providers"]]
P["staking_concentration"] = {"hhi": D["hhi"], "top_5_share_pct": D["top5"], "top_10_share_pct": D["top10"], "total_locked_egld": R["staking_intelligence"]["summary"]["total_delegated_egld"]}
P["exchange_balances"] = {k: pv["exchange_balances"][k] + D["chg"][k] for k in pv["exchange_balances"]}
# run #40: Gate.io now includes erd1nl5fcr6; the assembler's change was computed against last week + its Nov 30 balance
P["exchange_balances"]["Gate.io"] += json.load(open(f"{REPO}/data/collected/2026-11-30.json"))["run39_extra"]["gate_fresh_wallet"]["balance_egld"]
P["_exchange_balances_note"] = "'Binance.com' includes hot wallet 2 (erd1ts0g6r0h), erd1sdslvl, erd1ylwusw (reserve) and the 300K cold wallet. 'Gate.io' includes erd1nl5fcr6 (probable hot wallet 2) from run #40."
P["defi_tvl"] = D["TVL"]
P["lsd_supply"] = {t: float(c["tvl_tokens"][t].get("supply") or 0) for t in ["SEGLD-3ad2d0", "XEGLD-e413ed", "SWTAO-356a25", "USH-111e09"]}
P["lsd_staked_egld_emerging"] = D["EMERG"]
def stable(k): s = c[k]; return (int(s["minted"]) - int(s["burnt"])) / 10 ** s["decimals"]
P["stablecoin_supply"] = {"USDC-c76f1f": float(round(stable("stable_USDC-c76f1f"))), "USDT-f8c08c": float(round(stable("stable_USDT-f8c08c")))}
x = R["token_activity"]["xexchange"]
P["xexchange"] = {"volume_24h_usd": D["vol24"], "total_pairs": x["total_pairs"], "mex_price_usd": x["mex_price_usd"], "mex_market_cap_usd": x["mex_market_cap_usd"],
  "mex_price_source": "xExchange /mex/economics", "volume_status": x["volume_status"], "pool_tvl_usd": D["tvl"], "turnover_ratio_pct": x["turnover_ratio_pct"],
  "volume_24h_egld": D["vol24"] / D["price"], "pool_tvl_egld": D["tvl"] / D["price"]}
P["binance_rail"] = {"hot_wallet": H2["address"], "old_hot_wallet": "erd1sdslvlxvfnnflzj42l8czrcngq3xjjzkjp3rgul4ttk6hntr4qdsv6sets", "first_tx_utc": "2026-11-09 18:29",
  "deposits_7d": H2["deposits_egld"], "withdrawals_7d": H2["withdrawals_egld"], "deposit_sweeps_7d": H2["deposits_n"], "withdrawal_txs_7d": H2["withdrawals_n"], "state": "open",
  "reserve_wallet": A["ylw"]["address"], "reserve_balance_egld": A["ylw"]["info"]["balance_egld"], "withdrawal_pause_days": [], "reserve_draw_7d": A["ylw"]["out_to_binance_egld"],
  "rail_window_end_ts": c["_period"].get("rail_window_end_ts")}
wa = [w for w in pv["watch_addresses"]]
for w in wa:
    w["weeks_tracked"] = w.get("weeks_tracked", 0) + 1
    if w["address"] in c["accounts"]: w["balance_egld"] = int(c["accounts"][w["address"]]["info"]["balance"]) / E
    # run #39: never rewrite labels here; the collector reads them and venue matching drifted when run #38 did (reserve wallet dropped from Binance.com)
    if w["address"] == H2["address"]: w["balance_egld"] = H2["info"]["balance_egld"]; w["note"] = f"run #40: net outflow {H2['withdrawals_egld'] - H2['deposits_egld']:,.0f}"
    if w["address"] == A["ylw"]["address"]: w["note"] = f"run #40: drew {A['ylw']['out_to_binance_egld']:,.0f}"
have = {w["address"] for w in wa}
GF = X["gate_fresh_wallet"]
for w in wa:
    if w["address"] == GF["address"]: w["balance_egld"] = GF["info"]["balance_egld"]; w["note"] = "run #40: behaves as Gate.io hot wallet 2 (52 senders, 34 receivers); counted as Gate.io"
    if w["address"].startswith("erd1zj7vzv6f"): w["note"] = "run #40: no transaction in the window; withdrawal pending"
P["watch_addresses"] = wa
P["_run40_note"] = "SWTAO/HUSDC/HWTAO API prices present (no fallback). defi_tvl on a one-week basis from token market caps. Binance wallets and Gate.io wallet 2 pinned by address in the assembler."
json.dump(P, open(f"{REPO}/data/previous.json", "w"))

# ---------------------------------------------------------------- methodology
BEGIN, END = "<!-- run40:begin -->", "<!-- run40:end -->"
SECTION = BEGIN + """
### A CLOSED-DEPOSIT SQUEEZE REPEATS (run #40, 2026-12-07)

upbit-squeeze-deflates resolved against. The Upbit premium fell from 46% (Nov 30 close) to 24% (Dec 2 close), which by itself would have read as a fade, then Upbit volume rose from $1.2M to $39.6M (Dec 3) and $35.9M (Dec 4) and the price peaked at $4.98 vs $2.11 globally (+136%) while the global price fell about 20%. A single collection-time premium would have missed both the dip and the second spike. Rule: read the closed venue's premium as a daily series (Upbit candles are now fetched every run) and test for repeat spikes, not a monotone fade.

### COUNT A MIGRATED HOT WALLET IN BOTH WEEKS (run #40, 2026-12-07)

Gate.io's old wallet went idle (1.4 EGLD, no value-bearing transfer) and erd1nl5fcr6 took 52 depositors and paid 34 receivers. The watch-list label began with 'Gate.io', so the assembler's prefix match booked the wallet's whole 58,373 EGLD as a Gate.io inflow. Rule: when a venue migrates, pin the new wallet by address and add its previous balance to last week's venue total; the change is then like-for-like (Gate.io -2,290, not +58,373). The run #39 identity test also failed on its own wording: its 'operating wallet' branch required two-way flow with the old wallet, which had stopped moving. Identity tests are now written on the wallet's own behaviour.

### A LENDING BOOK CAN SWING FROM FROZEN TO DELEVERAGING IN ONE WEEK (run #40, 2026-12-07)

Hatom's EGLD market had 94 borrows (Nov 16-23), then none and 145 EGLD repaid (Nov 23-30), then still no borrows but 23,545 EGLD repaid in 49 calls and one liquidation (5,860 EGLD) as BTC fell 18%. USH supply fell 12.7% the same week. The run #38 test that read the loops as managed resolved on a quiet week; the stress came a week later. Keep the repayment and liquidation series running, and judge a leverage test on the first week with a real price shock.
""" + END
row = ("| 40 | 2026-12-07 | **MARKET-WIDE DROP; UPBIT SQUEEZED AGAIN; HATOM LOOPS STARTED TO UNWIND.** 7.0-day window. BTC -18.4% to $48,567, ETH -9.2%, EGLD -14.6% to $1.87 (+3.7pp vs BTC), a new low and the 5th straight decline. "
 "(1) Upbit (deposits closed): premium 46% -> 24% (Dec 2) -> peak +136% on Dec 4 ($4.98 vs $2.11) on $39.6M and $35.9M of daily volume; 62% at collection. upbit-squeeze-deflates AGAINST. "
 "(2) Binance hot wallet 2: 206,394 out, 166,464 in, net 39,930 (smallest of four); 129,785 withdrawn Dec 4-5; reserve sent 100,000 on Dec 5 (1,954,313 left). binance-reserve-draw-continues AS PREDICTED. "
 "(3) Hatom EGLD market: 0 borrows, 49 repayments of 23,545 EGLD, 1 liquidation (5,860); the Nov 24 exiting supplier re-supplied 14,687; USH -12.7%. "
 "(4) USDC bridge unwraps 750,406 vs wraps 185,720; wrapped USDC -3.1%. (5) Gate.io's fresh wallet erd1nl5fcr6 runs as its hot wallet (52 senders, 34 receivers, old wallet idle); pinned to Gate.io in both weeks (-2,290, not +58,373); gate-fresh-wallet-identity INCONCLUSIVE (spec defect). MEXC -15,982 to 1,010. "
 "Standing passes added: Upbit candles and Hatom market /transfers every run. Tests: 3 resolved (1 as predicted, 1 against, 1 inconclusive), 2 registered (upbit-squeeze-repeats, hatom-deleveraging-continues). 6/6 prior action items completed. |")
m = open(f"{REPO}/data/methodology.md").read()
if BEGIN in m:
    m = m[:m.index(BEGIN)] + m[m.index(END) + len(END):].lstrip("\n")
m = "\n".join(l for l in m.split("\n") if not l.startswith("| 40 | 2026-12-07 |"))
head, tail = m.split("## Evolution Log", 1)
m = head.rstrip("\n") + "\n\n" + SECTION + "\n## Evolution Log" + tail.rstrip("\n") + "\n" + row + "\n"
open(f"{REPO}/data/methodology.md", "w").write(m)

# ---------------------------------------------------------------- learnings
L["runs"] = [x for x in L["runs"] if x["date"] < RD]
prev = L["runs"][-1]; rb = copy.deepcopy(prev["running_baselines"])
def app(k, v):
    if isinstance(rb.get(k), list): rb[k].append(v)
for k in ("egld_price_usd", "dex_volume_24h_usd", "staked_egld", "mex_price_usd", "total_delegators", "staked_ratio", "exchange_net_flow_egld", "usdt_supply", "usdc_supply",
          "korea_premium_pct", "binance_staking_custody_egld", "binance_native_rail_egld_7d", "withdraw_egld_returned_7d"):
    app(k, B[k])
app("dex_volume_24h_egld", round(B["dex_volume_24h_egld"]))
app("dex_turnover_ratio_pct", round(R["token_activity"]["xexchange"]["turnover_ratio_pct"], 3))
app("reward_compound_pct", round(R["staking_intelligence"]["reward_behavior"]["compound_pct_at_function_level"], 2))
app("delegation_total_locked_egld", round(R["staking_intelligence"]["summary"]["total_delegated_egld"]))
app("unbonding_queue_undelegated_egld_7d", round(c["undelegated_this_week_total_egld"]))
app("pre_committed_tests_resolved", 3); app("pre_committed_test_hit_rate_pct", 33.3)
app("pre_committed_tests_open", sum(1 for t in R["pre_committed_tests"] if t["status"] == "open"))
app("binance_entity_egld", round(sum(P["exchange_balances"][k] for k in ("Binance.com", "Binance Staking"))))
rb["hatom_borrow_loops"]["run40"] = T["hatom_borrow_join"]["by_pattern"]
rb["hatom_borrowed_egld_by_pattern"]["run40"] = {k: round(v) for k, v in T["hatom_borrow_join"]["borrowed_egld_by_pattern"].items()}
rb["hatom_repaid_egld"] = dict(rb.get("hatom_repaid_egld") or {}, run40=round(T["hatom_repay"]["repaid_egld_total"]))
rb["hatom_liquidated_egld"] = dict(rb.get("hatom_liquidated_egld") or {}, run40=round(sum(r["egld"] for r in X["hatom_mm_transfers"]["rows"] if "|liquidateBorrow|" in r["key"])))
rb["upbit_daily_close_premium_pct"] = dict(rb.get("upbit_daily_close_premium_pct") or {}, **json.load(open(f"{S}/extra40_digest.json"))["daily_prem"])
rb["hatom_egld_mm_idle_egld"] = rb["hatom_egld_mm_idle_egld"] + [round(X["hatom_mm_transfers"]["balance_egld"])]
app("usdc_bridge_net_unwrap", round(T["usdc_bridge"]["unwrap_usdc"] - T["usdc_bridge"]["wrap_usdc"]))
rb["binance_reserve_egld"] = rb["binance_reserve_egld"] + [round(A["ylw"]["info"]["balance_egld"])]
rb["upbit_peak_premium_pct"] = dict(rb.get("upbit_peak_premium_pct") or {}, run40=round(json.load(open(f"{S}/extra40_digest.json"))["pk_prem"]))
ml = R["meta_learning"]
entry = {"date": RD, "run_number": RUN,
 "data_quality": {"endpoints_that_worked": ml.get("endpoints_that_worked", []), "endpoints_that_failed": ml["endpoints_that_failed"], "api_quirks_discovered": ml["api_quirks"]},
 "analysis_insights": {
   "what_worked": ["Daily Upbit candles turned a 62% collection-time premium into a dated second squeeze (24% on Dec 2 -> +136% on Dec 4)",
                   "Reading the Hatom market's /transfers every run attributed repayments, the liquidation and a supplier's return in one pass",
                   "One hop past Gate.io's fresh wallet identified its largest receiver as a Hatom-deployer-funded trading wallet, not an exchange",
                   "The null-price fallback correctly stood down when the API prices came back"],
   "what_needs_improvement": ml["data_gaps"] + ["The first stage-1 run printed Gate.io +58,373 because a watch-list label beginning with a venue name was prefix-matched; caught by eye, not by a gate. A venue sum moving more than 25% should fail the audit until membership is checked."],
   "surprising_findings": ["Upbit's squeeze repeated within ten days: Upbit price rose while the global price fell about 20% over Dec 2-4.",
                           "Hatom loopers repaid 23,545 EGLD in a week with no new borrows; the largest repayer was funded straight from a Binance withdrawal.",
                           "EGLD fell less than BTC in an 18% BTC drop, the first relative outperformance in four windows.",
                           "Binance deposits doubled to 166,464 in the crash week, narrowing the net outflow to 39,930."]},
 "methodology_changes": ml["methodology_changes"],
 "new_addresses_discovered": ml["new_addresses_discovered_detail"],
 "action_items_completed": ml["action_items_completed_detail"],
 "running_baselines": rb,
 "dashboard_feature_suggestions": ml["dashboard_feature_suggestions"],
 "dashboard_suggestions_followup": ml["dashboard_suggestions_followup"],
 "self_assessment": {"most_valuable_insight": ml["most_valuable_insight"], "recommendations_completed": "6 of 6", "next_week_2x_better": ml["self_assessment"]["what_would_make_it_2x_better"]},
 "recommendations_for_next_run": ml["recommendations_for_next_run"]}
L["runs"].append(entry)
json.dump(L, open(f"{REPO}/data/learnings.json", "w"), indent=1)
print("updated previous/methodology/learnings; runs:", len(L["runs"]), "| archived:", cur_prev["snapshot_date"], "| exch", {k: round(v) for k, v in P["exchange_balances"].items()})

# ---------------------------------------------------------------- known addresses (confident labels only)
kn2 = json.load(open(f"{REPO}/data/known-addresses.json"))
kn2.setdefault("unlabeled_whales", {})["erd1nr0t8uaq50r4yrq76v38sepjg0k8rtfxekgda93ahyrwwy9ql94qjneuxg"] = {
    "name": "Hatom-deployer-funded trading wallet (erd1nr0t8uaq)", "category": "other", "subcategory": "trader",
    "notes": "First funded by Hatom: Deployer Wallet (Feb 2025). Received 31,882 EGLD from Gate.io wallet 2 erd1nl5fcr6 on 2026-12-06 and spent it on order-book createOrder calls; 0.93 EGLD left on Dec 7. nonce 2376.",
    "first_seen": RD, "discovered_run": RUN}
if "erd1aujn5qer3nwlqdtsneqldf4yml639z7qryqxg3s2dg0frl7p97rs7qayeh" in kn2.get("unlabeled_whales", {}):
    kn2["unlabeled_whales"]["erd1aujn5qer3nwlqdtsneqldf4yml639z7qryqxg3s2dg0frl7p97rs7qayeh"]["notes"] += " Run #40: re-supplied 9,449 EGLD to the Hatom EGLD market and sent 5,000 back to erd14gdre9z8 (which re-supplied 5,238)."
kn2.setdefault("exchanges_probable", {})["erd1nl5fcr6tclfr34vycvjetvgzn9eg53mdrxm29n9ny9spt4zddshs73yd0p"] = {
    "name": "Probable Gate.io hot wallet 2 (erd1nl5fcr6)", "category": "unknown", "subcategory": "probable_exchange",
    "notes": "First tx 2026-11-26; received 81,747 EGLD from Gate.io's old wallet, which then went idle. Run #40: 52 inbound and 34 outbound counterparties, no further legs with the old wallet. Assembler pins it to Gate.io by address; category stays unknown until Gate.io is confirmed (label deliberately does not start with the venue name).",
    "first_seen": "2026-11-30", "discovered_run": 39}
json.dump(kn2, open(f"{REPO}/data/known-addresses.json", "w"), indent=2)
print("known-addresses updated")
