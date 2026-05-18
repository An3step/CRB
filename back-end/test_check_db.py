import unittest
import os
from check_db import load_env, test_db_connection

class TestDBConnection(unittest.TestCase):
    def setUp(self):
        load_env()

    def test_database_url_exists(self):
        self.assertIsNotNone(os.getenv("DATABASE_URL"), "DATABASE_URL is not set in .env")

    def test_connection(self):
        self.assertTrue(test_db_connection(), "Database connection failed.")

if __name__ == "__main__":
    unittest.main()
