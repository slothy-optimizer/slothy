import os

from common.OptimizationRunner import OptimizationRunner
from slothy.helper import SourceLine
import slothy.targets.riscv.riscv as RISC_V
import slothy.targets.riscv.xuantie_c908 as Target_XuanTieC908

SUBFOLDER = os.path.basename(os.path.dirname(__file__)) + "/"
# psABI callee-saved registers (ra, tp, s0-s11): reserved in the RVV kernels so that
# they need no save/restore (the naive versions only use caller-saved registers)
CALLEE_SAVED = ["x1", "x4", "x8", "x9"] + [f"x{i}" for i in range(18, 28)]


class RISC_V_ntt8l_singleissue_plant_rv64im(OptimizationRunner):
    def __init__(self, var="", arch=RISC_V, target=Target_XuanTieC908, timeout=None):
        name = "ntt_dilithium_8l_singleissue_plant_rv64im"
        # subpath = "ntt_dilithium/"
        infile = name

        if var != "":
            name += f"_{var}"
            infile += f"_{var}"
        # name += f"_{target_label_dict[target]}"

        super().__init__(
            infile,
            name,
            subfolder=SUBFOLDER,
            rename=True,
            arch=arch,
            target=target,
            funcname="ntt_8l_rv64im",
            timeout=timeout,
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 32
        slothy.config.inputs_are_outputs = True

        r = slothy.config.reserved_regs
        r += ["x3"]
        slothy.config.reserved_regs = r

        slothy.config.sw_pipelining.enabled = True
        slothy.config.sw_pipelining.halving_heuristic = True
        slothy.config.split_heuristic = True
        slothy.config.split_heuristic_factor = 5
        slothy.config.split_heuristic_repeat = 2
        slothy.config.split_heuristic_stepsize = 0.05
        # slothy.config.split_heuristic_factor = 10
        # slothy.config.split_heuristic_repeat = 1
        # slothy.config.split_heuristic_stepsize = 0.3
        slothy.optimize_loop("ntt_8l_rv64im_loop1")
        slothy.optimize_loop("ntt_8l_rv64im_loop2")


class RISC_V_ntt8l_dualissue_plant_rv64im(OptimizationRunner):
    def __init__(self, var="", arch=RISC_V, target=Target_XuanTieC908, timeout=None):
        name = "ntt_dilithium_8l_dualissue_plant_rv64im"
        infile = name

        if var != "":
            name += f"_{var}"
            infile += f"_{var}"

        super().__init__(
            infile,
            name,
            subfolder=SUBFOLDER,
            rename=True,
            arch=arch,
            target=target,
            funcname="ntt_8l_dual_rv64im",
            timeout=timeout,
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 32
        slothy.config.inputs_are_outputs = True

        r = slothy.config.reserved_regs
        r += ["x3"]
        slothy.config.reserved_regs = r

        slothy.config.sw_pipelining.enabled = False  # breaks due to use of gp as temp reg
        slothy.config.sw_pipelining.halving_heuristic = False
        slothy.config.split_heuristic = True
        slothy.config.split_heuristic_factor = 5
        slothy.config.split_heuristic_repeat = 2
        slothy.config.split_heuristic_stepsize = 0.05
        slothy.optimize_loop("ntt_8l_rv64im_loop1")
        slothy.optimize_loop("ntt_8l_rv64im_loop2")


class RISC_V_intt8l_plant_rv64im(OptimizationRunner):
    def __init__(self, var="", arch=RISC_V, target=Target_XuanTieC908, timeout=None):
        name = "intt_dilithium_8l_plant_rv64im"
        infile = name

        super().__init__(
            infile,
            name,
            subfolder=SUBFOLDER,
            rename=True,
            arch=arch,
            target=target,
            funcname=name if var == "" else f"{name}_{var}",
            timeout=timeout,
            var=var,
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 32
        slothy.config.inputs_are_outputs = True

        r = slothy.config.reserved_regs
        r += ["x3"]
        slothy.config.reserved_regs = r
        if self.var == "":
            slothy.config.sw_pipelining.enabled = True
            slothy.config.sw_pipelining.halving_heuristic = True
        if self.var == "dual":   # sw pipelining breaks since gp is used both as loop cntr and temp reg
            slothy.config.sw_pipelining.enabled = False
            slothy.config.sw_pipelining.halving_heuristic = False
        slothy.config.split_heuristic = True
        slothy.config.split_heuristic_factor = 5
        slothy.config.split_heuristic_repeat = 2
        slothy.config.split_heuristic_stepsize = 0.05
        # slothy.config.split_heuristic_factor = 10
        # slothy.config.split_heuristic_repeat = 1
        # slothy.config.split_heuristic_stepsize = 0.3
        slothy.optimize_loop("intt_rv64im_loop1")
        slothy.optimize_loop("intt_rv64im_loop2")


class RISC_V_ntt_rvv_vlen128(OptimizationRunner):
    def __init__(self, var="", arch=RISC_V, target=Target_XuanTieC908, timeout=None):
        name = "ntt_dilithium_rvv_vlen128"
        infile = name

        if var != "":
            name += f"_{var}"
            infile += f"_{var}"
        # name += f"_{target_label_dict[target]}"

        super().__init__(
            infile,
            name,
            subfolder=SUBFOLDER,
            rename=True,
            arch=arch,
            target=target,
            funcname="ntt_rvv_vlen128",
            timeout=timeout,
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 34
        slothy.config.constraints.stalls_maximum_attempt = 2048
        slothy.config.inputs_are_outputs = True

        slothy.config.split_heuristic = True
        slothy.config.split_heuristic_factor = 60
        slothy.config.split_heuristic_stepsize = 0.05
        slothy.config.timeout = 180
        slothy.config.split_heuristic_repeat = 2
        slothy.config.split_heuristic_estimate_performance = False

        slothy.config.with_preprocessor = True
        r = slothy.config.reserved_regs
        r += ["x3"] + CALLEE_SAVED
        slothy.config.reserved_regs = r
        slothy.config.compiler_include_paths = (
            "examples/naive/riscv/ntt_dilithium/include"
        )
        # slothy.config.allow_useless_instructions = True
        # slothy.fusion_region("start", "end", ssa=False)
        slothy.optimize("start", "end")


class RISC_V_ntt_rvv_vlen128_barret_mul(OptimizationRunner):
    def __init__(self, var="", arch=RISC_V, target=Target_XuanTieC908, timeout=None):
        name = "ntt_dilithium_rvv_vlen128_barret_mul"
        infile = "ntt_dilithium_rvv_vlen128_barret_mul_unfolded"

        if var != "":
            name += f"_{var}"
            infile += f"_{var}"
        # name += f"_{target_label_dict[target]}"

        super().__init__(
            infile,
            name,
            subfolder=SUBFOLDER,
            rename=True,
            arch=arch,
            target=target,
            funcname="ntt_rvv_vlen128_barret_mul",
            timeout=timeout,
        )

    def core(self, slothy):
        import slothy.targets.riscv.xuantie_c908 as target_module

        # The vsetivli (e32, m1) lives in the preamble, outside the loop kernel,
        # so SLOTHY can't infer LMUL/SEW from the body -- set it explicitly.
        target_module.lmul = 1
        target_module.sew = 32

        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 512
        slothy.config.inputs_are_outputs = True

        slothy.config.sw_pipelining.enabled = True
        slothy.config.sw_pipelining.halving_heuristic = True
        slothy.config.split_heuristic = True
        slothy.config.split_heuristic_factor = 5
        slothy.config.split_heuristic_stepsize = 0.05
        slothy.config.timeout = 180
        slothy.config.split_heuristic_repeat = 2

        slothy.config.with_preprocessor = True
        r = slothy.config.reserved_regs
        r += ["x3"]
        slothy.config.reserved_regs = r
        slothy.config.compiler_include_paths = (
            "examples/naive/riscv/ntt_dilithium/include"
        )
        # slothy.config.allow_useless_instructions = True
        # slothy.fusion_region("start", "end", ssa=False)
        slothy.optimize_loop("layer1234_start")
        slothy.optimize_loop("layer5678_start")


class RISC_V_intt_rvv_vlen128_barret_mul(OptimizationRunner):
    def __init__(self, var="", arch=RISC_V, target=Target_XuanTieC908, timeout=None):
        name = "intt_dilithium_rvv_vlen128_barret_mul"
        infile = "intt_dilithium_rvv_vlen128_barret_mul_unfolded"

        if var != "":
            name += f"_{var}"
            infile += f"_{var}"

        super().__init__(
            infile,
            name,
            subfolder=SUBFOLDER,
            rename=True,
            arch=arch,
            target=target,
            funcname="intt_rvv_vlen128_barret_mul",
            timeout=timeout,
        )

    def core(self, slothy):
        import slothy.targets.riscv.xuantie_c908 as target_module

        # as for the NTT: the vsetivli (e32, m1) is outside the loop kernels
        target_module.lmul = 1
        target_module.sew = 32

        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 512
        slothy.config.inputs_are_outputs = True

        slothy.config.sw_pipelining.enabled = True
        slothy.config.sw_pipelining.halving_heuristic = True
        slothy.config.split_heuristic = True
        slothy.config.split_heuristic_factor = 10  # layer4321 has ~350 instructions
        slothy.config.split_heuristic_stepsize = 0.05
        slothy.config.timeout = 180
        slothy.config.split_heuristic_repeat = 2

        slothy.config.with_preprocessor = True
        r = slothy.config.reserved_regs
        r += ["x3", "x7"] + CALLEE_SAVED  # x7 = t2: loop counter
        slothy.config.reserved_regs = r
        slothy.config.compiler_include_paths = (
            "examples/naive/riscv/ntt_dilithium/include"
        )
        slothy.optimize_loop("layer8765_start")
        slothy.optimize_loop("layer4321_start")


class RISC_V_intt_rvv_vlen128_barret_mul_reduce(RISC_V_intt_rvv_vlen128_barret_mul):
    # same source as the Barrett INTT, with INTT_REDUCE_INPUT: every input coefficient is
    # Barrett-reduced after the load (accepts any int32 input); same SLOTHY config (core).
    # Separate output file and function name, so both opt versions can be linked together.
    def __init__(self, var="", arch=RISC_V, target=Target_XuanTieC908, timeout=None):
        name = "intt_dilithium_rvv_vlen128_barret_mul_reduce"
        infile = "intt_dilithium_rvv_vlen128_barret_mul_unfolded"
        outfile = "intt_dilithium_rvv_vlen128_barret_mul_reduce_unfolded"

        if var != "":
            name += f"_{var}"
            infile += f"_{var}"
            outfile += f"_{var}"

        OptimizationRunner.__init__(
            self,
            infile,
            name,
            outfile=outfile,
            subfolder=SUBFOLDER,
            rename=True,
            arch=arch,
            target=target,
            funcname="intt_rvv_vlen128_barret_mul_reduce",
            timeout=timeout,
        )

    def core(self, slothy):
        # SLOTHY cannot pass -D to the preprocessor, so the define is put at the top of the
        # source. It ends up in the opt file as well, which therefore needs no -D either.
        define = SourceLine.read_multiline("#define INTT_REDUCE_INPUT")
        slothy.source = define + slothy.source
        slothy.original_source = define + slothy.original_source
        super().core(slothy)


class RISC_V_intt_rvv_vlen128(OptimizationRunner):
    def __init__(self, var="", arch=RISC_V, target=Target_XuanTieC908, timeout=None):
        name = "intt_dilithium_rvv_vlen128"
        infile = name

        if var != "":
            name += f"_{var}"
            infile += f"_{var}"
        # name += f"_{target_label_dict[target]}"

        super().__init__(
            infile,
            name,
            subfolder=SUBFOLDER,
            rename=True,
            arch=arch,
            target=target,
            funcname="intt_rvv_vlen128",
            timeout=timeout,
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 512
        slothy.config.inputs_are_outputs = True

        slothy.config.split_heuristic = True
        slothy.config.split_heuristic_factor = 60
        slothy.config.split_heuristic_stepsize = 0.05
        slothy.config.timeout = 180
        slothy.config.split_heuristic_repeat = 2
        slothy.config.split_heuristic_estimate_performance = False

        slothy.config.with_preprocessor = True
        r = slothy.config.reserved_regs
        r += ["x3"] + CALLEE_SAVED
        slothy.config.reserved_regs = r
        slothy.config.compiler_include_paths = (
            "examples/naive/riscv/ntt_dilithium/include"
        )
        slothy.optimize("start", "end")

class RISC_V_normal2ntt_order_rvv_vlen128(OptimizationRunner):
    def __init__(self, var="", arch=RISC_V, target=Target_XuanTieC908, timeout=None):
        name = "dilithium_normal2ntt_order_rvv_vlen128"
        infile = name

        if var != "":
            name += f"_{var}"
            infile += f"_{var}"
        # name += f"_{target_label_dict[target]}"

        super().__init__(
            infile,
            name,
            subfolder=SUBFOLDER,
            rename=True,
            arch=arch,
            target=target,
            funcname="normal2ntt_order_rvv_vlen128",
            timeout=timeout,
        )

    def core(self, slothy):
        import slothy.targets.riscv.xuantie_c908 as target_module

        target_module.lmul = 1

        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 32
        slothy.config.inputs_are_outputs = True

        # slothy.config.sw_pipelining.enabled = True
        # slothy.config.sw_pipelining.halving_heuristic = True
        slothy.config.split_heuristic = True
        slothy.config.split_heuristic_factor = 10
        slothy.config.split_heuristic_repeat = 1
        slothy.config.split_heuristic_stepsize = 0.05

        slothy.config.constraints.allow_renaming = False
        slothy.config.constraints.allow_reordering = False

        r = slothy.config.reserved_regs
        r += ["x3", "x12"] + CALLEE_SAVED
        slothy.config.reserved_regs = r
        slothy.optimize_loop("normal2ntt_order_rvv_vlen128_loop")
        #slothy.optimize("start", "end")


class RISC_V_ntt2normal_order_rvv_vlen128(OptimizationRunner):
    def __init__(self, var="", arch=RISC_V, target=Target_XuanTieC908, timeout=None):
        name = "dilithium_ntt2normal_order_rvv_vlen128"
        infile = name

        if var != "":
            name += f"_{var}"
            infile += f"_{var}"
        # name += f"_{target_label_dict[target]}"

        super().__init__(
            infile,
            name,
            subfolder=SUBFOLDER,
            rename=True,
            arch=arch,
            target=target,
            funcname="ntt2normal_order_rvv_vlen128",
            timeout=timeout,
        )

    def core(self, slothy):
        import slothy.targets.riscv.xuantie_c908 as target_module

        target_module.lmul = 1

        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 32
        slothy.config.inputs_are_outputs = True

        slothy.config.sw_pipelining.enabled = True
        slothy.config.sw_pipelining.halving_heuristic = True
        slothy.config.split_heuristic = True
        slothy.config.split_heuristic_factor = 5
        slothy.config.split_heuristic_repeat = 2
        slothy.config.split_heuristic_stepsize = 0.05

        r = slothy.config.reserved_regs
        r += ["x3", "x12"] + CALLEE_SAVED
        slothy.config.reserved_regs = r
        slothy.optimize_loop("ntt2normal_order_rvv_vlen128_loop")

example_instances = [
    RISC_V_ntt8l_singleissue_plant_rv64im(target=Target_XuanTieC908, timeout=300),
    RISC_V_ntt8l_dualissue_plant_rv64im(timeout=300),
    RISC_V_intt8l_plant_rv64im(timeout=300),
    RISC_V_intt8l_plant_rv64im(timeout=300, var="dual"),
    RISC_V_ntt_rvv_vlen128(target=Target_XuanTieC908),
    RISC_V_ntt_rvv_vlen128_barret_mul(target=Target_XuanTieC908),
    RISC_V_intt_rvv_vlen128_barret_mul(target=Target_XuanTieC908),
    RISC_V_intt_rvv_vlen128_barret_mul_reduce(target=Target_XuanTieC908),
    RISC_V_intt_rvv_vlen128(timeout=300),
    RISC_V_normal2ntt_order_rvv_vlen128(),
    RISC_V_ntt2normal_order_rvv_vlen128(),
]
