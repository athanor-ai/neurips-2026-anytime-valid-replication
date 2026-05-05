// Lean compiler output
// Module: QuantSlack
// Imports: public import Init public import QuantSlack.Lib.Basic public import QuantSlack.Lib.SubGaussianMG public import QuantSlack.Lib.Quantization public import QuantSlack.Lib.Sharpness public import QuantSlack.Lib.MatchingConstants public import QuantSlack.Lib.GaussianSmallBall public import QuantSlack.Lib.GaussianRandomWalk public import QuantSlack.Lib.StoppingRule public import QuantSlack.Lib.BettingStrategy public import QuantSlack.Lib.BettingCS public import QuantSlack.Lib.HowardRamdasCS public import QuantSlack.Lib.EquivalenceBreak public import QuantSlack.Lib.PhiTransform public import QuantSlack.Lib.ElegantUnification public import QuantSlack.Lib.DeploymentDesign public import QuantSlack.Lib.InformationTheoretic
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
lean_object* initialize_QuantSlack_QuantSlack_Lib_Basic(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_SubGaussianMG(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_Quantization(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_Sharpness(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_MatchingConstants(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_GaussianSmallBall(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_GaussianRandomWalk(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_StoppingRule(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_BettingStrategy(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_BettingCS(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_HowardRamdasCS(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_EquivalenceBreak(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_PhiTransform(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_ElegantUnification(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_DeploymentDesign(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_InformationTheoretic(uint8_t builtin);
static bool _G_initialized = false;
LEAN_EXPORT lean_object* initialize_QuantSlack_QuantSlack(uint8_t builtin) {
lean_object * res;
if (_G_initialized) return lean_io_result_mk_ok(lean_box(0));
_G_initialized = true;
res = initialize_Init(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_Basic(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_SubGaussianMG(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_Quantization(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_Sharpness(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_MatchingConstants(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_GaussianSmallBall(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_GaussianRandomWalk(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_StoppingRule(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_BettingStrategy(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_BettingCS(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_HowardRamdasCS(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_EquivalenceBreak(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_PhiTransform(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_ElegantUnification(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_DeploymentDesign(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_InformationTheoretic(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
return lean_io_result_mk_ok(lean_box(0));
}
#ifdef __cplusplus
}
#endif
