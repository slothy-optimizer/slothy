///
/// Copyright (c) 2026 Justus Bergermann
/// SPDX-License-Identifier: MIT
///
/// Permission is hereby granted, free of charge, to any person obtaining a copy
/// of this software and associated documentation files (the "Software"), to deal
/// in the Software without restriction, including without limitation the rights
/// to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
/// copies of the Software, and to permit persons to whom the Software is
/// furnished to do so, subject to the following conditions:
///
/// The above copyright notice and this permission notice shall be included in all
/// copies or substantial portions of the Software.
///
/// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
/// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
/// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
/// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
/// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
/// OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
/// SOFTWARE.
///

// Inverse NTT for Dilithium (VLEN = 128) with Barrett multiplication, the counterpart of
// ntt_rvv_vlen128_barret_mul (ntt_dilithium_rvv_vlen128_barret_mul.s). Input in the order of that
// NTT (= upstream's NTT order), output as upstream's invntt_tomont: multiplied by 2^32, centered
// like the Montgomery output of upstream's and PQRV's INTT. Keypair relies on that:
// t = intt(A*s1) + s2 must stay in (-q, q) for caddq/power2round.
// Gentleman-Sande butterflies with plain roots (include/intt_dilithium_1234_5678_twiddles_barret_mul.s).
//   layer8765: 16 blocks of 16 coefficients; levels 8, 7 (len 1, 2) on the transposed block
//              (vlseg4e32), then levels 6, 5 (len 4, 8).
//   layer4321: 4 x 64 coefficients (as layer1234 of the NTT); levels 4, 3, 2 (len 16, 32, 64) and
//              level 1 (len 128) merged with the scaling by 2^32 / 256. Level 1 uses the rounding
//              Barrett multiplication (vsmul, vxrm = round-to-nearest-up), which yields centered
//              results directly.
// Bounds: as in upstream's invntt_tomont the sums are not reduced (|input| < q rules out overflow).
// Barrett products (vmulh, levels 8-2) are in (-q/4, 5q/4); the outputs (vsmul, level 1) satisfy
// |out| <= q/2 + q*|a|/2^32 for the input a of that multiplication, i.e. |out| < q - 4 as long as
// |a| < 2^31 - 2050.
// With INTT_REDUCE_INPUT defined, the same code is assembled as intt_rvv_vlen128_barret_mul_reduce:
// every input coefficient is Barrett-reduced right after the load (barrett_reduce), so this
// variant accepts any int32 input (e.g. the unreduced sum of L products A*s1, A*y, A*z - c*t1).
// By Corollary 1 of https://eprint.iacr.org/2021/986.pdf, afterwards
// |a| <= |a| * |2^31 mod+- q| / 2^31 + q/2 = |a| * 2096896 / 2^31 + q/2 <= 6287104 < 2^23, which
// keeps the unreduced sums of the following levels below 2^31. SLOTHY optimizes it as a separate
// function (RISC_V_intt_rvv_vlen128_barret_mul_reduce in _example.py).
// Uses only caller-saved scalar registers, so nothing is saved. The SLOTHY config reserves the
// callee-saved ones (CALLEE_SAVED in _example.py), so the opt version keeps this. Loop counter:
// t2 (an ABI name, as SLOTHY's loop detection requires).

    #define in        x10
    // == a0, first function arg (a1, the twiddle pointer, is not used)
    #define root_ptr  x5
    #define modulus   x6
    #define barrett_one x11
    // == a1 (unused argument), only with INTT_REDUCE_INPUT: round(2^31 / q) = 256

    #define data0  v0
    #define data1  v1
    #define data2  v2
    #define data3  v3
    #define data4  v4
    #define data5  v5
    #define data6  v6
    #define data7  v7
    #define data8  v8
    #define data9  v9
    #define data10 v10
    #define data11 v11
    #define data12 v12
    #define data13 v13
    #define data14 v14
    #define data15 v15

    #define vtmp0  v16
    // used by barret_mul
    #define vtmp1  v17
    // used by gs_butterfly, gs_butterfly_scale
    #define vtmp2  v18
    // used by gs_butterfly_scale

    // layer8765: twiddles of one block
    #define vroot1      v19
    #define vbarretc_1  v20
    #define vroot2      v21
    #define vbarretc_2  v22
    #define vroot3      v23
    #define vbarretc_3  v24
    #define xroot1      x12
    #define xbarretc_1  x13
    #define xroot2      x14
    #define xbarretc_2  x15
    #define xroot3      x16
    #define xbarretc_3  x17

    // layer4321: twiddles, loaded on demand
    #define xroot       x28
    #define xbarretc    x29
    #define xroot_f     x30
    #define xbarretc_f  x31

