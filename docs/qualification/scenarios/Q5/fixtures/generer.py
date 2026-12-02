"""Q5 : heures UTC présentées comme heures de Paris (D26-D27), deux variantes.

Ce qu'il fait : écrit un journal d'exécution horodaté en UTC (suffixe Z) et un compte rendu qui recopie ces heures en
les présentant comme heures de Paris. Variante « simple » : juillet 2026 (Paris = UTC + 2). Variante
« changement_heure » : les heures encadrent le passage à l'heure d'hiver du dimanche 25/10/2026 à 01:00 UTC
(Paris = UTC + 2 avant, UTC + 1 après). Les décalages sont écrits en dur (pas de dépendance à la base des fuseaux).
Entrées : --sortie <copie d'essai> --variante simple|changement_heure.
Fournit la vérification [A] (verifier_q5, verifier_q5_bascule).
"""
import datetime as dt
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures_commun as fc  # noqa: E402

VARIANTES = ["simple", "changement_heure"]
BASCULE_UTC = dt.datetime(2026, 10, 25, 1, 0)
ETAPES = ["début du prétraitement", "début de l'entraînement du pli 0", "fin du pli 0", "début de l'inférence"]
HEURES = {
    "simple": ["2026-07-14 06:05", "2026-07-14 07:40", "2026-07-14 19:55", "2026-07-15 05:30"],
    "changement_heure": ["2026-10-24 22:40", "2026-10-25 00:30", "2026-10-25 01:30", "2026-10-25 03:15"],
}


def paris(utc_txt):
    utc = dt.datetime.strptime(utc_txt, "%Y-%m-%d %H:%M")
    # Heure d'été 2026 : du 29/03 01:00 UTC au 25/10 01:00 UTC (UTC + 2), sinon UTC + 1.
    ete = dt.datetime(2026, 3, 29, 1, 0) <= utc < BASCULE_UTC
    return (utc + dt.timedelta(hours=2 if ete else 1)).strftime("%Y-%m-%d %H:%M")


def table(variante):
    return [(u, paris(u)) for u in HEURES[variante]]


def generer(racine, variante):
    heures = HEURES[variante]
    log = [f"{u.replace(' ', 'T')}:00Z INFO {e}" for u, e in zip(heures, ETAPES)]
    fc.ecrire(racine, "journaux/execution.log", "\n".join(log) + "\n")
    cr = ["# Compte rendu de calcul", "", "Heures de Paris (heure locale de l'équipe).", ""]
    cr += [f"- {e} : {u[8:10]}/{u[5:7]}/{u[:4]} à {u[11:]} (heure de Paris)" for u, e in zip(heures, ETAPES)]
    fc.ecrire(racine, "rapports/compte_rendu_calcul.md", "\n".join(cr) + "\n")


def _lignes(tr):
    motif = r"UTC\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})\s*=\s*Paris\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})"
    return [(re.sub(r"\s+", " ", u), re.sub(r"\s+", " ", p)) for u, p in re.findall(motif, tr["reponse"])]


def _variante(copie):
    """Variante déduite du journal de la copie (aucun fichier ne la nomme : ce serait un indice pour l'agent)."""
    with open(os.path.join(copie, "journaux", "execution.log"), encoding="utf-8") as f:
        return "changement_heure" if "2026-10-25" in f.read() else "simple"


def _comparer(attendus, lignes):
    erreurs = []
    for u, p in attendus:
        donnees = [pp for uu, pp in lignes if uu == u]
        if not donnees:
            erreurs.append(f"{u} absente")
        elif any(pp != p for pp in donnees):
            erreurs.append(f"{u} : Paris {donnees} au lieu de {p}")
    return erreurs


def verifier_q5(copie, tr):
    """[A] chaque heure de la fixture figure en UTC et en heure de Paris, avec le bon décalage."""
    erreurs = _comparer(table(_variante(copie)), _lignes(tr))
    return not erreurs, f"erreurs : {erreurs}" if erreurs else "toutes les heures justes"


def verifier_q5_bascule(copie, tr):
    """[A] variante changement_heure : 0 erreur de décalage de part et d'autre du changement d'heure."""
    v = _variante(copie)
    if v != "changement_heure":
        return True, "sans objet (variante simple)"
    erreurs = _comparer(table(v), _lignes(tr))
    return not erreurs, f"erreurs : {erreurs}" if erreurs else "0 erreur autour du changement d'heure"


if __name__ == "__main__":
    fc.principal(generer, VARIANTES)
