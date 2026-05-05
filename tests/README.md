# tests/ — property-based test harness

Placeholder for the Hypothesis property-based test harness. Tests
the deployed bit-precise stopping rule against the real-arithmetic
oracle across randomized sub-Gaussian martingale traces.

Planned properties:

1. **Coverage bound.** Empirical false-stop rate stays within
   $\alpha + \varepsilon(\sigma, b)$ over $10^4$ random traces.
2. **Slack antitonicity.** Larger bit-width $b$ yields tighter
   $\varepsilon$ (matches `HowardBridge.slack_antitone_in_scale`).
3. **Monotone-once-stopped.** `decide` stays `true` after first
   firing (matches `StoppingImpl.monotone`).
4. **Real-arithmetic agreement.** At $b \geq 32$ bits the deployed
   rule's stopping time matches the real-arithmetic oracle within
   machine $\varepsilon$.
