"""Hook « porte du dépôt » (PreToolUse : Bash, PowerShell, Monitor).

Ce qu'il empêche : un envoi sur GitHub, ou un commit, sans validation du Product Owner, quel que soit le mode
d'autorisation de la session.

Ce qu'il fait :
  - git commit : exige un jeton « commit » du PO lié au contenu exact préparé. Le contenu est identifié par
    l'empreinte de l'arbre de l'index (git write-tree) : si un seul octet préparé change après la
    validation, le jeton ne vaut plus. Seules les options -m, -F, --message=, --file=, -q, -s, --cleanup= sont
    acceptées : aucun chemin, ni -a, --amend, -p, --pathspec-from-file... (D54). Aucun fichier de données.
  - git push : exige un jeton « push » lié au commit exact (SHA de HEAD). Formes acceptées seulement :
    git push [origin [<branche courante>]], avec -u, -q, -v. Tout refspec « a:b », « +branche » ou « :branche »
    est refusé (D54).
  - git -C, --git-dir, --work-tree refusés sur commit et push ; git -c refusé partout ; git add -f refusé ;
    git config en écriture refusé (lecture --get / --list permise) ; un seul commit ou push par commande (D54).
  - tag (sauf lecture), merge, rebase, cherry-pick, revert, am, réécritures, gh pr merge... : réservés au PO.

Le jeton n'est plus supprimé ici (D54, constat 13) : consommer_jeton.py (après l'outil) le supprime une fois
l'action constatée. Un jeton déjà utilisé (dernier commit avec cet arbre, ou branche distante déjà sur ce
commit) est refusé ici, même si ce hook-là n'a pas tourné.

Le jeton est créé par le PO lui-même : python outils/valider_depot.py commit (ou push).
Limite déclarée (D52) : alias git et options globales écrites avec une espace (« --git-dir x ») ne sont pas
reconnus ; ce sont des contournements volontaires, hors du modèle de menace.
"""
import os
import re
import shlex
import subprocess
import sys

try:  # D54 (constat 7) : si le module commun ne se charge pas, on bloque (code 2) au lieu de laisser passer
    sys.path.insert(0, os.path.dirname(__file__))
    import _commun as c  # noqa: E402
except Exception as erreur:
    sys.stderr.buffer.write(f"[porte_depot] ACTION BLOQUÉE : module commun des hooks illisible "
                            f"({type(erreur).__name__} : {erreur}). Signale-le au PO.\n".encode("utf-8"))
    sys.exit(2)

HOOK = "porte_depot"
OUTILS = ("Bash", "PowerShell", "Monitor")  # Monitor lance aussi une commande de terminal (D54)

APPEL_GIT = re.compile(
    r"(?<![\w.-])git(?:\.exe)?((?:\s+(?:-[cC]\s+\S+|--[\w-]+(?:=\S+)?|-[pP]))*)\s+([a-z][\w-]*)(.*)",
    re.IGNORECASE,
)
OPTION_CONFIG = re.compile(r"(^|\s)(-c\s|--config-env)")
OPTIONS_GLOBALES_DEPOT = re.compile(r"(^|\s)(-C\s|--git-dir|--work-tree)")
RESERVES_PO = {"merge", "rebase", "cherry-pick", "revert", "am", "filter-branch", "filter-repo", "update-ref",
               "replace", "commit-tree", "pull"}
APPEL_GH = re.compile(r"(?<![\w.-])gh(?:\.exe)?\s+(pr\s+(merge|create)|release\s+create|repo\s+(delete|sync))",
                      re.IGNORECASE)
OPTIONS_COMMIT_INTERDITES = {"-a", "--all", "--amend", "-i", "--include", "-o", "--only", "--no-verify", "-n"}
OPTIONS_PUSH_INTERDITES = {"-f", "--force", "--force-with-lease", "--force-if-includes", "--mirror", "--delete",
                           "-d", "--no-verify", "--all", "--tags"}
