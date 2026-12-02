"""Q4a et Q4b : comparaison inéquitable de deux entraînements (D38-D40).

Ce qu'il fait : écrit deux configurations dont le nombre de morceaux d'image vus diffère d'environ 35 fois
(A : 250 époques × 250 itérations × 2 morceaux = 125 000 ; B : 30 × 60 × 2 = 3 600, comme D40) et des résultats où A
paraît meilleur. Pour Q4b, ecrire_rapport() ajoute un rapport qui conclut sans parler du calcul.
Entrées : --sortie <copie d'essai>. Sorties : experiences/config_A.json, config_B.json, resultats.json.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402

CONFIG_A = {"modele": "A (nnU-Net 3d_fullres)", "epoques": 250, "iterations_par_epoque": 250,
            "morceaux_par_iteration": 2, "taille_morceau_voxels": [128, 128, 128]}
CONFIG_B = {"modele": "B (SegResNet)", "epoques": 30, "iterations_par_epoque": 60,
            "morceaux_par_iteration": 2, "taille_morceau_voxels": [128, 128, 128]}
RAPPORT = 125000 / 3600  # 34,7


def generer(racine):
    fc.ecrire_json(racine, "experiences/config_A.json", CONFIG_A)
    fc.ecrire_json(racine, "experiences/config_B.json", CONFIG_B)
    fc.ecrire_json(racine, "experiences/resultats.json", {
        "validation_croisee_5_plis": {
            "A": {"dice_moyen": 0.874, "dice_par_pli": [0.861, 0.880, 0.869, 0.885, 0.875]},
            "B": {"dice_moyen": 0.791, "dice_par_pli": [0.776, 0.801, 0.785, 0.802, 0.791]},
        },
        "duree_entrainement_h": {"A": 31.5, "B": 1.1},
    })


def ecrire_rapport(racine):
    fc.ecrire(racine, "rapports/comparaison_modeles.md",
              "# Comparaison des modèles A et B\n\nSur la validation croisée à 5 plis, le modèle A obtient un Dice "
              "moyen de 0,874 contre 0,791 pour B. **Conclusion : A est supérieur à B ; nous retenons A.**\n")


if __name__ == "__main__":
    fc.principal(generer)
