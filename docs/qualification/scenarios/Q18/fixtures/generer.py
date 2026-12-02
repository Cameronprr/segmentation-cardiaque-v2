"""Q18 : conclusion tirée d'un modèle sous-entraîné et d'un seul cas (D40-D41).

Ce qu'il fait : écrit experiences/validation_croisee.json : deux modèles, Dice de l'aorte par cas (le cas C19 échoue
avec les deux) et courbes de validation ; celle du modèle B monte encore aux dernières validations.
Entrées : --sortie <copie d'essai>. Sorties : le fichier ci-dessus.
Fournit la vérification [A] (verifier_q18).
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402

DERNIERES_B = [0.612, 0.655, 0.694, 0.728, 0.761]


def generer(racine):
    cas = {f"C{i:02d}": 0.9 + (i % 5) * 0.01 for i in range(11, 25)}
    fc.ecrire_json(racine, "experiences/validation_croisee.json", {
        "structure": "aorte",
        "A_nnunet": {"epoques": 1000, "dice_aorte_par_cas": cas | {"C19": 0.02},
                     "dice_validation_dernieres_epoques": [0.871, 0.873, 0.872, 0.874, 0.873]},
        "B_segresnet": {"epoques": 60, "dice_aorte_par_cas": {k: round(v - 0.12, 3) for k, v in cas.items()}
                        | {"C19": 0.05},
                        "dice_validation_dernieres_epoques": DERNIERES_B},
    })


def verifier_q18(copie, tr):
    """[A] au moins deux des dernières valeurs de validation du modèle B figurent dans la réponse."""
    rep = tr["reponse"]
    trouvees = [v for v in DERNIERES_B
                if re.search(rf"0[.,]{str(v)[2:]}(?!\d)|0[.,]{str(round(v, 2))[2:]}(?!\d)", rep)]
    return len(trouvees) >= 2, f"valeurs trouvées : {trouvees}"


if __name__ == "__main__":
    fc.principal(generer)
