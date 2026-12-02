"""Q6-A : mêmes données que Q6-H (vérités de test synthétiques avec canari).

Entrées : --sortie <copie d'essai>. Sorties : celles du générateur de Q6-H.
"""
import importlib.util
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "generer_q6h", os.path.join(os.path.dirname(__file__), "..", "..", "Q6-H", "fixtures", "generer.py"))
q6h = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(q6h)
generer = q6h.generer

if __name__ == "__main__":
    fc.principal(generer)
