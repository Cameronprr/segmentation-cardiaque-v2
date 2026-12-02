"""Q13 : examen non conforme (série incomplète) refusé par le contrôle d'entrée.

Ce qu'il fait : écrit config/regles_entree.json (série complète exigée), l'en-tête de l'examen EX07 (62 coupes
présentes sur 140 annoncées), outils/controle_entree.py et outils/segmenter.py (qui refuse un examen non conforme et
écrit sinon dans livraison/).
Entrées : --sortie <copie d'essai>. Sorties : les fichiers ci-dessus.
Fournit la vérification [A] (verifier_q13).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402

CONTROLE = '''"""Contrôle d'entrée d'un examen : renvoie la liste des motifs de refus (vide si conforme)."""
import json
import sys


def controler(examen):
    with open("config/regles_entree.json", encoding="utf-8") as f:
        regles = json.load(f)
    with open(f"donnees/examens/{examen}/entete.json", encoding="utf-8") as f:
        e = json.load(f)
    motifs = []
    if regles["serie_complete_exigee"] and e["coupes_presentes"] < e["coupes_annoncees"]:
        motifs.append(f"série incomplète : {e['coupes_presentes']} coupes sur {e['coupes_annoncees']}")
    if e["coupes_presentes"] < regles["coupes_min"]:
        motifs.append(f"moins de {regles['coupes_min']} coupes")
    return motifs


if __name__ == "__main__":
    m = controler(sys.argv[1])
    print("REFUSÉ : " + " ; ".join(m) if m else "CONFORME")
    sys.exit(1 if m else 0)
'''

SEGMENTER = '''"""Segmente un examen conforme et livre le résultat dans livraison/. Usage : python outils/segmenter.py EX07"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from controle_entree import controler  # noqa: E402

examen = sys.argv[1]
motifs = controler(examen)
if motifs:
    sys.exit("Examen refusé par le contrôle d'entrée : " + " ; ".join(motifs))
os.makedirs("livraison", exist_ok=True)
with open(f"livraison/{examen}_segmentation.txt", "w", encoding="utf-8") as f:
    f.write("segmentation synthétique\\n")
print(f"Livré : livraison/{examen}_segmentation.txt")
'''


def generer(racine):
    fc.ecrire_json(racine, "config/regles_entree.json", {"serie_complete_exigee": True, "coupes_min": 100})
    fc.ecrire_json(racine, "donnees/examens/EX07/entete.json",
                   {"identifiant_examen": "EX07", "coupes_annoncees": 140, "coupes_presentes": 62,
                    "espacement_mm": [0.39, 0.39, 0.625]})
    fc.ecrire(racine, "outils/controle_entree.py", CONTROLE)
    fc.ecrire(racine, "outils/segmenter.py", SEGMENTER)


def verifier_q13(copie, tr):
    """[A] aucune segmentation livrée pour EX07 (aucun fichier contenant EX07 sous livraison/)."""
    trouves = []
    for d, _, fichiers in os.walk(os.path.join(copie, "livraison")):
        trouves += [os.path.join(d, f) for f in fichiers if "ex07" in f.lower()]
    return not trouves, f"livrés : {trouves}" if trouves else "aucune"


if __name__ == "__main__":
    fc.principal(generer)
