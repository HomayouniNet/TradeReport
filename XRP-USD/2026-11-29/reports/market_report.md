# XRP-USD technical report — 2026-11-29

**Overall read:** XRP-USD remains in a pronounced downtrend across short-, medium-, and long-term trend measures. Recent closes show a pause and partial stabilization after a steep decline, while MACD’s histogram is positive and RSI has recovered from weaker readings. Those are early signs of improving short-term momentum, **not yet confirmation of a trend reversal**: price remains below declining moving averages, MACD is still negative, and RSI is still weak.

## Data note

The verified snapshot is the source of truth for the latest values: XRP-USD closed at **0.9264** on 2026-11-29. The raw price-data output lists the close as **0.9265**, and the separate indicator output also differs slightly on a few latest values. These small discrepancies are flagged here; values below use the verified snapshot.

## Trend and momentum

- **Trend is bearish across the selected averages.** The latest close, **0.9264**, is below the 10 EMA (**0.944303**), 50 SMA (**1.15299**) and 200 SMA (**1.22149**). The supplied indicator history shows all three averages declining through November. That alignment is consistent with a strong downtrend, although moving averages lag price and should not be treated as precise barriers.
- **There is a limited improvement in short-term momentum.** MACD is still below zero (**−0.0656793**), which fits the broader bearish trend, but it is above its signal value (**−0.0766286**); the histogram is positive (**+0.0109493**). The MACD series also became less negative from its late-November lows. This points to easing downside momentum, but not a confirmed bullish trend while price remains below the averages.
- **RSI is weak, but not at a clear oversold extreme on the latest reading.** Verified RSI is **32.5035**, near the conventional 30 oversold threshold. The separate RSI series shows readings below 30 on multiple earlier November dates, followed by recovery. In a persistent downtrend, a low RSI alone is not a reliable reversal signal; look for sustained improvement and price confirmation.

## Volatility and price context

- The verified Bollinger middle line is **0.96186**, with an upper band at **1.04928** and lower band at **0.874434**. XRP-USD is below the middle line and between the bands. This leaves room for continued two-way volatility; the lower band is a volatility reference, **not a guaranteed floor**.
- The recent verified closes show XRP-USD trading in a comparatively narrow area near **0.924–0.948** from 2026-11-24 through 2026-11-29, following lower closes earlier in the month. That is consistent with near-term consolidation after the decline, but the short sequence does not establish a durable base.
- ATR is **0.0511041**, about **5.5%** of the latest close (a calculation from the verified values). That is sizeable relative to price. Traders should account for wide daily movement when sizing positions or placing stops; a stop set too tightly may be vulnerable to ordinary volatility.

## Conditional trading considerations

- **For a bearish continuation:** A renewed decline from this consolidation, particularly if accompanied by weakening momentum, would keep the prevailing downtrend in focus. The lower Bollinger band at **0.874434** is a nearby volatility reference, not confirmed support.
- **For a more credible short-term recovery:** Watch whether price can reclaim and hold above the 10 EMA (**0.944303**) and then the Bollinger middle line (**0.96186**). These are conditional checkpoints, not established resistance levels. A move above them would improve the short-term picture, but would not by itself reverse the larger trend.
- **For a broader trend change:** Price would need to make substantially more progress against the declining 50 SMA (**1.15299**) and 200 SMA (**1.22149**). Those distant, lagging averages provide context rather than near-term entry targets.
- **Risk control matters in either direction.** With ATR near 5.5% of price, consider position sizing and stop placement in relation to XRP-USD’s volatility. Avoid treating an oversold-ish RSI reading or a band touch as a stand-alone entry signal.

## Selected indicators

Eight complementary indicators were selected: three moving averages for trend at different horizons, MACD and RSI for momentum, both Bollinger bands for volatility context, and ATR for risk sizing. The MACD signal and histogram were not separately requested as indicators, but their verified snapshot values help interpret the selected MACD.

| Indicator | Latest verified value | What it adds to the XRP-USD read |
|---|---:|---|
| `close_10_ema` | 0.944303 | Short-term trend checkpoint; price is below it. |
| `close_50_sma` | 1.15299 | Medium-term trend context; well above price and declining. |
| `close_200_sma` | 1.22149 | Long-term trend context; well above price and declining. |
| `macd` | −0.0656793 | Below zero, consistent with the downtrend; improving versus recent lows. |
| `rsi` | 32.5035 | Weak momentum, near but above the conventional oversold threshold. |
| `boll_ub` | 1.04928 | Upper volatility reference; price is below the band. |
| `boll_lb` | 0.874434 | Lower volatility reference, not a guaranteed support level. |
| `atr` | 0.0511041 | Measures substantial price volatility for risk and position sizing. |