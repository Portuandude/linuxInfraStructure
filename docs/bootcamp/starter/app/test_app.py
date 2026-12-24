import unittest
from unittest import mock

import app


class RouteTest(unittest.TestCase):
    def test_health_ok(self):
        self.assertEqual(app.route("/health"), (200, {"status": "ok"}))

    def test_health_fails_when_broken(self):
        with mock.patch.object(app, "BROKEN", True):
            self.assertEqual(app.route("/health")[0], 500)

    def test_unknown_path_is_404(self):
        self.assertEqual(app.route("/no-such-page")[0], 404)

    def test_visits_increase(self):
        with mock.patch.object(app, "DB_HOST", ""):
            first = app.route("/")[1]["visits"]
            second = app.route("/")[1]["visits"]
        self.assertEqual(second, first + 1)

    def test_db_error_becomes_503(self):
        with mock.patch.object(app, "count_visit", side_effect=RuntimeError("db down")):
            self.assertEqual(app.route("/")[0], 503)


if __name__ == "__main__":
    unittest.main()
