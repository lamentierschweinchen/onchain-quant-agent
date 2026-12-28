#!/usr/bin/env python3
"""Run #43 (from run #41): refresh previous.json, methodology (new rules + Evolution Log row) and append the learnings entry.
known-addresses.json was updated before assembly (hot wallet 2, depositor whale, two lookalikes). Idempotent: re-running
replaces this run's learnings entry and methodology block instead of appending twice."""
import json, copy, sys
sys.path.insert(0, "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent/scripts")
from report_template import archive_previous, load_previous
REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"; RD = "2026-12-28"; RUN = 43
S = "/private/tmp/claude-501/s/065947074633/scratchpad"
c = json.load(open(f"{REPO}/data/collected/{RD}.json")); R = json.load(open(f"{REPO}/reports/{RD}.json"))
cur_prev = json.load(open(f"{REPO}/data/previous.json"))
if cur_prev["snapshot_date"] < RD: archive_previous(cur_prev)   # keep the pre-run snapshot so assemblers can be re-run safely
pv = load_previous(RD)
kn = json.load(open(f"{REPO}/data/known-addresses.json")); L = json.load(open(f"{REPO}/data/learnings.json"))
D = json.load(open(f"{S}/digest43.json")); B = json.load(open(f"{S}/baselines43.json"))
A = c["run43_adhoc"]; H2 = A["hot2"]; T = c["run43_traces"]; X = c["run43_extra"]
LM = {}
for s, e in kn.items():
    if isinstance(e, dict):
        for a, m in e.items():
            if isinstance(m, dict) and a.startswith("erd1"): LM[a] = m.get("name")
eco = c["economics"]; st = c["stats"]; E = 1e18
P = copy.deepcopy(pv); P.pop("_run38_note", None); P.pop("_run39_note", None); P.pop("_run40_note", None); P.pop("_run41_note", None); P.pop("_run42_note", None)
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
    if w["address"] == H2["address"]: w["balance_egld"] = H2["info"]["balance_egld"]; w["note"] = f"run #43: net inflow {H2['deposits_egld'] - H2['withdrawals_egld']:,.0f}"
    if w["address"] == A["ylw"]["address"]: w["note"] = f"run #43: drew {A['ylw']['out_to_binance_egld']:,.0f}"
have = {w["address"] for w in wa}
GF = X["gate_fresh_wallet"]
for w in wa:
    if w["address"] == GF["address"]: w["balance_egld"] = GF["info"]["balance_egld"]; w["note"] = f"run #43: two-way ({GF['in_other_counterparties']} senders, {GF['out_other_counterparties']} receivers); depositors funded by Binance/KuCoin withdrawals"
    if w["address"] == X["upbit_reservoir_legs"]["address"]: w["label"] = "UPbit hot wallet - pays only its OTC desk"; w["note"] = f"run #43: {X['upbit_reservoir_legs']['in_egld']:,.0f} in, {X['upbit_reservoir_legs']['out_egld']:,.0f} out"   # keeps the 'UPbit hot' prefix the venue match needs
UL = c["run43_unlock"]
for w in wa:
    if w["address"] == UL["wallet"]: w["note"] = "run #43: 469,213 matured, not withdrawn (figment-unlock-sells re-dated to run #44)"
P["watch_addresses"] = wa
P["_run43_note"] = "Balances read about 09:10 UTC on Dec 28; rails end 09:15 UTC."
json.dump(P, open(f"{REPO}/data/previous.json", "w"))

# ---------------------------------------------------------------- methodology
BEGIN, END = "<!-- run43:begin -->", "<!-- run43:end -->"
SECTION = BEGIN + """
### KEEP THE MAC AWAKE, AND KEEP THE PROVIDER SCAN ALONE ON THE API (run #43, 2026-12-28)

Run #42's five-hour collection was idle sleep again (see run #33). Under caffeinate the collector took under an hour. The Upbit, rails and Binance passes ran next to it on a stub snapshot (SNAP environment variable, merged afterwards), which saved time but cost five HTTP 429s: two provider scans, one feeder hop and two minor lookups. Rule: run every long pass under caffeinate, and start parallel passes only after the provider scan is finished.

### REPAIR EVERY FAILED SCAN, NOT ONLY THE DESKS (run #43, 2026-12-28)

The follow-up pass writes back desk queries but only reports a failed provider scan, so the unstaking total stayed short. scripts/repair_provscan_run43.py re-pages those providers with fetch_all and recomputes the unstaked, caller and withdrawn totals (this week +160 and +159 EGLD). Run it after every other pass.

### DO NOT ADD BACK A FLOW THAT CAN RETURN BY ANOTHER ROUTE (run #43, 2026-12-28)

upbit-inventory-stays added Upbit's transfers to its OTC desk back to the wallet balance. The desks pass EGLD to Binance and Bybit, and wallets funded there carry it back to Upbit, so the same EGLD counted twice: 2,293,134 against a real balance of 2,016,134. Rule: when a loop exists, set the test on one leg (a gross flow) or on the plain balance, never on a mixture.

### FLOW WINDOWS MUST END WHERE THE NEXT ONE STARTS (run #43, 2026-12-28)

Run #42's flows ran five hours past its balance read, and run #43 started at the balance read, so transfers from Dec 21 09:29 to 14:43 are in both reports. Rule: end every flow pass at the balance snapshot time. With one start time for both, start balance + in - out must equal the end balance (Upbit and Binance hot wallet 2 both matched this week).
""" + END
UX = X["upbit_reservoir_legs"]
row = (f"| 43 | 2026-12-28 | **UPBIT BECAME THE OTC DESKS' SUPPLIER; THE 469K UNLOCK MATURED UNCLAIMED.** 7.0-day window. EGLD {D['pc']:+.1f}% to ${D['price']:.2f}, BTC {D['btc_wow']:+.1f}%. "
 f"(1) Upbit sent {UX['out_egld']:,.0f} EGLD to the UPbit OTC Desk in six transfers and nothing to anyone else; {UX['in_egld']:,.0f} came in. (2) erd1s0p8hjnh can withdraw 469,213 EGLD from Figment and has not. "
 f"(3) Binance {D['chg']['Binance.com']:+,.0f}, first inflow after six outflow windows, mostly desk-fed. (4) Whale B sent 52,876 to Coinbase, erd1rlqdj67qxp 31,044 to Binance. (5) Upbit volume $23M from $89M, no premium. "
 "Tests: upbit-inventory-stays, repricing-holds and delivery-price-relevance-2 INCONCLUSIVE; figment-unlock-sells re-dated to run #44; 3 registered (upbit-feeds-desks, binance-inflow-continues, whale-b-keeps-selling). 6/6 prior action items completed. |")
