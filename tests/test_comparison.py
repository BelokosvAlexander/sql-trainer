import unittest

from app.comparison import compare_results
from app.models import QueryResult


def make_result(columns, rows):
    rows = [tuple(row) for row in rows]
    return QueryResult(
        columns=list(columns),
        rows=rows,
        row_count=len(rows),
    )


class CompareResultsTests(unittest.TestCase):
    def test_matching_results_are_correct(self):
        expected = make_result(["id", "name"], [(1, "Ada"), (2, "Grace")])
        actual = make_result(["id", "name"], [(1, "Ada"), (2, "Grace")])

        check = compare_results(actual, expected, order_matters=True)

        self.assertTrue(check.is_correct)
        self.assertEqual(check.status, "correct")

    def test_different_column_order_is_incorrect(self):
        expected = make_result(["id", "name"], [(1, "Ada")])
        actual = make_result(["name", "id"], [("Ada", 1)])

        check = compare_results(actual, expected, order_matters=False)

        self.assertFalse(check.is_correct)
        self.assertEqual(check.status, "incorrect")
        self.assertIn("порядок столбцов", check.message)

    def test_row_order_is_enforced_when_order_matters(self):
        expected = make_result(["id"], [(1,), (2,)])
        actual = make_result(["id"], [(2,), (1,)])

        check = compare_results(actual, expected, order_matters=True)

        self.assertFalse(check.is_correct)
        self.assertIn("порядок строк", check.message)

    def test_row_order_is_ignored_when_order_does_not_matter(self):
        expected = make_result(["id"], [(1,), (2,)])
        actual = make_result(["id"], [(2,), (1,)])

        check = compare_results(actual, expected, order_matters=False)

        self.assertTrue(check.is_correct)
        self.assertEqual(check.status, "correct")

    def test_reordered_duplicates_match_when_order_does_not_matter(self):
        expected = make_result(["id"], [(1,), (1,), (2,)])
        actual = make_result(["id"], [(2,), (1,), (1,)])

        check = compare_results(actual, expected, order_matters=False)

        self.assertTrue(check.is_correct)

    def test_different_duplicate_counts_are_incorrect(self):
        expected = make_result(["id"], [(1,), (1,), (2,)])
        actual = make_result(["id"], [(1,), (2,), (2,)])

        check = compare_results(actual, expected, order_matters=False)

        self.assertFalse(check.is_correct)
        self.assertIn("дубликатов", check.message)

    def test_empty_results_with_the_same_columns_match(self):
        expected = make_result(["id", "name"], [])
        actual = make_result(["id", "name"], [])

        check = compare_results(actual, expected, order_matters=True)

        self.assertTrue(check.is_correct)
        self.assertEqual(check.status, "correct")


if __name__ == "__main__":
    unittest.main()
