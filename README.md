# neurips-2026-anytime-valid

NeurIPS 2026 submission:
**"Deployable anytime-valid inference: machine-checked
implementations with Kairos"**

Bridges the Howard--Ramdas--McAuliffe--Sekhon 2021 real-arithmetic
coverage theorem to a bit-precise deployed implementation. Verified
by three independent back-ends: a Lean 4 proof against mathlib (see
`lean/HowardBridge/`), an EBMC $k$-induction discharge of the
SystemVerilog encoding (see `sv/`), and a Dafny SMT cross-check
(see `dafny/`). Empirical validation via Hypothesis PBT lives under
`tests/`.

Tracks **ATH-458**. The current Lean scaffold (3/5 lemmas closed
directly, 2 residuals shipped to Aristotle) was ported from
`asabi/neurips-howard-bridge-scaffold` in the
`credit-assignment-formal-bench` repo.

## Build

```bash
bash build.sh          # pdflatex x3 + bibtex + paper_lint
```

Requires TeX Live with `texlive-latex-extra`, `texlive-science`, and
the athanor-builder `paper_lint` kit (set `PAPER_LINT_KIT` or clone
athanor-builder next to this repo).