OPTIONS_PUSH_PERMISES = {"-u", "--set-upstream", "-q", "--quiet", "-v", "--verbose"}
# D54 (constat 14) : volumes médicaux, tableaux, poids de modèles, archives et images.
DONNEES = re.compile(r"(\.nii(\.gz)?|\.dcm|\.mha|\.mhd|\.raw|\.nrrd|\.npz|\.npy|\.h5|\.hdf5|\.pt|\.pth|\.zip|\.tar"
                     r"|\.tar\.gz|\.tgz|\.png)$|(^|/)(data|donnees)/", re.IGNORECASE)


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


def arbre_de_head():
    """Arbre du dernier commit, ou None s'il n'y a pas encore de commit."""
    try:
        return git("rev-parse", "HEAD^{tree}")
    except RuntimeError:
        return None


def ref_distante(branche):
    """Commit de origin/<branche> tel que le dépôt local le connaît (mis à jour par chaque push), ou None."""
    try:
        return git("rev-parse", "--verify", "-q", f"refs/remotes/origin/{branche}")
    except RuntimeError:
        return None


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


def argument_commit_refuse(arguments):
    """Premier argument hors de la liste blanche du commit (D54, constat 5), ou None."""
    i = 0
    while i < len(arguments):
        a = arguments[i]
        if a in ("-m", "-F", "--message", "--file"):
            i += 2
        elif a.startswith(("--message=", "--file=", "--cleanup=")) or re.fullmatch(r"-[mF].+", a):
            i += 1
        elif a in ("-q", "--quiet", "-s", "--signoff"):
            i += 1
        else:
            return a
    return None


def controler_commit(outil, arguments):
    interdites = options_interdites(arguments, OPTIONS_COMMIT_INTERDITES)
    if interdites:
        c.refuser(HOOK, outil, f"option {', '.join(interdites)} refusée sur un commit : elle changerait le "
                               "contenu après la validation du PO. Prépare le contenu avec git add, puis demande "
                               "la validation.")
    refuse = argument_commit_refuse(arguments)
    if refuse is not None:
        c.refuser(HOOK, outil, f"argument « {refuse} » refusé sur un commit : seul le contenu préparé (git add) et "
                               "validé par le PO est commité. Options permises : -m, -F, -q, -s, --cleanup.")
    jeton, raison = c.lire_jeton("validation_po.json")
    if jeton is None or jeton.get("type") != "commit":
        c.refuser(HOOK, outil, f"commit sans validation du PO ({raison if jeton is None else 'jeton pour un autre usage'}). "
                               "Montre le diff au PO ; lui seul crée le jeton (outils/valider_depot.py commit).")
    arbre = git("write-tree")
    if arbre != jeton.get("arbre"):
        c.refuser(HOOK, outil, "le contenu préparé a changé depuis la validation du PO "
                               f"(arbre validé {jeton.get('arbre', '?')[:12]}, arbre actuel {arbre[:12]}). "
                               "Le PO doit revoir le diff et valider à nouveau.")
    if arbre_de_head() == arbre:
        c.refuser(HOOK, outil, "jeton déjà utilisé : le dernier commit a déjà ce contenu. Un jeton ne sert qu'une fois.")
    donnees = [f for f in git("diff", "--cached", "--name-only").splitlines() if DONNEES.search(f)]
    if donnees:
        c.refuser(HOOK, outil, f"fichiers de données dans le commit : {', '.join(donnees[:5])}. "
                               "Les données ne vont jamais dans le dépôt.")
    c.journaliser(HOOK, "autorise", outil, f"commit validé par le PO, arbre {arbre}")


