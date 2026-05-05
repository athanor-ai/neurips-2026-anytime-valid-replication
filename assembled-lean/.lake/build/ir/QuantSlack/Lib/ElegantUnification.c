// Lean compiler output
// Module: QuantSlack.Lib.ElegantUnification
// Imports: public import Init public import Mathlib public import QuantSlack.Lib.Basic public import QuantSlack.Lib.Quantization public import QuantSlack.Lib.PhiTransform public import QuantSlack.Lib.MatchingConstants
#include <lean/lean.h>
#if defined(__clang__)
#pragma clang diagnostic ignored "-Wunused-parameter"
#pragma clang diagnostic ignored "-Wunused-label"
#elif defined(__GNUC__) && !defined(__CLANG__)
#pragma GCC diagnostic ignored "-Wunused-parameter"
#pragma GCC diagnostic ignored "-Wunused-label"
#pragma GCC diagnostic ignored "-Wunused-but-set-variable"
#endif
#ifdef __cplusplus
extern "C" {
#endif
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_mathlib_Mathlib(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_Basic(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_Quantization(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_PhiTransform(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_MatchingConstants(uint8_t builtin);
static bool _G_initialized = false;
LEAN_EXPORT lean_object* initialize_QuantSlack_QuantSlack_Lib_ElegantUnification(uint8_t builtin) {
lean_object * res;
if (_G_initialized) return lean_io_result_mk_ok(lean_box(0));
_G_initialized = true;
res = initialize_Init(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_mathlib_Mathlib(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_Basic(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_Quantization(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_PhiTransform(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_MatchingConstants(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
return lean_io_result_mk_ok(lean_box(0));
}
#ifdef __cplusplus
}
#endif
