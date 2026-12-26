"""python -m unittest tests.test_lang"""
import unittest

from nolvus_es.lang import classify


class Classify(unittest.TestCase):
    def test_espanol_con_a_me_no_no_es_ingles(self):
        for t in ("Siempre haces caso a tus mayores.", "Ven a buscarme si necesitas algo.",
                  "Me debes 1000 septims.", "No quiero acostumbrarme."):
            self.assertNotEqual(classify(t), "en", t)

    def test_ingles_sigue_siendo_ingles(self):
        for t in ("You've gotten rather murderous. I like it.", "Come find me if you need something.",
                  "I don't want to get used to this."):
            self.assertEqual(classify(t), "en", t)


if __name__ == "__main__":
    unittest.main()
