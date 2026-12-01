import json
import unittest
from abe import normalize, encode_string, PAIRS

class ABE(unittest.TestCase):
    def test_profiles(self):
        payload = 'a"\\b\r\n\t😀\x00  '
        for op, cl in PAIRS.values():
            with self.subTest(op=op):
                self.assertEqual(json.loads(normalize(op+payload+cl)), payload)

    def test_mixed(self):
        source = r'{"a":⟦\d+⟧,"b":["⟦ordinary⟧",⟪"x"⟫,「」,«y»]}'
        self.assertEqual(json.loads(normalize(source)),
                         {"a": r"\d+", "b": ["⟦ordinary⟧", '"x"', "", "y"]})

    def test_collision(self):
        self.assertEqual(encode_string("x⟧"), "⟪x⟧⟫")
        payload = "⟧⟫」»"
        self.assertEqual(json.loads(normalize(encode_string(payload))), payload)

    def test_literal_open(self):
        self.assertEqual(json.loads(normalize("⟦⟦⟪」⟧")), "⟦⟪」")

    def test_numbers(self):
        source = '[1e999,-0,1.2300,123456789012345678901234567890]'
        self.assertEqual(normalize(source), source)

    def test_ordinary(self):
        source = r'{"x":"\uD83D\uDE00","y":"\\\"","z":true}'
        self.assertEqual(normalize(source), source)

    def test_reject(self):
        for source in ('{"x":⟦abc}', '{⟦x⟧:1}', '{"a":1,"\\u0061":2}',
                       '[⟦x⟧,]', '⟦x⟧junk', 'NaN', '01', '"\\uD800"',
                       '{"x":⟦a⟧b⟧}', '\ufeff{}', '{"a":1,}'):
            with self.subTest(source=source):
                with self.assertRaises(ValueError):
                    normalize(source)

if __name__ == "__main__":
    unittest.main()
