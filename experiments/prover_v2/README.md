# Prover V2 log-prob quantization hook (non-paper)

**Not part of the NeurIPS submission.** 2026-04-22:
*"strip [GPU from paper] but still setup infra for the last part with
prover 7b, I'd like to see that just for my own interests."*

## Purpose

Tie the Master Sharp-Slack Theorem to a real LLM workflow: run
DeepSeek-Prover-V2 7B (or the Lite variant) at 4 quantization levels
on a 10 GB VRAM GPU, treat per-candidate log-probabilities as a
(non-sub-Gaussian but empirically well-behaved) martingale, and apply
the 4 CS families to the log-prob stream. Measure empirical coverage
slack vs the theorem's prediction.

## Setup

- GPU: 10 GB VRAM sufficient for 7B at int8 (~7 GB + KV cache) or Lite
  at fp16. Higher precisions may require int4 quantization of the
  model itself.
- Corpus: miniF2F-test Lean theorem/proof candidates, or the
  Aristotle-refutation set from this paper's §5.
- Pipeline:
  1. Load model at target precision via `transformers` +
     `bitsandbytes` (int8/int4) or native `torch_dtype=bfloat16/float16`.
  2. Score N candidates, capture per-token log-probs.
  3. Treat log-probs as an online stream; apply HR, betting, vector,
     asymptotic CS with null hypothesis "model is correctly calibrated."
  4. Measure realized alpha vs stated alpha at each precision.
  5. Compare to theoretical $\eta_F(b) \cdot 2^{-s} \cdot \sigma$.

## Caveat

LLM log-prob streams are NOT provably sub-Gaussian. This is an
empirical hook — it shows whether the theorem's predictions
extrapolate beyond their strict precondition space. A positive
result would be conjecture-level, not theorem-level.

## Status

- 2026-04-22: infra scaffold only. `run_prover.py` is a stub.
- Live experiment: deferred until after NeurIPS paper submission.
  Not on the critical path.

## Dependencies

```
torch>=2.1
transformers>=4.40
bitsandbytes  # int8/int4 quantization
```

## Cost estimate

- 7B Prover V2 int8: ~8 GB VRAM, ~2 sec/candidate forward pass on a
  consumer GPU. 1000 candidates ≈ 35 min per precision. Four precisions
  ≈ 2.5 h total. No API cost — runs locally.
