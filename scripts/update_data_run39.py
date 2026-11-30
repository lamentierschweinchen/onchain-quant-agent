#!/usr/bin/env python3
"""Run #39 (from run #38): refresh previous.json, methodology (new rules + Evolution Log row) and append the learnings entry.
known-addresses.json was updated before assembly (hot wallet 2, depositor whale, two lookalikes). Idempotent: re-running
replaces this run's learnings entry and methodology block instead of appending twice."""
import json, copy, sys
sys.path.insert(0, "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent/scripts")
from report_template import archive_previous, load_previous
REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"; RD = "2026-11-30"; RUN = 39
S = "/private/tmp/claude-501/-Users-ls-Documents-MultiversX-projects-onchain-quant-agent/53bbdf79-4510-4f9b-8a3d-d158b24e4f5d/scratchpad"
c = json.load(open(f"{REPO}/data/collected/{RD}.json")); R = json.load(open(f"{REPO}/reports/{RD}.json"))
cur_prev = json.load(open(f"{REPO}/data/previous.json"))
if cur_prev["snapshot_date"] < RD: archive_previous(cur_prev)   # keep the pre-run snapshot so assemblers can be re-run safely
pv = load_previous(RD)
kn = json.load(open(f"{REPO}/data/known-addresses.json")); L = json.load(open(f"{REPO}/data/learnings.json"))
D = json.load(open(f"{S}/digest39.json")); B = json.load(open(f"{S}/baselines39.json"))
A = c["run39_adhoc"]; H2 = A["hot2"]; T = c["run39_traces"]; X = c["run39_extra"]
LM = {}
for s, e in kn.items():
    if isinstance(e, dict):
        for a, m in e.items():
            if isinstance(m, dict) and a.startswith("erd1"): LM[a] = m.get("name")
eco = c["economics"]; st = c["stats"]; E = 1e18
P = copy.deepcopy(pv); P.pop("_run37_note", None); P.pop("_run38_note", None)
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
P["_exchange_balances_note"] = "'Binance.com' includes hot wallet 2 (erd1ts0g6r0h), erd1sdslvl, erd1ylwusw (2.13M reserve) and the 300K cold wallet."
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
    if w["address"] == H2["address"]: w["balance_egld"] = H2["info"]["balance_egld"]; w["note"] = f"run #39: net outflow {H2['withdrawals_egld'] - H2['deposits_egld']:,.0f}"
    if w["address"] == A["ylw"]["address"]: w["note"] = f"run #39: drew {A['ylw']['out_to_binance_egld']:,.0f}"
have = {w["address"] for w in wa}
GF = X["gate_fresh_wallet"]
new_w = [{"address": GF["address"], "label": "Gate.io withdrawal receiver erd1nl5fcr6 (fresh Nov 26) - gate-fresh-wallet-identity", "balance_egld": GF["balance_egld"], "weeks_tracked": 1, "first_seen": RD},
         {"address": "erd1zj7vzv6fv4uuhza44m6763v2j6877wre4zajev5lkuyjn92dlqeqjwyk0x", "label": "equinoxecapital 18,000 unDelegate (Nov 27, matures ~Dec 7)", "balance_egld": 167.27, "weeks_tracked": 1, "first_seen": RD}]
P["watch_addresses"] = [w for w in new_w if w["address"] not in have] + wa
P["_run39_note"] = "SWTAO/HUSDC/HWTAO prices derived by null_price_fallback.py (API null). defi_tvl on a one-week basis from token market caps. Binance wallets pinned by address in the assembler."
json.dump(P, open(f"{REPO}/data/previous.json", "w"))

# ---------------------------------------------------------------- methodology
BEGIN, END = "<!-- run39:begin -->", "<!-- run39:end -->"
SECTION = f"""{BEGIN}
### A CLOSED-DEPOSIT VENUE IS ITS OWN MARKET (run #39, 2026-11-30)

On Nov 24 Upbit's KRW-EGLD market traded up to $7.42 (USDT-converted) while EGLD was $2.24 everywhere else: a 232% premium on $117M of Upbit volume that day, against $0.3M on Nov 22. Upbit deposits have been closed since the Sep halt, so no coins could be delivered to close the gap; the global price kept falling to a new low. Rule: while a venue's deposits are closed, its price, premium and volume share are excluded from demand readings, and a premium move of more than 10pp triggers a pull of Upbit's own daily and hourly candles (api.upbit.com/v1/candles, KRW-EGLD and KRW-USDT) into the snapshot.

### MOVE A FALLBACK INTO THE PIPELINE, NOT INTO THE REPORT (run #39, 2026-11-30) - closes run #38 rec #4

The three Hatom null prices came back a second week. scripts/null_price_fallback.py now runs after the rails pass: price = external base today x prior ratio, base from CoinGecko (TAO) or the wrapped USDC price, chain base rejected when it is more than 2x off the reference, every decision logged in dataapi_refetch_log.null_price_fallback with today's base so the next run has a prior.

### MATCH VENUES BY ADDRESS, NOT BY LABEL PREFIX (run #39, 2026-11-30)

The run #38 updater rewrote the reserve wallet's watch-list label ("Binance 2.13M reserve wallet ...") and the collector carried it into accounts[].label. The assembler's prefix match ("Binance.com") then dropped 2.05M from the venue and printed Binance.com -2,123,438. The assembler now pins Binance's wallets by address, and the updater no longer rewrites labels (it writes a note field instead). Any venue sum that moves by more than 25% is checked against wallet membership before narration.

### LENDING CASH MOVES THROUGH CONTRACT RESULTS (run #39, 2026-11-30)

Hatom's EGLD market had no borrow call in the window, yet idle EGLD fell 15,477 -> 5,712. Top-level calls explained 546 EGLD; /accounts/{{market}}/transfers showed the rest: a 9,208 EGLD exitMarketAndRedeem routed through the controller (a contract result, invisible to /transactions). Read a market's /transfers, not only its /transactions, before attributing a cash change.
{END}
"""
row = ("| 39 | 2026-11-30 | **UPBIT RAN ITS OWN EGLD MARKET; BINANCE KEPT LEAKING.** 7.0-day window. EGLD -5.6% to $2.19 vs BTC -3.1% (-2.5pp), a new low. "
 "(1) Upbit (deposits closed) hit $7.42 on Nov 24 vs $2.24 global: +232% on $117M of volume in a day; 60% premium at collection. No trigger found. "
 "(2) Binance hot wallet 2: 148,328 out, 79,459 in, net 68,869; no pause; reserve drew 80,000 (2,054,313 left, ~30 weeks at this pace). binance-outflow-persists AS PREDICTED. The Nov 18-19 pause was Binance-only (Coinbase and Gate.io paid both days). "
 "(3) Gate.io -69,015, mostly 81,747 to fresh wallet erd1nl5fcr6 (first tx Nov 26). (4) Hatom: 0 borrows (last Nov 21), 145 EGLD repaid, 0 liquidations; idle EGLD 5,712 after the Oct 20 Binance-funded supplier exited 9,208. hatom-loops-unwind-without-liquidation AS PREDICTED on the threshold (loops frozen, not unwound). "
 "(5) unDelegated 92,015 by 190 (equinoxecapital 18,000); staked -17,578; delegators -67 (12th straight); compound 59.9%. (6) USDT -6.1%, USDC -0.6%. "
 "Rules: closed-deposit venue is its own market; fallback in the pipeline; venues matched by address (a label rewrite had dropped 2.05M); lending cash read from /transfers. "
 "Tests: 2 resolved (2 as predicted), 3 registered (upbit-squeeze-deflates, binance-reserve-draw-continues, gate-fresh-wallet-identity). 6/6 prior action items completed. |")
