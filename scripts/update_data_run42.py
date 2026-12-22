#!/usr/bin/env python3
"""Run #42 (from run #41): refresh previous.json, methodology (new rules + Evolution Log row) and append the learnings entry.
known-addresses.json was updated before assembly (hot wallet 2, depositor whale, two lookalikes). Idempotent: re-running
replaces this run's learnings entry and methodology block instead of appending twice."""
import json, copy, sys
sys.path.insert(0, "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent/scripts")
from report_template import archive_previous, load_previous
REPO = "/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"; RD = "2026-12-21"; RUN = 42
S = "/private/tmp/claude-501/s/862345982222/scratchpad"
c = json.load(open(f"{REPO}/data/collected/{RD}.json")); R = json.load(open(f"{REPO}/reports/{RD}.json"))
cur_prev = json.load(open(f"{REPO}/data/previous.json"))
if cur_prev["snapshot_date"] < RD: archive_previous(cur_prev)   # keep the pre-run snapshot so assemblers can be re-run safely
pv = load_previous(RD)
kn = json.load(open(f"{REPO}/data/known-addresses.json")); L = json.load(open(f"{REPO}/data/learnings.json"))
D = json.load(open(f"{S}/digest42.json")); B = json.load(open(f"{S}/baselines42.json"))
A = c["run42_adhoc"]; H2 = A["hot2"]; T = c["run42_traces"]; X = c["run42_extra"]
LM = {}
for s, e in kn.items():
    if isinstance(e, dict):
        for a, m in e.items():
            if isinstance(m, dict) and a.startswith("erd1"): LM[a] = m.get("name")
eco = c["economics"]; st = c["stats"]; E = 1e18
P = copy.deepcopy(pv); P.pop("_run38_note", None); P.pop("_run39_note", None); P.pop("_run40_note", None); P.pop("_run41_note", None)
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
    if w["address"] == H2["address"]: w["balance_egld"] = H2["info"]["balance_egld"]; w["note"] = f"run #42: net outflow {H2['withdrawals_egld'] - H2['deposits_egld']:,.0f}"
    if w["address"] == A["ylw"]["address"]: w["note"] = f"run #42: drew {A['ylw']['out_to_binance_egld']:,.0f}"
have = {w["address"] for w in wa}
GF = X["gate_fresh_wallet"]
for w in wa:
    if w["address"] == GF["address"]: w["balance_egld"] = GF["info"]["balance_egld"]; w["note"] = f"run #42: two-way again ({GF['in_other_counterparties']} senders, {GF['out_other_counterparties']} receivers); depositors funded by Binance/KuCoin withdrawals"
    if w["address"].startswith("erd1zj7vzv6f"): w["note"] = "run #42: withdrew 18,000 on Dec 19; 6,000 moved on"
UL = c["run42_unlock"]
if UL["wallet"] not in have:
    wa.append({"address": UL["wallet"], "label": "Figment 469K unstaker (erd1s0p8hjnh)", "balance_egld": UL["balance_egld"], "weeks_tracked": 1, "note": f"run #42: unDelegated {UL['undelegated_egld']:,.0f} on 2026-12-16 16:58 UTC; unlock about 2026-12-26 16:35 UTC (figment-unlock-sells)"})
P["watch_addresses"] = wa
P["_run42_note"] = "Balances read about 09:30-11:30 UTC on Dec 21. UPbit reopened deposits on Dec 17; the 73,000 it sent to its OTC desk at 11:50 UTC on Dec 21 is after this snapshot."
json.dump(P, open(f"{REPO}/data/previous.json", "w"))

# ---------------------------------------------------------------- methodology
BEGIN, END = "<!-- run42:begin -->", "<!-- run42:end -->"
SECTION = BEGIN + """
### CHECK PAGED FLOWS AGAINST THE BALANCE CHANGE (run #42, 2026-12-21)

The rails pass pages from Sep 24 in ascending order and stops at 8,000 rows. Binance hot wallet 2 hit that cap, which dropped the newest rows: deposits printed as 552,684 instead of 1,535,273. Rule: for every busy wallet, start balance + internal funding + deposits - withdrawals must equal the end balance; if it does not, the paging is truncated. Fixed 2026-12-22: scripts/txpager.py (fetch_all) pages only the reported window, never stops at a row cap, and compares its result with the /transactions/count endpoint. Use it for any total. The audit gate fails when a rails or hot-wallet side carries an error.

### A RECOVERED QUERY IS NOT A REPAIRED DATASET (run #42, 2026-12-21)

The UPbit OTC Desk inbound query failed on DNS. The follow-up pass re-ran it and counted 766 transactions but did not write them back, so the stored hub trace showed 524,319 EGLD of net one-way delivery that did not exist (true desk flow: 1,015,201 in, 1,029,693 out). Rule: write recovered rows back and recompute everything derived from them, or mark the derived figure invalid. Fixed 2026-12-22: the follow-up pass writes recovered desk rows back and recomputes the netting through scripts/otc_hub.py (this window: 182,847 net one-way, not 524,319). The audit gate fails on an unrepaired desk query. A gap corrected another way is declared in the snapshot under _accepted_gaps with a reason.

### A SINGLE PROVIDER'S STAKE DROP CAN BE A DATED SUPPLY EVENT (run #42, 2026-12-21)

Figment lost 467,370 EGLD with no change in delegator count: one wallet unDelegated 469,213. /accounts/{address}/delegation returns userUndelegatedList with the seconds left, which dates the unlock. Rule: for any provider move above 50,000 EGLD, find the unDelegate call, decode its amount, and publish the unlock date. /economics staked barely moved, so it cannot be used to see exits.

### UPBIT STATUS HAS A PRIMARY SOURCE (run #42, 2026-12-21)

api.upbit.com/v1/market/all?isDetails=true returns market_event.warning per market. Use it before press reports. Deposits reopened about a day before the warning came off, and the premium closed on the reopening: date the two events separately, from the wallet's inbound transfers and from the flag.
""" + END
row = ("| 42 | 2026-12-21 | **UPBIT REOPENED; THE KOREA PREMIUM CLOSED; ONE WALLET UNSTAKED 469K.** 7.0-day window. EGLD +33.7% to $2.54 at the snapshot ($2.91 peak Dec 20, $2.42 at the end of collection), BTC -3.6%. "
 "(1) Upbit deposits reopened Dec 17 09:32 UTC, warning off Dec 18; 980,779 EGLD in from 71 addresses; premium 49% to 1% in two hours. "
 "(2) erd1s0p8hjnh unDelegated 469,213 from Figment Dec 16, unlock about Dec 26. "
 "(3) Binance net out 335,900 (492,818 on Dec 17), reserve draw 1,330,000. (4) Tracked exchanges +424,575. "
 "(5) Hatom 1,188 repaid, no borrows, big looper unchanged. "
 "Tests: upbit-premium-on-decision AS PREDICTED, binance-outflow-ends AGAINST, hatom-big-looper-unwinds AGAINST, upbit-premium-decays WITHDRAWN; 3 registered (figment-unlock-sells, upbit-inventory-stays, repricing-holds). Two pipeline faults found and corrected (rails row cap, unrepaired desk query). 6/6 prior action items completed. |")
