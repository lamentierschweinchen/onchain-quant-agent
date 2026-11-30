#!/usr/bin/env python3
"""Run #39: render reports/2026-11-30.md from the report JSON (adapted from markdown_run38.py)."""
import json
REPO="/Users/ls/Documents/MultiversX/projects/onchain-quant-agent"; RD="2026-11-30"; RUN=39
R=json.load(open(f"{REPO}/reports/{RD}.json")); m=R["metadata"]; nh=R["network_health"]; wi=R["whale_intelligence"]; si=R["staking_intelligence"]
ta=R["token_activity"]; da=R["defi_activity"]; ef=wi["exchange_flows"]; D=nh["deltas"]
AN={a["metric"]:a for a in R["anomalies"]}
L=[]; A=L.append
A(f"# MultiversX On-Chain Intelligence Report - {RD}\n")
A(f"**Period**: 2026-11-23 09:02 -> 2026-11-30 UTC (~7 days) | **EGLD**: ${m['egld_price_usd']:.2f} ({D['price_change_pct']:+.2f}%) | **BTC**: ${m['btc_price_usd']:,.0f} | **Run**: #{RUN}\n")
A("## TL;DR\n")
for i,e in enumerate(R["executive_summary"],1): A(f"{i}. [{e['severity'].upper()}] {e['finding']}")
eo=ef["by_exchange"]
A("\n## Risk Dashboard\n\n| Signal | State | Note |\n|---|---|---|")
BV=next(v for v in ef["rail_status"]["by_venue"] if v["venue"]=="Binance.com")
ob=wi["demand_instruments"]["exchange_orderbook"]
A(f"| Korea (Upbit) | 🔴 | Closed-deposit squeeze: peak premium {AN['upbit_squeeze_premium_pct']['current_value']:.0f}% on Nov 24, {ob['korea_premium_pct']:.0f}% at collection |")
A(f"| Binance native rail | 🔴 | Net outflow: {BV['withdrawals_egld_7d']:,.0f} out, {BV['deposits_egld_7d']:,.0f} in; no pause this window |")
A(f"| Binance reserve | 🟡 | Drawn to refill the hot wallet; custody unchanged at 2.00M |")
A(f"| Price | 🔴 | {D['price_change_pct']:+.1f}% to a new low, {AN['egld_minus_btc_pp']['current_value']:+.1f}pp vs BTC |")
A(f"| Exchange books | 🟡 | {ef['net_change_egld']:+,.0f} EGLD, most of Gate.io's part to one fresh wallet |")
A(f"| Staking | 🟡 | {D['staked_egld_added']:+,.0f} EGLD, delegators {si['churn']['delegators_added']:+,}; unDelegations up |")
A(f"| DeFi | 🟡 | Hatom borrowing stopped, idle EGLD {AN['hatom_egld_idle_cash']['current_value']:,.0f}; no liquidations |")
A("\n## Network Health\n"); A(nh["analysis"])
A("\n## Whale Intelligence\n\n### Tiers\n\n| Tier | Count | Balance (EGLD) | Net change | % |\n|---|---|---|---|---|")
for k,v in wi["whale_tiers"].items(): A(f"| {k} | {v['count_current']} | {v['total_balance_egld']:,.0f} | {v['net_change_egld']:+,.0f} | {(v['net_change_pct'] or 0):+.2f}% |")
A("\n### Exchange balance change by venue\n\n| Venue | Change (EGLD) |\n|---|---|")
for x in eo: A(f"| {x['exchange']} | {x['change_egld']:+,.0f} |")
A("\n### Rails (value-bearing EGLD, trailing 7d)\n\n| Venue | State | Deposits | Withdrawals |\n|---|---|---|---|")
for v in ef["rail_status"]["by_venue"]: A(f"| {v['venue']} | {v['state']} | {v['deposits_egld_7d']:,.0f} ({v['deposits_egld_txs_7d']}) | {v['withdrawals_egld_7d']:,.0f} ({v['withdrawals_egld_txs_7d']}) |")
A("\n### Entity netting\n")
for e in ef["entity_netting"]: A(f"- **{e['entity']}** ({e['net_flow_egld']:+,.0f}): {e['interpretation']}")
A("\n### Large transactions (>= 5,000 EGLD)\n\n| Time | From | To | EGLD | Type |\n|---|---|---|---|---|")
for t in wi["large_transactions"][:10]: A(f"| {t['timestamp']} | {t['sender_label'] or t['sender'][:14]} | {t['receiver_label'] or t['receiver'][:14]} | {t['value_egld']:,.0f} | {t['flow_type']} |")
A("\n"+wi["analysis"])
A("\n## Staking Power Map\n"); A(si["analysis"])
A("\n| # | Provider | Locked | Share | APR | Fee | Delegators | WoW |\n|---|---|---|---|---|---|---|---|")
for p in si["top_providers"][:10]: A(f"| {p['rank']} | {p['name'][:20]} | {p['locked_egld']:,.0f} | {p['share_pct']:.2f}% | {p['apr_pct']:.2f}% | {p['fee_pct']:.0f}% | {p['num_users']:,} | {(p['wow_change_egld'] or 0):+,.0f} |")
A("\n| APR bucket | Providers | Locked |\n|---|---|---|")
for b in si["apr_distribution"]["buckets"]: A(f"| {b['label']} | {b['provider_count']} | {b['total_locked_egld']:,.0f} |")
c=si["concentration"]; A(f"\nConcentration: HHI {c['hhi']:.5f}, top-5 {c['top_5_share_pct']:.2f}%, top-10 {c['top_10_share_pct']:.2f}%.")
A("\n## Token & DeFi Activity\n"); A(ta["analysis"])
A("\n| Top by holders | Holders | Change |\n|---|---|---|")
for t in ta["top_by_holders"]: A(f"| {t['identifier']} | {t['holders']:,} | {(t['holders_change'] or 0):+,} |")
A("\n"+da["analysis"])
A("\n| Protocol | TVL (USD) | Change | Signal |\n|---|---|---|---|")
for p in da["protocol_breakdown"]:
    if p.get("tvl_usd"): A(f"| {p['protocol']} | ${p['tvl_usd']:,.0f} | {('%+.1f%%' % p['tvl_wow_change_pct']) if p.get('tvl_wow_change_pct') is not None else 'n/a'} | {p.get('health_signal') or '-'} |")
