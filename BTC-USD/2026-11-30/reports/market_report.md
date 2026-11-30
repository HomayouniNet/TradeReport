## BTC-USD — market read as of 2026-11-30

**Overall:** BTC-USD remains in a pronounced downtrend, but the latest momentum readings show a tentative easing in downside pressure. That is not yet confirmation of a reversal: price remains below both the 50-day and 200-day averages, while RSI is still oversold. The setup is therefore vulnerable to further declines, as well as sharp countertrend swings.

### Data note

The retrieved OHLCV file reports a 2026-11-30 close of **$59,589.97**, while the required verified snapshot reports **$59,625.18**. This discrepancy is unresolved. I use the verified snapshot as the source of truth for the latest price and exact indicator levels below; the OHLCV file is not used to override them.

### Trend and momentum

- **Price is below both key averages:** the verified close of **$59,625.18** is well below the **50-day SMA of $72,837.71** and **200-day SMA of $71,501.43**. Both moving averages have been declining in the indicator output. This supports a bearish medium-term trend assessment; the averages are trend context, not assured floors.
- **The recent close sequence shows sustained weakness:** BTC-USD closed at **$78,248.45 on Nov. 1**, **$68,249.27 on Nov. 13**, **$58,798.98 on Nov. 20**, and **$59,625.18 on Nov. 30**. There has been a modest stabilization in the latest handful of closes, but not a clear recovery of the preceding losses.
- **MACD remains negative:** the verified MACD is **−3,986.90**, consistent with bearish broader momentum. Its histogram is **+307.34**, with MACD signal at **−4,294.24**. A positive histogram while MACD is still below zero can indicate downside momentum is easing, but by itself it does not establish a bullish trend change.
- **RSI is oversold:** the verified RSI is **28.44**, below the conventional 30 threshold. This raises the possibility of a relief bounce, but in a strong downtrend RSI can stay depressed; it is not a standalone buy signal.

### Volatility and reference levels

- **Bollinger Bands are wide:** the verified middle band is **$62,914.39**, upper band **$71,068.42**, and lower band **$54,760.36**. BTC-USD is below the middle band but above the lower band. These are volatility references, not proven support or resistance levels.
- **ATR is elevated:** verified ATR is **$2,805.94**. Treat position size and stop distance cautiously: a fixed, tight stop may be more exposed to ordinary BTC-USD price swings in this volatility regime.
- The separate VWMA output trends lower through November, consistent with weak price/volume-weighted direction. It is corroborative context, not a reversal trigger.

### Practical decision framework

For a **trend-following approach**, the bearish bias remains intact while BTC-USD is below the declining 50-day and 200-day averages. A more persuasive shift would require price stabilization followed by a reclaim of nearer-term benchmarks—first the Bollinger middle band, then evidence of recovery toward the longer averages. No such reclaim is present in the latest verified snapshot.

For a **countertrend setup**, oversold RSI and the positive MACD histogram may justify watching for a bounce, but confirmation matters: look for follow-through in closes and improving momentum rather than treating oversold conditions alone as an entry. The lower Bollinger Band near **$54,760** is a conditional volatility reference if weakness resumes, not a guaranteed floor. Given ATR, risk should be sized for substantial daily movement.

### Selected indicators

Eight indicators were selected to cover trend, momentum, volatility, and volume-weighted direction without using the three redundant MACD components together:

| Indicator | What it contributes | BTC-USD reading / use |
|---|---|---|
| `close_50_sma` | Medium-term trend | **$72,837.71**; price is materially below it. |
| `close_200_sma` | Longer-term trend context | **$71,501.43**; also above price. |
| `macd` | Direction of broader momentum | **−3,986.90**; still negative. |
| `rsi` | Momentum exhaustion context | **28.44**; oversold, but not a reversal confirmation. |
| `atr` | Volatility and risk sizing | **$2,805.94**; allow for wide swings. |
| `boll_ub` | Upper volatility reference | **$71,068.42**; not a forecast or resistance guarantee. |
| `boll_lb` | Lower volatility reference | **$54,760.36**; not confirmed support. |
| `vwma` | Volume-weighted directional context | The output trends lower through November, corroborating weakness. |