m = open(f"{REPO}/data/methodology.md").read()
if BEGIN in m:
    m = m[:m.index(BEGIN)] + m[m.index(END) + len(END):].lstrip("\n")
m = "\n".join(l for l in m.split("\n") if not l.startswith("| 43 | 2026-12-28 |"))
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
app("pre_committed_tests_resolved", 3); app("pre_committed_test_hit_rate_pct", 0.0)
app("pre_committed_tests_open", sum(1 for t in R["pre_committed_tests"] if t["status"] == "open"))
app("binance_entity_egld", round(sum(P["exchange_balances"][k] for k in ("Binance.com", "Binance Staking"))))
rb["hatom_borrow_loops"]["run43"] = T["hatom_borrow_join"]["by_pattern"]
rb["hatom_borrowed_egld_by_pattern"]["run43"] = {k: round(v) for k, v in T["hatom_borrow_join"]["borrowed_egld_by_pattern"].items()}
rb["hatom_repaid_egld"] = dict(rb.get("hatom_repaid_egld") or {}, run43=round(T["hatom_repay"]["repaid_egld_total"]))
rb["hatom_liquidated_egld"] = dict(rb.get("hatom_liquidated_egld") or {}, run43=round(sum(r["egld"] for r in X["hatom_mm_transfers"]["rows"] if "|liquidateBorrow|" in r["key"])))
XD = json.load(open(f"{S}/extra43_digest.json"))
rb["upbit_daily_close_premium_pct"] = dict(rb.get("upbit_daily_close_premium_pct") or {}, **XD["daily_prem"])
rb["upbit_daily_volume_usd_m"] = dict(rb.get("upbit_daily_volume_usd_m") or {}, **XD["daily_vol"])
rb["hatom_egld_mm_idle_egld"] = rb["hatom_egld_mm_idle_egld"] + [round(X["hatom_mm_transfers"]["balance_egld"])]
app("usdc_bridge_net_unwrap", round(T["usdc_bridge"]["unwrap_usdc"] - T["usdc_bridge"]["wrap_usdc"]))
rb["usdc_bridge_daily"] = dict(rb.get("usdc_bridge_daily") or {}, **{d: {k: round(v) for k, v in x.items()} for d, x in T["usdc_bridge"]["daily"].items()})
rb["binance_reserve_egld"] = rb["binance_reserve_egld"] + [round(A["ylw"]["info"]["balance_egld"])]
rb["binance_hot_wallet_net_outflow_egld"] = rb["binance_hot_wallet_net_outflow_egld"] + [round(H2["withdrawals_egld"] - H2["deposits_egld"])]
rb["otc_desk_in_out_egld"] = dict(rb.get("otc_desk_in_out_egld") or {}, run43=[round(XD["desk_in"]), round(XD["desk_out"])])
rb["upbit_wallet_egld"] = dict(rb.get("upbit_wallet_egld") or {}, run43=round(XD["up_now"]))
ml = R["meta_learning"]
entry = {"date": RD, "run_number": RUN,
 "data_quality": {"endpoints_that_worked": ml.get("endpoints_that_worked", []), "endpoints_that_failed": ml["endpoints_that_failed"], "api_quirks_discovered": ml["api_quirks"]},
 "analysis_insights": {
   "what_worked": ["Listing every Upbit withdrawal by receiver showed a single one, the OTC desk", "One start time for flows and balances let both be reconciled to the EGLD", "Tracing Binance's largest depositors one hop back tied most deposits to the OTC desks"],
   "what_needs_improvement": ml["data_gaps"] + ["Parallel passes cost five HTTP 429s; all provider scans were repaired."],
   "surprising_findings": ["Upbit's wallet pays nobody but its OTC desk.", "A 469,213 EGLD unbond matured and was left unclaimed.", "Whale B sent 42% of its recent Coinbase withdrawal back to Coinbase."]},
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

# ---------------------------------------------------------------- known addresses (behavioural labels only)
kn2 = json.load(open(f"{REPO}/data/known-addresses.json"))
for x in ml["new_addresses_discovered_detail"]:
    kn2.setdefault("unlabeled_whales", {})[x["address"]] = {"name": x["suggested_label"], "category": "other", "subcategory": "route", "notes": f"Run #43: {x['notes']}", "first_seen": RD, "discovered_run": RUN}
for sec in kn2.values():
    if isinstance(sec, dict) and X["upbit_reservoir_legs"]["address"] in sec: print("upbit label:", sec[X["upbit_reservoir_legs"]["address"]].get("name"))
json.dump(kn2, open(f"{REPO}/data/known-addresses.json", "w"), indent=2)
print("known-addresses updated", len(ml["new_addresses_discovered_detail"]))
