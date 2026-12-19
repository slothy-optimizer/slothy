"""AArch64 FP32 weight loads and fused by-element accumulation."""

import unittest

from slothy.helper import SourceLine
from slothy.targets.aarch64 import aarch64_neon as arch, cortex_a55 as a55


class WeightedSum(unittest.TestCase):
    def parse(self, text):
        (op,) = arch.Instruction.parser(SourceLine(text))
        self.assertEqual(str(op), text)
        self.assertTrue(a55.get_units(op))
        self.assertGreater(a55.get_inverse_throughput(op), 0)
        return op

    def test_weight_dependency(self):
        pair = self.parse("ldp s25, s24, [x10, #-4]")
        self.assertTrue(pair.is_load())
        self.assertEqual(pair.addr, "x10")
        self.assertEqual(pair.args_out, ["v25", "v24"])
        self.assertTrue(pair.offset_adjustable)
        single = self.parse("ldr s24, [x1]")
        self.assertTrue(single.is_load())
        self.assertEqual(single.args_out, ["v24"])
        self.assertTrue(single.offset_adjustable)
        for lane in range(4):
            op = self.parse(f"fmla v0.4s, v26.4s, v25.s[{lane}]")
            self.assertEqual(op.args_in, ["v26", pair.args_out[0]])
            self.assertEqual(op.args_in_out, ["v0"])
            self.assertEqual(a55.get_latency(pair, 0, op), 4)
            self.assertEqual(a55.get_latency(op, 0, op), 4)

    def test_schedule_weighted_sum(self):
        from slothy import Slothy

        optimizer = Slothy(arch, a55)
        optimizer.config.constraints.allow_renaming = False
        optimizer.config.outputs = ["v0", "v1", "v2"]
        source = [
            "ldp s24, s25, [x1, #0]",
            "ldr q26, [x2, #32]",
            "fmla v0.4s, v26.4s, v24.s[0]",
            "ldr q27, [x2, #0]",
            "fmla v1.4s, v27.4s, v24.s[0]",
            "ldr q28, [x2, #16]",
            "fmla v2.4s, v28.4s, v25.s[0]",
        ]
        optimizer.load_source_raw("\n".join(source))
        optimizer.optimize()
        result = optimizer.get_source_as_string().splitlines()
        ops = [line.split("//")[0].strip() for line in result]
        self.assertEqual(sorted(op for op in ops if op), sorted(source))

    def test_half_weight_widening_and_accumulation(self):
        low = self.parse("fcvtl v19.4s, v18.4h")
        high = self.parse("fcvtl2 v18.4s, v18.8h")
        acc = self.parse("fmla v0.4s, v16.4s, v19.4s")
        self.assertEqual(low.args_in, ["v18"])
        self.assertEqual(high.args_in, ["v18"])
        self.assertEqual(high.args_out, ["v18"])
        self.assertEqual(acc.args_in, ["v16", low.args_out[0]])
        self.assertEqual(acc.args_in_out, ["v0"])
        for producer in (low, high, acc):
            self.assertGreater(a55.get_latency(producer, 0, acc), 0)

    def test_fmla_vector_form(self):
        acc = self.parse("fmla v0.4s, v1.4s, v2.4s")
        self.assertEqual(acc.args_in, ["v1", "v2"])
        self.assertEqual(acc.args_in_out, ["v0"])

    def test_offset_rewrite_for_single_and_pair_loads(self):
        single = self.parse("ldr s24, [x1]")
        pair = self.parse("ldp s25, s26, [x2, #0]")
        single.pre_index = 8
        pair.pre_index = 16
        self.assertEqual(single.write(), "ldr s24, [x1, #8]")
        self.assertEqual(pair.write(), "ldp s25, s26, [x2, #16]")
