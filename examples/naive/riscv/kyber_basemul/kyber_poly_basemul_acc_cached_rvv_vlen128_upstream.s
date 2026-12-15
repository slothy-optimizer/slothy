// Kyber basemul with accumulation and cached b1 * zeta (VLEN = 128) for polynomials in upstream's
// NTT order (as written by ntt_kyber_rvv_vlen128_barret_mul): r += a * b in the NTT domain.
// Derived from PQRV's poly_basemul_acc_cached_rvv_vlen128 (kyber_poly_basemul_acc_cached_rvv_vlen128.s),
// which expects PQRV's permuted order. The arithmetic is the same, only loads and stores differ:
// in upstream's order the two coefficients (x0, x1) of a pair are adjacent, and vlseg2e16 splits
// 16 coefficients into an x0 register and an x1 register of 8 pairs each, which is the register
// layout PQRV's code computes with; vsseg2e16 merges r0 and r1 again on the store.
//   r0 += a0 * b0 + a1 * (b1 * zeta),   r1 += a0 * b1 + a1 * b0   (Montgomery products, as upstream)
// b_cache holds b1 * zeta of pair j at index j (j = 0..127, zeta = +zetas[64 + j/2] for even j,
// -zetas[64 + j/2] for odd j, as upstream's poly_basemul_montgomery), written by the matching
// cache_init. Same signature as PQRV's kernel; the table argument (a3) is not used.

.macro montmul_x4 vr0, vr1, vr2, vr3, \
        va0, va1, va2, va3, \
        vb0, vb1, vb2, vb3, \
        xq, xqinv, vt0, vt1, vt2, vt3
    vmul.vv  \vr0, \va0, \vb0
    vmul.vv  \vr1, \va1, \vb1
    vmul.vv  \vr2, \va2, \vb2
    vmul.vv  \vr3, \va3, \vb3
    vmul.vx  \vr0, \vr0, \xqinv
    vmul.vx  \vr1, \vr1, \xqinv
    vmul.vx  \vr2, \vr2, \xqinv
    vmul.vx  \vr3, \vr3, \xqinv
    vmulh.vv \vt0, \va0, \vb0
    vmulh.vv \vt1, \va1, \vb1
    vmulh.vv \vt2, \va2, \vb2
    vmulh.vv \vt3, \va3, \vb3
    vmulh.vx \vr0, \vr0, \xq
    vmulh.vx \vr1, \vr1, \xq
    vmulh.vx \vr2, \vr2, \xq
    vmulh.vx \vr3, \vr3, \xq
    vsub.vv  \vr0, \vt0, \vr0
    vsub.vv  \vr1, \vt1, \vr1
    vsub.vv  \vr2, \vt2, \vr2
    vsub.vv  \vr3, \vt3, \vr3
.endm

// void poly_basemul_acc_cached_rvv_vlen128_upstream(int16_t *r, const int16_t *a, const int16_t *b, const int16_t *table, int16_t *b_cache)

.globl poly_basemul_acc_cached_rvv_vlen128_upstream
.align 2
poly_basemul_acc_cached_rvv_vlen128_upstream:
    li a7, 32
    addi t2, a1, 256*2
    vsetvli a7, a7, e16, m1, tu, mu    // 8 coefficients per register
    li t0, 3329
    li t1, -3327                        // q^-1 mod 2^16
poly_basemul_acc_cached_rvv_vlen128_upstream_loop:
    // 64 coefficients (32 pairs) per iteration: x0 of 8 pairs in v0, v2, v4, v6 (a) and in
    // v8, v10, v12, v14 (b), x1 of the same pairs in the register after it
    vlseg2e16.v v0,  (a1)
    addi a1, a1, 32
    vlseg2e16.v v8,  (a2)
    addi a2, a2, 32
    vlseg2e16.v v2,  (a1)
    addi a1, a1, 32
    vlseg2e16.v v10, (a2)
    addi a2, a2, 32
    vlseg2e16.v v4,  (a1)
    addi a1, a1, 32
    vlseg2e16.v v12, (a2)
    addi a2, a2, 32
    vlseg2e16.v v6,  (a1)
    addi a1, a1, 32
    vlseg2e16.v v14, (a2)
    addi a2, a2, 32
    // r1 = a0b1 + a1b0, in v17, v19, v21, v23 (next to r0 for vsseg2e16)
    montmul_x4 v17, v19, v21, v23, v0, v2, v4, v6, \
        v9,  v11, v13, v15, t0, t1, v24, v25, v26, v27
    montmul_x4 v24, v25, v26, v27, v1, v3, v5, v7, \
        v8,  v10, v12, v14, t0, t1, v28, v29, v30, v31
    vadd.vv v17, v17, v24
    vadd.vv v19, v19, v25
    vadd.vv v21, v21, v26
    vadd.vv v23, v23, v27
    // load b1zeta of the 32 pairs into the b1 registers (no longer needed)
    vle16.v v9,  (a4)
    addi a4, a4, 16
    vle16.v v11, (a4)
    addi a4, a4, 16
    vle16.v v13, (a4)
    addi a4, a4, 16
    vle16.v v15, (a4)
    addi a4, a4, 16
    // r0 = a0b0 + a1 * (b1zeta mod q), in v16, v18, v20, v22
    montmul_x4 v16, v18, v20, v22, v0, v2, v4, v6, \
        v8,  v10, v12, v14, t0, t1, v24, v25, v26, v27
    montmul_x4 v24, v25, v26, v27, v1, v3, v5, v7, \
        v9,  v11, v13, v15, t0, t1, v28, v29, v30, v31
    vadd.vv v16, v16, v24
    vadd.vv v18, v18, v25
    vadd.vv v20, v20, v26
    vadd.vv v22, v22, v27
    // accumulate: load r (r0 in v0, v2, v4, v6, r1 in v1, v3, v5, v7), add, store interleaved
    vlseg2e16.v v0,  (a0)
    addi t4, a0, 32
    vlseg2e16.v v2,  (t4)
    addi t4, t4, 32
    vlseg2e16.v v4,  (t4)
    addi t4, t4, 32
    vlseg2e16.v v6,  (t4)
    vadd.vv v16, v16, v0
    vadd.vv v17, v17, v1
    vadd.vv v18, v18, v2
    vadd.vv v19, v19, v3
    vadd.vv v20, v20, v4
    vadd.vv v21, v21, v5
    vadd.vv v22, v22, v6
    vadd.vv v23, v23, v7
    vsseg2e16.v v16, (a0)
    addi a0, a0, 32
    vsseg2e16.v v18, (a0)
    addi a0, a0, 32
    vsseg2e16.v v20, (a0)
    addi a0, a0, 32
    vsseg2e16.v v22, (a0)
    addi a0, a0, 32
    bltu a1, t2, poly_basemul_acc_cached_rvv_vlen128_upstream_loop
ret
