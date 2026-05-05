"""Prover V2 log-prob sweep across quantization levels.

STATUS: infra stub (2026-04-22). Not paper-critical.

Usage:
    python run_prover.py \
        --model deepseek-ai/DeepSeek-Prover-V2-7B \
        --precision int8 \
        --corpus minif2f-test \
        --n-candidates 100 \
        --out results/prover_int8.jsonl

Emits one line per candidate:
    {
      "candidate_id": "minif2f_0001",
      "precision": "int8",
      "log_probs": [lp_1, lp_2, ...],   # per-token log probs
      "total_log_prob": ...,
      "correct": true/false              # ground-truth if available
    }

Downstream `cs_over_logprobs.py` applies HR/betting/vector/asymptotic
CS families to this stream and measures realized coverage vs predicted
eta_F(b) * 2^{-s} * sigma from MasterTheorem.lean.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def load_model(model_name: str, precision: str):
    """Load DeepSeek-Prover-V2 at the target precision.

    Precision options: fp32, bf16, fp16, int8, int4.
    int8/int4 require bitsandbytes; higher precisions use native
    torch_dtype.
    """
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    dtype_map = {
        "fp32": torch.float32,
        "bf16": torch.bfloat16,
        "fp16": torch.float16,
    }
    quant_kwargs = {}
    if precision == "int8":
        quant_kwargs = {"load_in_8bit": True}
    elif precision == "int4":
        quant_kwargs = {"load_in_4bit": True}
    elif precision in dtype_map:
        quant_kwargs = {"torch_dtype": dtype_map[precision]}
    else:
        raise ValueError(f"unknown precision {precision}")

    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(
        model_name, device_map="auto", **quant_kwargs
    )
    model.eval()
    return tokenizer, model


def score_candidates(
    tokenizer,
    model,
    corpus: list[dict],
    *,
    precision: str,
) -> list[dict]:
    """Capture per-token log-probs for each candidate in corpus."""
    import torch
    import torch.nn.functional as F

    results = []
    for cand in corpus:
        prompt = cand.get("prompt", "")
        proof = cand.get("proof", "")
        full = prompt + proof
        ids = tokenizer(full, return_tensors="pt").input_ids.to(model.device)
        with torch.no_grad():
            logits = model(ids).logits  # (1, T, V)
        log_probs = F.log_softmax(logits, dim=-1)
        # shift: log prob of token t is log_probs[t-1, token_t]
        token_log_probs = log_probs[0, :-1].gather(
            1, ids[0, 1:].unsqueeze(-1)
        ).squeeze(-1)
        results.append({
            "candidate_id": cand.get("id"),
            "precision": precision,
            "log_probs": token_log_probs.float().cpu().tolist(),
            "total_log_prob": float(token_log_probs.sum()),
            "correct": cand.get("correct"),
        })
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--model", default="deepseek-ai/DeepSeek-Prover-V2-7B"
    )
    ap.add_argument(
        "--precision",
        choices=["fp32", "bf16", "fp16", "int8", "int4"],
        required=True,
    )
    ap.add_argument(
        "--corpus",
        type=Path,
        required=True,
        help="JSONL: per-line {id, prompt, proof, correct?}",
    )
    ap.add_argument("--n-candidates", type=int, default=100)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    corpus = [
        json.loads(l) for l in args.corpus.read_text().splitlines()[:args.n_candidates]
    ]
    tokenizer, model = load_model(args.model, args.precision)
    results = score_candidates(tokenizer, model, corpus, precision=args.precision)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")
    print(f"wrote {len(results)} log-prob traces to {args.out}")


if __name__ == "__main__":
    main()