def controler_push(outil, arguments):
    interdites = options_interdites(arguments, OPTIONS_PUSH_INTERDITES)
    if interdites:
        c.refuser(HOOK, outil, f"option {', '.join(interdites)} refusée sur un push : réservée au PO.")
    positionnels = []
    for a in arguments:
        if a.startswith("-") and a not in OPTIONS_PUSH_PERMISES:
            c.refuser(HOOK, outil, f"option « {a} » refusée sur un push. Formes permises : "
                                   "git push [origin [<branche courante>]], avec -u, -q ou -v.")
        if not a.startswith("-"):
            positionnels.append(a)
    branche = git("symbolic-ref", "--short", "HEAD")
    if len(positionnels) > 2 or (positionnels and positionnels[0] != "origin"):
        c.refuser(HOOK, outil, f"push refusé ({' '.join(positionnels)}) : seule la forme "
                               f"git push origin {branche} est permise.")
    if len(positionnels) == 2:
        ref = positionnels[1]
        if ref.startswith("+") or ":" in ref:
            c.refuser(HOOK, outil, f"refspec « {ref} » refusé : il forcerait l'envoi, supprimerait une branche "
                                   "distante ou enverrait un autre commit que celui validé par le PO.")
        if ref != branche:
            c.refuser(HOOK, outil, f"push de « {ref} » refusé : seule la branche courante ({branche}) peut être envoyée.")
    jeton, raison = c.lire_jeton("validation_po.json")
    if jeton is None or jeton.get("type") != "push":
        c.refuser(HOOK, outil, f"push sans validation du PO ({raison if jeton is None else 'jeton pour un autre usage'}). "
                               "Lui seul crée le jeton (outils/valider_depot.py push).")
    tete = git("rev-parse", "HEAD")
    if tete != jeton.get("commit"):
        c.refuser(HOOK, outil, f"le commit à envoyer ({tete[:12]}) n'est pas celui validé par le PO "
                               f"({jeton.get('commit', '?')[:12]}).")
    if ref_distante(branche) == tete:
        c.refuser(HOOK, outil, "jeton déjà utilisé : origin/" + branche + " pointe déjà sur ce commit.")
    c.journaliser(HOOK, "autorise", outil, f"push validé par le PO, commit {tete}")


def controler(entree):
    outil = entree.get("tool_name", "")
    if outil not in OUTILS:
        return
    commande = (entree.get("tool_input") or {}).get("command", "")

    operations = 0
    for segment in c.segments_commande(commande):
        if APPEL_GH.search(segment):
            c.refuser(HOOK, outil, "opération GitHub réservée au PO (fusion, publication, suppression).")
        for appel in APPEL_GIT.finditer(segment):
            options_globales = appel.group(1)
            sous_commande = appel.group(2).lower()
            arguments = mots(appel.group(3))
            if OPTION_CONFIG.search(options_globales):
                c.refuser(HOOK, outil, "git -c est réservé au PO : il peut définir un alias ou lancer un programme.")
            if sous_commande in ("commit", "push"):
                if OPTIONS_GLOBALES_DEPOT.search(options_globales):
                    c.refuser(HOOK, outil, f"git {sous_commande} avec -C, --git-dir ou --work-tree refusé : le jeton "
                                           "est vérifié dans le dépôt principal seulement.")
                operations += 1
                if operations > 1:
                    c.refuser(HOOK, outil, "un seul commit ou push par commande : chaque action a son jeton.")
            if sous_commande == "commit":
                controler_commit(outil, arguments)
            elif sous_commande == "push":
                controler_push(outil, arguments)
            elif sous_commande == "config":
                # D54 (relecture de la maintenance, constat 3) : git config écrit dans .git/config sans le citer
                # (core.hooksPath, alias...). Seules les lectures --get, --get-all, --get-regexp, --list, -l passent.
                lectures = {"--get", "--get-all", "--get-regexp", "--list", "-l"}
                if not (any(a in lectures for a in arguments) or (arguments and arguments[0] in ("get", "list"))):
                    c.refuser(HOOK, outil, "git config en écriture réservé au PO : il modifie .git/config "
                                           "(dossier des hooks git, alias). Lecture permise : git config --get / --list.")
            elif sous_commande == "add":
                if options_interdites(arguments, {"-f", "--force"}):
                    c.refuser(HOOK, outil, "git add -f refusé : un fichier ignoré (données, état local) ne va pas "
                                           "dans le dépôt.")
            elif sous_commande == "tag":
                if arguments and not (arguments[0] in ("-l", "--list") or arguments[0].startswith("--list")):
                    c.refuser(HOOK, outil, "création ou suppression d'étiquette réservée au PO.")
            elif sous_commande in RESERVES_PO:
                c.refuser(HOOK, outil, f"git {sous_commande} réécrit ou combine l'historique : réservé au PO.")


if __name__ == "__main__":
    c.executer(HOOK, controler)
