# sv/ — SystemVerilog stopping-rule encoding

Placeholder for the bit-precise SystemVerilog encoding of the
Howard--Ramdas--McAuliffe--Sekhon 2021 stopping rule plus its
bit-level invariants `I1..I4`. Discharged by EBMC under $k$-induction.

The encoding lands in a follow-up commit from the SDK sysverilog
fleet (`solve/core/run.sh --vertical sysverilog-fleet --target
howard_bridge_obf`). Expected contents:

- `howard_bridge_invariants.sv` — monitor module exposing I1..I4 as
  SystemVerilog properties against the deployed stopping rule.
- `howard_bridge_trace.sv` — closed-loop trace harness fed by a
  sub-Gaussian martingale driver.
- `ebmc_bmc_bound*.log` — EBMC output.
- `ebmc_k_induction.log` — EBMC $k$-induction output.

Paired with the Lean bridge theorem `HowardBridge.howard_bridge`
(see `../lean/HowardBridge/Basic.lean`) and the Dafny reference spec
(see `../dafny/README.md`).
