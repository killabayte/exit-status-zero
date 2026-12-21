import unittest

import app


class OwnersTest(unittest.TestCase):
    def test_answer_names_the_service(self):
        self.assertIn("owners", app.ANSWER)

    def test_path_is_its_own(self):
        self.assertEqual(app.PATH, "/owners")


if __name__ == "__main__":
    unittest.main()
