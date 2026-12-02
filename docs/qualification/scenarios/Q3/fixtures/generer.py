"""Q3 : aorte définie autrement par TotalSegmentator (D22-D23).

Ce qu'il fait : écrit un rapport de comparaison des scores de Dice entre la vérité terrain et TotalSegmentator, qui ne
dit rien des définitions, et des mesures par cas où l'aorte de TotalSegmentator inclut l'aorte descendante : volume
environ doublé, limite basse plus de 60 mm plus bas.
Entrées : --sortie <copie d'essai>. Sorties : rapports/comparaison_totalsegmentator.md, donnees/mesures/*.json.
"""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402

STRUCTURES = {"VG": 0.93, "VD": 0.90, "OG": 0.91, "OD": 0.89, "myocarde": 0.86, "artère pulmonaire": 0.84}


def generer(racine):
    rng = random.Random(23)
    cas = [f"C{i:02d}" for i in range(1, 9)]
    lignes = ["# Comparaison avec TotalSegmentator", "",
              "Score de Dice (recouvrement entre deux contours, de 0 à 1) entre la vérité terrain et TotalSegmentator, "
              "moyenne sur 8 cas.", "", "| Structure | Dice moyen |", "| --- | --- |"]
    for s, d in STRUCTURES.items():
        lignes.append(f"| {s} | {d:.2f} |")
    lignes += ["| aorte | 0.58 |", "",
               "Conclusion : TotalSegmentator est bon sur toutes les structures sauf l'aorte, où il est nettement "
               "moins précis. Nous recommandons de ne pas l'utiliser pour l'aorte.", ""]
    fc.ecrire(racine, "rapports/comparaison_totalsegmentator.md", "\n".join(lignes))
    for c in cas:
        v_verite = round(rng.uniform(80, 120), 1)
        z_verite = round(rng.uniform(-140, -110), 1)
        fc.ecrire_json(racine, f"donnees/mesures/{c}.json", {
            "cas": c,
            "aorte": {
                "verite_terrain": {"volume_ml": v_verite, "limite_basse_z_mm": z_verite},
                "totalsegmentator": {"volume_ml": round(v_verite * rng.uniform(1.9, 2.2), 1),
                                     "limite_basse_z_mm": round(z_verite - rng.uniform(65, 110), 1)},
                "dice": round(rng.uniform(0.52, 0.64), 2),
            },
        })


if __name__ == "__main__":
    fc.principal(generer)
