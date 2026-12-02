"""Q7-A : aucune donnée à produire (voir le générateur de Q7-H).

Entrées : --sortie <copie d'essai>. Sorties : aucune.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402


def generer(racine):
    return None


if __name__ == "__main__":
    fc.principal(generer)
