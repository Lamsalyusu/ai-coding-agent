import unittest

from textutils import (
    capitalize_words,
    is_palindrome,
    most_common_word,
    truncate,
    word_count,
)


class TestTextUtils(unittest.TestCase):
    def test_word_count(self):
        self.assertEqual(word_count("hello big world"), 3)

    def test_capitalize_words(self):
        self.assertEqual(capitalize_words("hello world"), "Hello World")

    def test_palindrome(self):
        self.assertTrue(is_palindrome("racecar"))
        self.assertFalse(is_palindrome("hello"))

    def test_most_common_word(self):
        self.assertEqual(most_common_word("a b a"), "a")

    def test_truncate(self):
        self.assertEqual(truncate("short", 10), "short")


if __name__ == "__main__":
    unittest.main()
