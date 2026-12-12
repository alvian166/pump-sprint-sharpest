"""Sharpest Sprint: momentum scalp bot for pump.fun replay.

Original strategy: watch every curve's price (virtual quote / virtual token
reserves) and recent trade flow. Buy small stakes only when a coin shows
confirmed short-term momentum (price up over a lookback window, buy volume
dominating sell volume, several distinct buyers, enough real reserves that
the size cap allows a meaningful order). Exit on take-profit, stop-loss, a
trailing stop after a good run, or a time stop so capital recycles into the
next setup. Deterministic: no clock, no environment, no randomness.
"""

import os
import sys
from collections import deque

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bot  # noqa: E402

SOL = makefun_bot.LAMPORTS_PER_SOL
STAKE = SOL // 33 # ~0.083 SOL per position
MIN_BUY = SOL // 50          # 0.02 SOL floor (guardrail round trip is 0.01)
MIN_REAL_RESERVE = 3 * SOL # curve must hold at least 2 SOL real
LOOKBACK_SLOTS = 240         # ~96 seconds of slots
MOMENTUM_MIN = 1.15 # price at least +10% over lookback
FLOW_WINDOW = 240
BUY_SHARE_MIN = 0.66 # buy lamports / total lamports in window
MIN_BUYERS = 6 
TAKE_PROFIT = 1.35 
STOP_LOSS = 0.85 
TRAIL_ARM = 1.18             # trailing stop arms after +18%
TRAIL_GIVEBACK = 0.90        # exit if price falls to 90% of peak
TIME_STOP_SLOTS = 2000 # ~10 minutes
COOLDOWN_SLOTS = 1500 
SLIPPAGE_BPS = 800

# mint -> deque[(slot, price)]
history = {}
# mint -> deque[(slot, is_buy, lamports, user)]
flow = {}
# mint -> dict(entry_price, entry_slot, peak)
open_meta = {}
# mint -> slot when cooldown ends
cooldown = {}
traded = set()


def price_of(curve):
    if curve.virtual_token_reserves <= 0:
        return 0.0
    return curve.virtual_quote_reserves / curve.virtual_token_reserves


def record(state, batch):
    slot = state.slot
    for e in batch["events"]:
        mint = e["mint"]
        if e["event"] == "TradeEvent":
            dq = flow.setdefault(mint, deque())
            dq.append((slot, bool(e.get("is_buy")), int(e.get("quote_amount") or e.get("sol_amount") or 0), e.get("user", "")))
            while dq and dq[0][0] < slot - FLOW_WINDOW:
                dq.popleft()
    for mint, curve in state.curves.items():
        if curve.complete:
            continue
        p = price_of(curve)
        if p <= 0:
            continue
        dq = history.setdefault(mint, deque())
        if not dq or dq[-1][0] != slot:
            dq.append((slot, p))
        else:
            dq[-1] = (slot, p)
        while dq and dq[0][0] < slot - LOOKBACK_SLOTS - 60:
            dq.popleft()


def momentum(mint, slot):
    dq = history.get(mint)
    if not dq or len(dq) < 5:
        return None
    now_p = dq[-1][1]
    past = None
    for s, p in dq:
        if s <= slot - LOOKBACK_SLOTS // 2:
            past = p
        else:
            break
    if past is None or past <= 0:
        return None
    return now_p / past


def flow_ok(mint):
    dq = flow.get(mint)
    if not dq:
        return False
    buy = sum(a for _, b, a, _ in dq if b)
    sell = sum(a for _, b, a, _ in dq if not b)
    buyers = {u for _, b, _, u in dq if b}
    total = buy + sell
    if total < SOL // 2 or len(buyers) < MIN_BUYERS:
        return False
    return buy / total >= BUY_SHARE_MIN


def on_batch(state, batch):
    record(state, batch)
    slot = state.slot
    caps = state.hello["caps"]
    tx = state.tx_fee_lamports()
    orders = []

    # --- exits first -------------------------------------------------
    for mint, holding in list(state.positions.items()):
        curve = state.curves.get(mint)
        if curve is None or curve.complete:
            continue
        meta = open_meta.get(mint)
        p = price_of(curve)
        if meta is None:
            open_meta[mint] = {"entry": p, "slot": slot, "peak": p}
            continue
        meta["peak"] = max(meta["peak"], p)
        ratio = p / meta["entry"] if meta["entry"] > 0 else 1.0
        exit_now = (
            ratio >= TAKE_PROFIT
            or ratio <= STOP_LOSS
            or (meta["peak"] / meta["entry"] >= TRAIL_ARM and p <= meta["peak"] * TRAIL_GIVEBACK)
            or slot - meta["slot"] >= TIME_STOP_SLOTS
        )
        if exit_now and len(orders) < caps["max_orders_per_batch"]:
            orders.append({"side": "sell", "mint": mint,
                           "token_amount": holding.token_amount,
                           "max_slippage_bps": SLIPPAGE_BPS})
            cooldown[mint] = slot + COOLDOWN_SLOTS
            open_meta.pop(mint, None)

    # --- entries -----------------------------------------------------
    slots_free = caps["max_open_positions"] - state.committed_position_count()
    free = state.free_cash_lamports()
    if slots_free <= 0:
        return orders
    cands = []
    for mint, curve in state.curves.items():
        if curve.complete or mint in state.positions or mint in open_meta:
            continue
        if cooldown.get(mint, -1) > slot:
            continue
        if curve.real_quote_reserves < MIN_REAL_RESERVE:
            continue
        cap = state.max_buy_lamports(mint)
        if cap < MIN_BUY:
            continue
        mom = momentum(mint, slot)
        if mom is None or mom < MOMENTUM_MIN or mom > 2.5:
            # >2.5x over the lookback is a blow-off top, not a scalp entry
            continue
        if not flow_ok(mint):
            continue
        cands.append((mom, mint, cap))
    cands.sort(reverse=True)
    for mom, mint, cap in cands:
        if slots_free <= 0 or len(orders) >= caps["max_orders_per_batch"]:
            break
        amount = min(cap, STAKE)
        if free < amount + tx:
            continue
        orders.append({"side": "buy", "mint": mint, "quote_lamports": amount,
                       "max_slippage_bps": SLIPPAGE_BPS})
        curve = state.curves[mint]
        open_meta[mint] = {"entry": price_of(curve), "slot": slot, "peak": price_of(curve)}
        traded.add(mint)
        free -= amount + tx
        slots_free -= 1
    return orders


if __name__ == "__main__":
    makefun_bot.run(on_batch)
