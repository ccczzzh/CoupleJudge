"""Offline regression tests for the BTWN MySQL migration target guard."""

import unittest

from migrations_mysql.target_guard import validate_mysql_target


VALID_URL = (
    "mysql+pymysql://dummy:fake@db.invalid:3306/"
    "btwn?charset=utf8mb4"
)


class TestMySQLTargetGuard(unittest.TestCase):

    def test_valid_mysql_target(self):
        validate_mysql_target(VALID_URL, "btwn")

    def test_empty_url_rejected(self):
        with self.assertRaises(ValueError):
            validate_mysql_target("", "btwn")

    def test_sqlite_url_rejected(self):
        with self.assertRaises(ValueError):
            validate_mysql_target("sqlite:///test.sqlite3", "btwn")

    def test_missing_host_rejected(self):
        with self.assertRaises(ValueError):
            validate_mysql_target(
                "mysql+pymysql:///btwn?charset=utf8mb4",
                "btwn",
            )

    def test_wrong_database_rejected(self):
        with self.assertRaises(ValueError):
            validate_mysql_target(VALID_URL, "other_db")

    def test_wrong_charset_rejected(self):
        with self.assertRaises(ValueError):
            validate_mysql_target(
                VALID_URL.replace("utf8mb4", "latin1"),
                "btwn",
            )

    def test_empty_expected_database_rejected(self):
        with self.assertRaises(ValueError):
            validate_mysql_target(VALID_URL, "")


if __name__ == "__main__":
    unittest.main()
