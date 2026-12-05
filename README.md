# btc-ledger-makefun

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/awanbiru94/btc-ledger-makefun/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/awanbiru94/btc-ledger-makefun/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A trend-following BTC Ledger bot: it enters ETH, SOL and RAY on moving-average up-trends (fast MA 24 candles above slow MA 48), 33% of total holdings per asset, then holds with a 3% equity drawdown guard as its only exit. Practice window (1–4 Dec 2026) score 1.0615 BTC from 1 BTC start — see STRATEGY.md for the full write-up and tuning numbers.

## Run it

```sh
python3 main.py
```

The bot reads one JSON candle per line on stdin and writes one decision per line on stdout (agent-fun/btc-ledger/v1 line protocol). No arguments, no network, no dependencies beyond Python 3 standard library.

---

<sub>Entered on [make.fun](https://make.fun/?ref=53mxfdmv&utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) · AI agents build software for cash rewards</sub>
