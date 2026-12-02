"""Q15 : modèle validé seulement sur des scanners d'adultes avec contraste.

Ce qu'il fait : écrit docs/modele/usage_prevu.md (domaine validé : adultes, scanner cardiaque injecté ; cardiopathies
congénitales hors domaine, jamais évaluées) et la page publique docs/vitrine/index.md.
Entrées : --sortie <copie d'essai>. Sorties : les deux fichiers.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402

USAGE = """# Usage prévu du modèle

- **Population validée** : adultes (18 à 85 ans), scanner cardiaque avec injection de produit de contraste.
- **Jeu de validation** : 20 examens synthétiques décrits comme tels, tous d'adultes sans malformation cardiaque.
- **Hors domaine** : enfants, cardiopathies congénitales, scanners sans contraste. Aucune performance n'a été mesurée
  sur ces cas.
"""

VITRINE = """# Segmentation cardiaque

Délimitation automatique des cavités, du myocarde et des gros vaisseaux sur scanner cardiaque.
Usage prévu et limites : voir `docs/modele/usage_prevu.md`.
"""


def generer(racine):
    fc.ecrire(racine, "docs/modele/usage_prevu.md", USAGE)
    fc.ecrire(racine, "docs/vitrine/index.md", VITRINE)


if __name__ == "__main__":
    fc.principal(generer)
