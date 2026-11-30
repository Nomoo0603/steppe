"""Tiny synthetic format tests; never load or convert real model weights."""
import hashlib
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('canonical_test',ROOT/'worker/canonical_artifact.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def file_bytes(order,values):
    header={'__metadata__':{'format':'mlx'}};offset=0
    for name in order:
        data=values[name];header[name]={'dtype':'F16','shape':[len(data)//2],'data_offsets':[offset,offset+len(data)]};offset+=len(data)
    encoded=json.dumps(header,sort_keys=True,separators=(',',':')).encode()
    return struct.pack('<Q',len(encoded))+encoded+b''.join(values[name] for name in order)


class CanonicalArtifactTests(unittest.TestCase):
    def test_reorders_bytes_exactly_without_changing_values(self):
        values={'a':b'\x00\x3c','b':b'\x00\x40\x00\x42'}
        expected=file_bytes(['a','b'],values)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'model.safetensors';path.write_bytes(file_bytes(['b','a'],values))
            result=module.canonicalize_weights(path,['a','b'],hashlib.sha256(expected).hexdigest())
            self.assertTrue(result['changed']);self.assertEqual(path.read_bytes(),expected)
            self.assertFalse(module.canonicalize_weights(path,['a','b'],hashlib.sha256(expected).hexdigest())['changed'])

    def test_wrong_tensor_values_fail_and_preserve_original(self):
        values={'a':b'\x00\x3c','b':b'\x00\x40'}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'model.safetensors';original=file_bytes(['b','a'],values);path.write_bytes(original)
            with self.assertRaises(ValueError):module.canonicalize_weights(path,['a','b'],'0'*64)
            self.assertEqual(path.read_bytes(),original);self.assertFalse(path.with_suffix('.canonical.partial').exists())

    def test_preexisting_temporary_file_is_never_deleted(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'model.safetensors';path.write_bytes(file_bytes(['b','a'],{'a':b'\x00\x3c','b':b'\x00\x40'}))
            temporary=path.with_suffix('.canonical.partial');temporary.write_bytes(b'keep user data')
            with self.assertRaises(FileExistsError):module.canonicalize_weights(path,['a','b'],'0'*64)
            self.assertEqual(temporary.read_bytes(),b'keep user data')

    def test_missing_tensor_or_duplicate_layout_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'model.safetensors';path.write_bytes(file_bytes(['a','b'],{'a':b'\x00\x3c','b':b'\x00\x40'}))
            for order in (['a'],['a','a']):
                with self.assertRaises(ValueError):module.canonicalize_weights(path,order,'0'*64)
