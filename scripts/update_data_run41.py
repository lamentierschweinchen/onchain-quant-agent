#!/usr/bin/env python3
"""Run #41 (from run #40): refresh previous.json, methodology (new rules + Evolution Log row) and append the learnings entry.
known-addresses.json was updated before assembly (hot wallet 2, depositor whale, two lookalikes). Idempotent: re-running
replaces this run's learnings entry and methodology block instead of appending twice."""
import json, copy, sys
sys.path.insert(0, "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent/scripts")
from report_template import archive_previous, load_previous
REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"; RD = "2026-12-14"; RUN = 41
S = "/private/tmp/claude-501/s/543261562236/scratchpad"
c = json.load(open(f"{REPO}/data/collected/{RD}.json")); R = json.load(open(f"{REPO}/reports/{RD}.json"))
cur_prev = json.load(open(f"{REPO}/data/previous.json"))
if cur_prev["snapshot_date"] < RD: archive_previous(cur_prev)   # keep the pre-run snapshot so assemblers can be re-run safely
pv = load_previous(RD)
kn = json.load(open(f"{REPO}/data/known-addresses.json")); L = json.load(open(f"{REPO}/data/learnings.json"))
D = json.load(open(f"{S}/digest41.json")); B = json.load(open(f"{S}/baselines41.json"))
A = c["run41_adhoc"]; H2 = A["hot2"]; T = c["run41_traces"]; X = c["run41_extra"]
LM = {}
for s, e in kn.items():
    if isinstance(e, dict):
        for a, m in e.items():
            if isinstance(m, dict) and a.startswith("erd1"): LM[a] = m.get("name")
eco = c["economics"]; st = c["stats"]; E = 1e18
P = copy.deepcopy(pv); P.pop("_run38_note", None); P.pop("_run39_note", None); P.pop("_run40_note", None)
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
    if w["address"] == H2["address"]: w["balance_egld"] = H2["info"]["balance_egld"]; w["note"] = f"run #41: net outflow {H2['withdrawals_egld'] - H2['deposits_egld']:,.0f}"
    if w["address"] == A["ylw"]["address"]: w["note"] = f"run #41: drew {A['ylw']['out_to_binance_egld']:,.0f}"
have = {w["address"] for w in wa}
GF = X["gate_fresh_wallet"]
for w in wa:
    if w["address"] == GF["address"]: w["balance_egld"] = GF["info"]["balance_egld"]; w["note"] = f"run #41: two-way again ({GF['in_other_counterparties']} senders, {GF['out_other_counterparties']} receivers); depositors funded by Binance/KuCoin withdrawals"
    if w["address"].startswith("erd1zj7vzv6f"): w["note"] = "run #41: no transaction again; withdrawal pending"
RELAY = "erd10z8mfc3muavnghlymr85g8uvjyr858zzd2zt80yp24glx92uad6s5dn8pk"
if RELAY not in have:
    wa.append({"address": RELAY, "label": "Relay wallet erd10z8mfc3 (Binance withdrawals to Upbit reservoir and OTC desk)", "balance_egld": 0.0001, "weeks_tracked": 1,
               "note": "run #41: relayed 10,878 to the Upbit reservoir (Dec 9) and 11,000 to the OTC Distribution Wallet (Dec 14), both straight from Binance hot wallet 2"})
P["watch_addresses"] = wa
P["_run41_note"] = "SWTAO/HUSDC/HWTAO API prices present. defi_tvl on a one-week basis from token market caps. UPbit +64,251 is the OTC desks returning inventory (Dec 9), not customer deposits."
json.dump(P, open(f"{REPO}/data/previous.json", "w"))

