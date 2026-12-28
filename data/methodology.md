# Analysis Methodology — Living Document

**Last updated**: 2026-09-28 (run #27, schema v2)
**Status**: This document is read and updated by the agent on every run. It contains proven practices, known pitfalls, and evolving heuristics.

---

## Core Principles

1. **Every metric needs a "so what?"** — Data without interpretation is a spreadsheet, not intelligence. Always explain what a number means for someone making decisions on MultiversX.
2. **Deltas matter more than absolutes** — "Staked ratio is 48.1%" is a fact. "Staked ratio rose 0.3pp this week, continuing a 4-week trend of increasing lockup" is intelligence.
3. **Name everything** — Addresses are meaningless to readers. Always resolve via known-addresses.json. If you can't label it, note it for investigation.
4. **Flag what you can't see** — Missing data is itself a signal. If an endpoint fails or returns unexpected results, say so explicitly.
5. **Forward-looking beats backward-looking** — Anomalies tell you what already happened. Trend indicators tell you what is about to happen. Both matter, but the second is the higher-value insight.
6. **Stratify before aggregating** — A single "exchange flow" number hides whether retail or whales drove it. Tier the data: by whale size, by exchange entity, by protocol category.

---

## API Best Practices

### What Works
- `/economics` — reliable, fast, cached. Use for all macro metrics.
- `/accounts?size=50&sort=balance&order=desc` — dynamic whale discovery. Run every time.
- `/accounts/{addr}/transactions?size=25&after=TIMESTAMP` — the ONLY reliable way to find whale transactions. Query ~30 accounts per run.
- `/providers?sort=locked&order=desc` — complete staking provider data.
- `/identities` — returns all ~263 validator identities in one call. No pagination needed.
- `/mex/pairs` — full xExchange pair data with 24h volume and TVL.
- `/mex/tokens` — includes `previous24hPrice` for calculating 24h changes.
- `/tokens?sort=accounts|transactions|marketCap` — three different views of the token ecosystem.

### What Doesn't Work
- **`minValue` on `/transactions`** — silently ignored. DO NOT USE. Wastes API calls and returns wrong data.
- **Global `/transactions`** for whale detection — only returns most recent ~100 txs network-wide. You'll get xPortal claim spam, not whale movements.
- **Relying on account nonce for activity** — some whales have nonce 0 (received via internal transfers/genesis). Zero nonce ≠ inactive.
- **Assuming exchange txs are visible as standard transactions** — large exchanges (e.g., MEXC) use internal transfers or smart contract mechanisms that don't appear in `/accounts/{addr}/transactions`. Always verify balance changes against the exchange balance snapshot in previous.json, not just recent tx queries.
- **`/mex/tokens` volume24h field** — returns $0 for all tokens despite real trading occurring. Use `/mex/pairs` for DEX volume data. The pairs endpoint correctly shows per-pair 24h volume and trade counts.

### Intermediary Wallet Investigation Pattern
When a large transfer goes to an unknown account:
1. Check the recipient's **nonce** — low nonce (< 10) = high probability routing wallet; medium nonce (10–100) = still possible routing wallet
2. Fetch their **recent transactions** to see if they immediately forwarded the funds
3. Check **current balance** — near-zero balance after a large receipt = confirmed routing wallet (regardless of nonce)
4. **IMPORTANT: Low nonce ≠ cold storage guarantee**. Nonce 4 accounts can reactivate after weeks of dormancy. Always re-check activity if an account was previously classified cold.
5. This pattern identified: Binance 470K restaking (nonce 3 router), Coinbase 798K OTC (nonce 80 router)

### Coinbase OTC Pattern
When Coinbase shows large inflows AND outflows in the same week:
1. Check if the gross flows are from/to different counterparties — this confirms OTC intermediation
2. Net balance change is the signal (net -7K EGLD despite 1M+ gross flows = OTC neutral)
3. The buyers and sellers are identifiable as the counterparties
4. This pattern identified the Apr 18 2026 bilateral deal: Whale A+B sold 1.026M, mega-whale erd18mv2z6r2 received 798K

### Key Metric Distinction
- **`/economics` `staked`** = total EGLD locked in the Staking Module contract (14.25M EGLD) — includes both direct node staking and delegation
- **`/providers` `locked`** = total EGLD locked via delegation smart contracts only (11.17M EGLD) — excludes direct node operator staking
- These will always differ. Use `/economics` staked for macro staked ratio, `/providers` for delegation market concentration metrics.

### Rate Limiting
- No explicit rate limit headers, but add 200ms delays between requests.
- Budget ~50-60 API calls per run. Prioritize whale accounts over completeness.
- If you need to paginate, the per-request max is 50 items.

---

### Host idle sleep suspends background passes (run #33)

The run #33 collector ran about five hours with ~6 s of CPU. `sample` showed the process in `time.sleep` and blocked SSL reads while the API answered in under a second: the Mac idle-slept between agent turns and suspended the background job. Run every long pass as `caffeinate -ims zsh -c "python3 -u scripts/... > log"` (`-u` so progress lines appear live). Under caffeinate the follow-up, rails and traces chain took minutes. When a pass seems stuck, compare its CPU time with wall time before assuming rate limits.

### Rail state needs a value floor; internal staking moves stay off the rails (run #33)

A venue counts as deposit-open only on >= 10 EGLD of value-bearing receives in the window. At the old 1 EGLD floor, Bitget's 22 dust receives (~1 EGLD in total) flipped it to "open". Binance's de-staking wallet -> Binance Staking custody (320,000 on Oct 22) is internal to Binance: it is listed in the rail table but excluded from the window totals and the 7-day net. When a large transfer lands after the collector's balance read but before the rail/trace pass, store the post-transfer balance in previous.json (from the trace), or the next run shows a phantom delta.

## Whale Detection Methodology

### Priority Order for Account Queries
1. **Known exchange addresses** (~17) — always query, these are the flow indicators
2. **Top 10 non-exchange, non-system accounts** — dynamic whale discovery
3. **Accounts from previous.json that dropped out of top 50** — potential large outflows
4. **Addresses flagged in learnings.json** — follow up on previously discovered unknowns

### Whale Tier Stratification (v2)
Stratify the top-100 wallets into balance tiers and report the aggregate movement of each tier separately.

| Tier | Threshold | Typical Holders |
|------|-----------|-----------------|
| `mega_whale` | > 1,000,000 EGLD | Exchange staking pools, mega-OTC counterparties, foundation wallets |
| `large_whale` | 100,000 — 1,000,000 EGLD | Exchange hot wallets, individual mega-holders, large delegation contracts |
| `mid_whale` | 10,000 — 100,000 EGLD | Smaller exchanges, active traders, mid-tier holders |

**Why it matters**: a single "exchange flow" number is too coarse. If mega_whales are net-shrinking while mid_whales are net-growing, that's wealth distribution. If mega_whales grow while mid_whales shrink, that's accumulation by the very largest holders. Each pattern has different implications for liquidity and price stability.

### Entity Netting (v2)
Many entities (Binance, Coinbase) operate from multiple wallets. The per-wallet view is noisy. Collapse them to a single net-flow figure per parent entity.

Example: Binance Hot 1 (-77K) + Binance Hot 2 (-23K) + Binance Cold (0) + Binance Staking (+50K) = -50K Binance net.

Use entity netting alongside, not instead of, per-wallet flows. The per-wallet detail explains the *mechanism*; the entity-level netting tells you the *direction*.

### Transaction Classification
| Flow Type | Logic |
|-----------|-------|
| `exchange_inflow` | Receiver is known exchange, sender is not |
| `exchange_outflow` | Sender is known exchange, receiver is not |
| `defi_deposit` | Receiver is known DeFi contract |
| `defi_withdrawal` | Sender is known DeFi contract |
| `staking` | Receiver is known staking provider |
| `unstaking` | Sender is known staking provider |
| `bridge` | Either party is a bridge contract |
| `whale_to_whale` | Both are large holders, neither exchange/DeFi |
| `unknown` | Can't classify — flag for investigation |

### Balance Change Detection
- Compare top 50 accounts against `data/previous.json`
- Flag any account with >5% balance change
- Flag any account that dropped out of / entered the top 50
- Track exchange total balance WoW for the net flow signal

---


### Cross-Exchange OTC Funnel Pattern (run #6, 2026-05-04)

The OTC desks on MultiversX are NOT exchange-internal infrastructure — they are shared infrastructure that aggregates flow from multiple exchanges.

**Detection signature**:
1. Routing wallet receives identical-amount chunks (e.g. 5,999 / 7,999 / 8,000 EGLD) from a known exchange wallet
2. Routing wallet has near-zero balance immediately before AND immediately after the receipt
3. Within minutes, the same amount is forwarded to a known OTC desk
4. Wallet has medium-high nonce (>100) but low active balance — pure pass-through pattern

**First documented case**: Binance.com 2 (erd1sdsl) → 3 routing wallets (erd16nws nonce 169, erd1k4r6 nonce 180, erd1de38 nonce 147) → UPbit OTC Desk + OTC Distribution Wallet. ~80K EGLD routed in week 1.

**Implication**: A single OTC desk's gross inflows do NOT represent a single exchange's customer flow — they aggregate flows from multiple exchange counterparties. Net OTC flow analysis must consider the entire upstream chain.

**To validate next run**: query the OTC desks' downstream recipients (erd1f4kcxxn4, erd1tuvllxaf, erd1krmy7xld, erd142cjv2r5) — if they forward to other exchanges' deposit addresses, the multi-hop pipeline is confirmed.

**VALIDATED in run #7 (2026-05-11)**: Confirmed at scale. 8 routing wallets traced forwarding UPbit OTC + OTC Distribution chunks to Bybit/Binance/KuCoin. Plus reverse flows: Bybit→KuCoin (erd1rffkz8zwp3), KuCoin↔Binance↔Bybit (erd14n5vtgezss). The OTC pipeline is operational bidirectional cross-exchange settlement infrastructure. Detection method now industrialized: query each OTC desk's outflows, look for identical-amount chunks (1-8K EGLD typical) forwarded within minutes to wallets with near-zero balance and high nonce (>100). Then query those routing wallets to identify the destination exchange.

## Staking Analysis

### Concentration Metrics
- **Herfindahl-Hirschman Index (HHI)**: sum of squared market shares for all providers
  - < 0.15 = competitive market
  - 0.15-0.25 = moderate concentration
  - > 0.25 = highly concentrated
- **Top-5 and Top-10 share**: simple percentage of total stake
- Track these WoW — trend matters more than absolute level

### APR Analysis
- Base APR (10.8%) vs TopUp APR (6.5%) spread indicates how top-heavy the network is
- Provider APR varies from ~6.5% to ~9.3% — the spread is meaningful for delegators
- Low-fee providers (Incal 1%, Maple Leaf 0%) vs standard 12% fee is worth highlighting

### APR Distribution Histogram (v2)
Bucket all providers by APR into: `5-6%`, `6-7%`, `7-8%`, `8-9%`, `9-10%`, `10%+`. For each bucket, output `provider_count` and `total_locked_egld`.

**Interpretation**:
- Tight cluster around one bucket (e.g. all providers in 7-8%) → competitive equilibrium, fees converged
- Wide spread → market opportunity, delegators can earn meaningfully more by switching
- Most stake concentrated in a low-APR bucket while a high-APR bucket exists with little stake → delegator inertia (they're not chasing yield)

### APR vs Fee Outliers (v2)
- `top_apr` — top 5 providers ranked by APR (the highest yield available)
- `lowest_fee` — top 5 providers ranked by lowest fee (highest delegator-share value)

The intersection of these two lists is the asymmetric value zone. A high-APR + low-fee provider that has *not* attracted proportional stake is a clear delegator opportunity worth flagging.

### Delegator and Provider Reward Behavior (v3, run #11)

**Tool**: `scripts/delegator_behavior.py`

A focused analysis of what individual delegators do with claimed rewards (sell/hold/compound) and what staking providers do with service-fee earnings (compound/sell/treasury). This complements the per-provider WoW change view by tracking the *decisions* underlying those changes.

#### Function-call semantics on delegation contracts

| Function | Meaning |
|---|---|
| `reDelegateRewards` | Delegator compounds rewards back into their stake |
| `claimRewards` | Delegator pulls EGLD into their wallet |
| `delegate` | New stake added |
| `unDelegate` | Stake withdrawn (starts unbonding) |
| `withdraw` | Completion of an unbond |
| `reward` | Provider-initiated reward distribution |

#### Compound vs Claim ratio at function-level

For top-N providers, query inbound transactions over the past 7d, count function calls. The simplest metric is `reDelegateRewards / (reDelegateRewards + claimRewards)`. Run #11 baseline: **61.9% compound** across top 8 providers (348 redelegate vs 214 claim).

If this ratio falls during continued price decline, retail is panic-claiming (bearish DeFi sentiment). If it rises, delegators are doubling down on yield (bullish).

#### Delegator fate classification (per claim)

For each `claimRewards` event, look up the claimant's next outbound EGLD tx within 72h:

| Fate | Logic |
|---|---|
| `sold` | Next receiver is `category=exchange` in known-addresses.json |
| `rotated_provider` | Next receiver is another delegation contract |
| `defi_deposit` | Next receiver is `category=defi` |
| `held_or_other` | Next receiver unlabeled |
| `held` | No outbound tx > 0.001 EGLD within 72h |

Tier thresholds (per-claim value): retail <1 EGLD, mid-tier 1-50, institutional 50-1000, whale >1000.

#### Provider operator behavior

Each delegation contract has an `ownerAddress` (the operator wallet). Query its outbound EGLD over 30d, classify destinations the same way. Helps answer: does the provider sell, treasury, or re-deploy fees?

#### Discoveries from run #11 baseline

- **Retail (<1 EGLD/claim) does not sell rewards** — 0 of 68 retail claims went to a labeled exchange.
- **Institutional (50-1000 EGLD/claim) is ~50/50 sell vs hold** by value (small sample of 3).
- **No provider operator sold fees to exchanges** in 30d. Top destination = treasury wallets (held_or_other).
- **truststaking is operated by XOXNO: Deployer Wallet** — discovered via this analysis. XOXNO has both a flagship LSD and control of the 4th-largest provider.

Full results: [reports/2026-06-08-delegator-behavior.md](../reports/2026-06-08-delegator-behavior.md) and `data/collected/delegator_behavior_2026-06-08.json`.

### Churn Metric (v2)
Sum `numUsers` across all providers → `total_delegators_current`. Compare to previous week's sum:
- `delegators_added` — net new delegators this week
- `providers_gaining_delegators` / `providers_losing_delegators` — breadth of churn

**Interpretation matrix**:
| Delegators | Staked EGLD | Read |
|------------|-------------|------|
| ↑ | ↑ | Healthy retail growth |
| ↑ | flat | Retail joining, no whale conviction |
| flat | ↑ | Whale consolidation, no new participation |
| ↓ | ↑ | Concentrated re-staking by fewer larger holders (e.g. exchange restaking events) |
| ↓ | ↓ | Outflow / unstaking pressure |

---

## Token Analysis

### Noise vs Signal
- **Ignore high-holder-count tokens with zero market cap** — these are airdrop spam (DRX with 2.47M holders is not real adoption)
- **Real token ecosystem starts at WEGLD** (134K holders) and USDC (83K holders)
- Focus on tokens with both meaningful holder count AND market cap
- Volume spikes relative to a token's own baseline are more interesting than absolute volume

### xExchange Health Indicators
- Daily volume / EGLD market cap ratio: measures DEX utilization
- Number of pairs with >$1K daily volume: measures how many pairs are "alive"
- WEGLD/USDC dominance %: if one pair is >50% of all volume, the DEX is thin

### Newly-Issued Tokens (v2 — workaround active as of run #11)

**Note**: `/tokens?sort=timestamp` returns HTTP 400 — silently unsupported. Use the ESDT system SC scan workaround below.

#### Working method (run #11+):
1. Query `/accounts/erd1qqqqqqqqqqqqqqqpqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqzllls8a5w6u/transactions?after=SEVEN_DAYS_AGO&status=success&function=issue&size=50`
2. For each tx, decode `data` field: base64 → hex pairs separated by `@`
3. Format: `issue@<name_hex>@<ticker_hex>@<supply_hex>@<decimals_hex>@<flag_key_hex>@<flag_val_hex>@...`
4. Decode `<name_hex>` and `<ticker_hex>` from hex back to ASCII
5. Resolve the resulting `IDENTIFIER-randomhex` via `/tokens?search=<TICKER>&size=10` filtered by exact name match
6. Report top 5 ranked by holders traction (filter: >10 holders, >5 txs, identifiable deployer)

#### Quality filter (run #11+):
1. Has > 10 holders (filters spam mints)
2. Has > 5 transactions (filters dormant deploys)
3. Has identifiable deployer (cross-reference deployer against known-addresses.json)

Report top 5. A new token deployed by a known team or DeFi protocol is a higher-signal launch than an unknown deployer.

Run #11 detected 3 issuances this method: FRANZELA (FRA, 2 holders), GreenSmokeNetwork (GSN, 1 holder), GrandTheftAurum (GTA, 1 holder). All sub-quality filter, but the method itself worked reliably.

### (Deprecated, kept for context) Original method
Pull `/tokens?sort=timestamp&order=desc&size=50` and filter client-side for `timestamp >= SEVEN_DAYS_AGO`. Rank by holder traction.

**Quality filter** (in this order):
1. Has > 10 holders (filters spam mints)
2. Has > 5 transactions (filters dormant deploys)
3. Has identifiable deployer (cross-reference deployer against known-addresses.json)

Report top 5. A new token deployed by a known team or DeFi protocol is a higher-signal launch than an unknown deployer.

## DeFi Per-Protocol Breakdown (v2)

Each tracked protocol gets its own row in `protocol_breakdown`. Address sets come from `data/known-addresses.json`:

| Protocol | Category | Address Set | TVL Method |
|----------|----------|-------------|------------|
| xExchange | dex | `defi_xexchange` (16 addresses) | Sum contract balances + 24h volume from `/mex/pairs` |
| Hatom Lending | lending | `defi_hatom` (39 addresses) | Sum H-token market caps (HUSDC, HWBTC, HEGLD, HWETH, HUSDT, HWTAO, HHTM, HMEX, HUTK, HBUSD). Exclude HSEGLD/HSWTAO to avoid double-count |
| Hatom Liquid Staking | liquid_staking | `defi_hatom` subset | SEGLD-3ad2d0 market cap + SWTAO-356a25 market cap |
| Hatom USH | stablecoin | `defi_hatom` subset | USH-111e09 market cap |
| XOXNO LSD | liquid_staking | `defi_xoxno` subset | XEGLD-e413ed market cap |
| XOXNO Aggregator | aggregator | `defi_xoxno` subset | `transfers_24h` only (non-custodial) |
| XOXNO Marketplace | nft_marketplace | `defi_xoxno` subset | Operational EGLD only; NFT volume is the real metric |
| AshSwap | dex (stableswap) | `defi_ashswap` (9 addresses) | Pool TVL, swap volume |
| OneDex | aggregator | `defi_onedex` (5 addresses) | `transfers_24h` (aggregator) |
| JEXchange | dex (orderbook) | `defi_jexchange` (4 addresses) | `transfers_24h` (orderbook) |

### SWTAO null-mcap fallback (run #11, 2026-06-08)

The MultiversX /tokens/SWTAO-356a25 endpoint occasionally returns `price: null` and `marketCap: null` (verified live this run). When this happens, the assembler will silently zero out the SWTAO portion of Hatom LSD TVL, making it appear ~$1M smaller than reality and producing implausible WoW deltas (e.g., -26% EGLD).

**Fallback derivation**:
```
accumulator_ratio = prev_swtao_price / prev_wtao_price       # ~1.22 typical
swtao_price_est = wtao_price_current * accumulator_ratio
swtao_mcap_est = swtao_price_est * swtao_supply_current
```

The accumulator ratio is stable WoW (rewards accrue smoothly). Validated this run: derived $264.02/SWTAO produced ~$875K mcap, making Hatom LSD ~$3.38M (-0.8% EGLD WoW, essentially flat) — matching the expected magnitude given SEGLD supply only fell -0.9%.

Add this fallback to future assembler scripts. The audit script (`scripts/audit_report.py`) flags the null condition as an ERROR; treating it as one will catch the issue before publish.

### LSDs: report in SUPPLY terms, not market cap (run #13, 2026-06-22)

**Mcap-based LSD TVL is price-contaminated and produces phantom contraction signals.** SEGLD/XEGLD mcap = price × supply. During an EGLD decline, mcap falls even when the underlying staked position is unchanged; SWTAO mcap tracks TAO price entirely (not MultiversX flows). The run #11/#12 "synchronized LSD contraction" narrative was largely a price artifact built on mcap.

**Rule**: the primary LSD/stablecoin signal is **circulating supply** (the `/tokens/{id}` `supply` field, which is decimals-adjusted and never returns null), compared WoW. Mcap is secondary (USD context only).

Run #13 demonstration — in supply terms the LSDs were flat-to-up while USD mcaps fell:
| Token | Supply WoW | USD mcap WoW | Read |
|---|---|---|---|
| SEGLD-3ad2d0 | -0.51% | -5.3% | flat (mild redemption); USD drop is price |
| XEGLD-e413ed | **+0.63%** | -3.5% | GREW; the run #12 "3rd-week contraction" watch was NOT confirmed |
| SWTAO-356a25 | -0.06% | -17.7% | flat; mcap drop is TAO price |
| USH-111e09 | -0.08% | -0.2% | flat; 2-week burn trend ended |

`previous.json` now stores an `lsd_supply` block (SEGLD/XEGLD/SWTAO/USH raw supply) so the next run can compute supply WoW directly without needing the prior collected snapshot.

### Net exchange flow must be read JOINTLY with OTC throughput (run #14, 2026-06-29)

**A large net exchange OUTFLOW during a broad sell-off is NOT automatically bullish.** Run #14: net exchange flow reversed to -222K (Binance hot -158K, Bybit -56K) after a 3-week inflow streak — in isolation this reads as off-exchange accumulation. But the OTC pipeline simultaneously ran a record 195K of distribution throughput and reloaded the desks +35K. So distribution did not stop; it shifted channel (exchange deposits -> OTC pipeline). **Rule**: always pair the exchange-flow number with OTC desk throughput + balance delta before calling a flow bullish/bearish. The two channels substitute for each other. Large exchange hot-wallet moves are invisible in `/accounts/{addr}/transactions` (internal transfers/SC mechanisms) — Binance's -158K produced zero value-bearing standard txs, so the destination is inferred, not proven. Compute exchange flow from balance deltas, never tx scans.

### Custody<->hot transfers ARE traceable; tx-scan the custody address (run #15, 2026-07-06)

**When a tracked exchange CUSTODY wallet changes balance, tx-scan the custody address directly before assuming the move is untraceable.** Run #15 resolved the 7-week Binance Staking custody standoff: the custody drew down -158,853 and, UNLIKE the internal-transfer-invisible hot-wallet moves of prior weeks, the counterparty leg showed up as standard value txs on the custody address (received 241,147 from Binance.com hot, sent back 300,000 + 100,000). Lesson: staking-custody <-> exchange-hot transfers are standard value txs (visible in `/accounts/{addr}/transactions`); it's the hot <-> external/customer leg that is internal-transfer-invisible. So a custody move can usually be ATTRIBUTED (to which hot wallet), even if the onward external destination cannot. Always query the custody address's txs, not just its balance delta.

### Pre-commit the directional reading on a multi-week structural watch (run #15, 2026-07-06)

The Binance-custody watch (runs #9-14) carried a PRE-REGISTERED interpretation: a move to the protocol staked module = bullish delegation; a drawdown back to hot wallets = bearish distribution. When the move finally came (run #15, drawdown-to-hot), the pre-commit removed all ambiguity - no post-hoc rationalizing which way to read it. **Rule**: for any long-running "parked position, eventual move" watch, register the bull/bear reading of each possible outcome BEFORE the move happens. It disciplines the eventual call and makes the resolution instantly legible.

### Read exchange net-flow by ENTITY, not just aggregate (run #15, 2026-07-06)

A headline net exchange-flow number can invert the true breadth when ONE entity's move exceeds the net. Run #15: net -218K OUTFLOW, but ~all of it was a single Binance idiosyncratic move (-236K, the custody unwind); ex-Binance the exchange complex was net-INFLOW (Crypto.com +27K, Bybit +21K, KuCoin +9.6K) into the price bounce. Calling the aggregate "distribution" would have been wrong - it was one entity's plumbing on top of a mildly accumulative-onto-exchange tape. **Rule**: always decompose net flow to per-entity before labeling the aggregate bullish/bearish; if one entity exceeds the net, report it as that entity's move, not a market-wide signal. (Complements the run #14 "read flow jointly with OTC throughput" rule.)

### Bilateral inverse rule - first UP-week confirmation (run #15, 2026-07-06)

The bilateral inverse rule (Hatom Lending EGLD-denominated TVL moves counter to price) had only ever been tested on DOWN weeks (depositors DCA/hold, TVL up in EGLD terms). Run #15 gave the first UP-week test at |dPrice|>=5%: price +5.88%, Hatom Lending EGLD-TVL -2.86% (correct inverse sign) - depositors WITHDREW to capture gains, the mirror of dip-DCA. Response ratio 0.49. The rule now has two-sided confirmation.

### Newly-issued scan: holder-count guard against false positives (run #15, 2026-07-06)

The ESDT system-SC issue-function scan can resolve an `issue` tx onto a LONG-ESTABLISHED token via the name-search step. Run #15 it matched WrappedUSDC (USDC-c76f1f, 81,516 holders) - not a new mint. **Fix**: after resolving, drop any match with >1,000 holders OR an identifier already present in previous.json's token lists (a genuinely new token this window has a tiny holder base). Keep the existing >10-holder / >5-tx quality bar for the rest. A cleaner future guard would also check the token's own issuance timestamp against the window rather than trusting the scanned tx's timestamp.

### Net out the binance_staking DELEGATION provider before narrating delegation-TVL WoW (run #16, 2026-07-13)

Binance operates a delegation PROVIDER on MultiversX (identity `binance_staking`, ~8,500 delegators) that is DISTINCT from its Staking CUSTODY wallet (erd1rf4hv70...). Both are Binance staking legs and both can move independently. Run #16: the binance_staking provider shed -148,941 of locked stake, which by itself made the delegation total_locked look like it shrank -28K NET - when ex-Binance, delegation actually GREW +120K broadly (smartchainconnection +38K, pokerstaking +16.6K, Synexis +9.3K). **Rule**: treat a single-entity provider swing (binance_staking, or the erd1qqqq system aggregators) the same way as the run #15 exchange-entity rule - decompose/net it out before labeling the delegation-TVL aggregate. A -149K move on ONE provider inverted the breadth of a +120K broad-growth week.

### Read a CEX outflow by DESTINATION, not just its sign (run #16, 2026-07-13)

An exchange cold-wallet OUTFLOW during a price rally reads as bullish self-custody in isolation - but it can be OTC-routing. Run #16: UPbit's cold wallet fell -131K, which looks like accumulation, but UPbit fed its OWN UPbit OTC Desk 320,000 + 140,000 = 460K in standard transfers - the outflow was the LOADING leg of a record OTC distribution reload, not customer withdrawal. **Rule**: before calling an exchange outflow bullish, check whether the receiver is a known OTC desk/router (the transfer is a standard value tx and traceable). This is the per-transfer refinement of the run #14 read-flow-jointly-with-OTC rule. Contrast Bybit's -221K same week, which had NO value-bearing standard txs (internal-transfer-invisible) and therefore stayed genuinely ambiguous.

### z-score UNDER-flags a regime change after a 2+ week trend (run #16, 2026-07-13)

The run #9 degenerate-z guard covered z OVER-flagging tiny moves (spurious huge z on a low-variance baseline). Run #16 is the opposite failure: EGLD ripped +15.93% (an EGLD-SPECIFIC decoupling - BTC/ETH flat) but produced z=-0.09, because two consecutive up-weeks pulled the baseline mean up to the current level. **Rule**: when a metric has trended one direction for 2+ weeks, the absolute z-score understates a genuine break - cross-check with the rule-based read (here: EGLD up while majors flat = EGLD-specific, not macro). A de-trended or relative-strength anomaly measure (EGLD WoW vs BTC/ETH WoW) would catch what the absolute z misses; flagged as a future improvement.

### USH MINT as a leverage-returning indicator (run #16, 2026-07-13) - mirror of the run #11 burn rule

Run #11 established: USH (Hatom CDP stablecoin) supply BURNING >1% in a week during a decline = borrowers force-closing CDP positions (de-leveraging). Run #16 is the clean mirror: USH supply MINTED +6.49% (626,942, the largest move since the run #11 -7% burn) during the +16% rally = borrowers OPENING new CDP positions (leverage RETURNING). Paired with XEGLD (XOXNO LSD) supply +4.54% (re-accumulating after its -29% collapse) and reward compound rate up a 3rd week to 61.59%, it is a genuine-demand cluster. **Rule**: surface USH supply moves >5% in EITHER direction in exec_summary; mint = leverage returning (constructive), burn = de-leveraging (de-risking). Supply is price-independent, so this is robust to the price move contaminating mcap.

### Bilateral inverse rule - 2nd UP-week confirmation, larger magnitude (run #16, 2026-07-13)

The bilateral inverse rule (Hatom Lending EGLD-denominated TVL moves counter to price) got its 2nd up-week test at a LARGE magnitude: price +15.93%, Hatom Lending EGLD-TVL -11.48% (correct inverse sign - depositors withdrew to bank gains), response ratio 0.72. Up-week response-ratio series so far: 0.49 (run #15), 0.72 (run #16). The rule now has two up-side confirmations and holds cleanly at a big up-move. Note the coexistence with the USH mint: Lending-deposit withdrawal (profit-taking) and USH minting (new leverage) are DIFFERENT cohorts, not a contradiction.

### Whale-tier boundary-crossing guard (run #14, 2026-06-29)

Before narrating tier-aggregate net changes, check whether a single wallet crossed a tier threshold. Run #14: Mega Whale erd18mv2z6r2 crossing 1M (998,971 -> 1,010,011) produced a phantom +997K mega / -1.2M large swing that is a reclassification artifact, not real accumulation. Net out boundary crossings first, or the tier story is dominated by one wallet stepping over a line.

### Supply-based LSD reporting VALIDATED under stress (run #14, 2026-06-29)

The run #13 supply-first LSD rule paid off in its first real stress test. XOXNO LSD (XEGLD) supply COLLAPSED -29.2% in one week (321,592 -> 227,765, ~94K redeemed) — the largest single-protocol LSD supply move in tracking. On a supply basis this is unambiguous and large; an mcap-only view would have blended it into the parallel -10.5% EGLD price drop and missed it entirely. The move was XOXNO-specific (SEGLD supply only -0.7%, SWTAO flat), so it was NOT a synchronized LSD event. **Lesson reaffirmed**: supply is the primary, price-independent LSD signal; mcap is USD context only. Large single-week supply moves point to one/few large redeemers — trace the LSD contract's outbound flows next run to distinguish migration (to native delegation / another LSD — bullish) from exit (to exchange — bearish).

### SWTAO can stay null for an ENTIRE run; carry prior price when WTAO also null (run #14, 2026-06-29)

The run #13 dataApi re-fetch guard (re-fetch dataApi-priced tokens individually at >=2.5s, up to 4 retries) was implemented this run and recovered 3 of 4 tokens (SEGLD/XEGLD/USH populated first pass). But SWTAO-356a25 stayed null through the main pass AND all 4 isolated 2.5s retries — the dataApi feed can keep a SPECIFIC token null for a whole run, not just under sequential load. The run #11 accumulator-ratio fallback (`swtao_price = wtao_price * prev_swtao_price/prev_wtao_price`) was ALSO unavailable because WTAO price was null too. **Last-resort fallback**: carry the prior-week SWTAO price applied to current supply for the USD mcap, mark it estimated (`_price_estimated`), and write it into the persisted snapshot so the audit's null-mcap ERROR and the report stay self-consistent. Supply (never null, flat +0.27%) remains the reliable signal. A more robust TAO price source would remove the dependency.

### dataApi token null-price recovery (run #13, 2026-06-22) — SUPERSEDES the run #12 1.0s rule

The run #12 rule ("≥1.0s spacing fixes /tokens/{id} nulls") is **incomplete**. This run, the four `priceSource.type == "dataApi"` tokens (SEGLD, SWTAO, USH, XEGLD) returned `price=null marketCap=null` on the sequential pass **even at 1.05s spacing**, while the H-tokens (a different price source) populated fine. Isolated re-fetch of just those four at **2.5s spacing** recovered all of them.

**Rule**: after the main `/tokens/{id}` pass, detect any dataApi-class token with `price is None` and re-fetch it individually at ≥2.5s spacing (up to ~4 retries). Do NOT treat a single null pass as an outage — it is a transient dataApi feed hiccup under sequential load that recovers on isolated retry. Combined with supply-based TVL (above), this makes the LSD/stablecoin TVL robust to the feed. The audit script's null-mcap ERROR remains the backstop.

### Exit-liquidity-bounce pattern VALIDATED (run #13, 2026-06-22)

Run #12 flagged the "exit liquidity bounce": EGLD +1.36% on collapsing engagement (delegators, DEX volume, on-exchange capital). Run #13 resolved it — the bounce **failed within one week**, breaking to a new low ($2.85 < the $2.95 floor) while exchange inflows continued (3rd week) and the OTC pipeline reloaded. **Promote to a reusable bearish forward indicator**: a relief rally on contracting engagement is distribution, not reversal; expect it to fail to new lows within 1-2 weeks.

### Stablecoin contraction as de-risking indicator (run #11, 2026-06-08)

When USH (Hatom stablecoin) supply BURNS >1% in a single week during a price decline, this signals borrowers actively closing CDP positions to release collateral and avoid liquidation. USH is the borrowing token in Hatom CDPs, so supply burn = position closures.

This week: USH -47,072 (-7.08%), the largest single-week burn observed. Synchronized with SEGLD -6,510 (-0.9%) and XEGLD -3,790 (-1.2%) supply contractions = cross-Hatom de-risking visible. Bearish signal for DeFi engagement: users actively reducing leverage.

Surface this in:
- `executive_summary` (when USH change >5%)
- `anomalies` (severity high when USH change >5%, medium when 1-5%)
- `defi_activity.analysis` (always, when any of USH/SEGLD/XEGLD move >1%)

### Critical TVL Lesson (run #5, 2026-04-27)

Lending protocols on MultiversX denominate contract balance in deposit-receipt tokens (HUSDC, HWBTC, HSEGLD, etc.), NOT in EGLD. Summing contract EGLD balance produces a near-zero TVL for the entire lending stack. The correct method is to sum the H-token market caps, which represent the total deposited collateral.

Applied to Hatom: previous TVL estimate was $528K (sum of EGLD-only contract balances). Corrected: $10.23M ($5.15M LSD + $4.37M Lending + $708K USH). A **19x underestimate** before correction.

### LSD Double-Count Avoidance

When a user stakes EGLD into Hatom LSD they receive SEGLD. If they then deposit SEGLD into Hatom Money Market they receive HSEGLD. Both SEGLD and HSEGLD have non-zero market caps, but counting both double-counts the same underlying EGLD. Same applies to SWTAO/HSWTAO and XEGLD (XOXNO's LSD has its own deposit market via the LSD Composability contract).

Rule: when computing protocol TVL, **exclude H-tokens that wrap LSDs**. Count the LSD itself once.

### TVL Method by Protocol Category

| Category | Method | Reason |
|----------|--------|--------|
| Liquid staking | LSD-token market cap | Underlying is delegated to validators, not held in contract |
| Lending | Sum of deposit-receipt token market caps | Balance is denominated in lent tokens, not EGLD |
| DEX (AMM) | Sum contract balance × 2 (pool ratio) | Both sides of pair counted |
| DEX (aggregator) | `transfers_24h` only — TVL is irrelevant | Non-custodial routing |
| NFT marketplace | NFT trading volume — contract balance is operational only | NFTs are escrowed but value is in NFTs not EGLD |
| Stablecoin | Stablecoin market cap | Direct measure of collateralized value |

**Health signal mapping**:
- `growing` — TVL up >5% WoW, transfers up
- `flat` — TVL within ±2%, transfers stable
- `shrinking` — TVL down 2-15% WoW, sustained
- `spiking` — TVL or transfers up >50% WoW (likely event-driven)
- `draining` — TVL down >15% WoW (concerning, investigate)

Always sum addresses per protocol — a single address can be misleading. xExchange has separate WEGLD contracts per shard; both must be summed for accurate TVL.

---


### Protocol-level transfers_24h (run #6, 2026-05-04)

The correct endpoint for protocol activity throughput is:
```
/accounts/{addr}/transfers/count?after={unix_ts}
```

Previous attempts using account-object fields (`scrCount`, `transfersLast24h`) returned 0 or null because those fields are not present in `/accounts/{addr}` response. The dedicated `/transfers/count` endpoint is the correct path. Verified with XOXNO Aggregator (12,181 transfers in 24h), OneDex (8,110), JEXchange Lite Pool (2,229).

## Anomaly Detection — Graceful Degradation (v2)

The agent now ships z-score logic on every run, with a documented fallback when sample size is insufficient.

### Three Methods, Selected by Data Availability

**Method 1 — Z-score** (used when N >= 4 data points exist for the metric in `learnings.json` `running_baselines`)
- mean = average of baseline array (excluding current)
- stddev = population stddev of baseline array
- z = (current - mean) / stddev
- Severity:
  - |z| > 4 → critical
  - |z| > 3 → high
  - |z| > 2 → medium
  - |z| > 1.5 → low (note as "approaching anomaly threshold")
- Set `method: "z_score"` and populate `average_value`, `stddev`, `z_score`

**Method 2 — Percent threshold** (fallback when N < 4 data points)
- |% change vs previous| > 50% → low
- > 100% → medium
- > 200% → high
- > 500% → critical
- Set `method: "percent_threshold"` and populate `change_pct`. Note in `description` that this is degraded mode and full z-score will activate at week N+1.

**Method 3 — Rule-based** (always available, complements above)
- Dormant wallet activations
- Exchange exits >25% in a single week
- Validator joining/leaving events with >50K EGLD
- Token holder declines on a streak ≥3 consecutive weeks
- **Failed forward indicator convergence** (new run #11): when 3+ of a prior run's `recommendations_for_next_run` bullish forwards resolve in the BEARISH direction within the same reporting period, this is a decisive bearish convergence signal. Emit as high-severity rule-based anomaly. Distinguishes random noise (one prediction misses) from regime shift (multiple bullish forwards all failing simultaneously).
- **Bilateral inverse rule magnitude deterioration** (new run #11): track ratio `|Hatom Lending EGLD %| / |EGLD price %|` across confirmed events. Series so far: 0.88, 0.80, 0.70, 0.21 (this week). Sustained decline = depositor capacity exhaustion. Emit when ratio drops below 0.30.
- Set `method: "rule_based"`

### Common False Positives to Filter
- Epoch transitions can cause temporary metric spikes
- Token listing/delisting on xExchange creates volume anomalies
- Weekend/holiday activity dips are not anomalies
- Single-week routing wallet activity (Binance restaking, OTC desk injection) is *expected* once flagged — don't re-flag the same pattern week after week

## Trend Indicators (v2)

Distinct from anomalies (point-in-time deviations), trend indicators capture multi-week trajectories — the leading edge of where the network is going.

### accelerating_exchange_outflows
For each exchange in `previous.json` `exchange_balances`, check whether the current WoW change is in the same direction as previous 2+ weeks.
- 3 consecutive weeks of decline → emit a trend entry with `cumulative_change_pct` and `interpretation`
- Example: Gate.io declined 3 weeks running (-25%, -22%, -22%) cumulating -54% — likely customer exit or treasury rebalance

### validator_movements
Compare provider list this week vs previous week:
- `providers_joining` — providers in current `/providers` but not in `previous.staking_providers`
- `providers_leaving` — providers in previous but not in current (or current locked = 0)
- `notable_joiners`/`notable_leavers` — providers with >50K EGLD locked

Sustained net validator joining = network growth signal. Net leaving = consolidation pressure.

### token_supply_events
Compare `supply` field for tracked tokens vs previous week:
- > 1% supply change for normal tokens → mint or burn event
- > 0.1% for stablecoins (USDC, USDT) → meaningful issuance/redemption
- 100% supply change (zero → nonzero or vice versa) → lock/unlock event

### consecutive_streaks
Across the running_baselines arrays, identify metrics that have moved in the same direction for 3+ consecutive weeks. The interpretation field should explain *what* the streak means (e.g. "EGLD price up 5 weeks → momentum regime").

### regime_shifts
Step-changes that look like regime breaks rather than mean-reverting noise. Distinct from anomalies — an anomaly is a point spike that could revert; a regime shift is a level change that persists.

Heuristic: if a metric jumps >2 sigma AND the new level is sustained for 2+ weeks, promote it from anomaly to regime_shift.

---

## Report JSON Schema — CRITICAL

The dashboard (`dashboard/src/types/report.ts`) enforces a strict schema. **A blank page means the JSON doesn't match** and the React tree unmounted due to an unhandled error (no App-level error boundary). The report JSON **must** have these exact top-level keys:

```
metadata, executive_summary, network_health, whale_intelligence,
staking_intelligence, token_activity, defi_activity, anomalies,
watch_list, meta_learning
```

### Two-layer pre-publish gate (run AFTER assemble, BEFORE manifest/commit/deploy)

**Layer 1 — Data-integrity audit** (added run #11 after the SWTAO/USH miss):

```bash
python3 scripts/audit_report.py reports/${REPORT_DATE}.json data/collected/${REPORT_DATE}.json
```

Catches the class of bug that schema validation cannot:
- Token API returning null price/marketCap (e.g., SWTAO-356a25 ran null this week, silently making Hatom LSD appear -26% EGLD WoW when the real value was -1%)
- Large supply events under-emphasized (e.g., USH -7.08% surfaced only in trend_indicators, not exec_summary — the audit flags any >5% supply change not appearing in TL;DR)
- Implausible protocol_breakdown WoW deltas (>25% suggests missing input data)
- Null-but-derivable fields (top_by_market_cap.holders, top_by_volume.previous_transactions)
- Excessive Unknown labels in large_transactions (>60% triggers a warning to trace recurring routers)
- APR distribution coverage below 95% of total delegated
- Hatom LSD sum = SEGLD + SWTAO (cross-check against the raw API totals)

Exit 0 if no errors (warnings allowed), 1 if errors.

**Layer 2 — Schema + dashboard invariant validator** (existing, added run #8):

```bash
python3 scripts/validate_report.py reports/${REPORT_DATE}.json
```

Checks three layers:
1. JSON Schema (`data/report-schema.json`) — types and enums
2. Dashboard-rendering invariants — required fields the React components call methods on
3. Enum string-literal unions

Exit 0 means safe to manifest+deploy. Non-zero exit means **do not push**; fix the JSON and re-run.

### Field-name canon (the parts the validator can't infer)

The dashboard's `dashboard/src/types/report.ts` is the source of truth. Common gotchas worth memorizing:

| Section | Required field name | Common wrong name |
|---|---|---|
| `trend_indicators.validator_movements.notable_leavers[]` | `previous_locked_egld` | `locked_egld_previous` ← run #8 broke this |
| `whale_intelligence.whale_tiers.{tier}_whales` | `count_current`, `total_balance_egld`, `previous_total_balance_egld` | `count`, `total_egld`, `total_egld_previous` |
| `whale_intelligence.exchange_flows.by_exchange[]` | `exchange`, `change_egld`, `pct` | `name`, `flow_egld` |
| `staking_intelligence.apr_distribution.buckets[]` | `label`, `min_apr_pct`, `max_apr_pct`, `provider_count`, `total_locked_egld` | `bucket`, `min`, `max`, `count`, `locked` |
| `token_activity.top_by_holders[]` | `previous_holders`, `holders_change` | `holders_previous`, `holders_wow_change` |
| `whale_intelligence.large_transactions[].timestamp` | ISO 8601 string | Unix int |

### Extending enums

If you genuinely need a new enum value (new flow type, new protocol category), extend ALL THREE in the same commit:
1. `data/report-schema.json` (the schema)
2. `dashboard/src/types/report.ts` (the TS union — additive only)
3. `scripts/validate_report.py` `ENUM_INVARIANTS` table
4. Then rebuild + redeploy the dashboard

### Why this matters

Run #8 had `locked_egld_previous` instead of `previous_locked_egld` in notable_leavers. JSON loaded fine, HTTP 200, but `formatEgldBare(undefined).toLocaleString()` threw at first render. Because there's no App-level error boundary, the WHOLE React tree unmounted — page completely blank, no spinner, no error message. The validator catches this class of bug before deploy.

### Deployment steps (run AFTER validator passes)
1. `cd dashboard && npx tsx scripts/generate-manifest.ts` — copies JSON to public/
2. `git add ... && git push`
3. `cd dashboard && vercel --prod` — deploy to Vercel
4. Return the stable URL: **https://dashboard-omega-lyart-99.vercel.app**

---

## Report Quality Checklist

Before committing the report, verify:
- [ ] All EGLD amounts are human-readable (divided by 10^18)
- [ ] All addresses are labeled where possible
- [ ] Every section has an analysis paragraph, not just tables
- [ ] Executive summary has 5 actionable bullets
- [ ] Watch list items from previous week are addressed (kept, updated, or graduated)
- [ ] JSON report matches the schema in data/report-schema.json
- [ ] previous.json is updated with current snapshot
- [ ] learnings.json is updated with this run's findings
- [ ] methodology.md is updated if new practices were established

---

### PAGINATE desk/router tx queries - prior throughput figures were ~4x undercounts (run #17, 2026-07-20)

**The collector's `/accounts/{addr}/transactions?size=50` call is NOT a 7-day window on a busy address.** On the OTC desks (400-900 txs/week) a 50-tx page covers only the most recent ~2.5 days, so every "7d throughput" figure reported in runs <= #16 was a truncated tail, not a weekly total.

Verified by re-querying with full pagination:

| Window | Reported at the time (size=50) | True paginated 7d, net of inter-desk |
|---|---|---|
| run #16 (Jul 6-13) | ~323K | **1,100,791** |
| run #17 (Jul 13-20) | 213K | **1,328,037** |

**Consequences**: (1) the historical throughput series (85K / 145K / 163K / 172K / 195K / 323K) is a set of lower bounds on inconsistently-sized windows and is NOT a comparable time series - no trend claim about OTC throughput built on it is defensible; (2) the pipeline was systematically understating the scale of the distribution it exists to detect, by roughly 4x.

**Rule**: page with `from=` until the `after=` boundary is reached (or the result set is empty), for desks, routers, and any high-activity tracked address. Then **subtract desk<->desk transfers** - UPbit OTC sent 315,000 to the OTC Distribution Wallet this week and 255,500 in the run #16 window; counting gross double-counts the pair. Backfill runs #13-#15 the same way before using the series.

### A wallet going to zero may be a MIGRATION, not a sale - resolve the receiver (run #17, 2026-07-20)

An emptied wallet reads as distribution from balance deltas alone, but two of this run's largest apparent "exits" were internal moves:

| Source | Amount | Destination | Reality |
|---|---|---|---|
| Coinbase Custody | 65,090 | erd1z4xerdjq6aa2 (nonce 0) | Custody migration - destination still holds it |
| Whale erd102hmf79en4 | 165,006 | erd18pwhucm0rd89 (nonce 0) | Wallet migration - destination still holds it |
| Whale erd15ku2r2j6 | 145,443 | KuCoin | **Genuine full exit onto an exchange** |

**Rule**: when a tracked wallet empties, resolve its single large outbound receiver and check that receiver's **nonce and balance**. Nonce 0 + holding the exact amount = migration, exclude from flow analysis. Only a receiver that is a known exchange/desk counts as distribution. Without this check, Coinbase would have been logged at -75,338 outflow when the real figure is ~-10K. This is the wallet-level analogue of the run #15 entity-decomposition rule.

### Read a distribution wave by DESTINATION, two hops out (run #17, 2026-07-20)

The run #16 rule said to check whether a CEX outflow's receiver is an OTC desk. Run #17 extends it one hop further: when the DESKS drain, trace where the desk outflows terminate. This week the five largest unlabeled desk recipients were all zero-balance, high-nonce pass-through routers forwarding to **Bybit and Binance.com**, with a further 150,000 sent straight back to UPbit.

That changes the interpretation completely: a 1.33M drawdown dispersing to many small unlabeled wallets would be retail distribution (supply absorbed by holders), whereas one terminating at exchange deposit addresses is **distribution onto venues** (supply arriving at the order book). Same headline number, opposite meaning. Two-hop tracing should be standard on any large desk drawdown. Corroborating evidence this week: net exchange flow simultaneously reversed to +193,747 inflow.

### Honor the |dPrice| >= 5% guardrail - record non-tests explicitly (run #17, 2026-07-20)

EGLD moved only +0.96% this week, below the run #12 guardrail, so the bilateral inverse rule was **not evaluable** and Hatom Lending's -0.63% EGLD-TVL move carries no information about it. The run recorded this as an explicit NON-observation rather than logging a spurious confirmation. The confirmed up-week series stands unchanged at 0.49 (run #15) and 0.72 (run #16).

The failure mode this guards against is subtle: on a small-move week the inverse sign will appear correct roughly half the time by chance, and logging those inflates the apparent evidence base for the rule. Any run where |dPrice| < 5% must state that the rule was not tested.

### PAGINATION IMPLEMENTED AND THE SERIES BACKFILLED - throughput is now a real time series (run #18, 2026-07-27)

Run #17 discovered the size=50 undercount; run #18 fixed it in the collector and backfilled the history.

`collect_run18.py` now pages `/accounts/{addr}/transactions` with `from=` until the `after=` boundary for both OTC desks, in BOTH directions, and nets out desk<->desk transfers. The runs #13-#15 windows were re-queried with the identical method.

| Run | Window | Net paginated 7d throughput (EGLD) |
|---|---|---|
| 13 | Jun 15-22 | 66,128 |
| 14 | Jun 22-29 | 186,124 |
| 15 | Jun 29 - Jul 6 | 506,053 |
| 16 | Jul 6-13 | 1,100,791 |
| 17 | Jul 13-20 | 1,284,688 |
| 18 | Jul 20-27 | 313,173 |

**Validation**: re-measuring the run #16 window reproduces 1,100,791 exactly, matching run #17's independently derived figure. Re-measuring the run #17 window gives 1,284,688 against the 1,328,037 reported at the time (-3.3%, boundary timing); the series uses the internally consistent numbers.

**What it revealed**: five consecutive weeks of escalating distribution peaking in run #17, then a 76% break. That structure did not exist in the truncated figures - the old series (85K/145K/163K/172K/195K/323K) was noise.

**Limits**: runs <= #12 are NOT backfillable (raw snapshots start at run #10 and the tx windows are no longer economically queryable). The comparable series starts at run #13 and must not be extended backwards. The `otc_pipeline_throughput_egld_7d` baseline in learnings.json was REPLACED outright in run #18 because it had been mixing desk-balance deltas with throughput values - any z-score computed against the old array was meaningless.

### A BASELINE ARRAY WHOSE UNITS CHANGE MID-SERIES IS WORSE THAN NO BASELINE (run #18, 2026-07-27)

`otc_pipeline_throughput_egld_7d` contained `[-881, 7028, 35401, 35401, 237717, 1328037]` - the first five are desk-balance DELTAS and the last is a true throughput figure. Nothing errored; the z-score just silently described a quantity that does not exist. Rule: when a metric's definition or units change, replace the whole baseline array rather than appending, and state in the same run that prior entries are not comparable.

### PRE-FLIGHT BECH32 VALIDATION (run #18, 2026-07-27) - closes a run #12 recommendation

Run #12 lost ~222K EGLD of Binance balance to an invalid-checksum address that returned HTTP 400 and silently produced nothing. The recommendation to pre-validate addresses stayed open for six runs. Run #18 hit the same bug again: run #17's KuCoin watch entry was invalid, so the KuCoin resolution test would have returned empty rather than erroring.

`scripts/validate_addresses.py` now checks every address in `known-addresses.json` and `previous.json` against the bech32 checksum. Run it BEFORE the collector; it exits 1 on any offender.

First run found **four** invalid entries: the KuCoin watch address, the System Delegation Manager (fixed to the canonical `erd1qqqqqqqqqqqqqqqpqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqylllslmq6y6`), Hatom UTK Money Market and OneDex Launchpad (both flagged, not guessed - a wrong replacement is worse than a known gap).

**Why the failure mode is nasty**: an invalid address does not crash anything. It returns `{"__error__": "HTTP Error 400"}`, the balance helper returns `None`, and the entity silently contributes zero. Every downstream figure looks plausible.

### EXCLUDE NEWLY TRACKED ADDRESSES FROM THEIR FIRST WoW DELTA (run #18, 2026-07-27)

An address added to the tracked set mid-series has no prior-week balance, so entity netting books its ENTIRE balance as an inflow. This has now caused an error two runs running:

| Run | Address | Phantom |
|---|---|---|
| 17 | Coinbase Custody 2 (added as a migration destination) | +65,090 |
| 18 | a third Binance.com hot wallet absent from the stored top-60 | +6,995 |

This week the headline exchange flow was +166,978, of which +156,995 (94%) was non-flow once the Binance custody reload (+150,000, intra-entity parking) and the phantom were removed. True external flow was +9,983 - flat. Reporting the raw number would have manufactured a bearish signal.

**Rule**: every address contributing to a current-week entity total must also have a prior-week balance. If it does not, either seed the prior balance or exclude it from that week's delta and say so.

### PROMOTE A REPEATED NON-OBSERVATION AT A PRE-REGISTERED THRESHOLD (run #18, 2026-07-27)

The delegator base was reported as "flat again" for six consecutive runs. That is narrative cost with no information. Run #17 pre-registered the promotion criterion (a 6th flat week); it was met, and participation inertia is now a base rate rather than a weekly finding.

**Rule**: when the same non-event is reported three or more times, pre-register the threshold at which it becomes a background assumption, then stop re-reporting it. Only a genuine BREAK is newsworthy afterwards. The corollary matters too: having established that the base does not move with price, "flat delegators" can no longer be cited as bearish confirmation of a rally.

### WHEN EVERY TRACKED SUPPLY CHANNEL IS OFF AND PRICE STILL FALLS, SWITCH THE DIAGNOSIS TO DEMAND (run #18, 2026-07-27)

This pipeline is instrumented almost entirely on the supply side: OTC desks, throughput, custody wallets, exchange balances, routers. For runs #14-#17 that was sufficient - EGLD weakness had a traceable distribution behind it every week.

Run #18 broke the pattern. OTC throughput fell 76% with no desk reload, Binance's custody de-staking programme reversed into a +150,000 reload, and true external exchange flow was flat. Every supply channel switched off, and EGLD still fell 10.13% - while BTC rose 1.71% and ETH rose 5.35%.

The instruments that DID move were all demand-side: the Mega Whale absorber recorded zero transactions (Coinbase Routing pipe drained to 77 EGLD), DEX volume collapsed 61% while pool TVL and WEGLD supply ROSE (depth stayed, trading left), and bridged stablecoins resumed burning.

**Rule**: read the demand instruments as a group with equal standing, not as colour. And note the asymmetry that makes this the worse condition: supply exhausts, absent demand does not.

**Diagnostic tell**: a distribution week produces HIGH volume. Price falling on COLLAPSING volume with intact depth is an absent bid, not an aggressive offer.


### GROSS THROUGHPUT IS NOT DISTRIBUTION - NET THE DESK HUB PER VENUE, BOTH LEGS (run #19, 2026-08-03)

Run #17 established: read a distribution wave by DESTINATION, two hops out. Run #19 shows the rule must be applied SYMMETRICALLY, because the desks can be fed by the same venues they deliver to.

This week the desks moved 301,498 EGLD out and 307,283 in. Resolving both legs two hops:

| Venue | desk -> venue | venue -> desk | net |
|---|---|---|---|
| Bybit | 160,410 | 132,074 | +28,336 |
| Binance.com | 67,293 | 54,062 | +13,231 |
| Gate.io | 38,190 | 31,560 | +6,631 |
| UPbit | 0 | 67,000 | -67,000 |
| Unknown Whale I | 32,538 | 22,367 | +10,171 |

**240,063 EGLD (80%) round-trips to the venue that supplied it.** Genuine one-way movement is 61,435, with UPbit the only net source.

**Rules**:
1. Report TWO numbers every week: gross throughput (pipeline activity) and net one-way (distribution). They differed 5x this week.
2. The runs #12-#18 series is GROSS only - circularity was never measured. It is valid as an activity series and must NOT be described as distribution volume.
3. Do not append net one-way to the gross baseline array (run #18's units rule). `otc_net_one_way_egld_7d` is a separate array starting at run #19.

`scripts/trace_otc_hub_run19.py` performs the resolution and persists it into the collected snapshot as `otc_hub_trace`, so the netting is reproducible from stored raw data.

### A ZERO-VALUE TRANSACTION IS NOT AN EMPTY TRANSACTION - READ THE function FIELD (run #19, 2026-08-03)

Run #18 recorded the origin of the +150,000 Binance custody "reload" as unresolvable: the sending wallet erd1r3w62vq showed one inbound transfer of 0.0001 EGLD in 30 days. Its EGLD had arrived as a **smart-contract result**, which does not appear as a value transfer.

The answer was in its OUTBOUND list, on transactions with `value: 0`:

| Date | function | target |
|---|---|---|
| 2026-07-09 | `unDelegate` | binance_staking delegation contract |
| 2026-07-22 | `withdraw` | binance_staking delegation contract |
| 2026-07-22 | transfer 150,000 | Binance Staking custody |

The unbonding period lines up with the -148,941 the binance_staking PROVIDER shed in the run #16 window. So the "reload" was the delegation unwind completing, not accumulation - and run #18's "strongest bullish structural counter-signal" was withdrawn.

**Rule**: before concluding a wallet's funding is untraceable, read `function`/`action` on its zero-value transactions. Delegation-layer movements (unDelegate/withdraw/reDelegateRewards) move EGLD via SC results and are invisible to a value-transfer scan. This is the delegation-layer analogue of the run #15 custody tx-scan rule.

### THREE CONSECUTIVE RUNS HAVE HAD A HEADLINE CONCLUSION OVERTURNED BY MEASURING ONE LEVEL DEEPER (run #19, 2026-08-03)

| Run | Conclusion as first reported | What overturned it |
|---|---|---|
| 17 | OTC throughput ~323K (run #16 window) | pagination: true figure 1,100,791 (~4x) |
| 18 | otc throughput baseline z-scores | the array mixed desk-balance deltas with throughput |
| 19 | "supply channels switched off"; "custody de-staking reversed" | circularity netting; the funder's unDelegate/withdraw |

The common mechanism is that a flow AGGREGATE was reported as a fact before its constituent legs were resolved. **Rule**: treat any single-week structural conclusion drawn from an aggregate as provisional, and say so in the report, until the legs have been resolved.

### DEMAND-SIDE INSTRUMENTS (run #19, 2026-08-03) - closes run #18's top recommendation

Three standing metrics, all built this run:

1. **DEX turnover ratio** = sum(volume24h) / sum(totalValue) over `/mex/pairs`. Turns "depth held while trading left" into a measurement. Run #19: 2.14% vs 4.06% the prior week on -2.8% pool TVL. Independent of both price and the flow plumbing, which makes it the cleanest demand series the model has.
2. **Identifiable-bid composite** = Coinbase Routing wallet balance + Mega Whale erd18mv2z6r2 delta. Run #19: zero absorption for a second consecutive week.
3. **Withdrawal breadth** = distinct non-exchange addresses receiving >1,000 EGLD out of tracked exchange wallets. **Must be reported ex-pipeline**: 84% of this week's volume went to OTC desks, feeders and routers. Raw 34 addresses / 361,830 EGLD; ex-pipeline 20 addresses / 56,896 EGLD.


### NET THE OTC HUB OVER THE WAVE, NOT THE REPORTING WEEK (run #21, 2026-08-17)

Circularity does not respect week boundaries, so weekly netting counts legs whose mirrors sit in the adjacent window. Run #21 measured it directly:

| Frame | Gross out | Circular | Net one-way |
|---|---|---|---|
| Week Aug 3-10 (run #20) | 604,086 | 69% | 188,658 |
| Week Aug 10-17 (run #21) | 222,532 | **38%** | 138,265 |
| **Wave Aug 3-17, netted feed-to-drain** | **826,619** | **74%** | **210,922** |

Summing the two weekly nets gives 326,924 - a **55% overstatement** of the 210,922 the wave actually delivered. The mechanism is visible in one venue: UPbit fed 319,000 into the desks in the first week and took 130,000 back out in the second, so week 1 books UPbit as a -319,000 source and week 2 as a +116,000 receiver, while over the wave it is a -73,000 net source.

**Rules**:
1. Report the WAVE-window net (feed-to-drain) alongside the weekly figure. Treat every weekly net one-way number as an **upper bound**.
2. The 38%-circularity reading is the diagnostic tell: when a week's circularity drops far below the 63-80% band, a return leg has landed whose feed sat in a prior window.
3. Do not append a wave-window figure to the weekly baseline array (run #18's units rule) - it lives in `otc_net_one_way_measured_windows` keyed by window.

### THE STAKED-MINUS-DELEGATED RESIDUAL IS NOT A DIRECT-NODE MEASURE (run #21, 2026-08-17)

`economics.staked` minus the sum of `/providers` `locked` also contains **delegation unbonding in flight**. An `unDelegate` removes EGLD from a provider's `locked` immediately, but the EGLD stays inside the staking module for the 7-10 epoch unbonding period, so:

```
d(residual) = d(direct-node stake) + d(new unDelegations) - d(completed withdrawals)
```

Run #21: the residual flipped +282,713 and ONE wallet explained 229,865 of it - `unDelegate` of 149,585 from p2p_org_ (2026-08-15) and 80,279 from a second provider (2026-08-14), both confirmed still unbonding via `/accounts/{addr}/delegation`. Corrected, direct-node stake GREW +52,848.

This **withdraws the runs #18-#20 "direct-node unwind"** (~215K, described in run #20 as the largest unexplained structural flow tracked). A falling residual alongside rising delegation is equally consistent with earlier unbondings *completing*.

**Method**: `/accounts/{addr}/delegation` returns, per delegation contract, `userActiveStake`, `userUnBondable` and a `userUndelegatedList` of `{amount, seconds}`. Query it for the wallets behind any provider move above ~20K EGLD before attributing a residual to node operators. The protocol Staking SC cannot be used as a cross-check: `erd1qqqqqqqqqqqqqqqpqqqqqqqqqqqqqqqqqqqqqqqqqqqqqplllst77y4l` returns a valid `/accounts` response but **HTTP 400 on every transaction query** (with/without status, with/without direction filter, and on the global `/transactions?receiver=` form).

### A FEE CHANGE IS NOT EVIDENCE OF COMPETITION (run #21, 2026-08-17)

Run #20 read `egldstakingprovider` cutting 24% -> 15% as "the first competitive fee repricing in twenty runs". One week later the same provider set **serviceFee = 1.0 (100%)**, and `procryptostaking` - the incumbent named as the one that had *not* cut - did the same, both taking delegator APR to 0 while still running 50 nodes each. Owner wallets differ, so it is two unrelated operators.

**Rules**:
- A single parameter move by an incumbent under pressure is ambiguous between competing, winding down and squeezing. Wait for the direction to persist two weeks, or for stake to actually return, before assigning intent.
- `serviceFee: 1.0` with `apr: 0` is a REAL API state (verified on `/providers`, `/providers?identity=`, `/providers/{address}`), not an indexer artifact. Such providers fall outside every APR bucket, so report bucket coverage against total delegated (run #21: 5 providers, 251,266 EGLD, 2.3% of delegated stake, at 0% APR).
- A zero-yield signal moved **capital but not people**: egldstakingprovider lost 26% of its book and 13 of ~1,124 users. This is the strongest available confirmation of participation inertia.

### DECOMPOSE DELEGATION TVL AS SURVIVORS PLUS LEAVERS (run #21, 2026-08-17)

A provider whose `locked` goes to 0 drops out of the `locked>0` working set, so its whole balance silently becomes a validator-departure statistic instead of part of the TVL delta. Run #21 reconciles only with all three terms:

```
-212,841 (negative moves) + 99,353 (positive moves) - 122,947 (the leaver's full locked) = -236,435
```

### CHECK THE CHEAP THING BEFORE REPEATING AN EXPLANATION (run #21, 2026-08-17)

Runs #19 and #20 both attributed MEX outperforming EGLD to "stale pricing in illiquid pairs" without querying the pair. One field already present in the collected snapshot (`totalValue` on `/mex/pairs`) shows MEX/WEGLD is the **#2 deepest pool on xExchange** at $291,459 - 15.9% of all pool TVL - with 125 trades in 24h. The explanation is withdrawn.

**Rule**: an explanation repeated in a second run must be verified in that run, not restated. Three claims were withdrawn in run #21 and all three had the same shape: a quantity reported before the cheapest available check was run.

### TRACE THROUGH THE CALLERS WHEN A CONTRACT HAS NO OUTBOUND VALUE TXS (run #21, 2026-08-17)

The XOXNO LSD contract settles redemptions via smart-contract results, so `/accounts/{addr}/transactions?sender=` returns **zero** value transactions no matter the window. The working method is to enumerate the *callers* by function (`unDelegate`, `unDelegatePending`, `withdraw`, `withdrawPending`) and follow each caller's own outbound flows. Run #21: 8 wallets, onward flows of 80-600 EGLD each, 531 EGLD into native delegation contracts and ZERO to any labelled exchange - retail rotation, not an exit. The same technique resolved the delegation unwind.


### THE SCOREBOARD AND ERRATA ARE NOW REPORT FIELDS - MAINTAIN THEM EVERY RUN (run #21, 2026-08-17)

Two schema additions turn the model's self-correction from prose into structure. Both are **forward-only** and must be populated by every future run, or the dashboard panels silently degrade to their null states.

**1. `pre_committed_tests` (top-level array).** Every falsifiable claim registered with a numeric threshold. Each run must:
- RESOLVE the prior run's open tests: set `status: "resolved"`, `resolved_in_run`, `measured_value`, `resolution`, and an `outcome` of `as_predicted` / `against` / `inconclusive` / `withdrawn`.
- REGISTER this run's tests as `status: "open"` with `threshold` and `branches` (condition -> reading) filled in BEFORE the next run's data exists.

`inconclusive` is a real and useful outcome - run #21's wave-escalation test resolved that way, and the attempt to force it into a branch is what exposed the weekly-netting error. `withdrawn` means the test's premise died rather than the test resolving (both the fee-cut and direct-node tests ended there).

**Never reconstruct tests from older prose.** Runs <= #19 have no structured tests and must stay that way; a falsifiability ledger built on retrofitted data entry is worthless.

**2. `meta_learning.withdrawn_claims` (array).** Claims published in EARLIER runs that this run withdraws: `claim`, `asserted_in_runs`, `withdrawn_in_run`, `reason`, optional `replacement`. `dashboard/scripts/generate-manifest.ts` aggregates these across all reports into `public/errata.json`, which the dashboard uses to (a) warn on a superseded archived report and (b) show the correcting run its own withdrawals.

**3. Score the record, and keep the two numbers apart.** Each run appends its prediction record to `running_baselines`: `pre_committed_tests_resolved`, `pre_committed_test_hit_rate_pct`, `pre_committed_tests_open`. The hit rate is `as_predicted / resolved`. Report it two ways when they differ, because they measure different things - the rate over tests that actually RESOLVED is prediction quality; the rate including `withdrawn` premises also charges the model for publishing claims that did not survive deeper measurement. Run #21 baseline: 3 of 5 resolved tests fired as predicted, or 3 of 7 counting the two withdrawn premises (42.9%).

The dashboard aggregates the same figures at build time into `public/scoreboard.json` (per-run record plus a cross-run ledger, so an open test stays visible until it settles). A rate over fewer than ~12 resolved tests is a record being built, not a rate to trust, and the panel says so.

**Why this matters**: the archive is immutable. Before run #21 a reader opening run #19 saw the direct-node-unwind narrative asserted with full confidence, with nothing indicating it had been withdrawn. For a report whose distinguishing virtue is self-correction, an archive that silently re-asserts corrected claims is the one bug that undermines the project.

**Dashboard panels added run #21** (all read from report fields, no hardcoded data): `OtcPipeline` (gross vs net one-way per week with a bracket over the runs belonging to one wave - the bars inside the bracket sum to more than the bracket's own number, which IS the finding), `UnbondingCard` (one number, one countdown, one open question - the only forward-looking quantity tracked), `ErrataBanner`, `Scoreboard`. Validator invariants were extended in the same commit for `pre_committed_tests[]`, `meta_learning.withdrawn_claims[]`, `otc_pipeline.wave_window_netting` and `staking_intelligence.unbonding_in_flight`.



### THE PROVIDER JOIN KEY IS IDENTITY, NOT ADDRESS - AND THE MISMATCH FAILS SILENTLY (run #22, 2026-08-24)

`data/previous.json` stores `staking_providers[].provider` as the provider's **identity** (falling back to the contract address only when a provider has no identity). The live `/providers` response keys on `provider` = the **contract address**. Joining the two on `provider` therefore matches almost nothing.

Run #22's collector did exactly that. It reported **79 of 105 providers as having moved more than 20,000 EGLD**, found **zero** unDelegate callers, and wrote an empty unbonding pool. Nothing errored. The only reason it was caught is that 79 large movers is implausible on its face; the true count at a 5,000 EGLD threshold is **ten**.

**Rules**:
1. Join on `identity or provider`, both sides.
2. Assert a minimum match rate on every cross-snapshot join (>80% of the smaller set). A join that silently degrades to near-zero matches is indistinguishable from a quiet week.

### A DEREGISTERED PROVIDER DOES NOT LEAVE /providers (run #22, 2026-08-24)

When an operator calls `unStakeNodes`, the provider stays in the API with `numNodes` unchanged, `numUsers` unchanged, and `stake`/`topUp`/`locked` all zero with `apr: 0`. Run #22: p2p_org_ went from 67,500 stake + 2,083 topUp to zero while still listing **50 nodes and 1,244 delegators**.

Any "providers leaving" count built on set membership misses this entirely. **Detection signature: `locked == 0` with `numNodes > 0`**, confirmed by an `unStakeNodes` call on the contract's inbound transaction list (it appears there as a normal function alongside delegate/unDelegate/claimRewards).

**Consequences that must be netted out before narrating anything**:
- Its full prior `locked` drops out of delegation TVL in one step (87% of run #22's -80,367).
- Its `numUsers` drop out of the delegator count **without anyone undelegating**, because the working set is providers with `locked > 0`. Run #22: 1,244 of an apparent -1,311 "break" in a nine-week flat series. Report the count both ways.

### AN UNBONDING CAN COMPLETE AND STILL NOT MOVE - DESTINATION TESTS NEED A NO-ACTION BRANCH (run #22, 2026-08-24)

`/accounts/{addr}/delegation` reports a finished unbonding as `userUnBondable > 0` with a `userUndelegatedList` entry at `seconds: 0`. The EGLD is claimable but has **not left the contract**: it is absent from the wallet balance, absent from the provider's `locked`, and present inside `economics.staked`.

Run #21 registered a three-branch destination test on 229,865 EGLD (delegation contract / exchange / wallet). Run #22 found a **fourth state none of them covered** - the holder simply did not withdraw. The test could not resolve and was recorded `inconclusive`.

**Rule**: every destination test needs an explicit **no-action branch with a time bound** ("still unmoved after N weeks = an inactive holder, retire it as a live flow"). Without one, a counterparty doing nothing produces an unresolvable test rather than an answer.

### NARROWING RUN #21's WEEKLY-NETTING RULE - TEST THE WAVE, DO NOT ASSUME THE FRAME (run #22, 2026-08-24)

Run #21 measured a 55% overstatement on one wave and generalised it to "every weekly net one-way figure is an upper bound". Run #22 re-netted the **July episode** (Jul 6-27) feed-to-drain as one window:

| Frame | Net one-way | vs sum of weekly nets |
|---|---|---|
| July episode Jul 6-27, one window | **829,863** | 833,754 summed -> **0.47% apart** |
| August wave Aug 3-24, one window | **392,029** | 579,032 summed -> **47.7% overstatement** |

Weekly framing was **accurate** for July. The overstatement is a property of waves whose feed and drain legs sit in **different reporting weeks** - which the August wave does (UPbit fed 319,000 in one week and took 130,000 back in the next) and July's did not.

**Rules**:
1. Report the wave-window net alongside the weekly figure **when a straddle is detected**, not unconditionally.
2. The diagnostic tell is unchanged: a weekly circularity reading far outside the 63-80% band means a return leg landed whose feed sat in a prior window.
3. Do not generalise a measurement correction from a single instance. Run #21 did, and run #22 had to correct the correction.

### DO NOT PUBLISH A CORRECTED DIRECT-NODE FIGURE FROM A PARTIAL UNBONDING SUBTRACTION (run #22, 2026-08-24)

Run #21 subtracted ONE wallet's 229,865 EGLD from the staked-minus-delegated residual and published the remainder as "direct-node stake GREW +52,848". That subtraction is incomplete by construction - delegator unDelegations happen across the whole provider set every week. Run #22 measured **70,498 EGLD across the ten largest-moving providers alone**, plus 69,583 from p2p_org_'s node unstake, against a residual of 114,046.

**Rule**: when measured unbonding in flight meets or exceeds the residual, the correct statement is that **the residual carries no extractable direct-node signal** - not a smaller direct-node number. Publish `corrected_direct_node_egld: null`. Run #21's +52,848 is withdrawn on this basis.

### RECOVER NULL TOKEN PRICES FROM THE LIST ENDPOINTS BEFORE DERIVING THEM (run #22, 2026-08-24)

`/tokens/{id}` and `/tokens?sort=marketCap` can disagree about whether a price exists **for the same token in the same run**. Run #22: `/tokens/SWTAO-356a25` returned `price: null` through the main pass and all four isolated 2.5s retries (the run #14 pattern that previously forced a prior-price carry-forward), while the list endpoint carried a live $305.80 and a populated marketCap.

**Fallback order**, most-preferred first:
1. Cross-check the `/tokens?sort=...` list endpoints already in the snapshot. A measured value beats a derived one and costs one lookup.
2. Run #11 accumulator ratio (`swtao_price = wtao_price * prev_swtao/prev_wtao`).
3. Run #14 prior-price carry-forward, marked `_price_estimated`.

Write whatever is recovered back into the persisted snapshot so `audit_report.py` and the report stay self-consistent.

### WHEN TWO INSTRUMENTS FOR THE SAME QUANTITY DISAGREE, ADJUDICATE (run #22, 2026-08-24)

Run #22's two demand instruments inverted against each other: DEX turnover tripled to 10.83% of pool TVL/day while the identifiable bid read **exactly zero** (the Mega Whale absorber's balance unchanged to four decimal places, no transactions).

Reporting that as a contradiction is a non-answer. The adjudication: **turnover covers a whole venue and is price-independent; the identifiable bid is one wallet.** On this evidence the single-wallet proxy has stopped being informative about aggregate demand and should be repaired (discover absorbers dynamically from the desks' outbound terminals) or retired.

**Rule**: when two instruments for one quantity disagree, say which is better measured and why, in the same paragraph. Do not present both and leave the reader to choose.

### COMPUTE WHALE TIERS ON A COMMON-ADDRESS BASIS (run #22, 2026-08-24)

`previous.json` stores the top 60 accounts; the collector pulls the top 100. Bucketing both raw produced a phantom **+264,556 (+18.8%) mid-tier gain** that is entirely the extra 40 stored addresses. Restricting to the addresses present in BOTH snapshots (48 this run) gives +19,840 (+1.4%).

This is the run #18 "exclude newly tracked addresses from their first WoW delta" rule applied to the tier aggregates. It compounds with the run #14 boundary-crossing guard: check both before narrating a tier move.


### A REQUIRED FIELD THAT IS PRESENT-BUT-NULL IS AS FATAL AS A MISSING ONE (run #22, 2026-08-24)

Run #22 published `staking_intelligence.unbonding_in_flight.corrected_direct_node_egld: null`. That was the **correct editorial call** - the residual was fully absorbed by unbonding in flight, so no direct-node number could honestly be published. Both pre-publish gates exited 0. The deployed page was **blank**: `formatEgldBare(null)` calls `null.toLocaleString()`, and with no App-level error boundary the whole React tree unmounted. HTTP 200, no spinner, no message - the run #8 failure mode, reached by a different route.

The validator's dashboard-invariant check only verified that required fields were **present**, and only rejected nulls in a hand-listed set of STRING fields. Presence is not sufficient.

**Fixed in the same run**:
- `scripts/validate_report.py` now rejects ANY present-but-null required field, unless its full path is listed in a new `NULLABLE_REQUIRED` set.
- An entry may only be added to `NULLABLE_REQUIRED` **after** the corresponding component gains a null branch. The comment in the file says so; keep it that way.
- `UnbondingCard` renders "no signal extractable" for the null case and the TS type is `number | null`.

**The wider lesson, and the standing gap**: schema validation cannot prove a page renders. Twenty-two runs of it did not catch this. The publish gate should end with a headless load of the live URL that fails on any console error - a few seconds, and the only check that exercises what the reader actually sees.


### RUN A NEWLY INVENTED DETECTOR BACKWARDS OVER THE ARCHIVE, IN THE SAME RUN (run #23, 2026-08-31)

Run #22 invented the deregistration signature (`locked == 0` with `numNodes > 0`), applied it to one week, and published "the first operator deregistration in tracking". Applying that same signature to the stored snapshots - one loop over `data/collected/*.json` - shows it was wrong by two cases and ten runs:

| Provider | State | Discovered |
|---|---|---|
| ledgerbyfigment | 170,808 EGLD -> 0 between the 2026-06-08 and 2026-06-15 snapshots (run #13 window), 7 nodes and 3,961 delegators retained | run #23, retrospectively |
| stakedinc | zero-locked with 10 nodes and ~639 users across the ENTIRE stored archive | run #23, retrospectively |
| p2p_org_ | 69,583 -> 0 in the run #22 window; exit COMPLETED run #23 (removeNodes x11 + unBondNodes, numNodes 50 -> 0) | run #22 |

**Why both were invisible**: `previous.json` stored only providers with `locked > 0`. A provider that goes to zero drops out of the stored comparison set entirely and can never register as a WoW event. Fixed run #23 - the snapshot now stores the full `/providers` list (187 entries including zero-locked).

**Rules**:
1. Any claim of the form "first X in tracking" must be checked against the archive with the detector that found it, in the same run. The archive is where a detector's false-negative rate is measurable and the check is nearly free.
2. Widen the signature to `locked == 0 AND (numNodes > 0 OR numUsers > 0)` - a fully exited operator removes its nodes and stops matching run #22's version.
3. Store the full provider list, not a filtered subset. Any filter applied at snapshot time is a class of event the model can never see.

### PARTICIPATION INERTIA IS A MEASURED CONSTANT, NOT A WEEKLY OBSERVATION (run #23, 2026-08-31)

The deregistration backfill turned a one-week question into three natural experiments running at different durations, all with the same answer:

| Contract | Weeks at 0% APR | Delegators | Change |
|---|---|---|---|
| ledgerbyfigment | 11 | 3,961 -> 3,883 | -2.0% |
| stakedinc | whole archive (13+) | 639 -> 637 | -0.3% |
| p2p_org_ | 2 | 1,244 | 2 unDelegate calls in a week (0.16%) |

Against that, the two 100%-fee providers' BOOKS collapsed - egldstakingprovider -51.8% over three weeks, procryptostaking -20.5% over two - with user counts down 7.2% and 1.3%.

**Rule**: state it as a rate, not as a surprise. In this delegation market a total loss of yield removes roughly half a provider's EGLD in a month and roughly two percent of its people in a quarter. Capital responds to price signals; people do not. Note also that four wallets called `reDelegateRewards` on p2p_org_ - a contract with zero stake and zero APR - in the run #23 window, so the inertia is active rather than merely passive.

### THE PRE-FLIGHT ADDRESS VALIDATOR DOES NOT COVER COLLECTOR SOURCE (run #23, 2026-08-31)

`scripts/validate_addresses.py` checks `known-addresses.json` and `previous.json`. Run #23 hardcoded a Binance hot wallet with an invalid bech32 checksum directly in `collect_run23.py`. It returned HTTP 400, `paged_txs` broke on the error dict and returned `[]`, and the collector printed "0 outbound recipients >=10K" - which, taken at face value, would have resolved a pre-committed test on evidence that did not exist. The valid address is `erd1sdslvlxvfnnflzj42l8czrcngq3xjjzkjp3rgul4ttk6hntr4qdsv6sets`; the invalid variant ends `gdvvz2eqra76xc`.

**Rule**: extend the pre-flight to grep `erd1` literals out of `scripts/*.py` and validate those too. This is the third time in six runs an invalid address has produced a confident wrong answer rather than an error (runs #12, #18, #23).

### A PAGINATION HELPER MUST NOT RETURN [] ON AN ERROR (run #23, 2026-08-31)

`paged_txs` used `if not isinstance(batch, list) or not batch: break`, which treats an HTTP error dict identically to a genuinely empty page. Three separate findings were nulled this way in run #23 - the Binance hot-wallet scan (HTTP 400), the unbond wallet's info/delegation/outbound (HTTP 429) and the entire wave-window desk trace (transient). Every one produced "nothing happened" rather than a failure.

**Rules**:
1. Distinguish "no transactions" from "the query failed" and record the latter in the failure list.
2. Use exponential backoff on 429 (1s doubling to ~12s), not a fixed delay. Run #23's main pass at a fixed 0.22s drew 429s once the all-provider scan pushed it past roughly 800 requests; the followup pass with backoff hit zero errors.
3. A run that adds a large new scan should re-check its total request count against the rate limit, not just its per-request delay.

### SPECIFY A TEST'S THRESHOLD ON THE QUANTITY THAT CARRIES THE SIGNAL (run #23, 2026-08-31)

Run #22 registered: "the Binance.com hot wallet falling more than ~150,000 next week while the OTC feed continues = the two channels are one programme". The hot wallet's balance ROSE 159,709 - because custody refilled it with 500,000 faster than it distributed 135,003 into the desks. Applied literally the test would have resolved backwards.

**Rule**: a balance-delta threshold cannot detect a flow whose funding outruns its spending. Write flow tests on the flow (does X send to Y, and how much), which is directly measurable via the two-hop trace the model already runs.

### BRANCH CONDITIONS MUST PARTITION THE OUTCOME SPACE (run #23, 2026-08-31)

Run #22's compound-rate test offered "below 56%" and "above 59%". The reading was 57.51% and the test could not resolve. That is the second consecutive run in which a test failed on how it was WRITTEN rather than on what happened - run #22's unbond test lacked a no-action branch, this one lacks the middle of its range.

**Rule**: branches must cover every possible outcome with no gaps. Where a middle band is genuinely uninformative, say so explicitly as a third branch ("between X and Y = no conclusion, re-measure") rather than leaving it undefined.

### REPORT VENUE THROUGHPUT IN EGLD AS WELL AS USD (run #23, 2026-08-31)

Run #22 flagged that the DEX turnover spike was confounded with a +30% price move. One extra division settles it: in run #23 the USD turnover ratio held at 10.51% (above its 5% regime threshold) while EGLD-denominated volume FELL from 63,885 to 61,110 EGLD/day (-4.3%) and EGLD pool depth fell 1.4%. Both sides of the ratio scale with price, so the ratio is nearly price-invariant while its components are not - and the EGLD series is the one that answers a chain-native demand question.

**Rule**: record `volume_24h_egld` and `pool_tvl_egld` alongside the USD figures every run, and treat the EGLD series as primary for demand.

### THE DESKS' OUTBOUND TERMINALS CONTAIN NO ABSORBERS (run #23, 2026-08-31)

Run #22 proposed repairing the identifiable-bid instrument by discovering absorber wallets dynamically from the desks' outbound terminals instead of watching one Mega Whale. All 14 terminals were scanned for retention: **505,597 EGLD passed through and 8,545 (1.7%) stayed**. Every terminal is a zero-balance, high-nonce pass-through router.

**Conclusion**: there are no absorbers on the outbound side of this pipeline to discover - it delivers exclusively to venues through routers. The single-wallet instrument is RETIRED rather than repaired, and the demand read is carried by DEX turnover (in EGLD terms) plus ex-pipeline withdrawal breadth. A decisive negative is a better outcome than a plausible-looking replacement.

### THE PIPELINE CAN ACCUMULATE FASTER THAN IT DISTRIBUTES (run #23, 2026-08-31)

Every prior wave drained inventory while delivering. Run #23 did both at once: the desks pushed **272,396 EGLD one-way** to five venues (Binance.com, Bybit, Gate.io, Bitget - new - and Unknown Whale I) and still ended **+156,356 at a record 266,213**, 2.4x the prior record and more than the entire run #17 peak wave delivered (409,680 from a starting inventory of 335,430).

**Rule**: report desk INVENTORY (a stock) alongside gross throughput and net one-way (flows). The stock is what tells a reader whether a distribution wave is ahead of them or behind them, and no flow figure contains it. Added to `previous.json` as `otc_desk_inventory_series` and to the baselines as `otc_desk_inventory_egld`.

### BINANCE IS NOW A DESK FEEDER, NOT JUST THE PIPELINE'S DISTANT ORIGIN (run #23, 2026-08-31)

Run #10 traced the pipeline's ultimate origin to Binance through a source-funder chain. Run #23 shows direct participation: the staking custody sent 500,000 to the Binance.com hot wallet, which forwarded **135,003 EGLD** into the OTC desks - 73,421 through the feeder labelled in run #19, 30,554 through the run #20 feeder, 21,297 direct - and returned 303,242 to custody. Custody has fallen 497K over two weeks.

**Consequence**: the Binance-custody watch (open since run #9) and the OTC-pipeline watch (open since run #6) are ONE instrument. UPbit is no longer the sole net source. Track hot-wallet outbound above 10,000 EGLD against the desk inbound list every run.

### THE PUBLISH STEP DEPLOYS THE WORKING TREE, NOT THE COMMIT (run #23, 2026-08-31)

`cd dashboard && vercel --prod` uploads the local working directory. Every run before #23 assumed that was equivalent to deploying the pushed commit. It is not, and the difference is currently load-bearing:

| Deployed from | Renders |
|---|---|
| clean checkout of HEAD | eight original sections only - NO ErrataBanner, Scoreboard, OtcPipeline or UnbondingCard |
| local working tree | all of the above, plus an "ONCHAIN / CODE" tab bar whose `/code` route returns HTTP 404 |

The cause: committed `src/App.tsx` renders the eight sections directly and never imports `src/pages/HomePage.tsx`, which IS committed and DOES wire the four run #21 panels. Only an UNCOMMITTED `App.tsx` refactor references it, alongside untracked `PageTabs.tsx`, `CodePage.tsx`, `useRoute.tsx`, `useDigests.ts` and `useStats.ts` from another session.

**Rules**:
1. Before deploying, diff the dashboard working tree against HEAD. If it is dirty, say so in the run summary - the deployed site is then not reproducible from the repo.
2. Never "restore production to the committed state" without checking what the committed state actually renders. Run #23 did exactly that and removed four panels that had been live for two weeks; it had to redeploy the working tree to undo it.
3. The post-deploy render check must assert on PANEL PRESENCE, not just on the absence of console errors. A page missing four sections throws nothing.


### A 404 ON A HARDCODED IDENTIFIER IS A SPELLING FAILURE UNTIL PROVEN OTHERWISE (run #23, 2026-08-31, post-publication)

Run #23 published `/tokens/WTAO-3ec9c0: HTTP 404` in its failure list and concluded "the run #11 accumulator-ratio fallback for SWTAO is permanently unavailable". Re-querying after publication shows that is wrong twice over.

`WTAO-3ec9c0` does not exist and never did in the stored archive — it has returned HTTP 404 on **every run since #13**, eleven consecutive snapshots. One call to `/tokens?search=WTAO` returns the live token: **`WTAO-4f5363`**, WrappedTAO, $221.90, 1,177 holders.

**Consequences that were mis-attributed for eleven runs**:
- The run #11 accumulator fallback (`swtao_price = wtao_price * prev_swtao/prev_wtao`) needs a WTAO price. It has been unavailable the whole time.
- Run #14 recorded that the fallback "was ALSO unavailable because WTAO price was null too" and blamed the dataApi feed. Withdrawn: the price was never requested for a token that exists.

**Rules**:
1. Search the endpoint for the ticker before concluding a source is gone. One call.
2. A source that has failed EVERY run since it was added never worked — that is a bug in our code, not an outage. Only a source that used to succeed has actually broken.
3. Re-test the standing failure list each run. A failure that repeats weekly stops reading as news, which is precisely how this survived eleven runs of being carried forward as a known gap.

### SEPARATE RECOVERED SOURCES FROM MISSING ONES (run #23, 2026-08-31, post-publication)

Run #23's metadata listed four failed sources, three of which were transient failures of the main pass that the follow-up pass re-queried successfully. Those three were simultaneously present in `data_sources_ok` (as follow-up entries) and in `data_sources_failed` (as main-pass failures), so the dashboard header counted them and told the reader **"4 failed"** when exactly one thing was missing from the report.

`metadata.data_sources_recovered` now holds sources that failed on the main pass and succeeded on retry. The header reads **ok / retried / missing**. The audit trail is preserved — a retry is still recorded — without overstating the holes in the data.

**Rule**: a source is only "failed" if the report ships without its data. If a follow-up pass recovered it, it is recovered.


### DISCOVERING LIQUID-STAKING PROTOCOLS WE DO NOT TRACK YET (run #23, 2026-08-31)

Until now the tracked LSD set was whatever had been added by hand: Hatom and XOXNO, plus a labelled-but-unmeasured JewelSwap. There was no way to notice a new one. A protocol could reach hundreds of holders before anyone looked, and one had.

**The signature.** A liquid-staking protocol is a smart contract that (a) owns an ESDT and (b) has `userActiveStake > 0` on delegation contracts. It stakes EGLD for other people and hands them a transferable claim; nothing else on this chain has that shape.

**The approach that does NOT work.** Scanning delegation contracts for smart-contract senders calling `delegate` returns *nothing*. A contract-to-contract delegate call settles as a smart-contract result and never appears in `/accounts/{provider}/transactions`. Verified against the VoxEGLD contract: zero hits as a sender in the provider's `/transactions`, **50** in its `/transfers`. This is the run #19/#21 lesson (SC results are invisible to value-transfer scans) surfacing in a new place, and it cost a full scan of 35 providers to learn.

**The approach that works.** `/tokens/{identifier}` exposes `owner` directly, so the chain is token → owner → delegation, one hop:

1. Gather candidate tokens: `/tokens?search=EGLD|staked|stake` plus three pages each of `sort=marketCap|accounts|transactions`. The ranked lists catch anything with adoption; the name search catches a launch with neither market cap nor holders yet, which is precisely the case that would otherwise go unseen for months.
2. Reduce to distinct owners where `owner` starts with `erd1qqqq`. 333 tokens collapsed to 48 owners.
3. For each owner, `/accounts/{owner}/delegation`. Any `userActiveStake > 0` is a liquid-staking protocol.

About 60 calls total. `scripts/discover_liquid_staking.py`.

**First sweep — three real protocols were being missed**, and the largest was not the one that prompted the search:

| Protocol | Token | Staked EGLD | Holders | Status |
|---|---|---|---|---|
| Hatom Liquid Staking | SEGLD-3ad2d0 | 845,814 | — | tracked |
| XOXNO EGLD Liquid Staking | XEGLD-e413ed | 256,493 | — | tracked |
| **SALSA** (Staking Agency) | LEGLD-d74da9 | **6,451** | 382 | **was untracked** |
| JewelSwap Liquid Staking | JWLEGLD-023462 | 1,795 | — | labelled, never measured |
| **Dinovox VoxEGLD** | VOXEGLD-5872e5 | **1,757** | 78 | **was untracked** |
| **VestaX Finance** | VEGLD-2b9319 | **1,121** | 439 | **was untracked** |

Two further contracts matched at 1–2 EGLD with 2 holders each — abandoned test deploys, excluded by a 100 EGLD floor.

**Rules**:
1. Run the sweep every week. It is ~60 calls and it is the only mechanism that can surface a protocol nobody told us about.
2. Apply a 100 EGLD staked floor. Below that it is a test deploy, not a protocol.
3. Report emerging LSDs on the **supply** basis like the established ones (run #13 rule). Supply is the leading indicator, and SALSA had reached 5,080 LEGLD before it was measured once.
4. The same signature generalises: swap the delegation check for another balance-sheet test and it finds any contract issuing a receipt against a position.



### COMPARE ACROSS A SNAPSHOT-SCHEMA CHANGE ON A COMMON BASIS (run #24, 2026-09-07)

Run #23 fixed a real bug by storing the FULL `/providers` list in `previous.json` instead of the `locked > 0` subset. The next run's naive delegator comparison - current `locked > 0` total against the stored sum - printed **-28,141 delegators**, a 14% collapse that is entirely the schema change. The real number is **-73**.

Rule: when the shape of a stored snapshot changes, every WoW derived from it must be recomputed on the OLD basis, or the change itself becomes the finding. The assembler now filters `previous.json` to `locked > 0` explicitly and stores the full-list total separately as `prev_users_all_contracts`, so the two bases are never confused again.

### A DETECTION SIGNATURE NEEDS A RECENCY QUALIFIER (run #24, 2026-09-07)

Run #22 detected deregistration as `locked == 0 with numNodes > 0`; run #23 widened it to `locked == 0 AND (numNodes > 0 OR numUsers > 0)` because a fully exited operator has no nodes left. Applied to the full stored list, the widened signature matches **82 contracts carrying 28,032 delegator records** - and running it backwards over all 16 snapshots shows only **four** ever had `locked > 0` inside the archive. Exactly one of the 82 saw a single inbound transaction in the week.

Rule: a state predicate describes a state, not an event. Deregistration is an observed TRANSITION from `locked > 0` to zero in a stored snapshot. Everything else is archaeology - report it as cohort context, never as this week's news, and score the fourth-deregistration test on transitions only.

### NEVER SUBTRACT ONE WINDOW'S FLOW FROM ANOTHER'S (run #24, 2026-09-07)

The run #23 absorber scan set `received_from_desks = max(7-day, wave-window)` and `forwarded_out = 7-day only`, then reported `retained = received - forwarded`. In run #23 that happened to give the right conclusion; this week it produced **789,331 EGLD of apparent retention on terminals whose balances total 15,534**.

Rule: any derived quantity that mixes windows is wrong by construction, and a coincidentally-correct conclusion hides it. Retention is measured on the terminal's END-OF-WEEK BALANCE. Where two windows must appear in one figure, name the window in the field name.

### SPECIFY A ROUTING TEST ON WHAT A WALLET SENDS, NOT ON WHAT IT HOLDS (run #24, 2026-09-07)

Three runs asked whether Binance funds the OTC desks. Run #22 wrote the threshold on the hot wallet's BALANCE and could not resolve; run #23 re-specified it on the FLOW (hot -> desks or known feeders) and it resolved on the first attempt at **97,390 EGLD** against a 50,000 bar. The balance test would have read backwards this week: the hot complex fell while custody ROSE +372,434, and the feed ran anyway.

Rule: an intermediary's balance is a residual of two flows and can move either way while the flow under test is constant. Test the flow. The corollary fired too - the registered reading ("a standing programme means the custody drawdown is scheduled supply") was itself wrong, because custody refilled; report the branch that fired AND the part of its reading the data contradicts.

### A TRACKED CONTRACT READING ZERO WHILE ITS NEIGHBOURS DO NOT IS AN ADDRESS PROBLEM (run #24, 2026-09-07)

The JEXchange aggregator returned 0 transfers for four consecutive runs while the JEXchange fees contract reported thousands. Tracing the fees contract's INBOUND leg back to its callers (the run #21 rule) identified the live router in one query: **11,802 transfers in 7 days**, with four more routers behind it. Same failure mode as `WTAO-3ec9c0`, which 404'd for eleven runs.

Rule: when a tracked contract reads zero and a related contract does not, suspect the identifier before the protocol, and re-derive from whichever neighbour still reports. Both of this run's DeFi corrections came from this one habit.

### REJECTING A CANDIDATE REGIME SHIFT IS A RESULT (run #24, 2026-09-07)

Run #23 flagged record desk inventory as a CANDIDATE regime shift and declined to promote it, because the methodology requires a new level to hold two weeks. It fell 64% the following week. The rule prevented a one-week staging peak from being published as a structural change in the pipeline's operating scale.

Rule: keep the two-week promotion requirement, and report the rejection explicitly in `trend_indicators.regime_shifts` so the archive records that the test ran.

### SLICE A BUSY WALLET BY DAY, AND CHECK THE CAP LOG AGAINST THE RE-SCAN LIST (run #24, 2026-09-07, post-publication)

Two of the three sources run #24 first published as failures were not what they looked like.

**The Binance.com hot wallet was genuinely truncated** - it fills a 1,000-transaction budget in 4.4 of 7 days - and the fix is to page it one calendar day at a time, deduping by `txHash`, so each slice fits the budget. That took the hot-to-pipeline figure from 112,126 to **255,442 EGLD**, a 2.3x undercount on a number that resolves a pre-committed test. Rule: any address above roughly 200 transactions a day is queried in daily slices, not in one window.

**The 16 page-capped provider scans were not truncated at all.** They were the shallow first pass, and every one was re-paged at 30 pages in the same run - largest deep result 765 txs against a 1,500 cap. Rule: a page-cap log entry is not a data gap if a later pass superseded it. Reconcile the cap log against the re-scan list before publishing either.

And a third, smaller trap: **attribution shifts if the label set changes between assembly passes.** Re-running the assembler after `update_data` added 17 router labels moved 110,573 EGLD out of "unattributed" and into named feeders. Same data, better labels. Freeze the label set for a run, or re-run every stage after a known-addresses change - never mix stages across it.


### READ VENUE STATE FROM THE CONTRACT, NOT FROM API ABSENCE (run #25, 2026-09-14)

`/mex/economics` returned MEX at `price: 0`, and the MEX/WEGLD pair (last week the #2 deepest pool, $442,977) had vanished from `/mex/pairs`, with `/mex/pairs/MEX-455c57/WEGLD-bd4d79` returning 404. Read as an outage, that would have gone into the failure list. The pair contract `erd1qqqqqqqqqqqqqpgqa0fsfshnff4n76jhcye6k7uvd7qacsq42jpsp6shh2` still exists. Its own transaction list shows a `pause` call at 2026-09-13 16:43 UTC from the router owner `erd1ss6u80ruas2p...`, followed by 172 failed transactions (116 `removeLiquidity`). Reserves are 191B MEX + 141,281 WEGLD.

**Rules**:
1. When a tracked pair or contract disappears from an aggregate endpoint, query the contract directly: `/accounts/{addr}`, `/accounts/{addr}/tokens`, and `/accounts/{addr}/transactions/count?function=pause|resume|setState...`.
2. The xExchange API drops paused pairs and zeroes MEX price. Every MEX-dependent figure then needs a like-for-like base: remove the pair from the PRIOR pool TVL and volume, and price MEX from a third party (CoinGecko `maiar-dex`).
3. An H-token whose underlying has no on-chain price must be excluded from lending TVL. HMEX alone added +44pp to Hatom Lending in EGLD terms.

### PROVIDER IDENTITIES ARE MUTABLE - JOIN ON THE CONTRACT ADDRESS (run #25, 2026-09-14)

Run #22 moved the provider join to `identity or provider` to fix an address/identity mismatch. Run #25 hit the reverse failure: `cslabsio` renamed to `chainstatelabs`, and the identity-keyed join booked 177,587 EGLD as a leaver. The real move was +200. `kevinlallement` -> `dinovox` did the same at 8,804 EGLD. `previous.json` stores `address` on every provider row, and that address is the stable key. **Rule**: join on `address`, log identity changes as an event list, and treat any "left the active set" entry whose address is still present as a rename.

### PUT PIPELINE FLOWS IN MARKET SCALE (run #25, 2026-09-14) - closes run #24's top recommendation

CoinGecko `/coins/elrond-erd-2/tickers?depth=true` gives per-venue `cost_to_move_up_usd` / `cost_to_move_down_usd` (±2% depth) and `/market_chart?interval=daily` gives rolling 24h spot volume. The first reading reframed the report. Run #24's record 536,459 EGLD delivery was **2.1%** of that week's CEX spot volume, and run #25's 401,353 was **2.3%**. Weekly net delivery into Binance+Bybit (~$1.23M) was about 10x their combined ±2% bid depth ($125K), so delivery is worked into the book over days.

**Rules**:
1. Report net one-way delivery as a share of 7d spot volume every week, alongside the absolute figure.
2. Do not read a week's delivery against the week's price as if nothing else traded. The open question is whether a persistent, one-directional ~2% offer moves EGLD relative to BTC, and that is the registered test.
3. This is third-party data. Store it in the snapshot (`cg_tickers`, `cg_market_chart`) so the series is reproducible.

### THE BILATERAL INVERSE RULE IS PARTLY MECHANICAL - READ IT ON THE HEGLD LEG (run #25, 2026-09-14)

Hatom Lending TVL is summed across dollar, BTC, ETH and EGLD markets and then divided by the EGLD price. When EGLD falls, the non-EGLD collateral rises in EGLD terms with no depositor doing anything. Run #25 had the "correct" inverse sign (ex-HMEX +8.35% on a -7.59% week) while EGLD depositors actually withdrew: HEGLD supply -5.45%, and the EGLD money-market contract lost 89,886 EGLD. **Rule**: the behavioural test of the rule is HEGLD supply (EGLD-native deposits). Report the aggregate ratio as context only.

### CONCURRENT SCRIPTS SHARE ONE RATE LIMIT; DISCOVERY MUST SEED FROM LAST WEEK (run #25, 2026-09-14)

Running `delegator_behavior.py` alongside the collector produced HTTP 429 on the OTC Distribution Wallet's wave scan (inbound 0, outbound cut at 400). `paged_txs` logged these as errors, so `followup_run25.py` could recover them. It also cut the reward sample to 4 of 8 providers with nothing in its output to say so, and that sample produced a false 46.79% compound rate. Separately, `discover_liquid_staking.py` failed to surface SALSA (6,420 EGLD) and VestaX (1,121) even though both still stake, because its candidate-token pages vary week to week.

**Rules**: run API-heavy scripts sequentially; check `providers_sampled` before using the compound rate; seed the LSD sweep from `previous.json` `lsd_protocol_seeds`.


### PLOT THE TIMESTAMPS BEFORE NARRATING A SEQUENCE (run #25, 2026-09-14)

The first draft of run #25 said xExchange paused the MEX/WEGLD pool and MEX "went up sevenfold the next day". That ordering came from CoinGecko DAILY closes (Sep 13: 4.08e-07, Sep 14: 3.05e-06). Drawing the hourly series against the pause timestamp for the dashboard showed the reverse: MEX was 1.7x by 15:00 UTC and about 4x by 16:00, and the pause landed at 16:43, inside the move. A daily close stamped at 00:00 cannot tell you whether a move came before or after an event at 16:43 on the previous day.

**Rule**: before writing "X happened, then Y", put both on a time axis at a resolution finer than the gap between them. For event-versus-price claims that means hourly data at minimum.


### A PROTOCOL'S STATEMENT IS A POINTER, THE CHAIN IS THE RECORD (run #25, 2026-09-14)

The MEX/WEGLD pause was first published with "the reason is not visible onchain". Hatom's statement the next evening (x.com/HatomProtocol/status/2099605029715906573) named it a MEX money market incident: funds safe, contained, recovery plan to unwind without user losses or bad debt, the MEX market and the MEX/EGLD, MEX/USH and MEX/USDC pools paused until about Wednesday. It gave no mechanism.

Tracing the callers of Hatom's MEX market (`scripts/enrich_run25_hatom_incident.py`) found it. One wallet spent 85,200 EGLD buying 220B MEX through xExchange's compose-tasks contract, posted 322B MEX (8% of circulating supply) as collateral, and borrowed 73,600 EGLD in 11 draws from 15:23 to 16:37 UTC. xExchange paused MEX/WEGLD at 16:43, then MEX/USH at 19:06 and MEX/USDC at 19:09. A second wallet borrowed 552 EGLD the same way, and a liquidation bot repaid MEX debt 15 times as MEX shorts went underwater.

**Rules**:
1. When a pool or market pauses, pull the protocol's public statement for the framing, then reconstruct the flows from the contract's callers. Report what each source supports, and keep the cause attributed to the protocol until its incident report is out.
2. A pool admin's pause list is enumerable: query `function=pause` on the router owner. One pause is rarely the only one.
3. Recheck earlier contract-balance attributions against the incident. The Hatom EGLD money market's -89,886 EGLD was first read as depositors leaving; 74,152 of it was incident borrowing.


### CHECK CHAIN LIVENESS BEFORE ANYTHING ELSE (run #26, 2026-09-21)

MultiversX stopped producing blocks at 2026-09-19 07:37-07:41 UTC (shard 0 07:37:49, metachain 07:41:12) after a VM-level exploit. The run #26 collector ran 55 hours later and the API answered every call normally: /economics, /accounts, /providers and /stats all returned plausible data. Nothing said the chain had stopped. It was found only because /stats `blocks` did not change between two calls an hour apart, and `/blocks?size=1&shard=N` then showed the last block's timestamp.

**Consequences if missed**: every "7-day" window silently becomes 5.3 days; every 24h aggregate (/mex/pairs volume24h, /transfers/count after now-24h) reads zero and looks like a collapse; and the week's price move is compared against flows that stopped two days earlier.

**Rules**:
1. Read the latest block timestamp per shard at collector start. If any shard is more than an hour behind, record the halt time and end every flow window there.
2. A metric whose window contains no blocks is NOT EVALUABLE. Report it as such, and do not append it to a baseline (a zero would poison the z-score for eight weeks).
3. Post-halt market readings (CoinGecko order book, spot volume) are taken while exchange deposits and withdrawals are closed. Keep them as a flagged side-reading, not as the next point of the series.

### CHECK ACCOUNT BALANCES AGAINST TOTAL SUPPLY (run #26, 2026-09-21)

After the exploit, `/accounts?sort=balance` listed a wallet holding 41,307,412 EGLD and its contract 25,559,887, more than the 30,816,932 total supply that /economics still reported. The derived stage printed an exchange net flow of +4,913,831 EGLD, ten times the largest week in tracking. 4,859,875 of it was minted EGLD deposited at Binance.com, KuCoin and MEXC in three minutes.

**Rules**:
1. Any account above total supply, or a NEW top account above 5% of supply, is invalid state until explained. `audit_report.py` check 9 now errors on it unless the report documents the incident (`whale_intelligence.chain_halt_incident`).
2. Net incident balances out of every balance-derived metric: exclude the attacker's addresses from the top-account set, subtract what the fan-out delivered from each receiving wallet, and publish the raw figure alongside. Store the NET balances in previous.json, so a recovery that reverses the invalid state does not register next week as a phantom outflow.
3. Trace the fan-out one hop past the fresh wallets before writing. That single pass quantified exactly how much reached each venue.

### AN ATTACKER'S CASH-OUT ROUTE LABELS EXCHANGE WALLETS (run #26, 2026-09-21)

The exploit wallet sent minted EGLD through 12 fresh one-hop wallets to Binance.com, KuCoin, MEXC, an unlabelled high-nonce wallet (erd1a6lte0...u48u4l) and Unknown Whale I. Someone cashing out sends to exchange deposit infrastructure. Unknown Whale I had been treated since run #19 as an OTC operator's inventory, on both legs of the desks; this is strong evidence it is an exchange hot wallet. The claim is withdrawn and registered as a test (>500 distinct inbound senders in 7 days = exchange).

**Rule**: a wallet on the far side of a known cash-out path is a deposit address until shown otherwise. Treat long-standing "operator" labels that rest on flow shape alone as provisional.

### A PAUSED POOL CAN STILL TRADE FOR WHITELISTED CALLERS - READ ITS /transfers (run #26, 2026-09-21)

Run #25 read the MEX/WEGLD pause from the pair's transactions. Its /transactions list for the pause window then showed only the admin's whitelist calls. The pair's `/transfers` showed 89 swaps on Sep 15 19:15-21:11 from a contract Hatom's deployer had created that afternoon. It redeemed 13.04T HMEX of seized collateral for 270B MEX and sold 222B of it into the paused pool for 75,792 WEGLD, while every other caller's swap or withdrawal failed. The router owner had added each MEX pool to its pause whitelist at 15:56. Hatom's EGLD money market went 28,418 -> 112,295 EGLD.

**Rule**: when a contract is paused, enumerate `addToPauseWhitelist`-type calls on the admin and read the contract's /transfers (smart-contract results), not only its /transactions. The privileged exit is the part a protocol's statement is least likely to mention.

### DECODE WITHDRAW AMOUNTS FROM SMART-CONTRACT RESULTS (run #26, 2026-09-21) - closes run #25 rec #5

`withdraw` on a delegation contract carries no amount argument. `/transactions/{hash}?withScResults=true` returns the EGLD sent back to the caller in `results` (receiver == caller). 377 calls decoded in about 90 seconds: 108,941 EGLD returned in the 5.3 pre-halt days, against 84,169 EGLD of new unDelegations. Report both every run. The unbonding queue's net direction is the difference, and before this run it was inferred from call counts.

### ADDRESS POISONING OF PIPELINE ROUTERS (run #26, 2026-09-21)

Two wallets whose first and last characters match the OTC desks (erd1z7wy...ppm63r vs the OTC Distribution Wallet erd1z7fn...nm63r; erd1v6k4...ryxnk5 vs the UPbit OTC Desk erd1v6x9...hcxnk5) sent 369 dust transfers of 0.0001 EGLD to 33 pipeline routers each in 30 days. They show up in hub traces as "UNRESOLVED" terminals at dust amounts. `attribute()` weights terminals by value, so they do not move venue attribution. Watch them for any inbound above dust, which would mean a router operator was fooled.

### A CLOSED RAIL READS AS A PERFECT ZERO - COUNT ACTIVITY SINCE THE EVENT (run #27, 2026-09-28)

After the restart every tracked exchange balance matched the stored figure to the EGLD. A flow table presents that as a flat week. Counting EGLD sends and receives since restart 2 (`/accounts/{addr}/transactions/count?sender=|receiver=&after=RESTART`) found one send across 20 wallets, a re-executed Sep 19 transfer; the only other inbound items were token-spam ESDT airdrops. The rails were closed, not balanced.

**Rules**:
1. After any network event (halt, restart, exchange notice), count per-venue EGLD sends and receives since the event before narrating an exchange aggregate.
2. Readings taken with rails closed (exchange flow, OTC throughput, order book, CEX volume, withdrawal breadth) are CLOSED-BOOK: record them under a `closed_book_readings_runN` key and do NOT append them to the baselines. A zero from a suspended market would poison the z-score for eight weeks, the same failure as a zero from a halted chain (run #26).
3. Price and premium readings from a closed book describe the venue that cannot receive supply (Upbit at +32% on 77% of volume this week), not supply and demand at open rails.

### THE HUB-TRACE VENUE RESOLVER DRIFTS WITH LABEL TEXT (run #27, 2026-09-28)

Re-netting wave #4 on transactions identical to last week's gave 618,762 EGLD one-way against run #26's 467,107. The difference was 152K of circularity lost because `venue_of()` treats any label containing "Whale" as a venue, and router labels added in runs #24-#25 ("OTC Desk->Unknown Whale I (active) Router") became pseudo-venues of their own.

**Rules**: a closed wave keeps the figure netted with the label set frozen at the time (run #24 rule). Fix the resolver to use `category == exchange` plus an explicit venue map rather than label substrings, and re-derive any historical window only after the fix, with the label set recorded.

### A ROLLBACK RECOVERY: WHAT THE CHAIN AND THE INDEX SHOW (run #27, 2026-09-28)

The Sep 19 exploit was reversed by rolling every shard back to 06:37:45 and replaying most of the rolled-back hour after restart 2. Balances reflect the rollback exactly: the stored net-of-incident balances matched to the EGLD. The API index, however, still serves the orphaned transactions as `success` in account histories. **Rule**: any tx-scan window that covers a rollback point must be cross-checked against balances (or block hashes) before it is read as flow, and net-of-incident balances should always be the stored basis during an incident. That choice is what kept this week's exchange flow from showing a -4.9M phantom outflow.

### SHORT LIVE WINDOWS: RECORD, DO NOT EXTRAPOLATE INTO A WEEKLY SERIES (run #27, 2026-09-28)

62,093 EGLD was unDelegated in 3.71 live days (~117K/week pace). The figure is stored under `unbonding_short_window_readings` and not appended to the weekly baseline. The question it raises (an exit wave or a burst) is registered as a test on the next full live window. Extrapolating a pace into a resolution would have let a restart burst decide a test on a staked ratio that was frozen for five of seven days.


### RAIL STATE IS VALUE-BEARING ONLY (run #28, 2026-10-05)

Account transaction counts include ESDT spam airdrops: after the restart Binance.com's hot wallet showed 33 receives and Gate.io 17, most of them airdrops. `scripts/rails_run28.py` pages every tracked exchange wallet since restart 2 and keeps only transactions with value > 0 EGLD, recording count, EGLD, distinct counterparties and the first EGLD deposit/withdrawal timestamp per wallet. A venue is `open` (both legs), `deposit_only`, `withdrawal_only` or `closed`. MEXC's and KuCoin's only post-restart transactions were the Sep 24 15:41 replays of Sep 19 transfers and are excluded. EXCLUDE EXCHANGE-INTERNAL FLOWS TOO: Crypto.com's hot wallet sends a daily 02:00 UTC sweep to its own staking wallet (erd1uskf6..., delegates to Figment) and receives 0-value 02:00 bot pings; both ran before the halt. Counting them dated Crypto.com's reopening to Sep 29; the first customer-like flows were Oct 2. Check a counterparty's pre-event history before reading a flow as a reopening. Internal wallets are listed in INTERNAL in rails_run28.py and labelled category exchange_ops.

### A REOPENING WEEK PRINTS AN INFLOW (run #28, 2026-10-05)

Venues reopen deposits before withdrawals (Binance.com: deposits from Sep 29, zero native sends; Upbit says it will reopen withdrawals first). A partial-rail week therefore shows a net exchange inflow that says nothing about demand to sell. Partial-rail exchange flow, OTC throughput, order book and CEX volume are recorded (`partial_rail_readings_runN` in baselines) and NOT appended until Binance and UPbit move EGLD both ways.

### READ A ROUTER'S INBOUND BEFORE CALLING A DELIVERY NEW (run #28, 2026-10-05)

At Gate.io's reopening five 'OTC Desk->Gate.io' routers delivered 12,184 EGLD at the 23:00 sweep. Their inbound showed desk tranches of Sep 18-19 (before the rollback point), held 16 days by the closed venue. That EGLD was already counted as delivered in wave #4 (desk -> Gate router resolves to Gate.io), so it is a stranded tail, not a restart and not additional delivery.

### TRACE EXITS PAST THE DEX: THE BRIDGE UNWRAP CARRIES THE PRICE (run #28, 2026-10-05)

With CEX rails closed, the largest post-restart unDelegator withdrew each leg as it matured, sold 26,678 EGLD through the XOXNO aggregator (`xo`) and xExchange `composeTasks`, and sent the USDC to the xBridge Tokens Wrapper (`erd1qqqqqqqqqqqqqpgq305jfaqrdxpzjgf9y5gvzh60mergh866yfkqzqjv2h`) via `unwrapTokenCreateTransaction`. The transaction `action.arguments.transfers[0]` gives the USDC amount; `functionArgs[2]` is the Ethereum destination. USDC out / EGLD in gives the realised exit price ($4.17 vs $4.60 CEX, ~9% discount). That one exit was 66% of the week's USDC supply burn: stablecoin burns can be exit flow, not only redemption.

### A FLAT GLOBAL RATE BUDGET IS NOT ENOUGH (run #28, 2026-10-05)

A shared 4 req/s token bucket across all collector calls cut HTTP 429s only from 47 to ~40; they cluster in the paged provider scan. The API limit is burstier than a flat rate. Give the provider scan its own ~0.5 s spacing; keep the follow-up re-page as the repair path. The reward sampler hit 429 on 2 of 8 providers on the first attempt; re-run it rather than publish a partial sample (run #25 rule).

### NET AN EXCHANGE'S OWN TREASURY MOVES BEFORE READING CUSTOMER FLOW (run #30, 2026-10-12)

Binance.com's raw Oct 12 withdrawals were 187,532 EGLD; 161,137 of that was one send from the hot wallet to Binance Staking custody. Read raw, the day looks like a 145K withdrawal surge; netted, customers deposited more than they withdrew. Rule: before any customer-flow or deposit-persistence claim, subtract the venue's sends to its own custody, staking and de-staking wallets (category `exchange` or `exchange_router` with the same parent). Report both the raw and the netted figure.

### EXIT-ROUTE SCAN, COLLECTOR SIDE (run #30, 2026-10-12)

`trace_run30.py` section 5 scans every provider `withdraw` call above 3,000 EGLD (from the follow-up decode, `withdraw_legs_decoded_all`) and classifies the next value-bearing hop: cex / bridge / re-delegate / dex-defi / held (balance >= 80% of the withdrawal) / internal (sender is exchange-operated). Zero-value `withdraw`, `claimRewards`, `unDelegate` and `reDelegateRewards` calls are the exit call itself and must be excluded from next-hop lists: the first version counted them as re-delegation.

### A CEX-INTERMEDIATED WHALE-TO-WHALE TRANSFER IS NOT A BID (run #30, 2026-10-12)

When Coinbase reopened (Oct 10 22:26), Unknown Whale B deposited 122,054 EGLD at 22:32 and Coinbase's routing wallet paid 120,172 to the Mega Whale at 22:35-22:55; Whale B then received 55,036 back over two days. The same two wallets did this in April. A matched deposit and withdrawal through the same custody path within minutes is a bilateral transfer, recorded separately from demand instruments.

### RUN LONG PASSES UNBUFFERED (run #30, 2026-10-12)

A collector launched with buffered stdout produces an empty log until exit, so a stalled run (here ~5 hours at 3 seconds of CPU, likely host sleep) looks the same as a slow one. Launch with `python3 -u` and watch the log lines; if the log stops advancing for more than a few minutes, check the process CPU time and restart.

### DE-DUPLICATE RAIL WINDOWS AGAINST THE PREVIOUS RAIL PASS (run #31, 2026-10-15)

The rail pass (rails_runNN.py) counts every transaction with ts >= window start and has no upper bound, and it runs after the collector. Run #30's collector ended at 14:48 UTC Oct 12 but its rail pass read flows up to ~15:05, including a 15,179 EGLD Gate.io -> Binance.com arbitrage deposit at 15:00. Starting run #31's rails at the collector's 14:48 would have counted that deposit twice. The rail pass now stores `_period.rail_window_start_ts`; start the next run's rails after the previous run's rail pass (check the max timestamp the previous rails/traces read, or the snapshot file's write time). Balance-based exchange deltas still run collector-to-collector and are not affected; say so when the two disagree.

### CONFIRM PENDING UNBONDS FROM /delegation (run #31, 2026-10-15)

`/accounts/{addr}/delegation` returns `userUndelegatedList` entries with `amount` and `seconds` remaining. That confirms an exchange's or whale's unbond is still pending and gives its maturity to the minute (Binance's 320,002: 543,959 s at collection -> ~2026-10-21 16:14 UTC) without a transaction scan. Use it before tracing any announced unbond.

### QUOTE EXCHANGE NET FLOW RAW AND EX CROSS-VENUE WALLETS (run #31, 2026-10-15)

With five venues open, three wallets (erd1d2anjjha, erd13sytuz92, erd1reh7sy2c) cycle EGLD between Binance.com, Bybit, Coinbase and Gate.io and keep no balance. One of them emptied 20,542 EGLD into Gate.io this window, turning Gate.io's -18,172 into +2,370. They are labelled `subcategory: arbitrage` in known-addresses; trace them by counterparty each run and quote venue flow both ways.

### RUN A FIXED 7-DAY RAIL PASS NEXT TO AN OFF-CADENCE WINDOW (run #32, 2026-10-19)

When the schedule fires off the Monday cadence, a weekly pre-committed test cannot be read from the point-in-time window. rails_runNN.py now records, per tracked exchange wallet, `egld_7d`, `egld_txs_7d`, `distinct_counterparties_7d` and `by_cp_7d` (top 15 counterparties) from a fixed 7-day start (after the earlier run's rail pass), alongside the window figures. The report carries the totals under `whale_intelligence.exchange_flows.rail_status.rail_7d`. Store the rail pass's own end time in `_period.rail_window_end_ts` (run #32 did, from the rails log write time) so the next window starts exactly there; run #31 did not, and run #32 had to start at run #31's commit time.

### NET CROSS-VENUE WALLETS ON THE RAILS, NOT JUST ON BALANCES (run #32, 2026-10-19)

On the rails, remove known cross-venue wallets as counterparties: net ex cross-venue = net - (their deposits) + (their withdrawals). When they keep nothing inside the window (in = out) the total is unchanged and only entity figures move; when they deposit inventory withdrawn before the window (run #32: erd1d2anjjha's +20,152 on Oct 12) it is removed from the total. Quote raw, ex cross-venue, and the balance-basis equivalent, and say which one a test resolves on. Compare per-day pace on the same basis across runs: run #32's draft claimed inflow fell to a third of run #31's on raw figures, while ex cross-venue the pace was unchanged.

### ATTRIBUTE STABLECOIN SUPPLY CHANGES TO BRIDGE FLOWS BY CHAIN (run #32, 2026-10-19)

`/transfers?token=USDC-c76f1f&receiver=<xBridge Tokens Wrapper>&after=...` lists bridge-outs (function unwrapTokenCreateTransaction); `functionArgs[0]` is the hex of the destination-chain token (BSCUSDC-887875, ETHUSDC-220753). `sender=<wrapper>` lists bridge-ins. Wrap minus unwrap matched the USDC supply change to within ~350 USDC in run #32. The Ethereum Safe shows 0 USDC transfers because the wrapper converts first; query the wrapper, not the Safe. For the top unwrappers, check EGLD swap calls and exchange inflows in the prior 7 days before calling it "EGLD sold for dollars".

### READ STORED RECORDS, NOT CONSOLE SUMMARIES KEYED BY LABEL (run #32, 2026-10-19)

The collector's `[reopen]` console line is a dict keyed by label; three wallets labelled "Binance.com" collapse to one and printed 0/0 while the stored `exchange_reopen` record held 194 sends / 252 receives. Never draw a conclusion from a label-keyed console summary.

### RESOLVE A PRE-COMMITTED WINDOW ON A FIXED [START, END), NOT ON THE RUN CADENCE (run #34, 2026-10-26)
The rails pass now stores per-wallet counts and per-counterparty totals for a fixed window (`rail_ov_start_ts` / `rail_ov_end_ts`) next to the rail window and the trailing 7 days. Read the test's price leg (EGLD vs BTC) from the CoinGecko hourly series at the same two endpoints, not from report-to-report prices. overhang-absorbed resolved exactly on Oct 19 14:40 -> Oct 26 14:40 although the run fired 4.4 days after the last one.

### A FIX TO previous.json MUST COVER EVERY FIELD THE NEXT RUN READS (run #34, 2026-10-26)
Run #33 stored Binance custody's post-receipt balance in `exchange_balances`, but the derived exchange flow reads `top_accounts`, which still held the pre-receipt balance, so +320,000 reappeared at 'Binance'. When an internal transfer lands between the balance read and the snapshot write, either patch `top_accounts` too, or net the named transfer out in the next run (publish raw and ex-internal both).

### FOLLOW AN EXITER'S LEGS FOR THE WHOLE WINDOW, NOT SIX HOPS (run #34, 2026-10-26)
The exit-route scan classed the ninjastaking exiter 'split/unresolved' because its first six legs were swaps and Hatom calls. The full window showed 56% re-delegated to the same provider (rotation) and the rest swapped into stablecoins supplied on Hatom with EGLD borrowed against them: an on-chain short. Before resolving a destination test, pull every outbound leg from withdraw to trace, and check `/accounts/{addr}/delegation` for new active stake.

### A CLOSED VENUE CAN SET THE MARGINAL PRICE (run #34, 2026-10-26)
With Upbit's EGLD wallet idle, Upbit still carried 90% of global 24h volume at a 20.6% premium. Exchange deposit tracking cannot see that market, and the out-of-Korea book was thin enough that EGLD fell 10.9% while tracked exchanges lost EGLD on net. Report venue volume share and premium every run while a major venue is closed on chain; do not read a net exchange outflow as 'no selling'.

<!-- run37:begin -->
### A REOPENED RAIL CAN SIT ON A WALLET NOBODY TRACKS - FOLLOW CUSTODY'S OUTBOUND (run #37, 2026-11-16)

Run #36 read Binance's zero flow correctly as a dark rail. Run #37's tracked Binance wallets read zero customer flow again, yet the rail had been live for a week on a new hot wallet (erd1ts0g6r0h, first transaction Nov 9 18:29 UTC): 1,592 withdrawals (204,493 EGLD) and 396 deposit sweeps (174,725 EGLD). It was found only because the custody wallet and a tagged Binance.com wallet sent it 100,300 EGLD. Rule: when every tracked wallet of an exchange is silent, list the outbound of its custody and cold wallets and profile each unknown receiver (transaction count, distinct receivers, external senders) before reporting the rail as dark. A receiver funded by the exchange with hundreds of small fan-out transfers is the new hot wallet. The explorer tag lags (none after a week); do not wait for it.

### NET AN EXCHANGE'S OWN WALLET MOVES AT ENTITY LEVEL, IN BOTH DIRECTIONS (run #37, 2026-11-16)

On Nov 12 Binance Staking custody sent 2,264,611 EGLD to Binance.com wallet erd1ylwusw (custody now exactly 2,000,000). Per wallet that prints -2.28M and +2.25M; the entity figure is -29,768, which equals customer net flow at the hot wallet. Run #30's rule covered hot -> custody; this is custody -> exchange wallet, and the assembler now treats any transfer between two Binance-labelled wallets as internal. The move is still a finding (7.3% of supply relabelled from staking reserve to exchange inventory), but it is not a flow.

### A VENUE'S NET INFLOW CAN BE ANOTHER VENUE'S WITHDRAWALS (run #37, 2026-11-16)

Tracked exchanges gained 36,358 EGLD, the first net inflow in three windows. 76,720 EGLD of the Bybit and Coinbase gain came from Binance's new hot wallet within one hop (via erd1tx933j8r and two routers). Before reading aggregate net flow as supply arriving, trace the top depositors of each gaining venue one hop back; relocation between venues nets to zero for the market.

### LABEL-PREFIX ROLL-UPS NEED A CATEGORY CHECK (run #37, 2026-11-16)

The venue balance roll-up matches labels by prefix. Run #36 added the watch entry 'KuCoin round-trip whale ...', and in run #37 its 168,358 EGLD was summed into KuCoin's book (+173K phantom inflow, caught in the stage-1 digest). Roll-ups now skip that wallet; any new watch label that begins with a venue name must not be an exchange-category entry.

### THE >5% NEW-ACCOUNT AUDIT RULE HAS A CONSERVATION BRANCH (run #37, 2026-11-16)

audit_report.py check 9 (run #26) fails any new top account above 5% of supply. erd1ylwusw tripped it. The rule now accepts a new account when at least 95% of its balance arrived inside the window from wallets that were already top accounts last week (read from the snapshot's own transactions), and reports it as a warning. A minted balance, the case the rule exists for, still fails.

### JOIN HATOM BORROWS TO THE BORROWER'S NEXT 30 MINUTES (run #37, 2026-11-16) - closes a recommendation carried three runs

trace_run37.py section 22: every borrow call on the EGLD money market is joined to the same wallet's next transactions and classed loop (swap or stake, then supply), swap only, re-supply, stake only, or none. Run #37: 51 borrows by 12 wallets; 15 loops by 3 wallets, 15 swap only, 5 re-supply, 3 stake, 13 none. Amounts are not decoded yet (they sit in smart-contract results). Rail liveness (section 19) and the OTC vault's daily legs (section 21) are part of the same pass.
<!-- run37:end -->

<!-- run38:begin -->
### A FEED PRICE CAN BE A POOL PRICE - CHECK IT AGAINST AN EXTERNAL REFERENCE (run #38, 2026-11-23)

On Nov 23 /tokens returned null price for SWTAO-356a25, HUSDC-d80042 and HWTAO-2e9136, and /tokens/WTAO-4f5363 reported TAO at $462 while CoinGecko had $192. Applying the run #11 ratio fallback with the API's WTAO price would have printed Hatom Liquid Staking +25.8% in a -10% week. Rule: the ratio fallback's base price comes from CoinGecko for any asset with a CoinGecko listing; a chain price more than 2x the external reference is rejected and logged in dataapi_refetch_log. HUSDC uses USDC (about $1) as its base.

### SIZE BORROWS FROM THE CALL'S RESULTS (run #38, 2026-11-23) - closes run #37 rec #4

trace_run38.py section 22 now fetches /transactions/{hash} for every borrow and sums the smart-contract results paid to the borrower. Run #38: 94 borrows by 15 wallets took 52,499 EGLD; 70 loops (45,645 EGLD) by 4 wallets. Repayments are not sized yet; until they are, net leverage change is read from the money market's idle EGLD (55,973 -> 15,477).

### A BACKLOG TEST NEEDS A DAILY VIEW (run #38, 2026-11-23)

binance-backlog-fades resolved against: withdrawals held at ~205K and net outflow rose to 104,559. Inside the window the hot wallet paid nothing on Nov 18-19 (with ~52K on hand) and 114,410 on Nov 20 after a 50,000 reserve top-up. A weekly total cannot separate a queue from a standing exit; read per-day withdrawals next to reserve top-ups before interpreting any exchange's weekly net.
<!-- run38:end -->

<!-- run39:begin -->
### A CLOSED-DEPOSIT VENUE IS ITS OWN MARKET (run #39, 2026-11-30)

On Nov 24 Upbit's KRW-EGLD market traded up to $7.42 (USDT-converted) while EGLD was $2.24 everywhere else: a 232% premium on $117M of Upbit volume that day, against $0.3M on Nov 22. Upbit deposits have been closed since the Sep halt, so no coins could be delivered to close the gap; the global price kept falling to a new low. Rule: while a venue's deposits are closed, its price, premium and volume share are excluded from demand readings, and a premium move of more than 10pp triggers a pull of Upbit's own daily and hourly candles (api.upbit.com/v1/candles, KRW-EGLD and KRW-USDT) into the snapshot.

### MOVE A FALLBACK INTO THE PIPELINE, NOT INTO THE REPORT (run #39, 2026-11-30) - closes run #38 rec #4

The three Hatom null prices came back a second week. scripts/null_price_fallback.py now runs after the rails pass: price = external base today x prior ratio, base from CoinGecko (TAO) or the wrapped USDC price, chain base rejected when it is more than 2x off the reference, every decision logged in dataapi_refetch_log.null_price_fallback with today's base so the next run has a prior.

### MATCH VENUES BY ADDRESS, NOT BY LABEL PREFIX (run #39, 2026-11-30)

The run #38 updater rewrote the reserve wallet's watch-list label ("Binance 2.13M reserve wallet ...") and the collector carried it into accounts[].label. The assembler's prefix match ("Binance.com") then dropped 2.05M from the venue and printed Binance.com -2,123,438. The assembler now pins Binance's wallets by address, and the updater no longer rewrites labels (it writes a note field instead). Any venue sum that moves by more than 25% is checked against wallet membership before narration.

### LENDING CASH MOVES THROUGH CONTRACT RESULTS (run #39, 2026-11-30)

Hatom's EGLD market had no borrow call in the window, yet idle EGLD fell 15,477 -> 5,712. Top-level calls explained 546 EGLD; /accounts/{market}/transfers showed the rest: a 9,208 EGLD exitMarketAndRedeem routed through the controller (a contract result, invisible to /transactions). Read a market's /transfers, not only its /transactions, before attributing a cash change.
<!-- run39:end -->

<!-- run40:begin -->
### A CLOSED-DEPOSIT SQUEEZE REPEATS (run #40, 2026-12-07)

upbit-squeeze-deflates resolved against. The Upbit premium fell from 46% (Nov 30 close) to 24% (Dec 2 close), which by itself would have read as a fade, then Upbit volume rose from $1.2M to $39.6M (Dec 3) and $35.9M (Dec 4) and the price peaked at $4.98 vs $2.11 globally (+136%) while the global price fell about 20%. A single collection-time premium would have missed both the dip and the second spike. Rule: read the closed venue's premium as a daily series (Upbit candles are now fetched every run) and test for repeat spikes, not a monotone fade.

### COUNT A MIGRATED HOT WALLET IN BOTH WEEKS (run #40, 2026-12-07)

Gate.io's old wallet went idle (1.4 EGLD, no value-bearing transfer) and erd1nl5fcr6 took 52 depositors and paid 34 receivers. The watch-list label began with 'Gate.io', so the assembler's prefix match booked the wallet's whole 58,373 EGLD as a Gate.io inflow. Rule: when a venue migrates, pin the new wallet by address and add its previous balance to last week's venue total; the change is then like-for-like (Gate.io -2,290, not +58,373). The run #39 identity test also failed on its own wording: its 'operating wallet' branch required two-way flow with the old wallet, which had stopped moving. Identity tests are now written on the wallet's own behaviour.

### A LENDING BOOK CAN SWING FROM FROZEN TO DELEVERAGING IN ONE WEEK (run #40, 2026-12-07)

Hatom's EGLD market had 94 borrows (Nov 16-23), then none and 145 EGLD repaid (Nov 23-30), then still no borrows but 23,545 EGLD repaid in 49 calls and one liquidation (5,860 EGLD) as BTC fell 18%. USH supply fell 12.7% the same week. The run #38 test that read the loops as managed resolved on a quiet week; the stress came a week later. Keep the repayment and liquidation series running, and judge a leverage test on the first week with a real price shock.
<!-- run40:end -->

<!-- run41:begin -->
### A CLOSED VENUE'S BALANCE JUMP CAN BE INVENTORY, NOT DEPOSITS (run #41, 2026-12-14)

Upbit's tracked balance rose 64,251 EGLD in a week when its public deposits were closed. The inbound legs showed 53,373 returned by the two OTC desks (the OTC Distribution Wallet 52,124, five hours after the Bybit/Gate.io feeder sent it 39,589; the UPbit OTC Desk 1,249) and 10,878 relayed from Binance hot wallet 2 through erd10z8mfc3. Rule: before booking a closed venue's balance change as flow, read its inbound legs; when they come from the desks or the reservoir chain, report it as an inventory move and keep it out of the customer-flow reading. The Upbit wallet is also the desks' reservoir (methodology, Sep 3), so flow runs both ways.

### PASS ORDER: RAILS BEFORE TRACE (run #41, 2026-12-14)

The trace pass reads D["exchange_rails"], which only the rails pass writes. Run #41's chain ran trace before rails and the trace failed with a KeyError; it was re-run after rails and came back clean. Order: collect, followup, rails, trace, null-price fallback, ad-hoc, extra, discovery, delegator behaviour.

### A PAUSE IS NOT AN UNWIND (run #41, 2026-12-14)

Hatom repayments fell from 23,545 to 1,695 EGLD as EGLD bounced, with no new borrows. The per-wallet table showed the largest Nov 16-23 looper (43,412 EGLD looped) had repaid nothing in either window: the aggregate repayment series overstated how much of the loop debt was closed. Keep the per-wallet ledger standing and test the large looper directly (hatom-big-looper-unwinds).
<!-- run41:end -->

<!-- run42:begin -->
### CHECK PAGED FLOWS AGAINST THE BALANCE CHANGE (run #42, 2026-12-21)

The rails pass pages from Sep 24 in ascending order and stops at 8,000 rows. Binance hot wallet 2 hit that cap, which dropped the newest rows: deposits printed as 552,684 instead of 1,535,273. Rule: for every busy wallet, start balance + internal funding + deposits - withdrawals must equal the end balance; if it does not, the paging is truncated. Fixed 2026-12-22: scripts/txpager.py (fetch_all) pages only the reported window, never stops at a row cap, and compares its result with the /transactions/count endpoint. Use it for any total. The audit gate fails when a rails or hot-wallet side carries an error.

### A RECOVERED QUERY IS NOT A REPAIRED DATASET (run #42, 2026-12-21)

The UPbit OTC Desk inbound query failed on DNS. The follow-up pass re-ran it and counted 766 transactions but did not write them back, so the stored hub trace showed 524,319 EGLD of net one-way delivery that did not exist (true desk flow: 1,015,201 in, 1,029,693 out). Rule: write recovered rows back and recompute everything derived from them, or mark the derived figure invalid. Fixed 2026-12-22: the follow-up pass writes recovered desk rows back and recomputes the netting through scripts/otc_hub.py (this window: 182,847 net one-way, not 524,319). The audit gate fails on an unrepaired desk query. A gap corrected another way is declared in the snapshot under _accepted_gaps with a reason.

### A SINGLE PROVIDER'S STAKE DROP CAN BE A DATED SUPPLY EVENT (run #42, 2026-12-21)

Figment lost 467,370 EGLD with no change in delegator count: one wallet unDelegated 469,213. /accounts/{address}/delegation returns userUndelegatedList with the seconds left, which dates the unlock. Rule: for any provider move above 50,000 EGLD, find the unDelegate call, decode its amount, and publish the unlock date. /economics staked barely moved, so it cannot be used to see exits.

### UPBIT STATUS HAS A PRIMARY SOURCE (run #42, 2026-12-21)

api.upbit.com/v1/market/all?isDetails=true returns market_event.warning per market. Use it before press reports. Deposits reopened about a day before the warning came off, and the premium closed on the reopening: date the two events separately, from the wallet's inbound transfers and from the flag.
<!-- run42:end -->

<!-- run43:begin -->
### KEEP THE MAC AWAKE, AND KEEP THE PROVIDER SCAN ALONE ON THE API (run #43, 2026-12-28)

Run #42's five-hour collection was idle sleep again (see run #33). Under caffeinate the collector took under an hour. The Upbit, rails and Binance passes ran next to it on a stub snapshot (SNAP environment variable, merged afterwards), which saved time but cost five HTTP 429s: two provider scans, one feeder hop and two minor lookups. Rule: run every long pass under caffeinate, and start parallel passes only after the provider scan is finished.

### REPAIR EVERY FAILED SCAN, NOT ONLY THE DESKS (run #43, 2026-12-28)

The follow-up pass writes back desk queries but only reports a failed provider scan, so the unstaking total stayed short. scripts/repair_provscan_run43.py re-pages those providers with fetch_all and recomputes the unstaked, caller and withdrawn totals (this week +160 and +159 EGLD). Run it after every other pass.

### DO NOT ADD BACK A FLOW THAT CAN RETURN BY ANOTHER ROUTE (run #43, 2026-12-28)

upbit-inventory-stays added Upbit's transfers to its OTC desk back to the wallet balance. The desks pass EGLD to Binance and Bybit, and wallets funded there carry it back to Upbit, so the same EGLD counted twice: 2,293,134 against a real balance of 2,016,134. Rule: when a loop exists, set the test on one leg (a gross flow) or on the plain balance, never on a mixture.

### FLOW WINDOWS MUST END WHERE THE NEXT ONE STARTS (run #43, 2026-12-28)

Run #42's flows ran five hours past its balance read, and run #43 started at the balance read, so transfers from Dec 21 09:29 to 14:43 are in both reports. Rule: end every flow pass at the balance snapshot time. With one start time for both, start balance + in - out must equal the end balance (Upbit and Binance hot wallet 2 both matched this week).
<!-- run43:end -->
## Evolution Log

| Run | Date | Changes |
|-----|------|---------|
| 1 | 2026-04-02 | Initial methodology established. Per-account whale detection, entity resolution, staking HHI, baseline snapshot format. |
| 2 | 2026-04-07 | Added BTC/ETH price context. Confirmed OTC desk pattern for recurring large exchange outflows. Added `exchange_balances` and `watch_addresses` to previous.json for cleaner WoW tracking. Discovered that `/providers` total locked ≠ `/economics` staked (different metrics). |
| 3 | 2026-04-13 | Established intermediary wallet investigation pattern for routing wallets (check nonce + immediate txs). Confirmed mex/tokens volume24h is unreliable (returns $0) — use mex/pairs exclusively. OTC desk lifecycle confirmed at ~3 weeks. Begin 3-point running baselines for z-score prep. |
| 4 | 2026-04-20 | Confirmed routing wallet nonce is NOT always near-zero (nonce 80 wallet was pure pass-through). Confirmed low nonce ≠ cold storage guarantee (nonce 4 wallet reactivated). Established Coinbase OTC pattern: simultaneous large inflows+outflows from different counterparties = OTC intermediation — watch net balance, not gross flows. mex/pairs field names confirmed: baseName, quoteName, volume24h, totalValue. 4-run z-score baselines now active. |
| 5 | 2026-04-27 | **Schema v2 expansion**: top 10/10/5 token coverage, whale tier stratification (mega/large/mid >1M / 100K-1M / 10K-100K), exchange entity netting, per-protocol DeFi breakdown (xExchange, Hatom, AshSwap, OneDex, XOXNO, JEXchange), APR distribution histogram, staking churn metric, top APR + lowest fee outliers, dormant_days field on dormant_activations, graceful-degradation z-scores (z when N>=4, % threshold when N<4, rule_based always), new trend_indicators section (accelerating_exchange_outflows, validator_movements, token_supply_events, consecutive_streaks, regime_shifts). All schema additions backward-compatible. |
| 5.1 | 2026-04-27 | **XOXNO ecosystem expansion**: added 14 XOXNO contracts to known-addresses.json under new `defi_xoxno` section. Split XOXNO tracking into 4 sub-protocols (LSD, Aggregator, Marketplace, Other) since they have different metrics. **TVL method discovery**: for liquid staking protocols, contract balance is misleading — use the staked-derivative token's market cap as TVL proxy (XEGLD-e413ed market cap = $1.54M = ~359K EGLD staked). For non-custodial routers (XOXNO Aggregator, OneDex), TVL is irrelevant — the metric is `transfers_24h`. **Activity ranking**: XOXNO Aggregator handles 21,926 transfers/24h (highest single-contract throughput on the network); OneDex 13,308; JEXchange 3,772; xExchange 5 contracts combined 3,120. **Dashboard ergonomics**: added expand/collapse to long DataTables (top 5 default → "Show all (N)" footer button) for providers, wallets, transactions, tokens, protocol breakdown — full-set sort still active when collapsed. |
| 5.2 | 2026-04-27 | **Hatom ecosystem expansion + lending TVL methodology fix**. Hatom has 59 contracts total (deployer wallet erd1cc2yw...99pvt); previously tracked 16 → now 39. Added: 13 money markets (EGLD, sEGLD, USDC, USDT, WBTC, WETH, BUSD, HTM, MEX, UTK, wTAO, swTAO), TAO Liquid Staking + Wrapped TAO Minter, isolated lending (EGLD + wTAO), USH stablecoin suite (4 strategy contracts), 7 asset facilitators (cross-protocol), Booster v2, Price Aggregator v2, deployer wallet. **CRITICAL TVL FIX**: lending protocols denominate balance in H-tokens (deposit receipts), not EGLD — summing contract EGLD balances missed the entire lending stack. Corrected method: sum H-token market caps. **Hatom TVL recalibrated $528K → $10.23M** (~19x underestimate before correction). Split Hatom into 3 sub-protocols in `protocol_breakdown`: Lending ($4.37M), Liquid Staking ($5.15M = SEGLD + SWTAO), USH ($708K). **New ranking**: Hatom dominates MultiversX DeFi with 70% of total tracked TVL ($10.23M of $14.7M total). xExchange $2.32M, XOXNO LSD $1.54M. **Double-count avoidance rule**: exclude H-tokens that wrap LSDs (HSEGLD, HSWTAO) since the underlying value is already in the LSD-token market cap. |
| 6 | 2026-05-04 | **Cross-exchange OTC funnel discovery**: First observed shared OTC infrastructure on MultiversX. Binance.com 2 (erd1sdsl) → 3 routing wallets (erd16nws nonce 169, erd1k4r6 nonce 180, erd1de38 nonce 147) → UPbit OTC Desk + OTC Distribution Wallet. Pattern: identical-amount chunks (5,999/7,999/8,000 EGLD), forwarded within minutes, near-zero-balance routers. **Yield-chasing migration confirmed** as a recurring trend indicator: Ninja Staking +15.5K and Egld Staking Provider +14.2K (both 0%-fee, 9%+ APR) gained the equivalent of what 5 lower-APR providers lost — first activation after 4 weeks of inertia. **API endpoint discovery**: /accounts/{addr}/transfers/count?after={ts} is the correct endpoint for protocol-level transfers_24h (NOT account object fields). **Hatom H-token discovery**: /tokens?search={ticker} filtered for 'Hatom' name prefix is reliable token-discovery path; full Hatom Lending stack: HUSDC + HUSDT + HEGLD + HWBTC + HWETH + HHTM + HMEX + HUTK + HWTAO + HBUSD = $4.41M. **Z-score reversion validated**: EGLD price went +3.29σ → +0.77σ in one week, confirming the run #5 'one-week event' classification. Stored FULL provider list (108) in previous.json — enables churn analysis from run #7. New section in known-addresses.json: 'exchange_routers' with 3 entries. |
| 7 | 2026-05-11 | **Cross-exchange OTC pipeline VALIDATED**: 8 new routing wallets traced confirming multi-hop CEX-to-CEX settlement layer. Routes: UPbit OTC + OTC Distribution → routers (erd1g8ll, erd1n5wcu, erd1cwkw3, erd1dmmh5, erd1fs0c4, erd17cfk3, erd1fdkq6, erd1ljlcx) → Bybit/Binance/KuCoin. PLUS reverse flows: Bybit → erd1rffkz8zwp3 → KuCoin; KuCoin → erd14n5vtgezss → Bybit (bidirectional). The OTC fabric is general-purpose CEX-CEX settlement, not unidirectional distribution. **First major unstaking event**: -325K from /economics staked module, +377K to Binance Staking wallet. Single-source single-destination flow (Binance unstaked ~377K from direct nodes). 50% staked-ratio approach REVERSED 49.50% → 48.33%. **NEW RULE**: When EGLD price ripping, lending TVL underperforms (depositors withdraw to capture gains). Hatom Lending flat in USD = -13% in EGLD terms during the +14.7% rally. **NEW RULE**: Major staking-wallet balance increases (Binance Staking +377K) predict directional pressure within 1-2 weeks — the capital is parked, watch for movement. **NEW RULE**: DEX volume during EGLD rallies concentrates in WEGLD/USDC (91% this week). Single-pair dominance = CEX-derived buyers parking in stablecoin pairs. **Z-score history**: egld_price +3.29σ (run #5) → +0.77σ (run #6) → +3.40σ (run #7). Second elevation in 4 weeks suggests structural pattern, not noise. **DEX volume +5.86σ — largest z-score in tracked history**. Watch for regime shift confirmation next week. **Yield-chase sustained for 2 weeks**: Egld Staking Provider +17K (after +14.2K last week), Ninja Staking +3K. Top losers all 7-12% fee 7-9% APR. **All 10 protocol_breakdown TVLs computed**: Hatom Lending $5.31M, Hatom LSD $4.49M, Hatom USH $686K, XOXNO LSD $1.71M, xExchange TVL aggregated. |
| 9 | 2026-05-25 | **Binance staking-custody accumulation discovered**: hot wallet erd1sdsl -316K -> Binance Staking custody wallet +267K (now 3.38M), but the protocol staked module rose only +2K -> capital PARKED, not delegated. Combined with run #7's 377K, Binance holds a large undeployed EGLD position in its staking wallet. New top forward indicator: track this wallet vs economics.staked weekly (jump in staked = delegation/bullish; drawdown to hot wallets = distribution/bearish). **NEW RULE - degenerate z-scores**: when a baseline's stddev is tiny relative to the metric (total_delegators sd~18 on ~179K base), small moves produce spurious huge z-scores (z=-4.5 for a -0.03% move). Always cross-check absolute % change; downgrade severity when economic move <0.1%. **CONFIRMED - decompose entity netting**: intra-entity wallet shuffles (Binance hot->staking custody) dominate the headline exchange-flow number; always break entity net into per-wallet moves before calling a flow bullish/bearish. **Exchange-flow reversal VALIDATED**: run #8's +169K bearish inflow was a single-week reaction (reverted to -56K outflow) - the two-week confirmation rule worked. **ZoidPay DEX event**: ZPAY +59% price, ZPAY/WEGLD pair captured 40.8% of xExchange volume - first non-WEGLD/USDC pair >40% in tracking history; WEGLD/USDC dominance 91.6%->56.2%. **Yield-chase week 4** with rotating leadership (procryptostaking +17K, valuestaking +16K took over from ninjastaking/egldstakingprovider). **MEX z-score activated** (N=4, z=-0.83 normal). **Bilateral inverse rule scales with price**: +2.3% price -> Hatom Lending -1% EGLD (mild). **Token supply-event fix**: previous.json now stores supply_raw (raw integer) so run #10 can diff like-for-like (prior runs stored decimals-adjusted, breaking comparison). **OTC source funder found**: erd12tq6ax5k -> erd17l22 (~2K). erd17l22 dormant after run #8 distribution wave; OTC desks in distribution phase (~145K throughput). |
| 8 | 2026-05-18 | **OTC source wallet template ESTABLISHED**: Tracing run #7's flagged Unknown Whale erd17l22 (last week +58K) revealed it distributes 2K EGLD chunks through erd1nhtq4 (nonce 2543, ~7.5K balance) → erd1ecyftln (nonce 50, 0 balance) → OTC Distribution Wallet + UPbit OTC Desk. erd17l22 is therefore an OTC SOURCE wallet — completing the missing upstream link in the pipeline taxonomy (source → router → desk → desk-router → exchange). Detection method: when a top-100 non-exchange whale shows large WoW balance change, query top 1-2 outbound recipients, then trace through 2-3 hops — typically terminates at a known OTC desk. **BILATERAL INVERSE RULE CONFIRMED**: Run #7 saw Hatom Lending -13% EGLD during +14.7% rally; this week's mirror image: Hatom Lending +13.6% EGLD during -16.9% decline, Hatom LSD +21.9% EGLD. Depositors capture gains during rallies, DCA during dips. Useful as leading indicator of expected behavior. **DEX volume regime-shift watch CLOSED**: Run #7 +5.86σ peak ($328K) fully reverted to -0.67σ ($75K), -77% retrace. Confirmed event-driven anomaly, not regime. **Yield-chase PROMOTED to regime shift** after 3 consecutive weeks: ninjastaking +37.9K cumulative (run #6/7/8: +15.5K/+3K/+19.4K), egldstakingprovider +38.1K cumulative. Both providers near-tripled their stake in 3 weeks. **Exchange flows reverted to NET INFLOW** during the decline (-17%): +169K EGLD onto exchanges (Binance +76K, Coinbase +39K, Gate.io +21K, UPbit +14.5K). Classic bearish setup, opposite of run #7. **NEW QUIRK**: Always trim top-50-vs-top-50 when computing whale tier deltas. Run #7 stored only top 50 in previous.json — fetching top 100 silently inflated mid_whale tier (reported +30 wallets where actual is +1). **NEW QUIRK**: Hatom H-token identifiers — use `/tokens?search=Hatom` not guessed suffixes. Correct: HUSDC-d80042, HEGLD-d61095, HUSDT-6f0914, HWBTC-49ca31, HWETH-b3d17e, HBUSD-ac1fca, HHTM-e03ba5, HMEX-df6df7, HUTK-4fa4b2, HWTAO-2e9136, HSEGLD-c13a4e, HSWTAO-6df80c. |
| 10b | 2026-06-01 | **APR/Fee units schema bug fixed + retroactive migration**. The MultiversX /providers API returns `apr` already in percent units (6.37 = 6.37%) but `serviceFee` as a fraction (0.12 = 12%). Inconsistent. The pipeline was storing both raw, so `apr_pct` was correct but `fee_pct` was 100× too small in the JSON. Dashboard's `cleanServiceFee()` formatter (just `.toFixed(2) + "%"`) renders apr_pct correctly but rendered fee_pct=0.12 as "0.12%" instead of "12%". Bug present in runs #8 and #9 only — earlier runs happened to store `fee_pct` in percent units, #8 changed the convention silently. **Fix**: assembler now stores `fee_pct = serviceFee * 100`, matching apr_pct's percent convention. Markdown drops the `*100` everywhere. **Retroactive migration**: `scripts/migrate_fee_pct.py` patched runs #8 and #9 in-place (idempotent guard: only multiplies if max(fee_pct) <= 1.0). **NEW METHODOLOGY**: unit conventions for stored numeric fields must be documented in the schema. New rule — every `*_pct` field in the JSON is in percent units (12.0 means 12%), never a fraction. Validator could/should enforce this. **DONE same day**: raw collected.json now persisted under `data/collected/{REPORT_DATE}.json` and committed (1.6 MB this run; ~80 MB/year steady state). Backfilled run #10. AGENT_PROMPT.md updated so future runs save automatically. Earlier runs (#1-#9) only have whatever data was carried forward into the report JSONs — not backfillable retroactively. |
| 11a | 2026-06-08 | **DELEGATOR/PROVIDER REWARD-BEHAVIOR ANALYSIS** (new layer added late in run #11). New script `scripts/delegator_behavior.py` traces what individual delegators and provider operators do with EGLD rewards. Method: for each `claimRewards` event on top providers in a 7d window, look up the claimant's next outbound EGLD tx within 72h and classify (sold to CEX / rotated to another provider / DeFi deposit / held). For provider operators: query `ownerAddress` outbound flows over 30d. **Run #11 baseline findings**: function-level compound rate = **61.9%** across top 8 providers (348 redelegate vs 214 claim); retail (<1 EGLD/claim) does NOT sell rewards (0 of 68 went to a CEX, 88% held in-wallet); institutional (50-1000 EGLD/claim) splits ~50/50 sell vs hold by value (small sample of 3); zero provider operators sold to exchanges in 30d (all routed to treasury wallets). **NEW RELATIONSHIP DISCOVERED**: truststaking operator wallet = `erd1x45vnu7…` = **XOXNO: Deployer Wallet**. truststaking is the 4th-largest provider (366K locked, 7,171 users); XOXNO has both a flagship LSD AND control of a top delegation provider — significant strategic position. 30d operator outbound: 205 EGLD to held_or_other + 135 EGLD to defi_deposit (likely XOXNO LSD or XOXNO contracts). **New `staking_provider_operators` section added to known-addresses.json** with 7 operator wallets for the top providers. **API quirks**: (1) `/providers?size=N` parameter is IGNORED — always returns all ~185 providers; must slice client-side. (2) `urllib.parse.urlencode` requires explicit `import urllib.parse` at module level (Python scoping bug if imported inside function — silently fails as `__error__` dict). |
| 11 | 2026-06-08 | **EGLD FLOOR BROKE, BULLISH FORWARDS COLLAPSED**: EGLD -15.7% to $2.95, broke run #10's $3.50 floor, z=-3.32σ HIGH severity. 5-week cumulative -37% from May 4 peak. EGLD UNDERPERFORMED BTC (+1.3%) and ETH (+3.6%) - decoupled to the downside, MultiversX-specific weakness. **NEW PATTERN: 'failed forward indicator' as bearish signal**: 3 of 4 run #10 bullish forwards resolved BEARISH simultaneously - (1) Binance Staking custody STALLED at 3.51M (3-week accumulation ended, no delegation, no distribution); (2) $3.50 floor BROKE; (3) Coinbase 3-week outflow streak REVERSED (+43K inflow this week from a 3-week -62K outflow streak). When 3+ bullish forwards fail together during a decline, it is a decisive bearish convergence. The only directionally validated prediction was the BEARISH-for-retail OTC distribution wave. **OTC distribution wave HIT ON SCHEDULE (week 1 of 1-3 predicted window)**: UPbit OTC -14K (-30%), OTC Distribution -12.4K (-28%), combined -26.4K. Retail throughput 163K in 7d. The load-distribute cycle is now empirically validated at 1-week minimum period. **Newly-issued token detection WORKAROUND SUCCEEDED** (6-run blocker resolved): /accounts/erd1qqqqqqqqqqqqqqqpqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqzllls8a5w6u/transactions?function=issue returns ESDT issuance txs. Decode tx.data hex segments split on @ to extract [name, ticker, supply, decimals, ...flags]. Look up identifier via /tokens?search=<NAME>. 3 issuances detected (FRA, GSN, GTA - all low-quality spam, 0-2 holders). **Bilateral inverse rule 5th confirmation but MAGNITUDE DETERIORATING**: response ratios across events 0.88, 0.80, 0.70, 0.21 (this week). Hypothesis: depositor capacity diminishing OR conviction reducing as decline persists. **Yield-chase regime ENDED at week 5**: cohort net flow -2.6K, 3 of 5 prior leaders reversed; only ninjastaking sustained (+38K cumulative over 5 weeks). **Synchronized LSD contraction** during decline (Hatom LSD -1.6% EGLD, XOXNO LSD -1.4% EGLD) - new unusual pattern; watch for confirmation. **API quirk - funder address typo**: erd12tq6ax5k49dkp4lwmuvdv8sa9df5mqjnrv2mmjnxkv4m5ns562vsmtaujp is the ACTUAL funder (not the typo-variant carried from run #10). Now canonicalized in known-addresses.json. **Largest absolute delegator drop in tracking history**: -447 WoW (vs typical -24 to -53). Capitulation pattern emerging. |
| 10 | 2026-06-01 | **OTC PIPELINE FULLY TRACED TO BINANCE ORIGIN**: Verified erd12tq6ax5k as the missing link funder. 14d inbound = 100% from Binance.com hot wallet (erd1sdsl, 8,972 EGLD); 7d outbound = 100% to erd17l22 (OTC source). Balance 0, pure pass-through, nonce 1505 (heavy historical use). Full pipeline: Binance.com → erd12tq6ax5k (funder) → erd17l22 (source) → chain routers → UPbit OTC Desk + OTC Distribution → retail. Implication: Binance is the ultimate originator of MultiversX on-chain OTC distribution. New tracing methodology: query candidate funder's 14d inbound, check sender concentration + balance + outbound mirroring. **BINANCE STAKING CUSTODY 3RD WEEK OF ACCUMULATION** (3.11M → 3.38M → 3.51M, +402K cumulative). Protocol staked module barely moved — capital remains PARKED. Promoted from anomaly to structural-position regime shift. **EGLD -11.84% to $3.50, broke prior $3.74 floor**. z=-2.09σ (medium). 4-week trajectory -25% from May 4 peak. EGLD underperformed BTC (-1.4%) and ETH (-2.4%). **BILATERAL INVERSE RULE NOW WELL-CALIBRATED** across 3 events: +14.7%/-13%, -16.9%/+13.6%, -11.8%/+8.3% (linear magnitude relationship). **OTC DESKS REVERSED TO LOADING PHASE** (UPbit OTC Desk +56%, OTC Distribution +54%, combined +32.6K) — predicts new distribution wave in 1-3 weeks. **YIELD-CHASE REGIME STALLING WEEK 5**: cohort net flow dropped from ~+50K cumulative weeks 1-4 to +3.5K this week (only procryptostaking sustained; valuestaking/egldstakingprovider/orius all reversed). **ZoidPay/WEGLD dominance FULLY REVERTED** 40.8% → 8.9% — confirms run #9 event-driven. **TOKEN SUPPLY EVENT DETECTION ACTIVE** (supply_raw diff): WEGLD +4.7% (+26K wrapped) flagged as first real event. **NEW METHODOLOGY RULE**: filter erd1qqqq* system staking contracts from validator joiner/leaver lists — protocol direct-node aggregators that move above/below threshold are not real validator events. **API quirk**: /tokens/{id} batch hits HTTP 429 with sub-0.5s delays; use ≥0.5s between H-token mcap queries. |
| 14 | 2026-06-29 | **XEGLD SUPPLY COLLAPSED -29% + on-chain conviction DIVERGED from price**: XOXNO LSD supply fell 321,592->227,765 (~94K redeemed) in one week - largest single-protocol LSD supply move in tracking, XOXNO-specific (SEGLD flat). Supply-first LSD methodology (run #13) validated under stress - mcap framing would have buried it in the -10.5% price drop. **EGLD -10.5% to $2.55 (2nd-largest weekly drop), but a BROAD-MARKET dump** (BTC -6.4%, ETH -9.5% WoW), not EGLD-specific decoupling; z only -1.75σ (baseline widened by the multi-week decline). **DIVERGENCE**: despite the dump, protocol staked ROSE +81K (buy-the-dip), delegator base FLAT 2nd week at 174,407 (capitulation confirmed a one-shot), yield-chase REIGNITED (ninjastaking +11.6K, star_staking +7.7K, pi-staking +7.1K/+24 users - last run's isolated entry kept drawing), reward compound rate RECOVERED 55.31%->58.54%. **NET EXCHANGE FLOW REVERSED to -222K outflow** (Binance hot -158K, Bybit -56K) after a 3-week inflow streak - BUT distribution shifted channel: OTC pipeline ran a RECORD 195K throughput while reloading desks +35K. NEW RULE: read exchange flow JOINTLY with OTC throughput - a dump-week outflow is ambiguous (self-custody vs OTC routing). NEW RULE: whale-tier boundary-crossing guard (erd18mv2z6r2 crossing 1M created a phantom +997K mega swing). **OTC distribution wave HIT on schedule** (run #13 predicted week 1-3; arrived week 1). **Binance Staking custody STALLED 4th week** at 3.51M (7 weeks parked; the +81K staked came from yield-chase, not custody). **Stablecoin burn ACCELERATED 2nd week** (USDC -1.3%, USDT -3.7%; USH -3.2% CDP de-leveraging resumed). **Mega Whale erd18mv2z6r2 ACTIVATED** (+11K, crossed 1M; Apr-18 OTC-deal counterparty). **EMRS-6e4067 is a GENUINE large-cap** (10,331 holders, 151,107 txs - correcting run #13's thin-float assumption). **dataApi guard implemented** - recovered 3/4 tokens; SWTAO stayed null all run (WTAO also null) -> carried-prior-price fallback. 8/9 prior action items completed. |
| 16 | 2026-07-13 | **EGLD DECOUPLED TO THE UPSIDE vs a RECORD OTC DISTRIBUTION RELOAD - demand vs staged supply**: EGLD RIPPED +15.93% to $3.13 (2nd up-week) while BTC -0.2% / ETH +0.7% were FLAT - the FIRST EGLD-specific up-move of the cycle, flipping the high-beta-laggard pattern to potential leader. z=-0.09 (baseline caught up after 2 up-weeks) -> new rule: z-score UNDER-flags a regime change after a 2+ week trend; cross-check with the rule-based read (EGLD up while majors flat = EGLD-specific). **RECORD OTC RELOAD into the strength**: UPbit OTC + OTC Distribution desks loaded +237,717 combined (biggest single-week load in tracking, ~98K -> ~335K), fed by UPbit -> OTC Desk 460K, with a record ~323K 7d throughput - a large distribution wave being SET UP into the rally (the key bearish tell) -> new rule: read a CEX outflow by DESTINATION (UPbit's -131K 'outflow' WAS the OTC loading leg, not self-custody). **BINANCE DE-STAKING on two fronts**: custody 2nd-leg -43K (now -202K over 2 weeks from the 3.51M peak) + the binance_staking DELEGATION provider -149K = ~-192K out of staked positions, hot wallets net +115K inflow -> new rule: net out the binance_staking provider before narrating delegation-TVL WoW (its -149K masked +120K broad ex-Binance delegation growth). **DEFI LEVERAGE RETURNING**: USH supply MINTED +6.49% (largest since the run #11 -7% burn; borrowers re-opening CDPs) + XEGLD supply +4.54% (LSD re-accumulating after the -29% collapse) + reward compound rate up a 3rd week to 61.59% -> new rule: USH mint >5% = leverage returning (mirror of the run #11 burn rule). **Net exchange flow -196K (3rd outflow week) but NOT clean accumulation**: just Bybit -221K (untraced) + UPbit -131K (OTC-routed); the rest INFLOW (Binance +115K, Gate.io +26K, Crypto.com +15K). **Mega Whale erd18mv2z6r2 STEPPED BACK** (flat at 1.04M) after 2 accumulation weeks - the identifiable absorber went quiet just as OTC reloaded. **Total staked +80K** (holders staking through the rally); **delegator base FLAT 4th week (174,349)** - no new retail on the rip. **Bilateral inverse rule 2nd UP-week confirmation** (price +15.93%, Hatom Lending EGLD-TVL -11.48%, ratio 0.72; up-week series 0.49, 0.72). **Stablecoins choppy** (USDC -0.66% decelerating 4th wk, USDT -1.87% re-accelerated). **dataApi feed CLEAN 2nd run** (0 retries). 8/8 prior action items completed. |
| 15 | 2026-07-06 | **7-WEEK BINANCE CUSTODY STANDOFF RESOLVED - to the DISTRIBUTION side**: Binance Staking custody drew down -158,853 (3,512,650 -> 3,353,797) back to Binance.com hot wallets after 3 accumulation + 4 stall weeks. TRACEABLE this time via standard txs (custody +241K in, -400K out) -> new rule: tx-scan the custody address; custody<->hot legs are visible standard value txs (unlike hot<->external). The multi-week watch's PRE-COMMITTED reading (delegate=bullish / drawdown-to-hot=bearish) fired bearish - lesson: pre-register the directional interpretation of a structural watch before the move. **EGLD +5.88% to $2.70, FIRST up-week**, $2.55 held, but a broad relief bounce (BTC +5.2%, ETH +12.3%) in which EGLD badly UNDERPERFORMED (ETH 2x+ its gain) - high-beta laggard both directions; z=-1.08 LOW. **Net exchange flow -218K (2nd outflow week) but ~ENTIRELY Binance** (-236K); ex-Binance the complex was net-INFLOW (Crypto.com +27K, Bybit +21K) -> new rule: decompose net flow by entity before labeling it, one entity can invert the aggregate. **XEGLD -29% collapse was a ONE-SHOT**: supply stabilized at ~226,400 (-0.6%), no continuation - resolves last run's top watch (redeemer destination untraceable: LSD moves via SC results, not value txs). **Mega Whale erd18mv2z6r2 is the ABSORBER**: +32.7K routed FROM Coinbase Routing (2nd accumulation week, now 1.04M) - distribution meeting a real identifiable bid, not dumped into a vacuum. **OTC pipeline late-distribution phase**: ~172K throughput (vs 195K) but desks FLIPPED to DRAINING (-8.9K) after last week's +35K load; fresh UPbit->OTC Desk 160K reload landed. **Delegator base FLAT 3rd week (174,373)** - capitulation fully behind us; delegation TVL +70K broad (Synexis +18K) while total staked -46K = direct-node->delegation ROTATION; yield-chase spike UNWOUND (-8.6K, egldstakingprovider -13.7K) as price recovered, pi-staking the exception (+13 users, 3rd growth week). **Stablecoin flight DECELERATED and narrowed**: USDC -2.0% (3rd burn wk) but USDT burn nearly stopped (-0.3% vs -3.7%), USH de-leveraging ended (flat). **Reward compound rate recovered 58.54%->60.35%** (2nd week up). **Bilateral inverse rule got its first UP-week confirmation** (price +5.88%, Hatom Lending EGLD-TVL -2.86%, ratio 0.49). **dataApi feed CLEAN** (0 re-fetch retries, all 4 tokens first pass - last run's SWTAO null was transient). **Newly-issued scan false-positived onto WrappedUSDC** (81K holders) -> added holder-count guard. 9/9 prior action items completed. |
| 13 | 2026-06-22 | **CAPITULATION BOUNCE FAILED - exit-liquidity thesis VALIDATED**: EGLD -4.68% to $2.85, breaking back below the $2.95 floor to a new local low one week after run #12's +1.36% relief rally. EGLD again decoupled to the downside (WoW BTC -2.49%, ETH +1.43%). The run #12 'exit liquidity bounce' (price up on collapsing engagement) correctly predicted the failure - now promoted to a reusable bearish forward indicator. **DELEGATOR CAPITULATION WAS A ONE-SHOT**: -78 WoW (vs -4,003 last week); base stabilized at 174,406, staked-EGLD unstaking decelerated -38K->-9K. Run #9 degenerate-z-score guard applied (z=-2.68σ downgraded to LOW for a -0.04% move). **EXCHANGE NET INFLOW 3rd consecutive week** (+12K): Coinbase 3-week streak (+43K/+8.3K/+6.0K) exceeds the 2-week confirmation rule -> off-exchange-accumulation reversal STRUCTURAL. **BINANCE STAKING CUSTODY 3rd-week stall** at 3.51M (6 weeks parked, 779K). **OTC PIPELINE RELOADED** on schedule (+7K desk balance, 85K throughput; Binance->OTC Router 2 feeding 4,800 chunks) - distribution wave expected 1-3 weeks. **NEW METHODOLOGY - report LSDs in SUPPLY terms not mcap**: supply-based WoW (SEGLD -0.5%, XEGLD +0.6%) shows LSDs flat-to-up while USD mcaps fell; the multi-run 'synchronized LSD contraction' narrative was a price artifact. previous.json now stores lsd_supply. **NEW API QUIRK - dataApi tokens null even at 1.0s** (supersedes run #12 rule): SEGLD/SWTAO/USH/XEGLD returned null at 1.05s; isolated 2.5s re-fetch recovered all. Need a populated-or-retry guard. **Reward compound rate slid 3rd week** 61.9%->59.14%->55.31% (mild bearish drift). **Stablecoin supply contracted** USDC -0.5% USDT -1.8% (burn). USH 2-week de-leveraging ENDED (supply flat). 9 of 10 prior action items completed. |
| 12 | 2026-06-15 | **EXIT LIQUIDITY BOUNCE SIGNATURE** (new bearish pattern): EGLD +1.36% to $2.99 (FIRST up-week after 5 down-weeks, matching run #11's capitulation bounce prediction off the $2.95 floor) but ALL engagement metrics collapsed simultaneously - (1) delegator base -4,003 = largest single-week drop in tracking by 9x; (2) DEX volume -55% = largest WoW drop in tracking; (3) yield-chase cohort fully unwound, net -17K, ninjastaking (sole 5-wk sustained gainer) reversed -10.5K; (4) on-exchange capital build 2nd consecutive week (Coinbase +8.3K confirms 2-week net-inflow per run #11's confirmation rule); (5) reward compound rate 61.9% -> 59.14% (mild). Diagnosis: technical bounce on sell-side execution, not demand-driven recovery. Sellers used the bounce as exit liquidity. **NEW METHODOLOGY**: 'engagement composite' as forward indicator - if next week shows price flat-or-down WHILE engagement metrics keep contracting, regime is decisively bearish; if engagement recovers, the bounce is real. **NEW API QUIRK**: /tokens/{id} HTTP 429 rate-limit triggers at <1.0s spacing AND returns successful HTTP 200 responses with price=null marketCap=null silently. The run #10b 0.5s rule is INCORRECT. New rule: ≥1.0s between /tokens/{id} queries. This silently undercounted Hatom LSD by ~$1.18M in run #11 (SWTAO returned null due to rate-limit) and would have undercounted all 4 LSDs in run #12 if not caught by sanity check. **BILATERAL INVERSE RULE GUARDRAIL**: rule only applies for |Δprice|≥5%. Small moves (<3%) cannot test the rule - EGLD-denominated TVL noise dominates. This run's +1.4% / +0.9% does NOT count as observation #6. **DATA-QUALITY FIX**: run #11 watch_addresses contained an invalid-checksum bech32 address (erd1sdslv...29trp...76xc, HTTP 400). Canonical is erd1sdslv...3rgul...sets. Run #11 Binance.com entity undercounted by ~222K. Recommend pre-store bech32 validation. **REVISED PATTERN**: Run #11's 'synchronized LSD contraction' downgraded - Hatom LSD apples-to-apples (with SWTAO added back to prev) is FLAT, only XOXNO LSD contracting confirmed. **Capitulation prediction VALIDATED on price-up side, INVALIDATED on demand-up side**: the $2.95 bounce came as predicted but on collapsing engagement. The OTC pipeline entered an inter-cycle gap (-0.9K combined) - reload expected next 1-2 weeks per cycle pattern. |
| 17 | 2026-07-20 | **THE RECORD OTC RELOAD WAS DISTRIBUTED - TO EXCHANGES - AND THE RALLY STALLED**: run #16's staged supply was delivered in full. Desks DRAINED -255,736 (335,430 -> 79,694, -76.2%, largest drawdown in tracking) on **1,328,037 EGLD of true 7d throughput**, and for the first time destinations were traced two hops: five zero-balance high-nonce routers forwarding to Bybit and Binance.com, plus 150,000 straight back to UPbit -> new rule: read a distribution wave by DESTINATION two hops out (terminating at venues = distribution onto the order book, not retail absorption). **METHODOLOGY BUG FOUND - throughput undercounted ~4x in EVERY prior run**: the size=50 tx cap covers only ~2.5 of 7 days on a busy desk; re-measuring the run #16 window with pagination gives 1,100,791 vs the ~323K reported at the time. The whole historical throughput series is lower bounds on inconsistent windows and must be backfilled before any trend claim -> new rule: paginate to the after= boundary and net out desk<->desk transfers (315,000 this week). **EGLD LEADERSHIP THESIS FAILED IN ONE WEEK**: +0.96% to $3.16 while BTC +1.95% and ETH +4.36% BOTH outpaced it - run #16's registered 3rd-up-week test resolved to FADE, reclassifying the +15.93% decoupling as a one-week event, not a laggard->leader regime break (run #13 exit-liquidity signature: a rally that stalls the moment distribution lands). **NET EXCHANGE FLOW REVERSED to +193,747 INFLOW** after 3 outflow weeks - the confirming leg; first time since run #13 that the exchange-balance and OTC channels agree instead of substituting. **LARGEST PROPORTIONAL EXCHANGE MOVE IN TRACKING**: KuCoin +430.6% (33,156 -> 175,929) from ONE counterparty - whale erd15ku2r2j6 sent its entire 145,443 EGLD and went to zero (~0.5% of circulating supply). **New rule - an emptied wallet may be a MIGRATION**: Coinbase Custody's 65,090 and whale erd102hmf79en4's 165,006 both went to fresh nonce-0 wallets that still hold them; resolve the receiver's nonce+balance before calling an emptied wallet a sale (Coinbase's real move is ~-10K, not -75,338). **Absorber RESUMED but outgunned**: Mega Whale erd18mv2z6r2 +50,621 via Coinbase Routing - a live bid at ~1/25th the distributed volume. **Binance custody 3rd de-staking leg** -103,579 (-305,549 cumulative from the 3.51M peak; promoted event -> programme), while the binance_staking PROVIDER stabilized (+298) so delegation and total staked agree this week (+47,701 / +81,022, broad: valuestaking +12.7K, Synexis +11.7K, pi-staking +5.7K). **Delegator base FLAT a 5TH week (174,335)** across the entire +24% recovery - zero participation broadening. **DeFi leverage PAUSED**: USH flat +0.14% after +6.49% (borrowers stopped adding the week price stopped rising, no forced-closure burn), XEGLD +2.69% (2nd week), compound rate slipped 61.59% -> 60.19%. **Bilateral inverse rule NOT EVALUABLE** (|dPrice| 0.96% < 5% guardrail) - recorded as an explicit non-test rather than a spurious confirmation. Stablecoin bleed STOPPED (USDC -0.13%, USDT +0.05%) but no inflow. dataApi feed clean 3rd run. 8 new addresses (6 OTC routers + 2 migration destinations). 8/8 prior action items completed. |
| 18 | 2026-07-27 | **EVERY TRACKED SUPPLY CHANNEL SWITCHED OFF AND PRICE FELL ANYWAY - the diagnosis moves to the demand side**: EGLD -10.13% to $2.84 while BTC +1.71% and ETH +5.35% BOTH ROSE - the first time in tracking that EGLD fell double digits against a RISING tape (prior decouplings in runs #11/#13 came against flat-or-falling majors), which confirms and exceeds run #17's registered laggard test and formally reclassifies the +24% recovery as a BEAR-MARKET RALLY. **Three run #17 pre-committed tests resolved, two constructive**: (1) OTC WAVE EXHAUSTED - desks drained to 61,495 through the 80K trigger on 313,173 EGLD of 7d throughput (-76%), and critically UPbit sent NO reload after last week's 364,000; (2) BINANCE CUSTODY REVERSED - the three-leg de-staking programme (-305,549 from the 3.51M peak) broke with a single +150,000 reload to 3,357,101, from a nonce-8 pass-through whose own funder is unresolved; (3) KUCOIN resolved BEARISH - the whale's 145,443 deposit STAYED (-2.6%), so per the pre-commitment it was sold into the book, and a 90-day inbound trace shows the source was a long-dormant holder, not an OTC recipient. **PAGINATION IMPLEMENTED + SERIES BACKFILLED** (run #17's top recommendation): the collector now pages to the after= boundary by default and nets desk<->desk; runs #13-#15 were re-queried with the identical method giving a first-ever comparable series 66,128 / 186,124 / 506,053 / 1,100,791 / 1,284,688 / 313,173, validated by reproducing run #16's independent 1,100,791 exactly - revealing five weeks of escalating distribution that peaked in run #17 and broke. The polluted otc throughput BASELINE (mixed desk deltas with throughput) was replaced outright -> new rule: a baseline whose units change mid-series is worse than none. **HEADLINE EXCHANGE INFLOW +166,978 IS 94% ARTIFACT**: custody reload +150,000 (intra-entity) plus a +6,995 phantom from a Binance wallet with no prior-week balance; TRUE external flow +9,983, flat -> new rule: exclude newly tracked addresses from their first WoW delta (2nd occurrence after run #17's Coinbase Custody 2). **THE ABSORBER WENT TO ZERO**: Mega Whale erd18mv2z6r2 recorded NO value txs (flat 1,093,312) and the Coinbase Routing pipe feeding it drained to 77 EGLD - the one identifiable large bid disappeared in the worst possible week. **DEX VOLUME COLLAPSED -61.1% to $75K** (2nd-largest drop in tracking) on 95.6% WEGLD/USDC while pool TVL and WEGLD supply ROSE -> depth stayed, trading left; a distribution week produces HIGH volume, so this is an absent bid. **DEFI SPLIT**: USH burned -2.60% past the 1% threshold (run #11 de-leveraging rule re-activated; run #17's chase test resolved bearish - the run #16 +6.49% mint was a rally chase) and XEGLD reversed -2.70%, while Hatom Lending posted the STRONGEST bilateral-inverse response ever measured (price -10.13% vs EGLD-TVL +9.89%, ratio 0.98 against a prior down-week series of 0.88/0.80/0.70/0.21) - falsifying run #11's depositor-capacity-decay hypothesis, which was cyclical not terminal. **PARTICIPATION INERTIA PROMOTED TO A STRUCTURAL FINDING** at run #17's pre-registered 6-week threshold: delegators 174,341 (+6), flat across a +24% rally AND its -10% reversal -> new rule: promote a repeated non-observation to a background assumption at a pre-registered threshold and stop re-reporting it. Total staked -126,662 (first real unstaking since run #11) but ~110K left DIRECT-NODE stake, delegation only -16,634 and rotational (pi-staking +11,330/+35 users, a 6th growth week and the most persistent gainer in tracking; Synexis +10,429; against procryptostaking -11,051, ieleman -10,091). **BECH32 PRE-FLIGHT VALIDATION BUILT** (closes a run #12 recommendation open for six runs): scripts/validate_addresses.py found FOUR invalid addresses on its first run, including run #17's KuCoin watch entry which would have silently returned nothing for this week's resolution test; Delegation Manager fixed, two Hatom/OneDex entries flagged not guessed. Stablecoin bleed RESUMED (USDC -1.01%, USDT -2.79%) after exactly one flat week; compound rate slipped a 2nd week 60.19% -> 58.81%; dataApi feed clean 4th run. 8/8 prior action items completed plus the run #12 carry-over. |
| 19 | 2026-08-03 | **THE OTC PIPELINE IS 80% CIRCULAR AND RUN #18's BULLISH CUSTODY SIGNAL IS FALSIFIED - two headline conclusions overturned by measuring one level deeper**: (1) applying the run #17 two-hop destination rule to the INBOUND leg for the first time (never needed before, because UPbit had always been the sole feeder) shows Bybit pushing 132,074 EGLD into the desks through three zero-balance feeders and taking 160,410 back out through five routers, with Gate.io doing the same at smaller scale - so of 301,498 gross throughput, 240,063 (80%) round-trips to the venue that supplied it and genuine one-way movement is just 61,435, with UPbit the only net source (-67,000) -> new rule: report gross (pipeline activity) and net one-way (distribution) as two numbers, and relabel the runs #12-#18 series as gross-only. (2) The +150,000 custody "reload" that run #18 called the strongest bullish structural counter-signal came from a wallet whose complete 30-day history is an unDelegate (Jul 9) and a withdraw (Jul 22) on the binance_staking DELEGATION contract - the run #16 provider unwind (-148,941) completing after unbonding, not accumulation -> new rule: read the function/action field on ZERO-VALUE transactions before declaring an origin untraceable, because delegation-layer EGLD moves via SC results. **UPbit RESUMED FEEDING after exactly one week off** (fresh 67,000 tranche vs 364,000 at the run #17 peak and zero last week; desks +3,558 to 65,053), so run #18's exhaustion call lasted one week - though at ~1/20th of peak in net terms. **ALL THREE DEMAND INSTRUMENTS BUILT** (run #18's top recommendation): DEX turnover ratio 4.06% -> 2.14% of pool TVL traded daily on -2.8% depth (volume $38.6K, a NEW tracked low), identifiable-bid composite at ZERO for a 2nd week (Mega Whale unchanged to the decimal, Coinbase Routing still 77 EGLD), and withdrawal breadth which immediately showed 84% of >1,000 EGLD exchange outflows go into the OTC pipeline rather than self-custody (ex-pipeline: 20 addresses, 56,896 EGLD). **EGLD -5.28% to $2.69 but WITH the tape this time** (BTC -3.22%, ETH -5.56%) - no repeat of run #18's decoupling, so the week is broad risk-off and the chain-specific case now rests on the demand instruments rather than relative price. **pi-staking EXPLAINED** (run #18 question): 9.10% APR at 0% fee on a 63,922 EGLD base - the APR>=8.8% cohort took +37,090 while 20%-fee procryptostaking (-5,998) and 12%-fee syndicatex (-11,935) shed; with participation inert (174,325, -16, 7th flat week) fee arbitrage is the only force moving stake. **DIRECT-NODE UNWIND WEEK 2**: delegation +56,300 while total staked -23,213, implying ~79.5K left direct-node stake. **DEFI HELD**: USH -2.93% (2nd burn week, cumulative -5.45%, orderly rather than forced-closure), both LSDs FLAT for the first time in four drawdown weeks (XOXNO's redeem-on-weakness pattern broke), bilateral inverse 7th confirmation at 0.58 (mid-range - run #18's 0.98 was a spike, not a level), stablecoin outflow essentially stopped (USDC -0.17%, USDT -0.02%), and the reward compound rate made a NEW TRACKED HIGH at 62.25% with zero of 73 retail claims going to an exchange. Run #12 OTC window backfilled (44,335). dataApi feed clean 5th run. 8/8 prior action items completed. |
| 20 | 2026-08-10 | **Retrospective re-netting proven, and circularity found to be roughly CONSTANT.** The run #17 peak window (Jul 13-20), re-queried three weeks later, returned identical gross figures with every router and feeder still resolvable: 1,284,688 gross was 68% circular, leaving **409,680 genuinely one-way**. Combined with run #19's 80% and this run's 69%, circularity is approximately constant across windows -- which means the runs #13-#18 gross series has the **right SHAPE and the wrong UNITS** (a ~3-5x overstatement of distribution volume), rather than being unusable as run #19 feared. Rule: restate magnitudes, keep directions; retrospective re-netting is a standing capability for any window inside API retention (~60 queries). Two-hop both-legs netting is now folded into the collector (`collect_run20.py`), so gross and net one-way are produced together every week. NET one-way is stored as its own baseline array PLUS a keyed `otc_net_one_way_measured_windows` map -- a non-contiguous historical window must never be appended to a weekly array (run #18's units lesson, applied to the time axis). **Bilateral inverse rule must be SUPPRESSED, not computed, when \|price change\| < 5%**: a +1.30% TVL move against a -0.37% price move yields a mechanical 3.50 that is pure small-denominator artifact; the report now states the rule is not evaluable and the confirmation count does not advance. **Pre-committed tests are now the primary output discipline** -- four resolved this run, three fired as predicted, and it is the first run in four with zero corrections of a prior headline. **Raise max_pages for high-frequency addresses and LOG page-cap terminations**: the whale_i 60-day trace silently stopped at the 12-page cap (600 txs, ~25 days of a requested 60), the same failure class as the run #17 pagination miss one layer down. |
| 21 | 2026-08-17 | **THE WEEKLY NETTING FRAME OVERSTATES DISTRIBUTION BY 55%, AND THE THREE-WEEK 'DIRECT-NODE UNWIND' NEVER HAPPENED - a run of four self-corrections.** (1) Wave #2 stopped: UPbit's feed collapsed -96% to 14,000 and the desks returned 130,000 to UPbit, so run #20's pre-committed escalation thresholds (net >300K, tranche >350K) both missed. That return leg exposed the frame bug - netting the wave feed-to-drain (Aug 3-17) gives 210,922 one-way against the 326,924 its two weekly nets sum to, because circularity crosses week boundaries; this week's 38% circularity against a 63-80% band is the diagnostic tell -> new rule: net over the wave, weekly nets are UPPER BOUNDS. UPbit's replenishment source, flagged in run #20 as unobserved, turns out to be the desks and their own feeders - the hub recycles through it. (2) The 'direct-node unwind' (~215K over runs #18-#20) is a measurement artifact: the staked-minus-delegated residual also holds delegation unbonding in flight, and ONE wallet's 229,865 unDelegate pair (149,585 from p2p_org_, 80,279 from a provider that went to zero locked, both zero-value txs with the amount in the data field, both confirmed unbonding via /accounts/{addr}/delegation) explains this week's entire +282,713 flip. Corrected, direct-node stake GREW +52,848 -> new rule + new instrument. The protocol Staking SC returns HTTP 400 on all transaction queries. (3) Run #20's 'first competitive fee cut in twenty runs' is withdrawn: egldstakingprovider went 15% -> 100% and procryptostaking 20% -> 100%, zeroing delegator APR, different owners, 50 nodes each, both still bleeding -> new rule: a fee change is not evidence of competition. A zero-yield signal moved 26% of one book but only 13 of ~1,124 users - the strongest confirmation of participation inertia yet. (4) 'MEX is stale-priced' is falsified: MEX/WEGLD is the #2 deepest pool at $291,459 (15.9% of DEX depth) on 125 trades/24h, and MEX has matched or beaten EGLD four weeks running with no mechanism identified. **Constructive**: EGLD +2.99% vs BTC -0.25% / ETH +1.82%, the first EGLD-specific up-week since run #16, achieved with the identifiable bid at literally ZERO (absorber and Coinbase Routing both recorded no transactions - run #20's reactivation was the maintenance transfer its sub-10K branch predicted) - direct evidence the marginal SELLER sets this price. DEX turnover rose a 2nd week (2.24% -> 2.93%) and ex-pipeline withdrawal breadth hit its highest reading (24 addresses / 111,683 EGLD, pipeline share 47% vs 84% in run #19). **Bearish counterweight**: bridged USDT -15.42% (100,287 tokens), 4x the prior worst weekly contraction, 9th run with no stablecoin inflow. Binance re-parked 118,440 hot -> staking custody in one traceable transfer (3,475,540, not delegated). Net one-way series BACKFILLED to five anchors (run #16 309,197 at 72% circular; run #18 114,877 at 63%). 'Unknown Whale I' cleared the 60% test (62.5% two-way with hub infrastructure) and is reclassified as OTC operator inventory, so its hub take is no longer counted as demand. XEGLD redemption traced through its callers - zero exchange destinations. Delegators 174,353 (+23, 9th flat week); zero qualifying new tokens for a 5th week (the one issuance was a 'Bitcoin' ticker impersonation). dataApi feed clean 7th run; page-cap logging shipped and reported nothing. 8/8 prior action items completed. |
| 22 | 2026-08-24 | **A +30.43% RALLY ARRIVED WITH DISTRIBUTION, AND THE FIRST OPERATOR DEREGISTRATION IN TRACKING.** EGLD $2.76 -> $3.60, the largest weekly move in twenty-two runs, but a BETA move (BTC +23.78%, ETH +30.67%; EGLD between them) with no EGLD-specific component. **The OTC pipeline restarted into it**: UPbit fed 297,000 EGLD against 14,000 the week before, gross throughput 767,206 (3.4x), net one-way 252,109 at 67% circularity (back inside the 63-80% band), and the desks RELOADED +49,292 to a record 109,857 - more loaded than delivered. Destinations resolve two hops to Bybit +132,402, Binance.com +81,652, Gate.io +28,346, with UPbit the sole net source: supply arriving at order books. Run #21's feed-resumption test fired on the standing-programme branch at ~2x its threshold, a week early. **Binance's staking custody drew down -300,000 straight into its hot wallet** in one traceable transfer - the bearish branch pre-registered since run #9, firing for the second time (run #15 was the first). **p2p_org_ called unStakeNodes**, taking 67,500 stake + 2,083 topUp to ZERO locked while keeping 50 listed nodes, 1,244 delegators and an APR of 0 -> new rule: a deregistered provider does NOT leave /providers; detect `locked == 0 with numNodes > 0`, and net it out of BOTH delegation TVL (87% of this week's -80,367) and the delegator count (1,244 of an apparent -1,311 'break' in a nine-week flat series; ex-p2p_org_ the base moved -67). **The 229,865 EGLD unbond did not move** - both legs completed or nearly completed unbonding and NEITHER was withdrawn -> new rule: destination tests need a no-action branch with a time bound, or a counterparty doing nothing produces an unresolvable test. **Run #21's blanket weekly-netting rule is NARROWED**: the July episode (Jul 6-27) re-netted feed-to-drain gives 829,863 against 833,754 summed weekly - 0.47% apart, so weekly framing was ADEQUATE there; the August wave (Aug 3-24) still overstates 47.7% because it straddles a boundary -> test the wave, do not assume the frame. **Run #21's '+52,848 corrected direct-node' is WITHDRAWN**: 70,498 EGLD of fresh unDelegations across the ten largest-moving providers ALONE, plus p2p_org_'s 69,583, exceed the 114,046 residual -> publish null, not a smaller number. **Demand instruments inverted against each other**: DEX turnover TRIPLED to 10.83% (volume +328%, depth +15.6%, third consecutive rise, far past the 3.5% threshold) while the identifiable bid read exactly ZERO for a second week -> new rule: adjudicate, do not present both; turnover covers a venue and is price-independent, the bid is one wallet. **Every holding-side instrument de-risked into strength**: compound rate 57.03% (lowest of nine, third consecutive fall, institutional tier selling 3 of 4 claims - the first tier ever to lead with selling), Hatom Lending EGLD-TVL -8.39% (third up-week inverse confirmation at ratio 0.28, BELOW the 0.30 capacity-exhaustion threshold), USH burned -3.43% INTO the rally, and zero measurable LSD subscription. USDT recovered +0.44%, resolving run #21's -15.42% as one desk. MEX matched EGLD for a 5th week (+9.8pp cumulative) and BOTH candidate mechanisms were eliminated - supply -0.151% and pool depth grew with the market. **Silent-failure lesson**: the provider join used the wrong key (previous.json stores IDENTITY, the API stores ADDRESS), reporting 79 phantom 20K+ movers and zero unDelegate callers without erroring -> assert a match rate on every cross-snapshot join. Also new: SWTAO's price nulled on /tokens/{id} through four retries while the LIST endpoint had it live at $305.80 -> check the lists before deriving an estimate. Whale I's largest external counterparty resolved as a SECOND WALLET OF THE SAME OPERATOR, closing the classification. Withdrawal-breadth pipeline share 88.3% (was 47%), highest since run #17. Zero qualifying new tokens for a 6th week. 8/10 prior action items completed. **Caught post-deploy and fixed in-run**: both gates passed a report carrying `corrected_direct_node_egld: null` (the honest value) and the deployed dashboard rendered BLANK - `formatEgldBare(null).toLocaleString()` unmounted the React tree. The validator now rejects any present-but-null required field outside an explicit NULLABLE_REQUIRED allowlist, and the card handles the null case. Standing recommendation: end the publish gate with a headless render check, because schema validation has never proven a page renders. |
| 23 | 2026-08-31 | **RUN #22's HEADLINE WITHDRAWN, AND THE PIPELINE ACCUMULATED FASTER THAN IT DISTRIBUTED.** (1) Applying run #22's own deregistration signature BACKWARDS over the stored archive found TWO operator exits it had missed - ledgerbyfigment (170,808 EGLD, 3,961 delegators, run #13 window) and stakedinc (whole archive) - so "the first operator deregistration in tracking" is withdrawn; p2p_org_ was the third and completed its exit this run (removeNodes x11, numNodes 50 -> 0). Root cause: previous.json stored only locked>0 providers, so a provider going to zero could never register as an event; now stores the full 187-entry list. New rule: run a newly invented detector over the archive in the same run it is invented. (2) That backfill turns participation inertia into a MEASURED CONSTANT across three durations - ledgerbyfigment -2.0% of delegators over 11 weeks at 0% APR, stakedinc -0.3% across the archive, p2p_org_ 2 unDelegate calls from 1,244 users - against 100%-fee books falling 20-52%. Capital responds to price; people do not. (3) OTC: UPbit tranche 460,000 (series 14,000/297,000/460,000, 3x the escalation threshold), 272,396 net one-way delivered to FIVE venues (Bitget new), AND desk inventory ended +156,356 at a RECORD 266,213 - the first week the pipeline accumulated faster than it distributed. Wave #3 (Aug 17-31) nets 371,179 vs 524,505 summed weekly, a 41% overstatement predicted in advance by 62% circularity below the 63-80% band. (4) BINANCE IS A DESK FEEDER: custody -196,758 (2nd week, -497K over two) -> hot wallet -> 135,003 into the desks via the run #19 and #20 feeders. The custody watch and pipeline watch are one instrument. (5) The identifiable-bid REPAIR returned a decisive negative - all 14 desk terminals are zero-balance routers retaining 1.7% of 505,597 EGLD - so the instrument is RETIRED. (6) EGLD +6.39% to $3.83 while BTC -0.97% and ETH -1.07%, an EGLD-specific decoupling. (7) Three silent-failure defects found: an invalid hardcoded address in the collector (HTTP 400 -> empty list -> fabricated "zero"), a pagination helper that cannot distinguish error from empty, and HTTP 429s from exceeding the rate limit with the new all-provider scan. (8) First full-set unbonding scan: 151,443 EGLD from 300 callers across 107 contracts, 2.1x the ten-provider partial. (9) 8 of 8 pre-committed tests resolved, 7 as predicted (87.5%); the one inconclusive failed on non-contiguous branches - the second consecutive run to lose a test to a specification defect. | **(post-publication reconciliation)** Re-queried the four sources recorded as failed: three were transient and already recovered by the follow-up pass — they were double-counted as both failure and success, so the header said '4 failed' when one thing was missing; `metadata.data_sources_recovered` now separates them and the header reads ok / retried / missing. The fourth, `/tokens/WTAO-3ec9c0`, is a WRONG IDENTIFIER the collector has carried since run #13, 404ing on all eleven runs since; the live token is `WTAO-4f5363`. That withdraws run #23's own 'accumulator fallback permanently unavailable' claim and run #14's attribution of the same gap to the dataApi feed. **(liquid-staking discovery)** Built `scripts/discover_liquid_staking.py` after an operator flagged an untracked LSD. The delegation-side scan found nothing because SC-to-SC `delegate` calls are smart-contract results invisible to `/transactions`; the token-side chain (token -> `owner` -> `/delegation`) works in ~60 calls. First sweep found THREE untracked protocols - SALSA (LEGLD, 6,451 EGLD, 382 holders), Dinovox VoxEGLD (1,757 EGLD) and VestaX (VEGLD, 1,121 EGLD, 439 holders) - plus JewelSwap labelled but never measured. The largest miss was not the one reported.
| 24 | 2026-09-07 | **THE OVERHANG WAS DELIVERED, AND THE PRICE ROSE 17% THROUGH IT.** (1) Desk inventory 266,213 -> 96,114 (-64%) while the desks pushed a RECORD 536,459 EGLD one-way to order books (z=+4.60sigma, 31% past the run #17 peak of 409,680); wave #3 netted feed-to-drain across Aug 17 - Sep 7 is 878,809, more than double the largest wave previously tracked. Run #23's pre-committed drain test fires on its sub-120,000 branch, and its CANDIDATE regime shift on the same number is correctly REJECTED - the two-week promotion rule earned its keep. (2) EGLD +16.97% to $4.48 with BTC +0.36% and ETH +0.20%: a record delivery absorbed into a record up-week, and NO tracked demand instrument identifies the buyer (DEX volume -27.1% in EGLD, LSD supply flat a 7th week, staked ratio at an archive low, identifiable bid zero a 4th week, and 42% of the ex-pipeline withdrawal value is two wallets, one of them Binance hot-funded). Named as a gap in the model rather than filled with a story; the top recommendation is now to build an exchange-side demand instrument. (3) BINANCE'S FEED IS A STANDING PROGRAMME BUT NOT CUSTODY-FUNDED: hot wallet -> known OTC feeders 97,390 EGLD in a page-capped 4.4-day window (>50,000 branch) while staking custody REVERSED +372,434 after two weeks of -497K. The run #22 balance-based version of this test would have read backwards; the run #23 flow-based re-specification resolved on the first pass -> rule: specify a routing test on what a wallet SENDS, never on what it HOLDS. (4) THE DEREGISTRATION COHORT IS 82 CONTRACTS, NOT THREE: the widened signature matches 82 zero-stake contracts carrying 28,032 delegator records (14.0% of all records), but only FOUR have an observed transition inside the 16-snapshot archive and only ledgerbyfigment (-7 users, 47 inbound txs) shows any activity -> rule: a detection signature needs a recency qualifier; deregistration means an observed transition, not a zero reading today. (5) A STORAGE CHANGE ALMOST BECAME A HEADLINE: run #23's switch to storing the full /providers list makes the naive delegator WoW read -28,141, entirely artifact; the assembler now filters previous.json to locked>0 -> rule: recompute on a common basis across any snapshot-schema change. (6) THE ABSORBER RETENTION FIGURE WAS WRONG BY CONSTRUCTION for two runs (received = max(7d, wave) minus forwarded = 7d only); on the balance basis the 14 terminals hold 15,534 EGLD against 1,748,893 received -> rule: never subtract one window's flow from another's. (7) Two 100%-fee providers REVERSED their fees (100% -> 50% and 100% -> 35%, APR restored) and still lost book and users - restoring a yield does not bring capital back within a week. (8) The compound rate REVERSED to 62.05% (highest of eleven) in the week of the record delivery, resolving run #23's drift test on the 'stabilised' branch - the first of three attempts at that question to resolve on the data rather than on a specification defect. (9) THIRD consecutive contraction in the wrapped-dollar base (USDC -1.65%, USDT -2.39%) while USH MINTED +5.23%, reversing two burns: cash out, leverage in, and the run #23 claim that two burns made a behaviour is withdrawn. (10) JEXchange's aggregator address was STALE for four runs - the live router, re-derived from the fees contract's inbound callers, does 11,802 transfers a week -> rule: a tracked contract reading zero while its neighbours do not is an address problem first. (11) Infrastructure: exponential backoff and error-aware pagination folded into the main collector (zero 429s, zero paged errors on the largest run yet); the pre-flight validator extended to collector source caught run #23's invalid Binance literal on its first run; 16 busy provider contracts re-paged at 30 pages. 6 of 6 resolvable pre-committed tests resolved as predicted (100%); 13 of 13 prior action items completed. | **(post-publication reconciliation)** Two of the three published failed sources were re-examined: the Binance hot wallet was genuinely truncated (1,000-tx budget covering 4.4 of 7 days) and re-queried in per-day slices, taking hot-to-pipeline from 112,126 to 255,442 EGLD - 48% of everything the desks delivered one-way, and a 2.3x undercount on a figure that resolved a pre-committed test; the 16 'page-capped' provider scans were the shallow first pass and had already been re-paged at 30 pages, so that caveat was false and is withdrawn. Only the known-bad WTAO-3ec9c0 control remains in data_sources_failed.
| 25 | 2026-09-14 | **xEXCHANGE PAUSED ITS MEX/WEGLD POOL AND THE PIPELINE WAS PUT IN MARKET SCALE.** (1) The MEX/WEGLD pair (#2 deepest pool, $442,977) was paused 2026-09-13 16:43 UTC by the router owner. It vanished from /mex/pairs and /mex/economics priced MEX at $0. HMEX supply +672%, 172 failed txs. The hourly chart built for the dashboard showed MEX was already 1.7x before the pause; the first draft's 'pause, then spike' came from daily closes. New rule: read venue state from the contract, not from API absence; exclude HMEX from lending TVL. (2) First exchange-side instrument (CoinGecko ±2% depth + 7d spot volume): delivery is ~2% of CEX turnover, which withdraws run #24's 'invisible bid'. (3) Wave #4 confirmed (UPbit 372,000; net one-way 401,353; desks 56,596; Aug 17 - Sep 14 netted 1,336,721). (4) Staked ratio 46.55%, through the 46.80% branch, while delegation TVL rose and new unDelegations fell by two-thirds. (5) Compound rate 49.44%, first reading below 50%, claims held not sold. (6) Traps caught before publication: provider identity renames (cslabsio -> chainstatelabs, 177,587 EGLD phantom exit), HMEX priced off a frozen pool, a rate-limited 4-provider reward sample. (7) Largest unattributed feeder resolves to Bybit + Gate.io. (8) Dollar-base promotion withdrawn. Tests: 6 resolved (4 as predicted, 1 against, 1 inconclusive), 5 open. |
| 26 | 2026-09-21 | **THE CHAIN HALTED AFTER A VM EXPLOIT, AND EVERY BALANCE METRIC HAD TO BE NETTED.** (1) MultiversX produced no block after 2026-09-19 07:41 UTC. One wallet ran 30 doubling deposit rounds (31 compound calls) against its own contract, ended with 41.3M EGLD (plus 25.6M in the contract, over 2x total supply) and fanned out 9.81M through 12 fresh wallets; 4.86M reached Binance.com, KuCoin and MEXC. MultiversX: attempted exploit of a VM-level atomicity issue, fix on a shadow fork, targeted recovery planned. New rules: check liveness first; check balances against total supply (audit check 9); net incident balances and store net in previous.json. (2) Raw exchange flow +4,913,831, net +53,957. (3) The cash-out route ran through Unknown Whale I, and its OTC-operator label is withdrawn. (4) Hatom's MEX recovery sold 270B MEX of seized collateral through a pause whitelist on the paused pools; EGLD market refilled to 112,295; pools resumed Sep 17, a day late. (5) Pre-halt pipeline quiet: 64,665 one-way, 79% circular; wave #4 netted 467,107. (6) Compound back to 62.68%; withdraw amounts decoded for the first time (108,941 EGLD). (7) Address-poisoning lookalikes of both desks are dusting the routers. Tests: mex-incident-recovery as predicted, compound-regime against, delivery-price-relevance not evaluable. |
| 27 | 2026-09-28 | **THE CHAIN RESTARTED ON A ROLLBACK, AND THE EXCHANGE RAILS STAYED SHUT.** (1) Restart 1 Sep 23 16:35 (18 minutes), restart 2 Sep 24 15:30; every shard rolled back to Sep 19 06:37:45 and 1,597 non-exploit txs from the rolled-back hour were never replayed. Exploit balances 2.55 EGLD; desks and Binance custody equal to the EGLD. halt-recovery-clean resolved AGAINST (broader rollback). (2) New collector liveness gate; 3.71 live days in the window. (3) One EGLD send across 20 tracked exchange wallets since restart (a replay): closed-book week, exchange/OTC/order-book readings kept out of the baselines. (4) EGLD +5.66% vs BTC -2.61%; Upbit +32% premium on 77% of volume. (5) UnDelegations ~117K/week pace after restart; staked ratio 46.48% (staked-ratio-floor: settled lower, against). (6) Hatom EGLD market +13,442, no liquidation wave; USDT -4.32%, USDC -2.26%. (7) Wave #4 closed at 467,107; a re-net gave 618,762 through venue-resolver label drift. (8) Exploit wallet sprayed its last 10.7 EGLD to 105 wallets on Sep 27. Tests: 3 resolved (0 as predicted, 3 against), 4 open; new korea-premium-arbitrage and post-restart-exit-wave. |
| 28 | 2026-10-05 | **RAILS REOPENED VENUE BY VENUE; THE EXITS WENT THROUGH THE DEX AND THE BRIDGE.** (1) First full live week since the halt. Value-bearing rail counts (new rails_run28.py): open both ways at Tokero (Sep 28-29), Crypto.com (Oct 2; first published as Sep 29, corrected: the Sep 29 flows were its internal 02:00 staking sweep), Bitget (Oct 3-4), Gate.io (Oct 4); Binance.com deposit-only from Sep 29 (32 deposits, 4,240 EGLD, 0 sends); UPbit, Bybit, Coinbase, MEXC, KuCoin closed. Net exchange flow +19,442, partial-rail, not appended. (2) Gate.io's first deposit hour: five OTC Desk->Gate.io routers delivered 12,184 EGLD loaded Sep 18-19 and stranded 16 days; desks idle at 46,637 for a third week. (3) The largest post-restart unDelegator withdrew and sold 26,678 EGLD via XOXNO/xExchange and bridged 111,274 USDC to Ethereum at $4.17 (~9% below CEX); 66% of the USDC burn. (4) post-restart-exit-wave resolved AGAINST (59,094 < 90,000: one-off burst); 393 withdraw calls returned 83,604. (5) Upbit premium 32.4% -> 11.7% with Upbit still closed, share 77% -> 20%; Upbit review Oct 19-23. EGLD +2.68% vs BTC +3.82%; CEX 7d volume 12.99M -> 4.79M EGLD. (6) Staked ratio 46.27%, first print below 46.30%; compound back to 58.28% (8/8 after a retry). (7) venue_of() fixed (category + explicit map); global 4 req/s budget added, still ~40 429s. No MultiversX technical report as of Oct 3. Tests: 1 resolved (against), 5 open; new otc-pipeline-resumption and upbit-premium-decay. |
| 29 | 2026-10-09 | **BINANCE REOPENED, THE UNSTAKED EGLD WENT TO IT, AND THE PRICE FELL 14%.** Off-cadence 4-day window (Oct 5 -> Oct 9). (1) EGLD $4.60 -> $3.95 (-14.13%) vs BTC -4.39%, ETH -8.92%; the slide started Oct 7. (2) Binance.com sent its first EGLD withdrawal Oct 9 08:04 UTC (196 withdrawals, 21,535 EGLD) and took 124,524 EGLD of deposits from 114 senders; three wallets supplied 100,982. (3) Two meria withdrawals (27,970 EGLD, Oct 6) fed a 35,949 EGLD Binance deposit: with a CEX rail open the traced exit route switched from DEX+bridge to the exchange. A drafted 'Figment exit to Crypto.com' was dropped: the sender was Crypto.com's own sweep wallet. (4) UPbit OTC desk first post-halt send Oct 6 (5,745) and a 14,000 UPbit reload Oct 8; desks 54,893. (5) Upbit premium 11.7% -> 15.4% with UPbit closed: upbit-premium-decay resolved against. (6) Staked ratio 46.08% (new low); compound 60.85%; Hatom EGLD market -30,848. Rules: label every flow with its window length and keep short-window flows out of weekly baselines; sub-1-EGLD receives are dust, not deposits; check the sender against known-addresses before calling a withdraw-to-exchange transfer an exit. Tests: 1 resolved (against), 6 open; new binance-deposit-persistence and exit-route-cex. |
| 30 | 2026-10-12 | **BINANCE MOVED ITS OWN STAKE; COINBASE AND BYBIT REOPENED.** ~2.7-day window (Oct 9 21:00 -> Oct 12), back on Monday. (1) Binance's de-staking wallet unDelegated 320,002 EGLD from binance_staking (399,100 -> 79,328) at 06:16 UTC Oct 12, 94% of the window's 340,941 unDelegated; unbonds ~Oct 21. Four hours later the Binance.com hot wallet sent 161,137 to Binance Staking custody (3.65M, series high). (2) Net of that internal send, Binance.com customers deposited 106,259 and withdrew 52,072 (+19.8K/day): binance-deposit-persistence AS PREDICTED. New rule: net an exchange's own treasury moves before reading customer flow. (3) Coinbase reopened Oct 10 22:26; within minutes Whale B -> Coinbase -> routing wallet -> Mega Whale (+120,172), the April bilateral pattern; Bybit reopened Oct 12 10:18. Five venues open both ways; UPbit still closed for withdrawals (premium 18.8%, Upbit 18% of volume from 8%). (4) Collector-side exit scan of every withdraw > 3,000 EGLD (3 calls): none to a CEX (re-delegated, held, internal); exit-route-cex INCONCLUSIVE (no exits to route). (5) Unknown Whale I: 0 inbound with four major venues open, unknown-whale-i-is-exchange resolved AGAINST. (6) Hatom EGLD market -12,786 more; 46 redeems, 0 liquidations since Oct 5 (suppliers, not liquidations). (7) OTC desk terminal erd1y27r22 resolved: a nonce-1 holder of 5,836 EGLD. (8) EGLD -3.54% vs BTC +0.15%, third window trailing BTC. Tests: 3 resolved (1 as predicted, 1 inconclusive, 1 against); 2 registered (binance-undelegation-destination, mega-whale-coinbase-leg). Process: first collector launch stalled ~5h (buffered output) and was re-run unbuffered; the new exit classifier had a withdraw-as-redelegate bug, fixed before publication. 6/6 prior action items completed. |
| 31 | 2026-10-15 | **SUPPLY KEPT ARRIVING AT THE REOPENED VENUES.** ~2.8-day window (Oct 12 14:48 -> Oct 15, Thursday). (1) EGLD -7.09% to $3.54 vs BTC -1.60%, ETH -5.84%: fourth window trailing BTC, -23% since Oct 5 ($4.60); z -2.25. Binance bids within 2% $37,310 (from $45,076) while 7-day CEX spot volume rose to 6.14M EGLD. (2) Tracked exchanges +42,939 EGLD (Binance +19,600, Coinbase +11,215, Crypto.com +6,468, Bybit +3,730, Gate.io +2,370); about +7,200 after removing run #30's tail deposit and one cross-venue wallet's 20,542 into Gate.io. Net inflow in all four windows since Oct 5: pre-committed reopening-supply-overhang. (3) De-duplicated Binance.com customer flow +1,838 (+666/day), from +19,776/day: the deposit lead faded. (4) Binance's 320,002 unbond still pending (/delegation: matures ~Oct 21 16:14 UTC). (5) ninjastaking -26,445 from one 26,699 unDelegate by erd1me5hmqt5qg (registered ninjastaking-exit-destination); 76 wallets unDelegated 60,687 in 2.8 days. One withdraw > 3,000, to a personal wallet. (6) USDC -79,801 (-1.10%), above the 50,000 bridge line; third straight decline. (7) Upbit premium 18.8% -> 13.6%, volume share 18% -> 11%; UPbit no EGLD flow, 4 depositors since restart. (8) OTC desks silent; otc-pipeline-resumption resolved INCONCLUSIVE (UPbit closed through run #31). (9) Hatom EGLD market -2,161 only; 0 liquidations on a -7% window. Compound 59.40%. Rules: de-duplicate rail windows against the previous rail pass (17-minute overlap caught, 15,179 EGLD deposit); confirm pending unbonds from /delegation; quote exchange flow raw and ex cross-venue wallets. Tests: 1 resolved (inconclusive), 2 registered, 6 open. 5/6 prior action items completed (full 7-day window not possible on a Thursday firing). |
| 32 | 2026-10-19 | **THE OVERHANG WAS REAL; THEN IT STOPPED MOVING THE PRICE.** ~4.2-day window (Oct 15 09:08 -> Oct 19) plus a full 7-day rail pass from Oct 12 15:05. (1) 7-day rails: tracked exchanges +54,201 EGLD raw, +34,049 ex cross-venue wallets, EGLD -5.8% vs BTC -0.6% (-5.1pp): reopening-supply-overhang RESOLVED AS PREDICTED (balance-basis equivalent ~+20,061, thin margin). (2) Last 4.2 days: EGLD +1.41% to $3.59 vs BTC +0.98%, first non-negative relative window since run #27, while exchanges still took +12,843 (~3,000/day ex cross-venue, same pace as run #31): absorption. Registered overhang-absorbed. (3) Largest deposit 12,223 EGLD from labelled Binance funder erd1hhvfrw via a fresh nonce-1 hop (erd1rgm4td29). (4) Cross-venue wallets moved 38,440 between Binance/Bybit/Gate.io and kept none. (5) Binance 320,002 unbond still pending (matures Oct 21 16:21); ninjastaking exiter's 26,699 matures ~Oct 23, but it re-delegated 5,000 of a 7,071 withdraw and repaid Hatom USDC. (6) 108 wallets unDelegated 51,891 (~86K/week), no single large exit; 176 withdraws returned 27,404. (7) USDC +28,384: wrapper in 82,225 / out 53,842 (42,496 to BSC); top unwrappers sold no EGLD. (8) Whale B withdrew 8,628 from Coinbase; mega-whale-coinbase-leg RESOLVED INCONCLUSIVE. (9) Hatom EGLD market +1,622, repayments 31 vs borrows 23, 0 liquidations. Upbit premium 13.6% -> 10.6%; review Oct 19-23 open. Compound 60.93%. Rules: fixed 7-day rail pass next to an off-cadence window; cross-venue netting on rails; stablecoin supply attributed to bridge flows by chain; never read label-keyed console summaries. Tests: 2 resolved (1 as predicted, 1 inconclusive), 1 registered, 5 open. 4/6 prior action items completed (both unbonds mature after this run). |
| 33 | 2026-10-22 | **BINANCE'S UNBOND WENT TO CUSTODY; KOREA BOUGHT THE INFLOW.** ~2.7-day window (Oct 19 14:26 -> Oct 22 07:28, Thursday) plus a trailing 7-day rail pass (interim). (1) Binance's 320,002 EGLD unbond, withdrawn Oct 22 09:15 UTC, went 100% (320,000) to Binance Staking custody (now 3,974,671), not the hot wallet: binance-undelegation-destination RESOLVED AS PREDICTED (re-allocation). The send landed after the 07:28 balance read; staked should step down ~1pp at run #34 unless re-staked. Registered binance-custody-hold. (2) EGLD +2.51% to $3.68 vs BTC +0.19% (+2.3pp), the second window ahead of BTC, while tracked exchanges took +16,237 (~6,000/day, from ~3,000). Trailing 7d +32,108 ex cross-venue on +2.8pp: overhang-absorbed interim 'no conclusion'; its own window resolves at run #34. (3) Half of Binance.com deposits (25,000 of 49,453) came from erd1hhvfrw via a second one-shot hop (erd1rcty49, nonce 2), funded through erd1079hvt0 by Unknown Whale erd1hl5y4a (220,695). (4) Upbit 47% of global 24h volume (from 8%) at a 12.2% premium during its caution review; no decision published by Oct 22; UPbit moved no EGLD. (5) Unbonding ~20K/week (7,887 in 2.7 days, largest 1,000) from ~86K; delegation TVL +20,762; compound 62.03%. (6) USDC +93,649 (+1.30%), wrapper in 125,023 / out 36,127. (7) 10,004 EGLD Binance withdrawal supplied to Hatom's EGLD market within six minutes (market +4,759). (8) OTC desk relayed 5,302 Binance feeder -> Gate.io router. Rules: caffeinate background passes (host idle sleep cost ~5 h); rail deposit floor 10 EGLD (Bitget dust); internal staking moves off the rails; store post-transfer custody balance. Tests: 1 resolved (as predicted), 1 registered, 5 open. 4/6 prior action items completed (ninjastaking and overhang-absorbed windows not yet mature). |
| 34 | 2026-10-26 | **THE FLOW SIDE OF THE OVERHANG ENDED; THE PRICE DID NOT FOLLOW.** ~4.4-day window (Oct 22 07:28 -> Oct 26 16:03). (1) EGLD -10.87% to $3.28 vs BTC -2.33% (-8.5pp) while tracked exchanges lost -32,129 EGLD ex Binance's internal 320,000 custody move (+287,871 raw): KuCoin reopened customer withdrawals Oct 23 (-14,746), Bybit -14,743, Binance.com -12,407. overhang-absorbed resolved INCONCLUSIVE on its fixed rail window (Oct 19 14:40 -> Oct 26 14:40): net -15,453 ex cross-venue passes, EGLD -7.9pp vs BTC fails. (2) Upbit extended its caution review to Nov 16-20 (Oct 23 notice); Upbit 90% of global volume at a 20.6% premium. korea-premium-arbitrage retired; upbit-premium-on-decision registered. (3) Staked -385,166 (ratio 44.74%, -1.28pp): 320,002 is Binance's unbond into custody (custody held, no outbound), as forecast. (4) ninjastaking-exit-destination resolved AGAINST: 15,000 of 26,699 re-delegated to ninjastaking (56%); the rest, plus borrowed EGLD, swapped into stablecoins supplied on Hatom. (5) Seller chain erd1hl5y4a -> erd1079hvt0 -> erd1hhvfrw delivered 37,223-55,801 to Binance since Oct 9, none this window. New rules: fixed-window rails with matching price endpoints; patch every previous.json field a straddling transfer touches; trace exiters for the whole window. Tests: 3 resolved (0 as predicted, 1 against, 2 inconclusive), 2 registered (upbit-premium-on-decision, outflow-bottom). |

| 35 | 2026-11-02 | **Lean assembler; exchange outflow was two venues' halt backlogs.** 7.0-day window. EGLD +3.7% vs BTC -3.5% (+7.2pp). Exchange wallets -205,817 (KuCoin -149,563, MEXC -54,886); Binance hot -> custody 309,906 is internal and must be netted at entity level. outflow-bottom resolved 'bottoming', binance-custody-hold 'held'. Korea premium 14.2% (from 20.6%). The run #34 8-script assembler was replaced by assemble_run35_report.py + assemble_run35_stage2.py, which drop sections not re-collected (otc_pipeline, halt_recovery, unbonding_in_flight) instead of carrying stale text; defi_tvl/lsd_supply not restated this run. |
| 36 | 2026-11-09 | **BINANCE'S RAIL WENT DARK; THE KUCOIN BACKLOG WAS ONE WALLET.** 7.05-day window. EGLD -11.5% to $3.01 vs BTC -3.4% (-8.1pp). (1) Binance.com: 0 deposits, 0 withdrawals; hot wallet silent since its Oct 29 23:05 sweep of 309,906 to custody (3 EGLD left); 15 recent depositors also silent, so paused rail, not a new address. Spot trading continues. (2) Tracked exchanges -86,702 (KuCoin -40,396, Bybit -16,734, MEXC -15,014 withdraw-only, Gate.io -8,015) with price down: bottom-confirms INCONCLUSIVE. (3) KuCoin withdrawals traced one hop: erd15ku2r2j6 took 168,359 (deposited 145,443 in July) and holds; ex that, daily outflow fell under 400 EGLD. kucoin-backlog-decay INCONCLUSIVE (middle band; premise wrong). (4) Unknown Whale I moved 112,634 to an internal vault. (5) TVL restated from token market caps (two-week basis): Hatom Lending $5.86M, Hatom LSD $3.45M. Rules: read a zero-flow venue's hot-wallet last-tx time before calling it balanced; decompose venue outflow by withdrawer before calling it a backlog; filter zero-value poisoning dust. Tests: 2 resolved (both inconclusive), 2 registered (binance-rail-reopens, kucoin-whale-holds). 5/6 prior action items completed. |
| 36b | 2026-11-09 | **NUMBER AUDIT.** Post-publish audit (run #36): the lean assembler deep-copies last week's report, so any field it does not recompute ships stale. Before publishing, diff the new report against the previous one and treat every unchanged numeric as suspect (run #36 found stale legacy protocols, DEX turnover, four LSD TVL rows, the MEX incident block, a wrong XOXNO LSD transfer count, and a mislabelled window start). Incident-only dashboard graphics (MEX pause timeline, Binance unbond countdown) retired; OTC section now hidden when a report has no OTC data. |
| 36c | 2026-11-13 | **STALENESS FIX (long term).** Three parts: (1) `scripts/check_staleness.py`, layer 4 of the new single gate `scripts/prepublish.sh`, fails on floats/narrative identical to last week's report and on placeholder text; genuine carries go in `data/carry_declarations.json`. Proven on run #36's first publish (all stale fields caught) and its corrected version (passes). (2) `scripts/report_template.py`: `blank_template()` replaces `deepcopy(last_report)` so forgotten fields are visibly missing, not stale (rebuilding run #36 with it surfaced one more unrecomputed field). (3) `load_previous()`/`archive_previous()` + `data/previous_history/`, so re-running an assembler after the updater no longer diffs a week against itself. |
| 37 | 2026-11-16 | **BINANCE REOPENED ON A NEW HOT WALLET AND MOVED 2.26M EGLD OUT OF STAKING CUSTODY.** 6.95-day window. EGLD -14.3% to $2.58 with BTC -13.9% (-0.4pp): a market drop. (1) Binance hot wallet 2 (erd1ts0g6r0h), first transaction Nov 9 18:29 UTC, 10.8 days after the old wallet went silent: 1,592 withdrawals (204,493 EGLD), 396 deposit sweeps (174,725); binance-rail-reopens AS PREDICTED. (2) Nov 12: custody -> Binance.com erd1ylwusw 2,264,611 (custody exactly 2,000,000); internal, Binance entity -29,768. (3) Tracked exchanges +36,358, first net inflow in three windows; 76,720 of Bybit/Coinbase inflow was Binance withdrawals relocating; top-100 wallet erd1rlqdj67qxp deposited 43,586 to Binance. KuCoin deposits resumed; MEXC withdraw-only a third window. (4) kucoin-whale-holds AS PREDICTED (168,358, no outbound). (5) Staked +86,327 in the drop; delegators -307 (10th straight decline). (6) USDC bridge: 301,421 unwrapped vs 16,986 wrapped; USDC supply -1.61%. (7) Hatom borrow join built: 15 of 51 borrows were loops by 3 wallets; idle EGLD -20,922; 0 liquidations. Korea premium 19.8%; Upbit decision window Nov 16-20 open, nothing announced. Rules: follow custody's outbound when an exchange reads dark; net internal moves both directions; trace gaining venues' depositors one hop; category-check prefix roll-ups; conservation branch in the >5% audit rule. Tests: 2 resolved (both as predicted), 2 registered (binance-backlog-fades, binance-reserve-stays). 7/7 prior action items completed. |
| 38 | 2026-11-23 | **BINANCE'S REOPENED RAIL IS AN EXIT: NET 104,559 EGLD OUT, WITH A TWO-DAY WITHDRAWAL PAUSE.** ~7-day window. EGLD -10.1% to $2.32 vs BTC -4.7% (-5.4pp); new low for the series, below the $2.55 June-August floor. (1) Hot wallet 2: 205,572 withdrawn, 101,013 deposited; no withdrawals Nov 18-19, 114,410 on Nov 20 after a 50,000 top-up from the 2.13M reserve. binance-backlog-fades AGAINST; binance-reserve-stays AS PREDICTED. (2) 108,004 of the withdrawals reached Bybit, Gate.io and Coinbase within one hop; tracked books -37,011. (3) Hatom: 70 of 94 borrows were loops (45,645 EGLD, first decoded sizes) by 4 wallets; idle EGLD 55,973 -> 15,477; 0 liquidations; USH -8.2%. (4) Upbit extended its caution to Dec 14-18 (premium 18.1%); test re-dated once. (5) Staked +2,307; delegators -49 (11th straight); USDC -2.9% (net bridge unwrap 242,835); MEX z -4.27. (6) API nulls on three Hatom tokens and a $462 WTAO pool price; derived with CoinGecko TAO. erd1rlqdj67qxp first tx is 2024-10-29 (corrected). Rules: external price check on fallback bases; borrow sizes from results; daily view before reading an exchange's weekly net. Tests: 2 resolved (1 as predicted, 1 against), 2 registered (binance-outflow-persists, hatom-loops-unwind-without-liquidation). 6/6 prior action items completed. |
| 39 | 2026-11-30 | **UPBIT RAN ITS OWN EGLD MARKET; BINANCE KEPT LEAKING.** 7.0-day window. EGLD -5.6% to $2.19 vs BTC -3.1% (-2.5pp), a new low. (1) Upbit (deposits closed) hit $7.42 on Nov 24 vs $2.24 global: +232% on $117M of volume in a day; 60% premium at collection. No trigger found. (2) Binance hot wallet 2: 148,328 out, 79,459 in, net 68,869; no pause; reserve drew 80,000 (2,054,313 left, ~30 weeks at this pace). binance-outflow-persists AS PREDICTED. The Nov 18-19 pause was Binance-only (Coinbase and Gate.io paid both days). (3) Gate.io -69,015, mostly 81,747 to fresh wallet erd1nl5fcr6 (first tx Nov 26). (4) Hatom: 0 borrows (last Nov 21), 145 EGLD repaid, 0 liquidations; idle EGLD 5,712 after the Oct 20 Binance-funded supplier exited 9,208. hatom-loops-unwind-without-liquidation AS PREDICTED on the threshold (loops frozen, not unwound). (5) unDelegated 92,015 by 190 (equinoxecapital 18,000); staked -17,578; delegators -67 (12th straight); compound 59.9%. (6) USDT -6.1%, USDC -0.6%. Rules: closed-deposit venue is its own market; fallback in the pipeline; venues matched by address (a label rewrite had dropped 2.05M); lending cash read from /transfers. Tests: 2 resolved (2 as predicted), 3 registered (upbit-squeeze-deflates, binance-reserve-draw-continues, gate-fresh-wallet-identity). 6/6 prior action items completed. |
| 40 | 2026-12-07 | **MARKET-WIDE DROP; UPBIT SQUEEZED AGAIN; HATOM LOOPS STARTED TO UNWIND.** 7.0-day window. BTC -18.4% to $48,567, ETH -9.2%, EGLD -14.6% to $1.87 (+3.7pp vs BTC), a new low and the 5th straight decline. (1) Upbit (deposits closed): premium 46% -> 24% (Dec 2) -> peak +136% on Dec 4 ($4.98 vs $2.11) on $39.6M and $35.9M of daily volume; 62% at collection. upbit-squeeze-deflates AGAINST. (2) Binance hot wallet 2: 206,394 out, 166,464 in, net 39,930 (smallest of four); 129,785 withdrawn Dec 4-5; reserve sent 100,000 on Dec 5 (1,954,313 left). binance-reserve-draw-continues AS PREDICTED. (3) Hatom EGLD market: 0 borrows, 49 repayments of 23,545 EGLD, 1 liquidation (5,860); the Nov 24 exiting supplier re-supplied 14,687; USH -12.7%. (4) USDC bridge unwraps 750,406 vs wraps 185,720; wrapped USDC -3.1%. (5) Gate.io's fresh wallet erd1nl5fcr6 runs as its hot wallet (52 senders, 34 receivers, old wallet idle); pinned to Gate.io in both weeks (-2,290, not +58,373); gate-fresh-wallet-identity INCONCLUSIVE (spec defect). MEXC -15,982 to 1,010. Standing passes added: Upbit candles and Hatom market /transfers every run. Tests: 3 resolved (1 as predicted, 1 against, 1 inconclusive), 2 registered (upbit-squeeze-repeats, hatom-deleveraging-continues). 6/6 prior action items completed. |
| 41 | 2026-12-14 | **OTC DESKS RETURNED INVENTORY TO UPBIT; UPBIT WENT QUIET; BINANCE NEARLY BALANCED.** 7.0-day window. EGLD +1.6% to $1.90 vs BTC -3.2% (+4.8pp), first weekly rise after 5 declines. (1) Dec 9: OTC Distribution Wallet sent 52,124 and UPbit OTC Desk 1,249 to the Upbit reservoir, plus 10,878 from Binance via relay erd10z8mfc3; Upbit +64,251 with deposits closed (inventory, not demand). (2) Upbit volume $12.7M Dec 7, then <= $1.4M/day Dec 9-13; daily-close premium 49-78%, 56% at collection. upbit-squeeze-repeats INCONCLUSIVE. No Upbit decision by collection (window Dec 14-18). (3) Binance hot wallet 2: 135,783 out, 120,978 in, net 14,804 (smallest of five); no reserve draw (1,954,313). (4) Hatom: 1,695 repaid (from 23,545), no borrows, 1 liquidation (722); largest Nov looper (43,412) repaid nothing. hatom-deleveraging-continues AGAINST (paused). (5) USDC unwraps 307,446 vs wraps 204,005, 270,330 on Dec 8-10; supply +8,364. Ex-Upbit books -52,529 (Coinbase -17,637, Bybit -15,528, KuCoin -12,282). Gate.io wallet 2 depositors trace to Binance and KuCoin withdrawals. Trace pass re-run after rails (order bug). Tests: 2 resolved (1 against, 1 inconclusive), 3 registered (binance-outflow-ends, upbit-premium-decays, hatom-big-looper-unwinds). 6/6 prior action items completed. |
| 42 | 2026-12-21 | **UPBIT REOPENED; THE KOREA PREMIUM CLOSED; ONE WALLET UNSTAKED 469K.** 7.0-day window. EGLD +33.7% to $2.54 at the snapshot ($2.91 peak Dec 20, $2.42 at the end of collection), BTC -3.6%. (1) Upbit deposits reopened Dec 17 09:32 UTC, warning off Dec 18; 980,779 EGLD in from 71 addresses; premium 49% to 1% in two hours. (2) erd1s0p8hjnh unDelegated 469,213 from Figment Dec 16, unlock about Dec 26. (3) Binance net out 335,900 (492,818 on Dec 17), reserve draw 1,330,000. (4) Tracked exchanges +424,575. (5) Hatom 1,188 repaid, no borrows, big looper unchanged. Tests: upbit-premium-on-decision AS PREDICTED, binance-outflow-ends AGAINST, hatom-big-looper-unwinds AGAINST, upbit-premium-decays WITHDRAWN; 3 registered (figment-unlock-sells, upbit-inventory-stays, repricing-holds). Two pipeline faults found and corrected (rails row cap, unrepaired desk query). 6/6 prior action items completed. |
| 43 | 2026-12-28 | **UPBIT BECAME THE OTC DESKS' SUPPLIER; THE 469K UNLOCK MATURED UNCLAIMED.** 7.0-day window. EGLD -6.7% to $2.37, BTC +6.3%. (1) Upbit sent 350,000 EGLD to the UPbit OTC Desk in six transfers and nothing to anyone else; 265,774 came in. (2) erd1s0p8hjnh can withdraw 469,213 EGLD from Figment and has not. (3) Binance +54,941, first inflow after six outflow windows, mostly desk-fed. (4) Whale B sent 52,876 to Coinbase, erd1rlqdj67qxp 31,044 to Binance. (5) Upbit volume $23M from $89M, no premium. Tests: upbit-inventory-stays, repricing-holds and delivery-price-relevance-2 INCONCLUSIVE; figment-unlock-sells re-dated to run #44; 3 registered (upbit-feeds-desks, binance-inflow-continues, whale-b-keeps-selling). 6/6 prior action items completed. |