m = open(f"{REPO}/data/methodology.md").read()
if BEGIN in m:
    m = m[:m.index(BEGIN)] + m[m.index(END) + len(END):].lstrip("\n")
m = "\n".join(l for l in m.split("\n") if not l.startswith("| 42 | 2026-12-21 |"))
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
rb["hatom_borrow_loops"]["run42"] = T["hatom_borrow_join"]["by_pattern"]
rb["hatom_borrowed_egld_by_pattern"]["run42"] = {k: round(v) for k, v in T["hatom_borrow_join"]["borrowed_egld_by_pattern"].items()}
rb["hatom_repaid_egld"] = dict(rb.get("hatom_repaid_egld") or {}, run42=round(T["hatom_repay"]["repaid_egld_total"]))
rb["hatom_liquidated_egld"] = dict(rb.get("hatom_liquidated_egld") or {}, run42=round(sum(r["egld"] for r in X["hatom_mm_transfers"]["rows"] if "|liquidateBorrow|" in r["key"])))
XD = json.load(open(f"{S}/extra42_digest.json"))
rb["upbit_daily_close_premium_pct"] = dict(rb.get("upbit_daily_close_premium_pct") or {}, **XD["daily_prem"])
rb["upbit_daily_volume_usd_m"] = dict(rb.get("upbit_daily_volume_usd_m") or {}, **XD["daily_vol"])
rb["hatom_egld_mm_idle_egld"] = rb["hatom_egld_mm_idle_egld"] + [round(X["hatom_mm_transfers"]["balance_egld"])]
app("usdc_bridge_net_unwrap", round(T["usdc_bridge"]["unwrap_usdc"] - T["usdc_bridge"]["wrap_usdc"]))
rb["usdc_bridge_daily"] = dict(rb.get("usdc_bridge_daily") or {}, **{d: {k: round(v) for k, v in x.items()} for d, x in T["usdc_bridge"]["daily"].items()})
rb["binance_reserve_egld"] = rb["binance_reserve_egld"] + [round(A["ylw"]["info"]["balance_egld"])]
rb["binance_hot_wallet_net_outflow_egld"] = rb["binance_hot_wallet_net_outflow_egld"] + [round(H2["withdrawals_egld"] - H2["deposits_egld"])]
rb["otc_desk_in_out_egld"] = dict(rb.get("otc_desk_in_out_egld") or {}, run42=[round(XD["desk_in"]), round(XD["desk_out"])])
rb["upbit_wallet_egld"] = dict(rb.get("upbit_wallet_egld") or {}, run42=round(XD["up_now"]))
ml = R["meta_learning"]
entry = {"date": RD, "run_number": RUN,
 "data_quality": {"endpoints_that_worked": ml.get("endpoints_that_worked", []), "endpoints_that_failed": ml["endpoints_that_failed"], "api_quirks_discovered": ml["api_quirks"]},
 "analysis_insights": {
   "what_worked": ["Following Figment's stake drop to one wallet produced a dated 469,213 EGLD unlock",
                   "Hourly Upbit and global prices next to wallet inflows separated the reopening (Dec 17) from the ruling (Dec 18)",
                   "Reconciling paged flows with balances exposed the rails row cap"],
   "what_needs_improvement": ml["data_gaps"] + ["Main collector took almost five hours; passes after it ran 5 hours after the balance snapshot."],
   "surprising_findings": ["Upbit's premium closed within two hours of deposits reopening, a day before the warning was lifted.",
                           "Binance moved 1.33M EGLD out of its reserve in seven hours on Dec 17.",
                           "Upbit's wallet took in 3.1% of all EGLD in four days."]},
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
    kn2.setdefault("unlabeled_whales", {})[x["address"]] = {"name": x["suggested_label"], "category": "other", "subcategory": "unstaker" if x["address"] == UL["wallet"] else "route", "notes": f"Run #42: {x['notes']}", "first_seen": RD, "discovered_run": RUN}
json.dump(kn2, open(f"{REPO}/data/known-addresses.json", "w"), indent=2)
print("known-addresses updated", len(ml["new_addresses_discovered_detail"]))
