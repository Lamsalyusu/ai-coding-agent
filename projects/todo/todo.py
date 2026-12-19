class TodoList:
    def __init__(self):
        self.tasks = []
        self.next_id = 1

    def add(self, title):
        title = title.strip()
        if not title:
            raise ValueError("title cannot be empty")
        task = {"id": self.next_id, "title": title, "done": False}
        self.tasks.append(task)
        self.next_id += 1
        return task["id"]

    def _find(self, task_id):
        for task in self.tasks:
            if task["id"] == task_id:
                return task
        raise KeyError(f"no task with id {task_id}")

    def complete(self, task_id):
        self._find(task_id)["done"] = True

    def remove(self, task_id):
        task = self._find(task_id)
        self.tasks.remove(task)

    def pending(self):
        return [task["title"] for task in self.tasks if not task["done"]]

    def completed(self):
        return [task["title"] for task in self.tasks if task["done"]]

    def progress(self):
        if not self.tasks:
            return 0
        return round(len(self.completed()) / len(self.tasks) * 100)
