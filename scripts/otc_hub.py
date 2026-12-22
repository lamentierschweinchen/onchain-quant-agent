"""Two-hop OTC desk netting, shared by the collector and the follow-up pass (moved out of collect_run42.py, run #42 fix).
The follow-up pass needs it because a desk query recovered after collection changes the netting."""
import time


def make_hub(get, label_map, cat_map, DESKS, VENUE_MAP):
    """Returns (hub_trace(out_block, in_block, after, before=None, min_amt=1000), venue_of(address))."""
    VENUES = ["Binance.com","Binance","UPbit","Bybit","Gate.io","KuCoin",
              "Coinbase","Crypto.com","MEXC","Bitget","Bitfinex","Tokero","OKX","HTX","Kraken"]
    def venue_of(addr):
        if addr in VENUE_MAP:
            return VENUE_MAP[addr]
        if cat_map.get(addr) == "exchange":
            l = label_map.get(addr) or ""
            for v in VENUES:
                if v.split(".")[0] in l:
                    return v
            return l or "Exchange (unlabelled)"
        return None

    _resolve_cache = {}

    def resolve_hop(addr, direction, after, before=None):
        key = (addr, direction, after, before)
        if key in _resolve_cache:
            return _resolve_cache[key]
        v = venue_of(addr)
        if v:
            res = ({v: None}, "direct", None)
            _resolve_cache[key] = res
            return res
        side = "sender" if direction == "out" else "receiver"
        params = {"size":30, "after":after, "order":"desc", "status":"success", side:addr}
        if before:
            params["before"] = before
        txs = get(f"/accounts/{addr}/transactions", params)
        time.sleep(0.22)
        info = get(f"/accounts/{addr}")
        time.sleep(0.18)
        bal = int(info.get("balance","0"))/1e18 if isinstance(info, dict) and "balance" in info else None
        agg = {}
        for t in (txs if isinstance(txs, list) else []):
            val = int(t.get("value","0"))/1e18
            if val <= 0:
                continue
            other = t["receiver"] if direction == "out" else t["sender"]
            if other in DESKS:
                continue
            vv = venue_of(other) or ("UNRESOLVED:" + other)
            agg[vv] = agg.get(vv, 0) + val
        res = (agg, "router", bal)
        _resolve_cache[key] = res
        return res

    def attribute(block):
        per_venue, unresolved = {}, 0.0
        for addr, rec in block.items():
            amt, terms = rec["amount"], rec["terminals"]
            if rec["kind"] == "direct":
                v = venue_of(addr)
                per_venue[v] = per_venue.get(v, 0) + amt
                continue
            named = {k:v for k,v in terms.items() if v and not k.startswith("UNRESOLVED")}
            tot = sum(named.values())
            if tot <= 0:
                unresolved += amt
                continue
            for v, val in named.items():
                per_venue[v] = per_venue.get(v, 0) + amt * (val/tot)
        return per_venue, unresolved

    def hub_trace(out_block, in_block, after, before=None, min_amt=1000):
        out_dest, in_src = {}, {}
        for a, v in out_block.items():
            for t in v["txs"]:
                val = int(t.get("value","0"))/1e18
                if val <= 0 or t["receiver"] in DESKS:
                    continue
                out_dest[t["receiver"]] = out_dest.get(t["receiver"], 0) + val
        for a, v in in_block.items():
            for t in v["txs"]:
                val = int(t.get("value","0"))/1e18
                if val <= 0 or t["sender"] in DESKS:
                    continue
                in_src[t["sender"]] = in_src.get(t["sender"], 0) + val

        trace = {"outbound":{}, "inbound":{}}
        for addr, amt in sorted(out_dest.items(), key=lambda x:-x[1]):
            if amt < min_amt:
                trace["outbound"][addr] = {"amount":amt,"kind":"small","terminals":{},"balance":None,
                                           "label":label_map.get(addr,"Unknown")}
                continue
            agg, kind, bal = resolve_hop(addr, "out", after, before)
            trace["outbound"][addr] = {"amount":amt,"kind":kind,"terminals":agg,"balance":bal,
                                       "label":label_map.get(addr,"Unknown")}
            print(f"  OUT {amt:10,.0f} -> {addr[:14]} {kind} {list(agg)[:2]}")
        for addr, amt in sorted(in_src.items(), key=lambda x:-x[1]):
            if amt < min_amt:
                trace["inbound"][addr] = {"amount":amt,"kind":"small","terminals":{},"balance":None,
                                          "label":label_map.get(addr,"Unknown")}
                continue
            agg, kind, bal = resolve_hop(addr, "in", after, before)
            trace["inbound"][addr] = {"amount":amt,"kind":kind,"terminals":agg,"balance":bal,
                                      "label":label_map.get(addr,"Unknown")}
            print(f"  IN  {amt:10,.0f} <- {addr[:14]} {kind} {list(agg)[:2]}")

        out_venues, out_unres = attribute(trace["outbound"])
        in_venues, in_unres = attribute(trace["inbound"])
        venues = sorted(set(list(out_venues)+list(in_venues)))
        net = {v: out_venues.get(v,0)-in_venues.get(v,0) for v in venues}
        gross_out, gross_in = sum(out_dest.values()), sum(in_src.values())
        circular = sum(min(out_venues.get(v,0), in_venues.get(v,0)) for v in venues)
        trace["venue_netting"] = {"outbound_by_venue":out_venues, "inbound_by_venue":in_venues,
                                  "net_by_venue":net, "unresolved_out":out_unres,
                                  "unresolved_in":in_unres, "gross_out":gross_out,
                                  "gross_in":gross_in, "circular":circular,
                                  "net_one_way":gross_out-circular}
        return trace

    return hub_trace, venue_of
