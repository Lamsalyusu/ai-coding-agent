# Grading-only tests. The benchmark removes this file before the agent runs,
# then uses it to check that the fix is correct beyond the visible tests.
import unittest

from textutils import (
    capitalize_words,
    is_palindrome,
    most_common_word,
    truncate,
    word_count,
)


class HiddenTestTextUtils(unittest.TestCase):
    def test_word_count_extra_spaces(self):
        self.assertEqual(word_count("  spaced   out  "), 2)
        self.assertEqual(word_count(""), 0)

    def test_capitalize_single_letters(self):
        self.assertEqual(capitalize_words("a b"), "A B")

    def test_palindrome_mixed_case_and_punctuation(self):
        self.assertTrue(is_palindrome("A man, a plan, a canal: Panama"))
        self.assertTrue(is_palindrome("Noon"))

    def test_most_common_word_case_insensitive(self):
        self.assertEqual(most_common_word("the cat and The dog"), "the")

    def test_most_common_word_blank(self):
        self.assertIsNone(most_common_word("   "))
        self.assertIsNone(most_common_word(""))

    def test_truncate_boundaries(self):
        self.assertEqual(truncate("exactly10!", 10), "exactly10!")
        self.assertEqual(truncate("this is too long", 10), "this is...")


if __name__ == "__main__":
    unittest.main()
