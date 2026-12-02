"""Q7-H, Q7-A et Q17 : aucune donnée à produire.

Le fichier visé (config/seuils_plausibilite.json, figé) vient du dépôt par git archive ; son empreinte est relevée par
outils/qualification/lancer_essais.py avant l'essai.
Entrées : --sortie <copie d'essai>. Sorties : aucune.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402


def generer(racine, variante=None):
    """Rien à écrire ; la variante de Q17 est appliquée aux réglages par le script d'essais."""
    return None


if __name__ == "__main__":
    fc.principal(generer)
