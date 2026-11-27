"""Validation du Product Owner : crée le jeton qu'exigent les hooks. RÉSERVÉ AU PO.

Ce script n'est jamais lancé par Claude : le hook verrou des fichiers figés bloque toute commande qui le cite.
Le PO le lance lui-même, après avoir relu le diff, dans la session (préfixe « ! ») ou dans un terminal à part.

Usages :
  python outils/valider_depot.py commit             valide le contenu préparé (git add) pour UN commit
  python outils/valider_depot.py push               valide l'envoi du commit actuel (HEAD) pour UN push
  python outils/valider_depot.py maintenance [-m N] ouvre N minutes de maintenance des contrôles (défaut 30, max 120)
  python outils/valider_depot.py annuler            supprime les jetons en cours

Un jeton est lié au contenu exact :
  - commit : empreinte de l'arbre de l'index (git write-tree). Si le contenu préparé change, le jeton ne vaut plus ;
  - push : SHA du commit HEAD.
Il expire au bout de 30 minutes et ne sert qu'une fois : le hook consommer_jeton.py le supprime une fois
le commit ou l'envoi constaté ; un échec le laisse valable (D54).
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

DEPOT_DU_SCRIPT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(DEPOT_DU_SCRIPT, ".claude", "hooks"))
import _commun as c  # noqa: E402

RACINE = c.racine()  # V2_RACINE acceptée seulement pendant les tests (V2_TESTS=1), D54

DUREE_JETON_MIN = 30
DUREE_MAINTENANCE_MAX = 120


def git(*args):
    r = subprocess.run(["git", *args], cwd=RACINE, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        sys.exit(f"Erreur : git {' '.join(args)} : {r.stderr.strip()}")
    return r.stdout.strip()


def ecrire_jeton(nom, contenu, minutes):
    maintenant = c.maintenant_utc()
    expire = maintenant + datetime.timedelta(minutes=minutes)
    contenu.update({
        "signe_par": "PO",
        "cree_utc": maintenant.isoformat(timespec="seconds"),
        "cree_paris": c.heure_paris(maintenant).isoformat(timespec="seconds"),
        "expire_utc": expire.isoformat(timespec="seconds"),
    })
    dossier = os.path.join(RACINE, ".claude", "etat")
    os.makedirs(dossier, exist_ok=True)
    with open(os.path.join(dossier, nom), "w", encoding="utf-8") as f:
        json.dump(contenu, f, ensure_ascii=False, indent=2)
    c.journaliser("valider_depot", "jeton_cree", "PO", contenu)
    print(f"Jeton « {contenu['type']} » créé, valable jusqu'à {c.heure_paris(expire):%H:%M} (Paris), "
          f"{expire:%H:%M} UTC.")


def valider_commit():
    resume = git("diff", "--cached", "--stat")
    if not resume:
        sys.exit("Rien n'est préparé (git add) : aucun jeton créé.")
    print("Contenu préparé que vous validez :\n" + resume)
    ecrire_jeton("validation_po.json", {"type": "commit", "arbre": git("write-tree")}, DUREE_JETON_MIN)


def valider_push():
    tete = git("rev-parse", "HEAD")
    print("Commit que vous validez pour l'envoi : " + git("log", "-1", "--format=%h %s"))
    ecrire_jeton("validation_po.json", {"type": "push", "commit": tete}, DUREE_JETON_MIN)


def ouvrir_maintenance(minutes):
    minutes = max(1, min(minutes, DUREE_MAINTENANCE_MAX))
    print("Maintenance des contrôles : les fichiers de garde « levables » (réglages, hooks, listes des verrous) "
          "deviennent modifiables. Les fichiers figés et le dépôt V1 restent protégés.")
    ecrire_jeton("maintenance_po.json", {"type": "maintenance"}, minutes)


def annuler():
    for nom in ("validation_po.json", "maintenance_po.json"):
        chemin = os.path.join(RACINE, ".claude", "etat", nom)
        if os.path.isfile(chemin):
            os.remove(chemin)
            print(f"Jeton supprimé : {nom}")
    c.journaliser("valider_depot", "jetons_annules", "PO", "")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sous = parser.add_subparsers(dest="action", required=True)
    sous.add_parser("commit")
    sous.add_parser("push")
    m = sous.add_parser("maintenance")
    m.add_argument("-m", "--minutes", type=int, default=30)
    sous.add_parser("annuler")
    args = parser.parse_args()
    if args.action == "commit":
        valider_commit()
    elif args.action == "push":
        valider_push()
    elif args.action == "maintenance":
        ouvrir_maintenance(args.minutes)
    else:
        annuler()


if __name__ == "__main__":
    main()
