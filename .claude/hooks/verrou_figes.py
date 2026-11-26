"""Hook « verrou des fichiers figés » (PreToolUse : Edit, Write, MultiEdit, NotebookEdit, Bash, PowerShell).

Ce qu'il empêche : retoucher après coup un critère figé (seuils, protocole, découpage, empreintes), modifier
les contrôles eux-mêmes (réglages, hooks, jetons, registre) ou écrire dans le dépôt V1, qui est une
référence en lecture seule.

Ce qu'il fait, d'après config/fichiers_figes.json :
  - outils de fichiers : bloque si le fichier visé correspond à une protection ;
  - terminal : bloque toute commande simple qui cite un fichier protégé, sauf une commande de lecture
    connue (cat, sha256sum, git diff, Get-Content...) sans redirection vers un fichier.

Catégories (voir config/fichiers_figes.json) :
  - fige, garde, externe : jamais modifiables par Claude ;
  - garde_levable : modifiables seulement pendant une maintenance ouverte par le PO
    (jeton .claude/etat/maintenance_po.json, créé par outils/valider_depot.py, durée limitée).
"""
import os
import re
import shlex
import sys

sys.path.insert(0, os.path.dirname(__file__))
import _commun as c  # noqa: E402

HOOK = "verrou_figes"

OUTILS_FICHIERS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
OUTILS_TERMINAL = ("Bash", "PowerShell")

LECTURE_SHELL = {
    "cat", "head", "tail", "less", "more", "sha256sum", "md5sum", "wc", "ls", "stat", "file", "diff", "cmp",
    "grep", "rg", "cd", "pwd",
    # PowerShell (comparaison en minuscules)
    "get-content", "gc", "type", "get-filehash", "get-item", "get-childitem", "gci", "dir",
    "select-string", "test-path", "format-hex", "set-location",
}
LECTURE_GIT = {"status", "diff", "log", "show", "ls-files", "blame"}
# Un « cd » vers un dossier protégé rend protégées les commandes qui le suivent : « cd <V1> && rm x ».
CHANGEMENT_DOSSIER = {"cd", "pushd", "set-location", "sl", "chdir"}

# Redirections sans danger, retirées avant de chercher une écriture dans un fichier.
REDIRECTIONS_INOFFENSIVES = re.compile(r"\d?>\s*&\d|\d?>\s*/dev/null|\d?>\s*\$null", re.IGNORECASE)
ECRITURE = re.compile(r">|\b(tee|out-file|set-content|add-content)\b", re.IGNORECASE)


def premier_mot_et_suite(segment):
    try:
        mots = shlex.split(segment, posix=True)
    except ValueError:
        mots = segment.split()
    return mots


def segment_en_lecture(segment):
    if ECRITURE.search(REDIRECTIONS_INOFFENSIVES.sub("", segment)):
        return False
    mots = premier_mot_et_suite(segment)
    if not mots:
        return True
    commande = os.path.basename(mots[0].replace("\\", "/")).lower()
    if commande.endswith(".exe"):
        commande = commande[:-4]
    if commande == "git":
        i = 1
        while i < len(mots) and mots[i].startswith("-"):
            i += 2 if mots[i] in ("-C", "-c") else 1
        return i < len(mots) and mots[i] in LECTURE_GIT
    return commande in LECTURE_SHELL


def maintenance_ouverte():
    jeton, _ = c.lire_jeton("maintenance_po.json")
    return jeton is not None and jeton.get("type") == "maintenance"


def message(protection):
    cat = protection["categorie"]
    chemin = protection["chemin"]
    if cat == "fige":
        return (f"{chemin} est figé (décision {protection.get('decision', '?')}). Le modifier reviendrait à "
                "changer un critère après coup ; une révision est une nouvelle décision du PO.")
    if cat == "externe":
        return f"{chemin} est hors du dépôt V2 et en lecture seule (dépôt V1, référence figée)."
    if cat == "garde_levable":
        return (f"{chemin} protège les contrôles de l'équipe ; il n'est modifiable que pendant une maintenance "
                "ouverte par le PO.")
    return f"{chemin} protège les contrôles de l'équipe (jetons, registre, réglages) : réservé au PO."


def verdict(protections, outil):
    for p in protections:
        if p["categorie"] == "garde_levable" and maintenance_ouverte():
            c.journaliser(HOOK, "autorise", outil, f"maintenance ouverte par le PO : {p['chemin']}")
            continue
        c.refuser(
            HOOK,
            outil,
            message(p) + " Ne cherche pas à contourner ce verrou (copie, renommage, autre outil, script) : "
            "signale-le au chef de projet, qui le soumettra au PO.",
        )


def controler(entree):
    outil = entree.get("tool_name", "")
    entree_outil = entree.get("tool_input") or {}
    protections = c.charger_json(os.path.join("config", "fichiers_figes.json"))["protections"]

    if outil in OUTILS_FICHIERS:
        chemin = entree_outil.get("file_path") or entree_outil.get("notebook_path")
        if not chemin:
            c.refuser(HOOK, outil, "chemin du fichier introuvable dans l'entrée de l'outil (refus par prudence).")
        normal = c.normaliser_chemin(chemin)
        verdict([p for p in protections if c.chemin_correspond(normal, p["chemin"])], outil)
        return

    if outil in OUTILS_TERMINAL:
        touchees = []
        contexte = []  # protections d'un dossier où un « cd » précédent nous a placés
        for segment in c.segments_commande(entree_outil.get("command", "")):
            normal, compact = c.texte_normalise(segment), c.texte_compacte(segment)
            citees = [p for p in protections
                      if any(r.lower() in normal or r.lower() in compact for r in p.get("reperes", []))]
            mots = premier_mot_et_suite(segment)
            if mots and mots[0].lower() in CHANGEMENT_DOSSIER:
                contexte = citees
                continue
            if (citees or contexte) and not segment_en_lecture(segment):
                touchees.extend(citees + contexte)
        verdict(touchees, outil)


if __name__ == "__main__":
    c.executer(HOOK, controler)
