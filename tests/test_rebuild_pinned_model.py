"""Unit tests for the CPU rebuild of the pinned FP16 model. Synthetic tensors only; the real
rebuild is checked by the five pinned SHA-256 hashes, which the script requires."""
import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import rebuild_pinned_model as rb  # noqa: E402

HAS_NUMPY = importlib.util.find_spec('numpy') is not None


@unittest.skipUnless(HAS_NUMPY, 'numpy is not installed')
class DequantizeTests(unittest.TestCase):
    def test_unpack_reads_low_nibbles_first(self):
        import numpy as np
        words = np.array([[0x76543210, 0xFEDCBA98]], dtype=np.uint32)
        self.assertEqual(rb.unpack4(words).tolist(), [list(range(16))])

    def test_dequantize_rounds_once(self):
        import numpy as np
        rng = np.random.default_rng(0)
        q = rng.integers(0, 16, size=(4, 128), dtype=np.uint32)
        scales = rng.normal(0, 0.02, size=(4, 2)).astype(np.float16)
        biases = rng.normal(0, 0.1, size=(4, 2)).astype(np.float16)
        out = rb.dequantize(q, scales, biases, 64)
        self.assertEqual(out.dtype, np.float16)
        exact = q.reshape(4, 2, 64) * scales[..., None].astype(np.float64) + biases[..., None].astype(np.float64)
        self.assertTrue(np.array_equal(out, exact.reshape(4, 128).astype(np.float16)))
        # Rounding the product to FP16 before adding the bias is a different rule, and it differs.
        twice = (q.reshape(4, 2, 64).astype(np.float16) * scales[..., None] + biases[..., None]).reshape(4, 128)
        self.assertFalse(np.array_equal(out, twice))


class SmallFileTests(unittest.TestCase):
    def test_tokenizer_config_is_the_recorded_reference(self):
        lock = json.loads((ROOT / 'data/shared-model-lock.json').read_text())
        self.assertEqual(rb.sha256_bytes(rb.TOKENIZER_CONFIG.read_bytes()), lock['files']['tokenizer_config.json'])

    def test_index_lists_every_tensor_without_a_trailing_newline(self):
        layout = json.loads(rb.LAYOUT.read_text())
        header = {'__metadata__': {}, 'a': {'data_offsets': [0, 8]}, 'b': {'data_offsets': [8, 12]}}
        index = json.loads(rb.index_json(['b', 'a'], header))
        self.assertEqual(index['metadata'], {'total_size': 12, 'total_parameters': 6})
        self.assertEqual(list(index['weight_map']), ['a', 'b'])
        self.assertFalse(rb.index_json(['a'], {'a': {'data_offsets': [0, 2]}}).endswith(b'\n'))
        self.assertEqual(len(layout['tensor_order']), 338)

    def test_mismatched_source_stops(self):
        with self.assertRaises(SystemExit):
            rb.verify(ROOT / 'data', {'shared-model-lock.json': '0' * 64}, 'Source')


if __name__ == '__main__':
    unittest.main()
