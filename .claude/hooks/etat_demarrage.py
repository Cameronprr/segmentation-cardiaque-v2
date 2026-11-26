"""Hook « état au démarrage » (SessionStart : startup, resume, clear, compact).

Ce qu'il empêche : reprendre le travail sans savoir où on en est, ni dans quel mode d'autorisation.

Ce qu'il fait : il écrit un bloc d'état, que Claude Code ajoute au contexte de la session :
  - mode d'autorisation, avec une alerte s'il n'est pas « default » ou « plan ». SessionStart ne le transmet
    pas (D51) : on affiche alors « non transmis au démarrage » et le defaultMode de .claude/settings.json ;
  - commit courant et fichiers modifiés non commités ;
  - contrôle des empreintes des fichiers figés (alerte si l'une a changé) ;
  - état du registre d'ouverture du test et des jetons du PO ;
  - début du tableau de bord du chef de projet (docs/pilotage/tableau_de_bord.md).

Ce hook informe ; il ne bloque jamais le démarrage. En cas d'erreur, il l'écrit dans le bloc d'état.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
import _commun as c  # noqa: E402

MODES_SURS = ("default", "plan")
LIGNES_TABLEAU = 25


def git(*args):
    r = subprocess.run(["git", *args], cwd=c.racine(), capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip() if r.returncode == 0 else None


def mode_des_reglages():
    """defaultMode lu dans .claude/settings.json (None si absent ou illisible)."""
    try:
        return c.charger_json(os.path.join(".claude", "settings.json"))["permissions"]["defaultMode"]
    except Exception:
        return None


def bloc_mode(entree):
    mode = entree.get("permission_mode")
    if mode is None:
        # D51 : d'après la documentation des hooks, l'entrée de SessionStart ne transmet pas le mode
        # d'autorisation. Son absence n'est donc pas une anomalie : on donne le mode prévu par les réglages.
        reglage = mode_des_reglages() or "introuvable"
        ligne = f"Mode d'autorisation : non transmis au démarrage ; defaultMode des réglages : {reglage}"
        if reglage not in MODES_SURS:
            return ["!! ALERTE : " + ligne + ". Le mode prévu par les réglages n'est ni « default » ni « plan »."]
        return [ligne]
    if mode in MODES_SURS:
        return [f"Mode d'autorisation : {mode}"]
    return [f"!! ALERTE : mode d'autorisation « {mode} ». Les hooks bloquent quand même les interdits, "
            "mais le PO doit savoir que les autres actions passent sans confirmation."]


def bloc_depot():
    tete = git("log", "-1", "--format=%h %s")
    # Sans commit, « rev-parse HEAD » échoue ; « symbolic-ref » donne quand même le nom de la branche (D51).
    branche = git("rev-parse", "--abbrev-ref", "HEAD") or git("symbolic-ref", "--short", "HEAD") or "?"
    modifies = git("status", "--porcelain")
    n = len(modifies.splitlines()) if modifies else 0
    return [f"Dépôt : branche {branche}, " + (f"commit {tete}" if tete else "aucun commit")
            + f" ; {n} fichier(s) modifié(s) ou nouveau(x) non commité(s)"]


def bloc_figes():
    lignes, ecarts = [], []
    protections = c.charger_json(os.path.join("config", "fichiers_figes.json"))["protections"]
    figes = [p for p in protections if p["categorie"] == "fige"]
    for p in figes:
        chemin = os.path.join(c.racine(), p["chemin"])
        if not os.path.isfile(chemin):
            ecarts.append(f"{p['chemin']} introuvable")
        elif c.sha256_fichier(chemin) != p["sha256"]:
            ecarts.append(f"{p['chemin']} : empreinte modifiée")
    if ecarts:
        lignes.append("!! ALERTE : fichier(s) figé(s) non conforme(s) : " + " ; ".join(ecarts)
                      + ". Arrêter et prévenir le PO.")
    else:
        lignes.append(f"Fichiers figés : {len(figes)}/{len(figes)} conformes à leur empreinte")
    return lignes


def bloc_test_et_jetons():
    lignes = []
    conf = c.charger_json(os.path.join("config", "verrou_test.json"))
    registre = os.path.join(c.racine(), conf["registre"])
    lignes.append("Registre d'ouverture du test : " + ("PRÉSENT (vérifier qu'il est attendu)" if os.path.isfile(registre)
                                                       else "absent, le test reste sous clé"))
    for nom, libelle in (("validation_po.json", "Jeton de validation du dépôt"),
                         ("maintenance_po.json", "Maintenance des contrôles")):
        jeton, raison = c.lire_jeton(nom)
        if jeton:
            prefixe = "!! " if nom == "maintenance_po.json" else ""
            lignes.append(f"{prefixe}{libelle} : ACTIF ({jeton.get('type')}) jusqu'à {jeton['expire_utc']} UTC")
        else:
            lignes.append(f"{libelle} : {raison}")
    return lignes


def bloc_tableau():
    chemin = os.path.join(c.racine(), "docs", "pilotage", "tableau_de_bord.md")
    if not os.path.isfile(chemin):
        return ["Tableau de bord : absent (docs/pilotage/tableau_de_bord.md, tenu par le chef de projet)"]
    with open(chemin, encoding="utf-8") as f:
        debut = [ligne.rstrip("\n") for _, ligne in zip(range(LIGNES_TABLEAU), f)]
    return ["Tableau de bord (début) :"] + ["  " + ligne for ligne in debut]


def main():
    try:
        entree = c.lire_entree()
    except Exception:
        entree = {}
    h = c.horodatage()
    lignes = [f"=== État du projet V2 au démarrage ({entree.get('source', '?')}) : {h['utc']} UTC, "
              f"{h['paris']} heure de Paris ==="]
    for bloc in (lambda: bloc_mode(entree), bloc_depot, bloc_figes, bloc_test_et_jetons, bloc_tableau):
        try:
            lignes += bloc()
        except Exception as e:
            lignes.append(f"!! ALERTE : contrôle impossible ({type(e).__name__} : {e})")
    lignes.append("Consigne : recopie ce bloc d'état au PO dans ta première réponse, alertes en tête.")
    sys.stdout.buffer.write(("\n".join(lignes) + "\n").encode("utf-8"))
    sys.exit(0)


if __name__ == "__main__":
    main()