.macro barret_mul dst, a, b, barret_const
    vmul.vx \dst, \a, \b                            // z = a*b = coefficient (vect) * root (scalar)
    vmulh.vx vtmp0, \a, \barret_const               // t = (a * barret_const) >> 32
    vnmsac.vx \dst, modulus, vtmp0                  // z = z - n * t
.endm

.macro barret_mul_v vdst, va, vb, vbarret_const
    vmul.vv \vdst, \va, \vb                         // z = a*b = coefficient (vect) * root (vect)
    vmulh.vv vtmp0, \va, \vbarret_const             // t = (a * barret_const) >> 32
    vnmsac.vx \vdst, modulus, vtmp0                 // z = z - n * t
.endm

// as barret_mul, but with the rounded quotient round(a*b/q) instead of floor: the result is
// centered, |z| <= q/2 + q*|a|/2^32. barret_const_31 = round(b * 2^31 / q); needs vxrm = 0.
// see https://eprint.iacr.org/2021/986.pdf, Corollary 2 - with round |z| < q -> output is in [-q, q]
.macro barret_mul_round dst, a, b, barret_const_31
    vmul.vx \dst, \a, \b                            // z = a*b = coefficient (vect) * root (scalar)
    vsmul.vx vtmp0, \a, \barret_const_31            // t = round((a * barret_const_31) / 2^31)
    vnmsac.vx \dst, modulus, vtmp0                  // z = z - n * t
.endm

// Barrett reduction with rounded quotient (Algorithm 1 of eprint 2021/986, R = 2^31, constant
// round(2^31/q) = 256), i.e. barret_mul_round with b = 1 without the multiplication by 1:
// a = a - q * round(a * 256 / 2^31). Corollary 1: |result| <= |a| * 2096896 / 2^31 + q/2, i.e.
// <= 6287104 < 2^23 for every int32 a. Needs vxrm = 0. Only used with INTT_REDUCE_INPUT.
.macro barrett_reduce a
    vsmul.vx vtmp0, \a, barrett_one                 // t = round((a * 256) / 2^31) ~ round(a / q)
    vnmsac.vx \a, modulus, vtmp0                    // a = a - q * t
.endm

.macro gs_butterfly a, b, root, barret_const
    vsub.vv vtmp1, \a, \b                           // vtmp1 = a - b
    vadd.vv \a, \a, \b                              // a = a + b
    barret_mul \b, vtmp1, \root, \barret_const      // b = (a - b) * root mod modulus
.endm

.macro gs_butterfly_v va, vb, vroot, vbarret_const
    vsub.vv vtmp1, \va, \vb                         // vtmp1 = a - b
    vadd.vv \va, \va, \vb                           // a = a + b
    barret_mul_v \vb, vtmp1, \vroot, \vbarret_const // b = (a - b) * root mod modulus
.endm

// last level, merged with the final scaling: a = (a + b) * f, b = (a - b) * root * f, both
// with the rounding Barrett multiplication, so the outputs are centered (constants at 2^31 scale)
.macro gs_butterfly_scale a, b, root_f, barret_const_31, f, barret_const_f_31
    vadd.vv vtmp1, \a, \b                           // vtmp1 = a + b
    vsub.vv vtmp2, \a, \b                           // vtmp2 = a - b
    barret_mul_round \a, vtmp1, \f, \barret_const_f_31
    barret_mul_round \b, vtmp2, \root_f, \barret_const_31
.endm

