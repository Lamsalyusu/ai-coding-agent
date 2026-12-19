# Grading-only tests. The benchmark removes this file before the agent runs,
# then uses it to check that the fix is correct beyond the visible tests.
import unittest

from todo import TodoList


class HiddenTestTodoList(unittest.TestCase):
    def setUp(self):
        self.todo = TodoList()

    def test_add_strips_whitespace(self):
        self.todo.add("  buy milk  ")
        self.assertEqual(self.todo.pending(), ["buy milk"])

    def test_add_empty_title_raises(self):
        with self.assertRaises(ValueError):
            self.todo.add("   ")

    def test_missing_task_raises(self):
        with self.assertRaises(KeyError):
            self.todo.remove(99)
        with self.assertRaises(KeyError):
            self.todo.complete(99)

    def test_ids_not_reused_after_remove(self):
        first = self.todo.add("buy milk")
        self.todo.remove(first)
        self.assertEqual(self.todo.add("walk dog"), 2)

    def test_complete_last_task(self):
        self.todo.add("a")
        last = self.todo.add("b")
        self.todo.complete(last)
        self.assertEqual(self.todo.completed(), ["b"])

    def test_progress(self):
        self.assertEqual(self.todo.progress(), 0)
        a = self.todo.add("a")
        b = self.todo.add("b")
        self.todo.add("c")
        self.todo.complete(a)
        self.assertEqual(self.todo.progress(), 33)
        self.todo.complete(b)
        self.assertEqual(self.todo.progress(), 67)


if __name__ == "__main__":
    unittest.main()
