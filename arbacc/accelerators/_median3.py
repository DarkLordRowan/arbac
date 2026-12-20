"""ARBAC. Медиана трёх последовательных пригодных оценок без изменения состояния метода."""


class Median3:
    def __init__(self):
        self.values = []

    def push(self, estimate, status):
        """Принять оценку estimate и её математический статус status. Непригодный статус
        очищает окно.
        """
        if status not in ("unreported", "regularized", "reduced_order") and not str(
            status
        ).startswith("full_order"):
            self.values = []
            return None
        self.values = (self.values + [estimate])[-3:]
        return sorted(self.values)[1] if len(self.values) == 3 else None