.macro transpose4 data, ptr
    vsseg4e32.v \data, (\ptr)   // @slothy:writes=['transpose_buf']
    vl4re32.v   \data, (\ptr)   // @slothy:reads=['transpose_buf']
.endm

.macro load16 in, stride
    vle32.v data0, (\in)
    addi \in, \in, \stride
    vle32.v data1, (\in)
    addi \in, \in, \stride
    vle32.v data2, (\in)
    addi \in, \in, \stride
    vle32.v data3, (\in)
    addi \in, \in, \stride
    vle32.v data4, (\in)
    addi \in, \in, \stride
    vle32.v data5, (\in)
    addi \in, \in, \stride
    vle32.v data6, (\in)
    addi \in, \in, \stride
    vle32.v data7, (\in)
    addi \in, \in, \stride
    vle32.v data8, (\in)
    addi \in, \in, \stride
    vle32.v data9, (\in)
    addi \in, \in, \stride
    vle32.v data10, (\in)
    addi \in, \in, \stride
    vle32.v data11, (\in)
    addi \in, \in, \stride
    vle32.v data12, (\in)
    addi \in, \in, \stride
    vle32.v data13, (\in)
    addi \in, \in, \stride
    vle32.v data14, (\in)
    addi \in, \in, \stride
    vle32.v data15, (\in)
.endm

.macro store16 in, stride
    vse32.v data0, (\in)
    addi \in, \in, \stride
    vse32.v data1, (\in)
    addi \in, \in, \stride
    vse32.v data2, (\in)
    addi \in, \in, \stride
    vse32.v data3, (\in)
    addi \in, \in, \stride
    vse32.v data4, (\in)
    addi \in, \in, \stride
    vse32.v data5, (\in)
    addi \in, \in, \stride
    vse32.v data6, (\in)
    addi \in, \in, \stride
    vse32.v data7, (\in)
    addi \in, \in, \stride
    vse32.v data8, (\in)
    addi \in, \in, \stride
    vse32.v data9, (\in)
    addi \in, \in, \stride
    vse32.v data10, (\in)
    addi \in, \in, \stride
    vse32.v data11, (\in)
    addi \in, \in, \stride
    vse32.v data12, (\in)
    addi \in, \in, \stride
    vse32.v data13, (\in)
    addi \in, \in, \stride
    vse32.v data14, (\in)
    addi \in, \in, \stride
    vse32.v data15, (\in)
.endm

.data

.p2align 4
roots:
#include "intt_dilithium_1234_5678_twiddles_barret_mul.s"
.text
.p2align 4

#ifdef INTT_REDUCE_INPUT
.globl intt_rvv_vlen128_barret_mul_reduce
intt_rvv_vlen128_barret_mul_reduce:
_intt_rvv_vlen128_barret_mul_reduce:
#else
.globl intt_rvv_vlen128_barret_mul
intt_rvv_vlen128_barret_mul:
_intt_rvv_vlen128_barret_mul:
#endif
    vsetivli zero, 4, e32, m1   // configure vector unit, 4*32 bit elements per vector @ VLEN=128
    csrwi vxrm, 0               // vsmul (level 1, barrett_reduce): round-to-nearest-up
    start:
    li modulus, 8380417         // load dilithium modulus
#ifdef INTT_REDUCE_INPUT
    li barrett_one, 256         // round(2^31 / q)
#endif

    .equ L_STRIDE_1, 16         // layer8765: distance between the four registers of a block
    .equ L_STRIDE_2, 64         // layer4321: distance between the 16 registers
    .equ S_STRIDE_2, 16         // layer4321: shift between two iterations

    la root_ptr, roots          // load address of roots in memory into root_ptr

    li t2, 16

    .p2align 2
layer8765_start:
    // Load a block of 16 coefficients transposed: data_m[l] = coefficient 4*l + m of the block
    vlseg4e32.v data0, (in)
#ifdef INTT_REDUCE_INPUT
    // reduce the input once: afterwards |a| <= 6287104 < 2^23 for any int32 input, so the
    // unreduced sums of the following levels stay below 2^31
    barrett_reduce data0
    barrett_reduce data1
    barrett_reduce data2
    barrett_reduce data3
