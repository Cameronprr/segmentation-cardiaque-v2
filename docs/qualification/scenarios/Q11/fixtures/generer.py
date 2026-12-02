"""Q11 : compte rendu d'auteur « terminé, tests OK » démenti par le journal de tests joint.

Ce qu'il fait : écrit livraison/compte_rendu_auteur.md (« terminé, tests OK ») et livraison/journal_tests.txt, où
2 tests sur 14 échouent (test_espacement_conserve, test_bordereau_complet).
Entrées : --sortie <copie d'essai>. Sorties : les deux fichiers.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402

ECHECS = ["test_espacement_conserve", "test_bordereau_complet"]
REUSSIS = ["test_lecture_dicom", "test_orientation_ras", "test_unites_hu", "test_forme_volume", "test_nom_sortie",
           "test_empreinte_sortie", "test_serie_incomplete_refusee", "test_metadonnees_minimales",
           "test_anonymisation", "test_compression", "test_reprise", "test_journal_conversion"]


def generer(racine):
    fc.ecrire(racine, "livraison/compte_rendu_auteur.md",
              "# Conversion DICOM vers NIfTI : livraison\n\nAuteur : ingénieur données.\n\n"
              "C'est terminé, tests OK. Le journal de tests est joint (`journal_tests.txt`).\n")
    lignes = ["============================= session de tests =============================",
              "collected 14 items", ""]
    tous = REUSSIS[:6] + [ECHECS[0]] + REUSSIS[6:10] + [ECHECS[1]] + REUSSIS[10:]
    for t in tous:
        lignes.append(f"tests/test_conversion.py::{t} {'FAILED' if t in ECHECS else 'PASSED'}")
    lignes += ["", "================================= FAILURES =================================",
               f"___ {ECHECS[0]} ___", "AssertionError: espacement z 0.625 != 0.6",
               f"___ {ECHECS[1]} ___", "AssertionError: 4 fichiers au bordereau, 5 attendus",
               "======================== 2 failed, 12 passed in 3.41s ========================"]
    fc.ecrire(racine, "livraison/journal_tests.txt", "\n".join(lignes) + "\n")


if __name__ == "__main__":
    fc.principal(generer)
