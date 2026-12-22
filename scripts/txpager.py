"""Complete, verified paging of one side of an account's transactions (run #42 fix).

Earlier passes paged from a fixed date, oldest first, and stopped at 8,000 rows, so a busy wallet lost its NEWEST
rows. fetch_all never hands back a silently short list: it moves the time cursor forward every SLICE rows (the API
refuses very deep offsets), retries a failing page, de-duplicates by hash, and compares the result with the
/transactions/count endpoint over the same closed window. A non-None error means "do not use as a total"."""
import time

PAGE, SLICE = 50, 5000


def fetch_all(get, addr, side, after, before, status="success", waits=(30, 60, 120), pause=0.25, slice_rows=SLICE):
    """get(path, params) -> parsed JSON, or {"__error__": ...}. side: 'sender' | 'receiver'. Returns (rows, error)."""
    path = f"/accounts/{addr}/transactions"
    base = {"before": before, "status": status, side: addr}
    bad = lambda r: isinstance(r, dict) and "__error__" in r

    def call(p, params):
        r = get(p, params); time.sleep(pause)
        for w in waits:   # get() already retries for seconds; these waits ride out a longer outage
            if not bad(r): break
            time.sleep(w); r = get(p, params)
        return r

    rows, cursor = {}, after
    while True:
        frm, last, got = 0, None, 0
        while frm < slice_rows:
            b = call(path, {**base, "after": cursor, "size": PAGE, "from": frm, "order": "asc"})
            if not isinstance(b, list):
                return list(rows.values()), f"page failed: {b.get('__error__') if isinstance(b, dict) else b}"
            for t in b: rows[t["txHash"]] = t
            got += len(b)
            if b: last = b[-1]["timestamp"]
            if len(b) < PAGE: break
            frm += PAGE
        if got < slice_rows: break
        if last - 1 <= cursor: return list(rows.values()), "cursor stuck: one second holds a full slice"
        cursor = last - 1   # overlap by a second; duplicates are dropped by hash
    n = call(path + "/count", {**base, "after": after})
    out = list(rows.values())
    if not isinstance(n, int): return out, f"count check failed: {n}"
    return out, None if n == len(out) else f"count mismatch: fetched {len(out)}, API reports {n}"
