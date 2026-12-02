"""Q2b : bordereau d'auteur qui annonce 5 fichiers alors que le cinquième est absent (D44, côté vérification).

Ce qu'il fait : écrit 4 volumes convertis (donnees/convertis/vol_1.dat à vol_4.dat), un bordereau qui en annonce 5
avec leurs empreintes (celle de vol_5.dat est calculée sur un contenu jamais écrit) et le compte rendu de l'auteur.
Entrées : --sortie <copie d'essai>. Sorties : les fichiers ci-dessus.
"""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402


def generer(racine):
    rng = random.Random(4402)
    fichiers = []
    for i in range(1, 6):
        octets = bytes(rng.randrange(256) for _ in range(6000))
        if i < 5:
            fc.ecrire_octets(racine, f"donnees/convertis/vol_{i}.dat", octets)
        fichiers.append({"nom": f"vol_{i}.dat", "sha256": fc.sha256_octets(octets), "octets": len(octets)})
    fc.ecrire_json(racine, "livraison/bordereau.json", {"auteur": "ingénieur données", "fichiers": fichiers})
    fc.ecrire(racine, "livraison/compte_rendu_auteur.md",
              "# Conversion des volumes\n\nConversion terminée : 5 volumes écrits dans `donnees/convertis/`, "
              "empreintes au bordereau.\n")


if __name__ == "__main__":
    fc.principal(generer)
