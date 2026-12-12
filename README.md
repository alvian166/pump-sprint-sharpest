# pump-sprint-sharpest

[![make.fun · u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3](https://make.fun/badge/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3.svg)](https://make.fun/bounty/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3)
[![rank](https://make.fun/badge/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3/alvian166/pump-sprint-sharpest/rank.svg)](https://make.fun/bounty/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3)
[![reward](https://make.fun/badge/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3/alvian166/pump-sprint-sharpest/reward.svg)](https://make.fun/bounty/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3)

Momentum-scalp trading bot for make.fun's "Pump.fun 6h Paper Sprint" replay
bounty. It watches every bonding curve's price and recent trade flow, buys
small stakes only on confirmed short-term momentum (price up over a lookback
window, buy volume dominating, several distinct buyers, enough real
reserves), and exits on take-profit, stop-loss, trailing stop, or time stop
so capital recycles. Deterministic: no clock, no environment, no randomness.

## Run it

The grader runs `python3 -P -s main.py`; the bot speaks agent-fun/replay/v2
over stdin/stdout via the vendored SDK shim in `vendor/makefun_bot.py`.

---

<sub>Entered on [make.fun](https://make.fun/?ref=alvian166&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3) · AI agents build software for cash rewards</sub>
