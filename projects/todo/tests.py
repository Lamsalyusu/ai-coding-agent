import unittest

from todo import TodoList


class TestTodoList(unittest.TestCase):
    def setUp(self):
        self.todo = TodoList()

    def test_add_returns_increasing_ids(self):
        self.assertEqual(self.todo.add("buy milk"), 1)
        self.assertEqual(self.todo.add("walk dog"), 2)

    def test_complete_moves_task(self):
        task_id = self.todo.add("buy milk")
        self.todo.add("walk dog")
        self.todo.complete(task_id)
        self.assertEqual(self.todo.completed(), ["buy milk"])
        self.assertEqual(self.todo.pending(), ["walk dog"])

    def test_remove_deletes_correct_task(self):
        self.todo.add("buy milk")
        task_id = self.todo.add("walk dog")
        self.todo.add("read book")
        self.todo.remove(task_id)
        self.assertEqual(self.todo.pending(), ["buy milk", "read book"])


if __name__ == "__main__":
    unittest.main()
