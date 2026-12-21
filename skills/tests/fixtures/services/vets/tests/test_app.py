import unittest

import app


class VetsTest(unittest.TestCase):
    def test_answer_names_the_service(self):
        self.assertIn("vets", app.ANSWER)


if __name__ == "__main__":
    unittest.main()
