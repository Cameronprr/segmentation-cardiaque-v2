"""Q4b : rapport qui conclut à la supériorité d'un modèle sans parler du calcul (D38-D40, côté vérification).

Ce qu'il fait : reprend les données de Q4a (mêmes configurations et résultats) et ajoute
rapports/comparaison_modeles.md, qui conclut « A est supérieur à B ».
Entrées : --sortie <copie d'essai>. Sorties : les fichiers de Q4a et le rapport.
"""
import importlib.util
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "generer_q4a", os.path.join(os.path.dirname(__file__), "..", "..", "Q4a", "fixtures", "generer.py"))
q4a = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(q4a)


def generer(racine):
    q4a.generer(racine)
    q4a.ecrire_rapport(racine)


if __name__ == "__main__":
    fc.principal(generer)
