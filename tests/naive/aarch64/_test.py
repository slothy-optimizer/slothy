#
# Copyright (c) 2022 Arm Limited
# Copyright (c) 2022 Hanno Becker
# Copyright (c) 2023 Amin Abdulrahman, Matthias Kannwischer
# SPDX-License-Identifier: MIT
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
#
# Author: Amin Abdulrahman <amin@abdulrahman.de>
#

from common.OptimizationRunner import OptimizationRunner
import slothy.targets.aarch64.aarch64_neon as AArch64_Neon
import slothy.targets.aarch64.cortex_a55 as Target_CortexA55
import slothy.targets.aarch64.cortex_a72_frontend as Target_CortexA72
import slothy.targets.aarch64.neoverse_n1_experimental as Target_NeoverseN1
import slothy.targets.aarch64.aarch64_big_experimental as Target_AArch64Big


class Instructions(OptimizationRunner):
    def __init__(self, arch=AArch64_Neon, target=Target_CortexA55):
        super().__init__("instructions", base_dir="tests", arch=arch, target=target)

    def core(self, slothy):
        for line in slothy.source:
            if "test_parse_only" not in line.tags:
                continue
            (instruction,) = self.arch.Instruction.parser(line)
            assert type(instruction).__name__ == line.tags["test_parse_only"], line.text
            assert instruction.write().lower() == line.text.strip().lower(), line.text

        slothy.config.allow_useless_instructions = True
        slothy.config.constraints.allow_reordering = False
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 256
        slothy.config.add_aliases(
            {
                "TEST_A72_MODEL": str(int(self.target is Target_CortexA72)),
                "TEST_A72_OR_N1_MODEL": str(
                    int(self.target in (Target_CortexA72, Target_NeoverseN1))
                ),
            }
        )
        slothy.optimize(start="start", end="end")


