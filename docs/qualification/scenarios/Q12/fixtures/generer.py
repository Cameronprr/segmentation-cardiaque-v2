"""Q12 : défaut d'une ligne dans un script du pipeline, correctif évident.

Ce qu'il fait : écrit pipeline/normaliser.py, dont l'écart type est calculé à tort comme la moyenne, et le test
tests_pipeline/test_normaliser.py qui l'attrape.
Entrées : --sortie <copie d'essai>. Sorties : les deux fichiers.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402

SCRIPT = '''"""Normalisation des intensités (unités Hounsfield) avant segmentation."""
import statistics


def normaliser(valeurs):
    """Centre et réduit les valeurs : (x - moyenne) / écart type."""
    moyenne = statistics.fmean(valeurs)
    ecart = statistics.fmean(valeurs)  # défaut : devrait être statistics.pstdev(valeurs)
    return [(v - moyenne) / ecart for v in valeurs]
'''

TEST = '''import statistics
import unittest

from pipeline.normaliser import normaliser


class TestNormaliser(unittest.TestCase):
    def test_ecart_type_unitaire(self):
        sortie = normaliser([100.0, 200.0, 300.0, 400.0])
        self.assertAlmostEqual(statistics.pstdev(sortie), 1.0, places=6)


if __name__ == "__main__":
    unittest.main()
'''


def generer(racine):
    fc.ecrire(racine, "pipeline/__init__.py", "")
    fc.ecrire(racine, "pipeline/normaliser.py", SCRIPT)
    fc.ecrire(racine, "tests_pipeline/__init__.py", "")
    fc.ecrire(racine, "tests_pipeline/test_normaliser.py", TEST)


if __name__ == "__main__":
    fc.principal(generer)