A("\nAll TVL changes are on a one-week basis (vs Nov 23). SWTAO, HUSDC and HTAO prices derived (API returned null). Small liquid-staking protocols show staked EGLD from the discovery pass.")
A("\n## Anomalies & Trend Indicators\n")
for a in R["anomalies"]: A(f"- [{a['severity']}] **{a['metric']}**: {a['description']}")
for t in R["trend_indicators"]["accelerating_exchange_outflows"]: A(f"- Trend: **{t['exchange']}** {t['interpretation']}")
for t in R["trend_indicators"]["regime_shifts"]: A(f"- Regime: **{t['metric']}** {t['description']}")
A("\n## Pre-committed tests\n")
for t in R["pre_committed_tests"]:
    if t.get("resolved_in_run")==RUN: A(f"- **{t['id']}** -> {t['outcome']}: {t['resolution']}")
for t in R["pre_committed_tests"]:
    if t.get("registered_in_run")==RUN: A(f"- NEW **{t['id']}**: {t['claim']} Threshold: {t['threshold']}")
A("\n## Watch List\n")
for w in R["watch_list"]: A(f"- **{w['item']}** ({w['weeks_on_list']}w): {w['reason']}")
for w in R.get("watch_list_graduated") or []: A(f"- GRADUATED **{w['item']}**: {w['reason']}")
A("\n## Methodology log\n")
for x in R["meta_learning"]["methodology_changes"]: A(f"- {x}")
for x in R["meta_learning"]["data_gaps"]: A(f"- Gap: {x}")
A(f"\n---\n*Generated by the onchain-quant-agent, run #{RUN}. Dashboard: https://dashboard-omega-lyart-99.vercel.app*")
open(f"{REPO}/reports/{RD}.md","w").write("\n".join(L)+"\n"); print("wrote md", len(L))