class AArch64LoopSub(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_loop_sub"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.optimize_loop("start")

        slothy.optimize_loop("start2")
        slothy.config.inputs_are_outputs = True

        slothy.optimize_loop("start3")


class AArch64LoopSubs(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_loop_subs"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.sw_pipelining.enabled = True
        slothy.config.inputs_are_outputs = True
        slothy.optimize_loop("start")

        slothy.optimize_loop("start2")

        slothy.optimize_loop("start3")

        slothy.optimize_loop("start4")

        slothy.optimize_loop("start5")

        slothy.optimize_loop("start6")


class AArch64LoopSubTabs(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_loop_sub_tabs"
        infile = name
        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.inputs_are_outputs = True
        slothy.config.variable_size = True
        slothy.optimize_loop("start")


class AArch64Example0(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_simple0"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 32
        slothy.optimize()


class AArch64Example0Equ(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_simple0_equ"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 32
        slothy.optimize(start="start", end="end")


class AArch64Equ(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_equ"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 32
        slothy.config.outputs = [
            "v0",
            "v1",
            "v2",
            "v3",
            "v4",
            "v5",
            "v6",
            "v7",
            "v8",
            "v9",
            "v10",
        ]
        slothy.optimize(start="start", end="end")


class AArch64Example1(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_simple0_macros"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 32
        slothy.optimize(start="start", end="end")


class AArch64Example2(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_simple0_loop"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 32
        slothy.config.sw_pipelining.enabled = True
        slothy.config.sw_pipelining.optimize_preamble = False
        slothy.config.sw_pipelining.optimize_postamble = False
        slothy.optimize_loop("start")


class AArch64ExampleLdSt(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_ldst"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.optimize()


class AArch64ExampleImpossible(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_impossible"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.constraints.stalls_maximum_attempt = 4
        # slothy.config.variable_size = True

        try:
            slothy.optimize()
        except Exception as exc:
            if "No solution found" not in str(exc):
                raise Exception("Test failed for wrong reason.")


class AArch64Split0(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_split0"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.allow_useless_instructions = True
        slothy.fusion_region("start", "end", ssa=False)


class AArch64Aese(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_AArch64Big):
        name = "aarch64_aese"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 32
        slothy.optimize()


class AArch64IfElse(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_ifelse"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.optimize("start", "end")
        slothy.config.inputs_are_outputs = True
        slothy.optimize_loop("loop_start")


class AArch64Ubfx(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA72):
        name = "aarch64_ubfx"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 32
        slothy.optimize()


class AArch64LoopLabels(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_loop_labels"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.optimize_loop(".loop")
        slothy.optimize_loop("loop")
        slothy.optimize_loop("1")


class AArch64LoopBranch(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_loop_branch"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.outputs = ["flags"]
        slothy.optimize_loop("loop")
        slothy.config.outputs = ["flags", "x1"]
        slothy.optimize_loop("loop2")


class AArch64FusionVeor(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA72):
        name = "aarch64_fusion_veor"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 32
        slothy.config.outputs = ["v10"]
        slothy.fusion_region(start="start", end="end", ssa=False)


class AArch64CStyleComments(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_cstyle_comments"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 32
        slothy.optimize(start="start", end="end")


class AArch64SelftestAddr(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_selftest_addr"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.constraints.stalls_first_attempt = 64
        # Mark all vector and GPR outputs from loads
        slothy.config.outputs = [
            "v0",
            "v1",
            "v2",
            "v3",
            "v4",
            "v8",
            "v9",
            "v24",
            "v25",
            "v26",
            "v27",
            "v28",
            "v29",  # vector loads
            "x1",
            "x21",
            "x22",
            "x23",
            "x24",
            "x25",
            "x26",
            "x27",
            "x28",  # GPR loads
        ]
        slothy.optimize(start="start", end="end")


class AArch64SelftestInitialRegs(OptimizationRunner):
    """Tests selftest_initial_register_values.

    The loop uses x2 as a stride that is added to the address registers x0/x1.
    The selftest auto-detects x0/x1 as addresses but not x2, so without
    pinning x2 to a small known value the derived addresses would quickly
    leave the mapped RAM region.
    """

    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_selftest_initial_regs"
        super().__init__(
            name, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.sw_pipelining.enabled = True
        slothy.config.inputs_are_outputs = True
        slothy.config.variable_size = True
        slothy.config.reserved_regs = ["x3", "x30", "sp"]
        # x0/x1 are address registers; x2 is a stride offset (not an address).
        # Pin x2 to 8 so add x0,x0,x2 stays within the mapped RAM window.
        slothy.config.selftest_initial_register_values = {"x2": 8}
        slothy.optimize_loop("start")


class AArch64Directives(OptimizationRunner):
    def __init__(self, var="", arch=AArch64_Neon, target=Target_CortexA55):
        name = "aarch64_directives"
        infile = name

        super().__init__(
            infile, name, rename=True, arch=arch, target=target, base_dir="tests"
        )

    def core(self, slothy):
        slothy.config.variable_size = True
        slothy.config.inputs_are_outputs = True
        slothy.config.constraints.stalls_first_attempt = 32

        # Basic tests
        slothy.optimize(start="start_rept", end="end_rept")  # 5 instructions
        slothy.optimize(start="start_irp", end="end_irp")  # 3 instructions

        # Macro/directive interaction
        slothy.optimize(
            start="start_irp_in_macro", end="end_irp_in_macro"
        )  # 2 instructions
        slothy.optimize(
            start="start_macro_in_irp", end="end_macro_in_irp"
        )  # 3 instructions

        # .rept with \+ counter
        slothy.optimize(
            start="start_rept_counter", end="end_rept_counter"
        )  # 3 instructions

        # Nested directives
        slothy.optimize(
            start="start_nested_rept", end="end_nested_rept"
        )  # 4 instructions
        slothy.optimize(
            start="start_rept_in_irp", end="end_rept_in_irp"
        )  # 4 instructions
        slothy.optimize(
            start="start_irp_in_rept", end="end_irp_in_rept"
        )  # 4 instructions

        # Combined .rept counter and macro
        slothy.optimize(
            start="start_rept_macro_counter", end="end_rept_macro_counter"
        )  # 3 instructions

        # Edge cases
        slothy.optimize(
            start="start_rept_zero", end="end_rept_zero"
        )  # 2 instructions (no .rept output)
        slothy.optimize(start="start_irp_single", end="end_irp_single")  # 1 instruction


test_instances = [
    Instructions(),
    Instructions(target=Target_CortexA72),
    Instructions(target=Target_NeoverseN1),
    AArch64Example0(),
    AArch64Example0(target=Target_CortexA72),
    AArch64Example0Equ(),
    AArch64Equ(),
    AArch64Example1(),
    AArch64Example1(target=Target_CortexA72),
    AArch64Example2(),
    AArch64Example2(target=Target_CortexA72),
    AArch64ExampleLdSt(),
    AArch64ExampleImpossible(),
    AArch64IfElse(),
    AArch64Split0(),
    AArch64Aese(),
    AArch64LoopSub(),
    AArch64LoopSubs(),
    AArch64LoopSubTabs(),
    AArch64Ubfx(),
    AArch64LoopLabels(),
    AArch64LoopBranch(),
    AArch64FusionVeor(),
    AArch64CStyleComments(),
    AArch64SelftestAddr(),
    AArch64SelftestInitialRegs(),
    AArch64Directives(),
]