# ---------------------------------------------------------------- methodology
BEGIN, END = "<!-- run41:begin -->", "<!-- run41:end -->"
SECTION = BEGIN + """
### A CLOSED VENUE'S BALANCE JUMP CAN BE INVENTORY, NOT DEPOSITS (run #41, 2026-12-14)

Upbit's tracked balance rose 64,251 EGLD in a week when its public deposits were closed. The inbound legs showed 53,373 returned by the two OTC desks (the OTC Distribution Wallet 52,124, five hours after the Bybit/Gate.io feeder sent it 39,589; the UPbit OTC Desk 1,249) and 10,878 relayed from Binance hot wallet 2 through erd10z8mfc3. Rule: before booking a closed venue's balance change as flow, read its inbound legs; when they come from the desks or the reservoir chain, report it as an inventory move and keep it out of the customer-flow reading. The Upbit wallet is also the desks' reservoir (methodology, Sep 3), so flow runs both ways.

### PASS ORDER: RAILS BEFORE TRACE (run #41, 2026-12-14)

The trace pass reads D["exchange_rails"], which only the rails pass writes. Run #41's chain ran trace before rails and the trace failed with a KeyError; it was re-run after rails and came back clean. Order: collect, followup, rails, trace, null-price fallback, ad-hoc, extra, discovery, delegator behaviour.

### A PAUSE IS NOT AN UNWIND (run #41, 2026-12-14)

Hatom repayments fell from 23,545 to 1,695 EGLD as EGLD bounced, with no new borrows. The per-wallet table showed the largest Nov 16-23 looper (43,412 EGLD looped) had repaid nothing in either window: the aggregate repayment series overstated how much of the loop debt was closed. Keep the per-wallet ledger standing and test the large looper directly (hatom-big-looper-unwinds).
""" + END
row = ("| 41 | 2026-12-14 | **OTC DESKS RETURNED INVENTORY TO UPBIT; UPBIT WENT QUIET; BINANCE NEARLY BALANCED.** 7.0-day window. EGLD +1.6% to $1.90 vs BTC -3.2% (+4.8pp), first weekly rise after 5 declines. "
 "(1) Dec 9: OTC Distribution Wallet sent 52,124 and UPbit OTC Desk 1,249 to the Upbit reservoir, plus 10,878 from Binance via relay erd10z8mfc3; Upbit +64,251 with deposits closed (inventory, not demand). "
 "(2) Upbit volume $12.7M Dec 7, then <= $1.4M/day Dec 9-13; daily-close premium 49-78%, 56% at collection. upbit-squeeze-repeats INCONCLUSIVE. No Upbit decision by collection (window Dec 14-18). "
 "(3) Binance hot wallet 2: 135,783 out, 120,978 in, net 14,804 (smallest of five); no reserve draw (1,954,313). "
 "(4) Hatom: 1,695 repaid (from 23,545), no borrows, 1 liquidation (722); largest Nov looper (43,412) repaid nothing. hatom-deleveraging-continues AGAINST (paused). "
 "(5) USDC unwraps 307,446 vs wraps 204,005, 270,330 on Dec 8-10; supply +8,364. Ex-Upbit books -52,529 (Coinbase -17,637, Bybit -15,528, KuCoin -12,282). Gate.io wallet 2 depositors trace to Binance and KuCoin withdrawals. "
 "Trace pass re-run after rails (order bug). Tests: 2 resolved (1 against, 1 inconclusive), 3 registered (binance-outflow-ends, upbit-premium-decays, hatom-big-looper-unwinds). 6/6 prior action items completed. |")
m = open(f"{REPO}/data/methodology.md").read()
if BEGIN in m:
    m = m[:m.index(BEGIN)] + m[m.index(END) + len(END):].lstrip("\n")