m = open(f"{REPO}/data/methodology.md").read()
if BEGIN in m:
    m = m[:m.index(BEGIN)] + m[m.index(END) + len(END):].lstrip("\n")
m = "\n".join(l for l in m.split("\n") if not l.startswith("| 39 | 2026-11-30 |"))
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
app("pre_committed_tests_resolved", 2); app("pre_committed_test_hit_rate_pct", 100.0)
app("pre_committed_tests_open", sum(1 for t in R["pre_committed_tests"] if t["status"] == "open"))
app("binance_entity_egld", round(sum(P["exchange_balances"][k] for k in ("Binance.com", "Binance Staking"))))
rb["hatom_borrow_loops"]["run39"] = T["hatom_borrow_join"]["by_pattern"]
rb["hatom_borrowed_egld_by_pattern"]["run39"] = {k: round(v) for k, v in T["hatom_borrow_join"]["borrowed_egld_by_pattern"].items()}
rb["hatom_repaid_egld"] = {"run39": round(T["hatom_repay"]["repaid_egld_total"])}
rb["hatom_egld_mm_idle_egld"] = rb["hatom_egld_mm_idle_egld"] + [round(X["hatom_mm_transfers"]["balance_egld"])]
app("usdc_bridge_net_unwrap", round(T["usdc_bridge"]["unwrap_usdc"] - T["usdc_bridge"]["wrap_usdc"]))
rb["binance_reserve_egld"] = rb["binance_reserve_egld"] + [round(A["ylw"]["info"]["balance_egld"])]
rb["upbit_peak_premium_pct"] = {"run39": 232}
ml = R["meta_learning"]
entry = {"date": RD, "run_number": RUN,
 "data_quality": {"endpoints_that_worked": ml.get("endpoints_that_worked", []), "endpoints_that_failed": ml["endpoints_that_failed"], "api_quirks_discovered": ml["api_quirks"]},
 "analysis_insights": {
   "what_worked": ["Pulling Upbit's own candles turned a single 60% premium reading into a dated squeeze (peak +232% on Nov 24, $117M volume)",
                   "Reading the Hatom market's /transfers attributed a cash drop that /transactions could not see (9,208 EGLD exitMarketAndRedeem)",
                   "The null-price fallback ran as a pass with no hand patching",
                   "Daily cross-venue withdrawals settled whether the Nov 18-19 pause was Binance-only"],
   "what_needs_improvement": ml["data_gaps"] + ["The first stage-1 run printed Binance.com -2,123,438 because a label rewrite broke prefix matching; caught by eye, not by a gate."],
   "surprising_findings": ["Upbit EGLD traded at 3.3x the global price on Nov 24 with deposits closed, and the global price still fell to a new low.",
                           "Hatom borrowing stopped completely after 94 borrows the previous window; the leverage stayed open.",
                           "Gate.io's biggest outflow went to a wallet that did not exist before Nov 26 and already attracts poisoning dust.",
                           "Binance's deposits fell for a third window (174,725 -> 101,013 -> 79,459) while withdrawals eased."]},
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
kn2.setdefault("unlabeled_whales", {})["erd1aujn5qer3nwlqdtsneqldf4yml639z7qryqxg3s2dg0frl7p97rs7qayeh"] = {
    "name": "Hatom supplier exit receiver (9,208 EGLD, Nov 24)", "category": "other", "subcategory": "defi_user",
    "notes": "Received the 9,208 EGLD that the Oct 20 Binance -> Hatom supplier erd14gdre9z8 redeemed via exitMarketAndRedeem on 2026-11-24; held through Nov 30. nonce 8212.",
    "first_seen": RD, "discovered_run": RUN}
json.dump(kn2, open(f"{REPO}/data/known-addresses.json", "w"), indent=2)
