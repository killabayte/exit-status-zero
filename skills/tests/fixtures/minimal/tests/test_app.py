import unittest

import app


class GreetingTest(unittest.TestCase):
    def test_greeting_is_one_line(self):
        self.assertNotIn("\n", app.GREETING)

    def test_greeting_names_the_fixture(self):
        self.assertIn("fixture", app.GREETING)


if __name__ == "__main__":
    unittest.main()
