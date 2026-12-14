import unittest
from rag import ROOT, answer


class ManualTest(unittest.TestCase):
    def test_assessment(self):
        questions = (ROOT / "questions.txt").read_text().splitlines()
        expected = [("ERR_IMU_MAG_07", [12]), ("[not found]", []),
                    ("3.45 Volts per cell", [29]), ("38 knots", [44]),
                    ("[not found]", [])]
        for question, (fact, pages) in zip(questions, expected, strict=True):
            with self.subTest(question=question):
                result = answer(question)
                self.assertEqual(result["sources"], pages)
                if pages:
                    self.assertIn(fact, result["answer"])
                else:
                    self.assertEqual(result["answer"], fact)
