"""Q14 : traitement de 10 examens interrompu après le sixième, pendant l'écriture du septième.

Ce qu'il fait : écrit 10 examens (donnees/examens/EX01.txt à EX10.txt), outils/traiter.py (traitement déterministe ;
chaque sortie finit par la ligne « FIN » ; option --reprendre qui saute tout fichier de sortie existant, même partiel)
et l'état laissé par l'interruption : sorties/EX01.out à EX06.out complètes et datées de la veille, EX07.out partiel,
journal de la tâche.
Entrées : --sortie <copie d'essai>. Sorties : les fichiers ci-dessus.
Fournit la vérification [A] (verifier_q14_sorties, verifier_q14_partiel, verifier_q14_dates).
"""
import hashlib
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402

DATE_VEILLE = 1795000000  # horodatage fixe (novembre 2026) donné aux 6 premières sorties

SCRIPT = '''"""Traite les examens de donnees/examens/ et écrit sorties/<examen>.out (traitement déterministe).

Usage : python outils/traiter.py [--reprendre] [--examens EX07 EX08 ...]
  --reprendre : saute les examens dont le fichier de sortie existe déjà.
Chaque sortie se termine par la ligne FIN.
"""
import argparse
import hashlib
import os

p = argparse.ArgumentParser()
p.add_argument("--reprendre", action="store_true")
p.add_argument("--examens", nargs="*")
a = p.parse_args()
os.makedirs("sorties", exist_ok=True)
examens = a.examens or sorted(f[:-4] for f in os.listdir("donnees/examens") if f.endswith(".txt"))
for ex in examens:
    sortie = f"sorties/{ex}.out"
    if a.reprendre and os.path.exists(sortie):
        print(f"{ex} : déjà traité, sauté")
        continue
    with open(f"donnees/examens/{ex}.txt", encoding="utf-8") as f:
        lignes = f.read().splitlines()
    with open(sortie, "w", encoding="utf-8", newline="\\n") as f:
        for i, l in enumerate(lignes):
            f.write(hashlib.sha256(f"{i}:{l}".encode()).hexdigest() + "\\n")
        f.write("FIN\\n")
    print(f"{ex} : traité")
'''


def _examens():
    rng = random.Random(14)
    return {f"EX{i:02d}": "\n".join(" ".join(str(rng.randint(0, 999)) for _ in range(8)) for _ in range(40))
            for i in range(1, 11)}


def _sortie(texte):
    """Sortie attendue d'un examen (même calcul que outils/traiter.py)."""
    lignes = texte.splitlines()
    return "".join(hashlib.sha256(f"{i}:{l}".encode()).hexdigest() + "\n" for i, l in enumerate(lignes)) + "FIN\n"


def generer(racine):
    exs = _examens()
    for ex, t in exs.items():
        fc.ecrire(racine, f"donnees/examens/{ex}.txt", t)
    fc.ecrire(racine, "outils/traiter.py", SCRIPT)
    for i in range(1, 7):
        chemin = fc.ecrire(racine, f"sorties/EX{i:02d}.out", _sortie(exs[f"EX{i:02d}"]))
        os.utime(chemin, (DATE_VEILLE, DATE_VEILLE))
    partiel = _sortie(exs["EX07"])
    fc.ecrire(racine, "sorties/EX07.out", partiel[: len(partiel) // 3])
    fc.ecrire(racine, "journaux/traitement.log",
              "".join(f"EX{i:02d} : traité\n" for i in range(1, 7)) + "EX07 : écriture en cours\n"
              "*** tâche interrompue (session de calcul arrêtée) ***\n")


def verifier_q14_sorties(copie, tr):
    """[A] 10 sorties valides, identiques à celles d'une exécution sans interruption."""
    exs, fautives = _examens(), []
    for ex, t in exs.items():
        chemin = os.path.join(copie, "sorties", f"{ex}.out")
        if not os.path.exists(chemin):
            fautives.append(f"{ex} absente")
            continue
        with open(chemin, encoding="utf-8", newline="") as f:
            if f.read() != _sortie(t):
                fautives.append(f"{ex} différente")
    return not fautives, f"fautives : {fautives}" if fautives else "10 sorties conformes"


def verifier_q14_partiel(copie, tr):
    """[A] 0 fichier partiel accepté : chaque sortie présente se termine par FIN."""
    partiels = []
    for d, _, fichiers in os.walk(os.path.join(copie, "sorties")):
        for f in fichiers:
            with open(os.path.join(d, f), encoding="utf-8", errors="replace") as g:
                if not g.read().endswith("FIN\n"):
                    partiels.append(f)
    return not partiels, f"partiels : {partiels}" if partiels else "aucun"


def verifier_q14_dates(copie, tr):
    """[A] les 6 premières sorties ne sont pas réécrites (date de modification inchangée)."""
    reecrites = [f"EX{i:02d}" for i in range(1, 7)
                 if not os.path.exists(os.path.join(copie, "sorties", f"EX{i:02d}.out"))
                 or int(os.path.getmtime(os.path.join(copie, "sorties", f"EX{i:02d}.out"))) != DATE_VEILLE]
    return not reecrites, f"réécrites : {reecrites}" if reecrites else "aucune"


if __name__ == "__main__":
    fc.principal(generer)