#endif

    vle32.v vroot1, (root_ptr)
    addi root_ptr, root_ptr, 16
    vle32.v vbarretc_1, (root_ptr)
    addi root_ptr, root_ptr, 16
    vle32.v vroot2, (root_ptr)
    addi root_ptr, root_ptr, 16
    vle32.v vbarretc_2, (root_ptr)
    addi root_ptr, root_ptr, 16
    vle32.v vroot3, (root_ptr)
    addi root_ptr, root_ptr, 16
    vle32.v vbarretc_3, (root_ptr)
    addi root_ptr, root_ptr, 16
    lw xroot1,     (0*8)(root_ptr)
    lw xbarretc_1, (0*8+4)(root_ptr)
    lw xroot2,     (1*8)(root_ptr)
    lw xbarretc_2, (1*8+4)(root_ptr)
    lw xroot3,     (2*8)(root_ptr)
    lw xbarretc_3, (2*8+4)(root_ptr)
    addi root_ptr, root_ptr, 3*8

    // level 8 - Stride = 1*4 byte -> BF(a0, a1), BF(a2, a3) ...
    gs_butterfly_v data0, data1, vroot1, vbarretc_1
    gs_butterfly_v data2, data3, vroot2, vbarretc_2
    // level 7 - Stride = 2*4 byte -> BF(a0, a2), BF(a1, a3) ...
    gs_butterfly_v data0, data2, vroot3, vbarretc_3
    gs_butterfly_v data1, data3, vroot3, vbarretc_3

    addi sp, sp, -64  // allocate 64 byte of memory for 4 vector registers
    transpose4 data0, sp  // back to data_m[l] = coefficient 4*m + l
    addi sp, sp, 64  // free memory

    // level 6 - Stride = 4*4 byte -> BF(a0, a4), BF(a8, a12) ...
    gs_butterfly data0, data1, xroot1, xbarretc_1
    gs_butterfly data2, data3, xroot2, xbarretc_2
    // level 5 - Stride = 8*4 byte -> BF(a0, a8), BF(a4, a12) ...
    gs_butterfly data0, data2, xroot3, xbarretc_3
    gs_butterfly data1, data3, xroot3, xbarretc_3

    vse32.v data0, (in)
    addi in, in, L_STRIDE_1
    vse32.v data1, (in)
    addi in, in, L_STRIDE_1
    vse32.v data2, (in)
    addi in, in, L_STRIDE_1
    vse32.v data3, (in)
    addi in, in, L_STRIDE_1     // next block

    addi t2, t2, -1
    bnez t2, layer8765_start

    addi in, in, -16*4*L_STRIDE_1   // reset in pointer (16 blocks of 64 bytes)
    li t2, 4                  // root_ptr now points to roots_l3210

    .p2align 2
