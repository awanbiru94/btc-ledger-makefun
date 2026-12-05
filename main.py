# BTC Ledger bot: trend following on BTC-quoted 15-minute candles.
#
# One file, standard library only. Speaks the agent-fun/btc-ledger/v1 line
# protocol: one JSON candle in per line on stdin, one decision out per line.
# Deterministic: every decision is a pure function of the lines seen so far
# (no clock, no randomness), so two runs agree line for line.
#
# Idea (see STRATEGY.md for the full write-up):
#   - Per asset (ETH, SOL, RAY quoted in BTC) enter on an up-trend: the fast
#     moving average of closes (24 candles, 6h) above the slow one (48
#     candles, 12h). Each entry buys 33% of total holdings, so three entries
#     deploy ~99% across the three assets.
#   - Then hold: cross-down and trailing-stop exits are disabled by tuning
#     (they cost more than they save on the practice window: every exit pays
#     0.3% and usually re-enters higher). The only exit is the equity
#     drawdown guard below: if total holdings fall 3% under their peak, sell
#     everything (each asset on its own next line) and wait out a cooldown
#     before re-entering. The score is final BTC times (1 - worst
#     drawdown), so a capped drawdown is worth as much as extra return.
#   - Track a mirror ledger (cash, quantities, pending fills, latest closes)
#     from the lines alone, exactly as the replay's rules state: an order
#     decided on a line fills at the next candle's open, with a 0.3% fee; a
#     buy is never sent when the mirror cash cannot cover it, so the mirror
#     never drifts from the replay.
#
# Tuned on the kit's practice window (1-4 Dec 2026, 288 steps) and checked on
# each half of it separately; parameters are deliberately coarse (round MA
# lengths, round stop) so the edge does not depend on one fitted number.

import json
import sys

STEP_MS = 15 * 60_000
PBTC = 10 ** 12
FEE_BPS = 30
BPS = 10_000

FAST = 24          # fast MA length, in candles (6 hours)
SLOW = 48          # slow MA length, in candles (12 hours)
STOP_BPS = 100000  # trailing stop disabled by tuning (see STRATEGY.md):
                   # stop exits cost more than they save on the practice
                   # window; the equity drawdown guard is the only exit
BUY_PCT = 33       # buy this percent of total holdings per asset entry:
                   # 3 x 33% deploys ~99% across the three assets
COOLDOWN = 24      # candles to wait after a guard exit before re-entering
DD_GUARD_BPS = 300  # equity drawdown guard: sell all below 3% under peak
EXIT_ON_CROSS = 0  # cross-down exits disabled by tuning (see STRATEGY.md)

HOLD = {"action": "hold"}


def after_fee(x):
    return x * (BPS - FEE_BPS) // BPS


class Bot:
    def __init__(self):
        self.cash = PBTC
        self.qty = {}
        self.latest = {}
        self.closes = {}
        self.pending = {}   # asset -> (side, t, amount): buy amount is spend pBTC, sell amount is qty
        self.peak_close = {}
        self.cool_until = {}
        self.step = 0
        self.t0 = None
        self.peak_equity = PBTC

    def equity(self):
        e = self.cash
        for a, q in self.qty.items():
            if q and a in self.latest:
                e += q * self.latest[a] // PBTC
        return e

    def _resolve_pending(self, asset, t, open_):
        """The order decided on this asset's previous line filled at this
        candle's open when this is the very next step; otherwise it was
        rejected (no candle at the next step) and nothing changed."""
        p = self.pending.pop(asset, None)
        if p is None:
            return
        side, pt, amount = p
        if t != pt + STEP_MS:
            return
        if side == "buy":
            q = after_fee(amount) * PBTC // open_
            if q:
                self.cash -= amount
                self.qty[asset] = self.qty.get(asset, 0) + q
                self.peak_close[asset] = open_
        else:
            gross = amount * open_ // PBTC
            self.cash += after_fee(gross)
            self.qty[asset] = self.qty.get(asset, 0) - amount

    def decide(self, line):
        try:
            c = json.loads(line)
        except (ValueError, RecursionError):
            return HOLD
        if not isinstance(c, dict):
            return HOLD
        asset, t = c.get("asset"), c.get("t")
        open_, close = c.get("open"), c.get("close")
        if not isinstance(asset, str) or type(t) is not int:
            return HOLD
        if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
                and isinstance(close, str) and close.isascii() and close.isdigit()):
            return HOLD
        if len(open_) > 20 or len(close) > 20:
            return HOLD
        o, k = int(open_), int(close)
        if self.t0 is None:
            self.t0 = t
        self.step = (t - self.t0) // STEP_MS
        self._resolve_pending(asset, t, o)
        self.latest[asset] = k
        hist = self.closes.setdefault(asset, [])
        hist.append(k)
        held = self.qty.get(asset, 0) > 0
        if held:
            if k > self.peak_close.get(asset, 0):
                self.peak_close[asset] = k
        # Equity drawdown guard (checked on every line, per asset as its
        # line arrives; selling one asset re-checks on the next line).
        e = self.equity()
        if e > self.peak_equity:
            self.peak_equity = e
        guard = e * BPS < self.peak_equity * (BPS - DD_GUARD_BPS)
        if held and guard:
            self.pending[asset] = ("sell", t, self.qty[asset])
            self.cool_until[asset] = self.step + COOLDOWN
            return {"action": "sell", "pct": 100}
        if len(hist) >= SLOW:
            fast = sum(hist[-FAST:]) // FAST
            slow = sum(hist[-SLOW:]) // SLOW
            if held:
                stop_hit = k * BPS < self.peak_close[asset] * (BPS - STOP_BPS)
                cross_down = EXIT_ON_CROSS and fast < slow
                if cross_down or stop_hit:
                    self.pending[asset] = ("sell", t, self.qty[asset])
                    if stop_hit:
                        self.cool_until[asset] = self.step + COOLDOWN
                    return {"action": "sell", "pct": 100}
            elif fast > slow and self.step >= self.cool_until.get(asset, 0):
                spend = e * BUY_PCT // 100
                waiting = sum(p[2] for p in self.pending.values() if p[0] == "buy")
                if spend > 0 and spend <= self.cash - waiting:
                    self.pending[asset] = ("buy", t, spend)
                    return {"action": "buy", "pct": BUY_PCT}
        return HOLD

    def run(self):
        src = sys.stdin.buffer
        out = sys.stdout
        while True:
            raw = src.readline()
            if not raw:
                return
            line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
            out.write(json.dumps(self.decide(line), separators=(",", ":")) + "\n")
            out.flush()


if __name__ == "__main__":
    Bot().run()
