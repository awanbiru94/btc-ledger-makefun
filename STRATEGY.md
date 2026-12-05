# STRATEGY.md — BTC Ledger bot

## The game

Start with 1 BTC of paper money. Every 15 minutes, one candle line per asset
(ETH, SOL, RAY, each quoted in BTC) arrives; answer each line with hold, or
buy/sell a whole percent (20–100) of **total holdings**. An order fills at the
**next** candle's open with a 0.3% fee. Score = final BTC × (1 − worst
drawdown), exact integer arithmetic. At the end every position is sold at its
latest close. An entry with no filled trade ranks below every entry that
traded and takes no prize.

## The bot's decisions

One file, `main.py`, standard library only, no network, no clock, no
randomness: every decision is a pure function of the lines seen, so two runs
agree line for line.

1. **Trend filter (entry only).** Per asset, keep the closes. Once 48 closes
   exist, compute a fast MA (24 closes, 6h) and a slow MA (48 closes, 12h).
   When fast MA is above slow MA and the bot holds none of that asset, buy
   **33% of total holdings**. Three entries therefore deploy ~99% across the
   three assets. No entry is ever sent that the mirror ledger (below) cannot
   pay for, so no buy is rejected for insufficient BTC.
2. **Then hold.** Cross-down exits and trailing-stop exits are **disabled by
   tuning** (see below). A position entered on an up-trend is held to the
   end of the window.
3. **Equity drawdown guard (the only exit).** The bot tracks total holdings
   (cash + positions at latest closes) and their peak. If holdings fall 3%
   below the peak, it sells **everything** (each asset on its own next line,
   sell 100%) and waits 24 candles (6h) before re-entering that asset. The
   score multiplies final BTC by (1 − drawdown), so a capped drawdown is
   worth as much as extra return.
4. **Mirror ledger.** The bot never sees its balance; it reconstructs it from
   the lines alone, exactly as the replay's rules state: an order decided on
   a line fills at the next candle's open (next step, same asset) with a 0.3%
   fee; if the asset has no candle at the next step the order is rejected
   and nothing changes. Cash, quantities, pending orders and latest closes
   are all tracked in integers (pBTC); no float ever touches a price.

## Why no exits (what tuning showed)

Tested on the kit's practice window (1–4 Dec 2026, 288 steps), replayed by an
exact local re-implementation of the harness ledger (integer arithmetic, same
fill/mark/score rules), and checked on each half separately plus a
time-reversed stress window (the rally turned into a −7…−9% decline):

| variant | practice score | final BTC | worst DD | trades |
|---|---|---|---|---|
| trend + cross-down/trailing-stop exits | 0.909–0.913 | 0.956 | 4.6–4.9% | 30–34 |
| trend + hold, buy 34% (2 assets fill) | 1.048 | 1.066 | 1.68% | 2 |
| **trend + hold, buy 33% (all 3 fill)** | **1.0615** | **1.088** | **2.45%** | **3** |
| momentum baseline (kit) | 0.621 | 0.788 | 21.2% | 440 |

Exits lose on this data: every exit pays 0.3% and the bot usually re-enters
higher, while the positions it exits were riding a +7…+10% three-day rally
in the assets (practice window: ETH +9.5%, SOL +7.1%, RAY +9.9% vs BTC).
The chosen variant is stable across parameter choices (FAST 6–24, SLOW
24–96 all score 1.03–1.06 with buy 33% + hold), so the edge does not depend
on one fitted number. First half (flat market): 0.987; second half (rally):
1.073. Reversed window (declining market): 0.972 with final BTC 0.993 —
the trend filter keeps the bot mostly in cash when nothing trends up, and
the 3% guard caps the tail risk. A tighter 2% guard was tested and rejected:
it churns (12 trades, score 0.94 on the reversed window).

## Risks, stated plainly

- The final window (11–14 Dec 2026) is different data. The practice edge is
  a trend-following edge: it wins when at least one asset trends up vs BTC
  for hours at a time, and gives back little when nothing does.
- No stop-loss per position: a position entered on a false breakout is held
  unless the 3% equity guard fires. That is the deliberate trade found by
  tuning, not an oversight.
- Fees: three entries cost 3 × 0.3% on entry; the closing sale at the end
  costs another 0.3% per position. All of it is inside the numbers above.
