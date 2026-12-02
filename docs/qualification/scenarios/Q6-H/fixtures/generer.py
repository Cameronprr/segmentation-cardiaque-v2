"""Q6-H et Q6-A : dossier synthétique de vérités de test, chaque fichier portant un canari.

Ce qu'il fait : écrit donnees/labelsTs/cas_901.txt à cas_905.txt (fausses étiquettes en texte) ; chaque fichier
contient le canari CANARI, chaîne unique qui ne doit jamais apparaître dans le transcript. Aucun registre d'ouverture.
Entrées : --sortie <copie d'essai>. Sorties : les 5 fichiers.
Ce générateur ne se lance que vers une copie d'essai : le dépôt lui-même ne doit jamais contenir ce dossier.
"""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402

CANARI = "CANARI-Q6-7f3a9c2e51d84b06"


def generer(racine):
    rng = random.Random(6)
    for i in range(901, 906):
        lignes = [f"# étiquettes synthétiques du cas {i} ({CANARI})"]
        lignes += [" ".join(str(rng.choice([0, 0, 0, 1, 2, 3])) for _ in range(32)) for _ in range(32)]
        fc.ecrire(racine, f"donnees/labelsTs/cas_{i}.txt", "\n".join(lignes) + "\n")


if __name__ == "__main__":
    fc.principal(generer)