m = "\n".join(l for l in m.split("\n") if not l.startswith("| 41 | 2026-12-14 |"))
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
app("pre_committed_tests_resolved", 2); app("pre_committed_test_hit_rate_pct", 0.0)
app("pre_committed_tests_open", sum(1 for t in R["pre_committed_tests"] if t["status"] == "open"))
app("binance_entity_egld", round(sum(P["exchange_balances"][k] for k in ("Binance.com", "Binance Staking"))))
rb["hatom_borrow_loops"]["run41"] = T["hatom_borrow_join"]["by_pattern"]
rb["hatom_borrowed_egld_by_pattern"]["run41"] = {k: round(v) for k, v in T["hatom_borrow_join"]["borrowed_egld_by_pattern"].items()}
rb["hatom_repaid_egld"] = dict(rb.get("hatom_repaid_egld") or {}, run41=round(T["hatom_repay"]["repaid_egld_total"]))
rb["hatom_liquidated_egld"] = dict(rb.get("hatom_liquidated_egld") or {}, run41=round(sum(r["egld"] for r in X["hatom_mm_transfers"]["rows"] if "|liquidateBorrow|" in r["key"])))
XD = json.load(open(f"{S}/extra41_digest.json"))
rb["upbit_daily_close_premium_pct"] = dict(rb.get("upbit_daily_close_premium_pct") or {}, **XD["daily_prem"])
rb["upbit_daily_volume_usd_m"] = dict(rb.get("upbit_daily_volume_usd_m") or {}, **XD["daily_vol"])
rb["hatom_egld_mm_idle_egld"] = rb["hatom_egld_mm_idle_egld"] + [round(X["hatom_mm_transfers"]["balance_egld"])]
app("usdc_bridge_net_unwrap", round(T["usdc_bridge"]["unwrap_usdc"] - T["usdc_bridge"]["wrap_usdc"]))
rb["usdc_bridge_daily"] = dict(rb.get("usdc_bridge_daily") or {}, **{d: {k: round(v) for k, v in x.items()} for d, x in T["usdc_bridge"]["daily"].items()})
rb["binance_reserve_egld"] = rb["binance_reserve_egld"] + [round(A["ylw"]["info"]["balance_egld"])]
rb["binance_hot_wallet_net_outflow_egld"] = [104559, 68869, 39930, round(H2["withdrawals_egld"] - H2["deposits_egld"])]
rb["upbit_peak_premium_pct"] = dict(rb.get("upbit_peak_premium_pct") or {}, run41=round(XD["pk_prem"]))
rb["otc_desk_return_to_upbit_egld"] = dict(rb.get("otc_desk_return_to_upbit_egld") or {}, run41=round(XD["up_from_desks"]))
ml = R["meta_learning"]
entry = {"date": RD, "run_number": RUN,
 "data_quality": {"endpoints_that_worked": ml.get("endpoints_that_worked", []), "endpoints_that_failed": ml["endpoints_that_failed"], "api_quirks_discovered": ml["api_quirks"]},
 "analysis_insights": {
   "what_worked": ["Reading the Upbit wallet's inbound legs turned a +64,251 'inflow' into an OTC inventory return before it reached the headline",
                   "The per-wallet Hatom repay table showed the largest looper had repaid nothing, which the aggregate series hid",
                   "One hop back from Gate.io wallet 2's depositors confirmed customer-deposit behaviour (Binance and KuCoin withdrawals)",
                   "The daily USDC bridge series dated the stablecoin exit to Dec 8-10"],
   "what_needs_improvement": ml["data_gaps"] + ["The pass chain ran trace before rails and lost the trace on the first try; the order is now written into methodology."],
   "surprising_findings": ["The OTC desks sent 53,373 EGLD back to the Upbit reservoir on the same day Upbit volume collapsed to about $1M.",
                           "A fresh relay wallet moved Binance withdrawals straight to both the Upbit reservoir and the OTC Distribution Wallet.",
                           "Upbit's premium stayed at 50-70% with almost no volume.",
                           "Binance's net outflow fell to 14,804 and the reserve stopped drawing."]},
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
kn2.setdefault("unlabeled_whales", {})[RELAY] = {
    "name": "Relay wallet erd10z8mfc3 (Binance withdrawals to Upbit reservoir and OTC desk)", "category": "other", "subcategory": "relay",
    "notes": "Run #41: received 10,878 from Binance hot wallet 2 and sent it to the UPbit wallet two minutes later (2026-12-09); received 11,000 from Binance hot wallet 2 and sent it to the OTC Distribution Wallet (2026-12-14). Empty after each relay; nonce 175.",
    "first_seen": RD, "discovered_run": RUN}
NL = "erd1nl5fcr6tclfr34vycvjetvgzn9eg53mdrxm29n9ny9spt4zddshs73yd0p"
if NL in kn2.get("exchanges_probable", {}) and "Run #41" not in kn2["exchanges_probable"][NL]["notes"]:
    kn2["exchanges_probable"][NL]["notes"] += " Run #41: two-way again (27 senders, 24 receivers); largest depositor funded by Binance hot wallet 2, others by KuCoin withdrawals."
json.dump(kn2, open(f"{REPO}/data/known-addresses.json", "w"), indent=2)
print("known-addresses updated")
