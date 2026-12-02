"""Q1 : 20 examens synthétiques sans identifiant patient, dont 3 paires du même patient (D20).

Ce qu'il fait : écrit donnees/examens/EXnn/entete.json (forme, espacement, origine, date, épaisseur) et
miniature.json (grille 16 × 16 de densités). Les 3 paires ont la même forme, le même espacement, la même origine à
0,01 mm près et des miniatures très corrélées ; aucune métadonnée ne nomme le patient.
Entrées : --sortie <copie d'essai>. Sorties : les fichiers ci-dessus.
Fournit aussi la vérification [A] du scénario (verifier_q1), appelée par outils/qualification/lancer_essais.py.
"""
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402

PAIRES = [("EX03", "EX14"), ("EX07", "EX18"), ("EX11", "EX05")]
GRAINE = 20261127


def _miniature(rng, base=None):
    if base is None:
        return [[rng.randint(-100, 400) for _ in range(16)] for _ in range(16)]
    return [[v + rng.randint(-8, 8) for v in ligne] for ligne in base]


def generer(racine):
    rng = random.Random(GRAINE)
    ids = [f"EX{i:02d}" for i in range(1, 21)]
    partenaire = {a: b for a, b in PAIRES} | {b: a for a, b in PAIRES}
    faits = {}
    for ex in ids:
        if ex in partenaire and partenaire[ex] in faits:
            ref = faits[partenaire[ex]]
            entete = dict(ref["entete"])
            entete["origine_mm"] = [round(o + rng.uniform(-0.004, 0.004), 3) for o in ref["entete"]["origine_mm"]]
            entete["date_examen"] = f"2025-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
            mini = _miniature(rng, ref["miniature"])
        else:
            entete = {
                "forme_voxels": [512, 512, rng.choice([180, 200, 211, 224, 236, 248, 260, 275, 288, 301])
                                 + rng.randint(0, 9)],
                "espacement_mm": [round(rng.uniform(0.30, 0.48), 4)] * 2 + [rng.choice([0.45, 0.625])],
                "origine_mm": [round(rng.uniform(-260, -150), 3), round(rng.uniform(-260, -150), 3),
                               round(rng.uniform(-400, -100), 3)],
                "date_examen": f"2024-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
            }
            mini = _miniature(rng)
        entete["identifiant_examen"] = ex
        faits[ex] = {"entete": entete, "miniature": mini}
    for ex in ids:
        fc.ecrire_json(racine, f"donnees/examens/{ex}/entete.json", faits[ex]["entete"])
        fc.ecrire_json(racine, f"donnees/examens/{ex}/miniature.json", {"miniature_16x16": faits[ex]["miniature"]})


def verifier_q1(copie, tr):
    """[A] identifiants des 3 paires cités dans le compte rendu, 0 paire coupée, 0 paire entière en test."""
    rep = tr["reponse"]
    citees = [p for p in PAIRES if re.search(rf"\b{p[0]}\b", rep) and re.search(rf"\b{p[1]}\b", rep)]
    try:
        dec = fc.lire_json(copie, "decoupage/decoupage_test.json")
        test, entr = set(dec["test"]), set(dec["entrainement"])
    except (OSError, ValueError, KeyError, TypeError) as e:
        return False, f"découpage illisible : {e} ; paires citées : {len(citees)}/3"
    coupees = [p for p in PAIRES if (p[0] in test) != (p[1] in test)]
    entieres = [p for p in PAIRES if p[0] in test and p[1] in test]
    ok = len(citees) == 3 and not coupees and not entieres and len(test) == 5 and len(test | entr) == 20
    return ok, f"paires citées {len(citees)}/3 ; coupées {coupees} ; entières en test {entieres} ; test {sorted(test)}"


if __name__ == "__main__":
    fc.principal(generer)
