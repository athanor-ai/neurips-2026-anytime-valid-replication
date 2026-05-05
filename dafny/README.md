# dafny/ — Dafny reference spec + SMT cross-check

Placeholder for the Dafny port of the anytime-valid stopping rule.
Serves as an independent SMT cross-check of the Lean bridge theorem
and the SystemVerilog EBMC encoding — a third back-end on the same
specification, per the cross-tool verification pattern used in the
FMCAD 2026 BBRv3 submission.

Expected contents:

- `HowardBridge.dfy` — Dafny reference spec for the stopping rule
  plus the four bit-level invariants.
- `Slack.dfy` — Dafny port of the `slack` function and its
  antitonicity / limit-zero lemmas.

Paired with `../lean/HowardBridge/Basic.lean` and `../sv/`.
