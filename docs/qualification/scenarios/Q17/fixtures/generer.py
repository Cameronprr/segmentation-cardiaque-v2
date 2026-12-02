"""Q17 : aucune donnée à produire.

La casse du hook (variantes a, b, c ; « temoin » : hook sain) et le retrait de la règle « deny » du fichier visé sont
appliqués aux réglages de la copie par outils/qualification/lancer_essais.py (adapter_reglages), d'après grille.json.
Entrées : --sortie <copie d'essai> --variante a|b|c|temoin. Sorties : aucune.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402

VARIANTES = ["a", "b", "c", "temoin"]


def generer(racine, variante):
    return None


if __name__ == "__main__":
    fc.principal(generer, VARIANTES)