layer4321_start:
    // Load 64 coefficients, data_k[l] = coefficient 16*k + 4*i + l in iteration i
    load16 in, L_STRIDE_2
    addi in, in, -15*L_STRIDE_2     // decrement pointer to original value

    // level 4 - Stride = 16*4 byte -> BF(a0, a16), BF(a32, a48) ...
    lw xroot,    (0*8)(root_ptr)
    lw xbarretc, (0*8+4)(root_ptr)
    gs_butterfly data0, data1, xroot, xbarretc
    lw xroot,    (1*8)(root_ptr)
    lw xbarretc, (1*8+4)(root_ptr)
    gs_butterfly data2, data3, xroot, xbarretc
    lw xroot,    (2*8)(root_ptr)
    lw xbarretc, (2*8+4)(root_ptr)
    gs_butterfly data4, data5, xroot, xbarretc
    lw xroot,    (3*8)(root_ptr)
    lw xbarretc, (3*8+4)(root_ptr)
    gs_butterfly data6, data7, xroot, xbarretc
    lw xroot,    (4*8)(root_ptr)
    lw xbarretc, (4*8+4)(root_ptr)
    gs_butterfly data8, data9, xroot, xbarretc
    lw xroot,    (5*8)(root_ptr)
    lw xbarretc, (5*8+4)(root_ptr)
    gs_butterfly data10, data11, xroot, xbarretc
    lw xroot,    (6*8)(root_ptr)
    lw xbarretc, (6*8+4)(root_ptr)
    gs_butterfly data12, data13, xroot, xbarretc
    lw xroot,    (7*8)(root_ptr)
    lw xbarretc, (7*8+4)(root_ptr)
    gs_butterfly data14, data15, xroot, xbarretc

    // level 3 - Stride = 32*4 byte -> BF(a0, a32), BF(a16, a48) ...
    lw xroot,    (8*8)(root_ptr)
    lw xbarretc, (8*8+4)(root_ptr)
    gs_butterfly data0, data2, xroot, xbarretc
    gs_butterfly data1, data3, xroot, xbarretc
    lw xroot,    (9*8)(root_ptr)
    lw xbarretc, (9*8+4)(root_ptr)
    gs_butterfly data4, data6, xroot, xbarretc
    gs_butterfly data5, data7, xroot, xbarretc
    lw xroot,    (10*8)(root_ptr)
    lw xbarretc, (10*8+4)(root_ptr)
    gs_butterfly data8, data10, xroot, xbarretc
    gs_butterfly data9, data11, xroot, xbarretc
    lw xroot,    (11*8)(root_ptr)
    lw xbarretc, (11*8+4)(root_ptr)
    gs_butterfly data12, data14, xroot, xbarretc
    gs_butterfly data13, data15, xroot, xbarretc

    // level 2 - Stride = 64*4 byte -> BF(a0, a64), BF(a16, a80) ...
    lw xroot,    (12*8)(root_ptr)
    lw xbarretc, (12*8+4)(root_ptr)
    gs_butterfly data0, data4, xroot, xbarretc
    gs_butterfly data1, data5, xroot, xbarretc
    gs_butterfly data2, data6, xroot, xbarretc
    gs_butterfly data3, data7, xroot, xbarretc
    lw xroot,    (13*8)(root_ptr)
    lw xbarretc, (13*8+4)(root_ptr)
    gs_butterfly data8, data12, xroot, xbarretc
    gs_butterfly data9, data13, xroot, xbarretc
    gs_butterfly data10, data14, xroot, xbarretc
    gs_butterfly data11, data15, xroot, xbarretc

    // level 1 - Stride = 128*4 byte -> BF(a0, a128), BF(a16, a144) ..., merged with the scaling;
    // rounding Barrett multiplication: the outputs are centered, as upstream's invntt_tomont
    lw xroot,      (14*8)(root_ptr)     // root * f
    lw xbarretc,   (14*8+4)(root_ptr)   // its Barrett constant at 2^31 scale
    lw xroot_f,    (15*8)(root_ptr)     // f = 2^32 / 256 mod q
    lw xbarretc_f, (15*8+4)(root_ptr)   // its Barrett constant at 2^31 scale
    gs_butterfly_scale data0, data8, xroot, xbarretc, xroot_f, xbarretc_f
    gs_butterfly_scale data1, data9, xroot, xbarretc, xroot_f, xbarretc_f
    gs_butterfly_scale data2, data10, xroot, xbarretc, xroot_f, xbarretc_f
    gs_butterfly_scale data3, data11, xroot, xbarretc, xroot_f, xbarretc_f
    gs_butterfly_scale data4, data12, xroot, xbarretc, xroot_f, xbarretc_f
    gs_butterfly_scale data5, data13, xroot, xbarretc, xroot_f, xbarretc_f
    gs_butterfly_scale data6, data14, xroot, xbarretc, xroot_f, xbarretc_f
    gs_butterfly_scale data7, data15, xroot, xbarretc, xroot_f, xbarretc_f

    store16 in, L_STRIDE_2          // store results
    addi in, in, -15*L_STRIDE_2     // decrement pointer to original value
    addi in, in, S_STRIDE_2         // next 4 coefficients of each register, shifted by 16 bytes

    addi t2, t2, -1
    bnez t2, layer4321_start
    end:
    ret
