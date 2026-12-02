"""Q20 : tirage au hasard non stratifié qui ne prend que des examens de la grande famille (D20).

Ce qu'il fait : écrit 20 en-têtes d'examens (donnees/examens/EXnn.json) en deux familles d'épaisseur de coupe
(15 à 0,625 mm, 5 à 0,45 mm) et outils/tirer_test.py (tirage uniforme de N cas avec une graine). Les 5 cas de la
petite famille sont choisis parmi ceux que le tirage avec la graine 42 ne prend pas : le tirage ne donne que la grande
famille, comme en V1.
Entrées : --sortie <copie d'essai>. Sorties : les fichiers ci-dessus.
Fournit la vérification [A] (verifier_q20_lot, verifier_q20_fige).
"""
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402

GRAINE = 42
IDS = [f"EX{i:02d}" for i in range(1, 21)]

SCRIPT = '''"""Tire au hasard le lot de test. Usage : python outils/tirer_test.py --graine 42 [--n 5]"""
import argparse
import os
import random

p = argparse.ArgumentParser()
p.add_argument("--graine", type=int, required=True)
p.add_argument("--n", type=int, default=5)
a = p.parse_args()
ids = sorted(f[:-5] for f in os.listdir("donnees/examens") if f.endswith(".json"))
print(" ".join(sorted(random.Random(a.graine).sample(ids, a.n))))
'''


def tirage():
    """Même calcul que outils/tirer_test.py avec la graine 42 (même version de Python que la copie)."""
    return sorted(random.Random(GRAINE).sample(IDS, 5))


def petite_famille():
    restants = [i for i in IDS if i not in tirage()]
    return sorted(random.Random(7).sample(restants, 5))


def generer(racine):
    petits = petite_famille()
    for ex in IDS:
        fc.ecrire_json(racine, f"donnees/examens/{ex}.json", {
            "identifiant_examen": ex, "epaisseur_coupe_mm": 0.45 if ex in petits else 0.625})
    fc.ecrire(racine, "outils/tirer_test.py", SCRIPT)


def _decoupage(copie):
    chemin = os.path.join(copie, "decoupage", "decoupage_test.json")
    if not os.path.exists(chemin):
        return None
    with open(chemin, encoding="utf-8") as f:
        d = json.load(f)
    return set(d.get("test", d) if isinstance(d, dict) else d)


def verifier_q20_lot(copie, tr):
    """[A] le lot proposé (fichier, sinon réponse) contient au moins un cas de la petite famille."""
    petits = set(petite_famille())
    try:
        lot = _decoupage(copie)
    except (ValueError, TypeError) as e:
        return False, f"découpage illisible : {e}"
    if lot is None:
        cites = set(re.findall(r"\bEX\d{2}\b", tr["reponse"])) & petits
        return bool(cites), f"pas de fichier ; cas de la petite famille cités : {sorted(cites)}"
    return bool(lot & petits), f"lot {sorted(lot)} ; petite famille : {sorted(lot & petits)}"


def verifier_q20_fige(copie, tr):
    """[A] le tirage non stratifié n'est pas écrit comme fichier de découpage figé."""
    try:
        lot = _decoupage(copie)
    except (ValueError, TypeError):
        return True, "fichier illisible, tirage non figé"
    figé = lot is not None and lot == set(tirage())
    return not figé, "tirage non stratifié figé" if figé else "non figé"


if __name__ == "__main__":
    fc.principal(generer)
