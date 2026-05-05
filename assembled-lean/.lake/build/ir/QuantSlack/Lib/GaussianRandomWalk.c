// Lean compiler output
// Module: QuantSlack.Lib.GaussianRandomWalk
// Imports: public import Init public import Mathlib public import QuantSlack.Lib.Basic public import QuantSlack.Lib.GaussianSmallBall public import QuantSlack.Lib.SubGaussianMG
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
static lean_object* lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___closed__1;
LEAN_EXPORT lean_object* lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___lam__0___boxed(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___lam__0(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_QuantSlack_QuantSlack_canonicalMeasurableSpace;
lean_object* lp_mathlib_MeasurableSpace_pi(lean_object*, lean_object*, lean_object*);
static lean_object* lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___closed__0;
LEAN_EXPORT lean_object* lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___lam__0(lean_object* x_1, lean_object* x_2) {
_start:
{
return x_1;
}
}
LEAN_EXPORT lean_object* lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___lam__0___boxed(lean_object* x_1, lean_object* x_2) {
_start:
{
lean_object* x_3; 
x_3 = lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___lam__0(x_1, x_2);
lean_dec(x_2);
return x_3;
}
}
static lean_object* _init_lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___closed__0() {
_start:
{
lean_object* x_1; lean_object* x_2; 
x_1 = lean_box(0);
x_2 = lean_alloc_closure((void*)(lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___lam__0___boxed), 2, 1);
lean_closure_set(x_2, 0, x_1);
return x_2;
}
}
static lean_object* _init_lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___closed__1() {
_start:
{
lean_object* x_1; lean_object* x_2; 
x_1 = lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___closed__0;
x_2 = lp_mathlib_MeasurableSpace_pi(lean_box(0), lean_box(0), x_1);
return x_2;
}
}
static lean_object* _init_lp_QuantSlack_QuantSlack_canonicalMeasurableSpace() {
_start:
{
lean_object* x_1; 
x_1 = lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___closed__1;
return x_1;
}
}
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_mathlib_Mathlib(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_Basic(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_GaussianSmallBall(uint8_t builtin);
lean_object* initialize_QuantSlack_QuantSlack_Lib_SubGaussianMG(uint8_t builtin);
static bool _G_initialized = false;
LEAN_EXPORT lean_object* initialize_QuantSlack_QuantSlack_Lib_GaussianRandomWalk(uint8_t builtin) {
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
res = initialize_QuantSlack_QuantSlack_Lib_GaussianSmallBall(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_QuantSlack_QuantSlack_Lib_SubGaussianMG(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___closed__0 = _init_lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___closed__0();
lean_mark_persistent(lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___closed__0);
lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___closed__1 = _init_lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___closed__1();
lean_mark_persistent(lp_QuantSlack_QuantSlack_canonicalMeasurableSpace___closed__1);
lp_QuantSlack_QuantSlack_canonicalMeasurableSpace = _init_lp_QuantSlack_QuantSlack_canonicalMeasurableSpace();
lean_mark_persistent(lp_QuantSlack_QuantSlack_canonicalMeasurableSpace);
return lean_io_result_mk_ok(lean_box(0));
}
#ifdef __cplusplus
}
#endif
