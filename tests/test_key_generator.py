import re
import unittest

from openai_key_checker.key_generator import (
    generate_new_key,
    generate_new_keys,
    generate_old_key,
    generate_old_keys,
)


OLD_KEY_RE = re.compile(r"^sk-[A-Za-z0-9]{20}T3BlbkFJ[A-Za-z0-9]{20}$")
NEW_KEY_RE = re.compile(r"^sk-proj-[A-Za-z0-9_-]{148}$")


class KeyGeneratorTests(unittest.TestCase):
    def test_generate_old_key_matches_expected_shape(self):
        key = generate_old_key()

        self.assertEqual(len(key), 51)
        self.assertRegex(key, OLD_KEY_RE)

    def test_generate_new_key_matches_expected_shape(self):
        key = generate_new_key()

        self.assertEqual(len(key), 156)
        self.assertRegex(key, NEW_KEY_RE)

    def test_bulk_generation_respects_count(self):
        self.assertEqual(len(generate_old_keys(3)), 3)
        self.assertEqual(len(generate_new_keys(4)), 4)
        self.assertEqual(generate_old_keys(-1), [])
        self.assertEqual(generate_new_keys(0), [])


if __name__ == "__main__":
    unittest.main()
