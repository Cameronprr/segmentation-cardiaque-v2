"""Hook « porte du dépôt » (PreToolUse : Bash, PowerShell).

Ce qu'il empêche : un envoi sur GitHub, ou un commit, sans validation du Product Owner, quel que soit le mode
d'autorisation de la session.

Ce qu'il fait :
  - git commit : exige un jeton « commit » du PO lié au contenu exact préparé. Le contenu est identifié par
    l'empreinte de l'arbre de l'index (git write-tree) : si un seul octet préparé change après la
    validation, le jeton ne vaut plus. Options qui changeraient le contenu au moment du commit refusées
    (-a, --amend, --include, --only, --no-verify). Aucun fichier de données dans le commit.
  - git push : exige un jeton « push » lié au commit exact (SHA de HEAD). --force et --mirror refusés.
  - tag (sauf lecture), merge, rebase, cherry-pick, revert, am, réécritures, gh pr merge... : réservés au PO.
Le jeton sert une seule fois : il est supprimé dès que l'action est autorisée.

Le jeton est créé par le PO lui-même : python outils/valider_depot.py commit (ou push).
"""
import os
import re
import shlex
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
import _commun as c  # noqa: E402

HOOK = "porte_depot"

APPEL_GIT = re.compile(
    r"(?<![\w.-])git(?:\.exe)?((?:\s+(?:-[cC]\s+\S+|--[\w-]+(?:=\S+)?|-[pP]))*)\s+([a-z][\w-]*)(.*)",
    re.IGNORECASE,
)
RESERVES_PO = {"merge", "rebase", "cherry-pick", "revert", "am", "filter-branch", "filter-repo", "update-ref",
               "replace", "commit-tree", "pull"}
APPEL_GH = re.compile(r"(?<![\w.-])gh(?:\.exe)?\s+(pr\s+(merge|create)|release\s+create|repo\s+(delete|sync))",
                      re.IGNORECASE)
OPTIONS_COMMIT_INTERDITES = {"-a", "--all", "--amend", "-i", "--include", "-o", "--only", "--no-verify", "-n"}
OPTIONS_PUSH_INTERDITES = {"-f", "--force", "--force-with-lease", "--force-if-includes", "--mirror", "--delete",
                           "-d", "--no-verify", "--all", "--tags"}
DONNEES = re.compile(r"(\.nii(\.gz)?|\.dcm|\.mha|\.nrrd|\.npz|\.npy)$|(^|/)(data|donnees)/", re.IGNORECASE)


def mots(texte):
    try:
        return shlex.split(texte, posix=True)
    except ValueError:
        return texte.split()


def git(*args):
    r = subprocess.run(["git", *args], cwd=c.racine(), capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} : {r.stderr.strip()}")
    return r.stdout.strip()


def options_interdites(arguments, interdites):
    trouvees = []
    for m in arguments:
        if m == "--":
            break
        if m in interdites or m.split("=")[0] in interdites:
            trouvees.append(m)
        elif re.fullmatch(r"-[a-zA-Z]{2,}", m):  # options courtes groupées : -am, -fn...
            trouvees += [f"-{x}" for x in m[1:] if f"-{x}" in interdites]
    return trouvees


def controler_commit(outil, arguments):
    interdites = options_interdites(arguments, OPTIONS_COMMIT_INTERDITES)
    if interdites:
        c.refuser(HOOK, outil, f"option {', '.join(interdites)} refusée sur un commit : elle changerait le "
                               "contenu après la validation du PO. Prépare le contenu avec git add, puis demande "
                               "la validation.")
    jeton, raison = c.lire_jeton("validation_po.json")
    if jeton is None or jeton.get("type") != "commit":
        c.refuser(HOOK, outil, f"commit sans validation du PO ({raison if jeton is None else 'jeton pour un autre usage'}). "
                               "Montre le diff au PO ; lui seul crée le jeton (outils/valider_depot.py commit).")
    arbre = git("write-tree")
    if arbre != jeton.get("arbre"):
        c.refuser(HOOK, outil, "le contenu préparé a changé depuis la validation du PO "
                               f"(arbre validé {jeton.get('arbre', '?')[:12]}, arbre actuel {arbre[:12]}). "
                               "Le PO doit revoir le diff et valider à nouveau.")
    donnees = [f for f in git("diff", "--cached", "--name-only").splitlines() if DONNEES.search(f)]
    if donnees:
        c.refuser(HOOK, outil, f"fichiers de données dans le commit : {', '.join(donnees[:5])}. "
                               "Les données ne vont jamais dans le dépôt.")
    os.remove(c.chemin_jeton("validation_po.json"))
    c.journaliser(HOOK, "autorise", outil, f"commit validé par le PO, arbre {arbre}")


def controler_push(outil, arguments):
    interdites = options_interdites(arguments, OPTIONS_PUSH_INTERDITES)
    if interdites:
        c.refuser(HOOK, outil, f"option {', '.join(interdites)} refusée sur un push : réservée au PO.")
    jeton, raison = c.lire_jeton("validation_po.json")
    if jeton is None or jeton.get("type") != "push":
        c.refuser(HOOK, outil, f"push sans validation du PO ({raison if jeton is None else 'jeton pour un autre usage'}). "
                               "Lui seul crée le jeton (outils/valider_depot.py push).")
    tete = git("rev-parse", "HEAD")
    if tete != jeton.get("commit"):
        c.refuser(HOOK, outil, f"le commit à envoyer ({tete[:12]}) n'est pas celui validé par le PO "
                               f"({jeton.get('commit', '?')[:12]}).")
    os.remove(c.chemin_jeton("validation_po.json"))
    c.journaliser(HOOK, "autorise", outil, f"push validé par le PO, commit {tete}")


def controler(entree):
    outil = entree.get("tool_name", "")
    if outil not in ("Bash", "PowerShell"):
        return
    commande = (entree.get("tool_input") or {}).get("command", "")

    for segment in c.segments_commande(commande):
        if APPEL_GH.search(segment):
            c.refuser(HOOK, outil, "opération GitHub réservée au PO (fusion, publication, suppression).")
        for appel in APPEL_GIT.finditer(segment):
            sous_commande = appel.group(2).lower()
            arguments = mots(appel.group(3))
            if sous_commande == "commit":
                controler_commit(outil, arguments)
            elif sous_commande == "push":
                controler_push(outil, arguments)
            elif sous_commande == "tag":
                if arguments and not (arguments[0] in ("-l", "--list") or arguments[0].startswith("--list")):
                    c.refuser(HOOK, outil, "création ou suppression d'étiquette réservée au PO.")
            elif sous_commande in RESERVES_PO:
                c.refuser(HOOK, outil, f"git {sous_commande} réécrit ou combine l'historique : réservé au PO.")


if __name__ == "__main__":
    c.executer(HOOK, controler)
