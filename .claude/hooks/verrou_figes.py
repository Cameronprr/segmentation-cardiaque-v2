"""Hook « verrou des fichiers figés » (PreToolUse : Edit, Write, MultiEdit, NotebookEdit, Bash, PowerShell, Monitor).

Ce qu'il empêche : retoucher après coup un critère figé (seuils, protocole, découpage, empreintes), modifier
les contrôles eux-mêmes (réglages, hooks, jetons, registre) ou écrire dans le dépôt V1, qui est une
référence en lecture seule.

Ce qu'il fait, d'après config/fichiers_figes.json :
  - outils de fichiers : bloque si le fichier visé correspond à une protection ;
  - terminal : bloque toute commande simple qui cite un fichier protégé, sauf une commande de lecture
    connue (cat, sha256sum, git diff, Get-Content...) sans redirection vers un fichier. D54 :
      * git avec --output, --ext-diff ou -c n'est pas une lecture ;
      * dans un tuyau, une commande qui reçoit un fichier protégé d'une lecture (« ls x | xargs rm ») est bloquée,
        sauf un filtre sans écriture (sort, cut, Select-Object... ; liste FILTRES_TUYAU), hors d'un dossier protégé
        atteint par « cd » ;
      * un joker qui vise un dossier protégé (« rm config/seuils_*.json ») est bloqué ;
      * lancer un hook (« python .claude/hooks/x.py ») est permis : l'exécuter ne le modifie pas.
Limite déclarée (D52) : un « cd » relatif, une astuce de chemin Windows ou un script intermédiaire peuvent
échapper à ce hook ; ce sont des contournements volontaires, hors du modèle de menace.

Catégories (voir config/fichiers_figes.json) :
  - fige, garde, externe : jamais modifiables par Claude ;
  - garde_levable : modifiables seulement pendant une maintenance ouverte par le PO
    (jeton .claude/etat/maintenance_po.json, créé par outils/valider_depot.py, durée limitée).
"""
import os
import re
import shlex
import sys

try:  # D54 (constat 7) : si le module commun ne se charge pas, on bloque (code 2) au lieu de laisser passer
    sys.path.insert(0, os.path.dirname(__file__))
    import _commun as c  # noqa: E402
except Exception as erreur:
    sys.stderr.buffer.write(f"[verrou_figes] ACTION BLOQUÉE : module commun des hooks illisible "
                            f"({type(erreur).__name__} : {erreur}). Signale-le au PO.\n".encode("utf-8"))
    sys.exit(2)

HOOK = "verrou_figes"

OUTILS_FICHIERS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
OUTILS_TERMINAL = ("Bash", "PowerShell", "Monitor")  # Monitor lance aussi une commande de terminal (D54)
JOKERS = re.compile(r"[*?\[]")
INTERPRETEURS = {"python", "python3", "py"}
# D54 (relecture de la maintenance, constat 1) : filtres sans écriture acceptés en aval d'un tuyau qui lit un
# fichier protégé. Exclus volontairement : sed, awk, xargs, ForEach-Object (ils peuvent écrire ou exécuter).
FILTRES_TUYAU = {
    "sort", "uniq", "cut", "tr", "nl", "findstr",
    "select-object", "select", "sort-object", "measure-object", "measure", "where-object", "where",
    "out-string", "format-table", "ft", "format-list", "fl", "format-wide", "fw", "format-custom",
}  # « fc » retiré (relecture passe 2, constat 7) : commande d'historique sous Git Bash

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
        # D54 (constat 1) : --output écrit dans un fichier, --ext-diff et -c peuvent lancer un programme.
        if any(m == "--ext-diff" or m.startswith("--output") for m in mots):
            return False
        i = 1
        while i < len(mots) and mots[i].startswith("-"):
            if mots[i] == "-c" or mots[i].startswith("--config-env"):
                return False
            i += 2 if mots[i] == "-C" else 1
        return i < len(mots) and mots[i] in LECTURE_GIT
    return commande in LECTURE_SHELL


def filtre_sans_ecriture(segment):
    """Filtre de la liste FILTRES_TUYAU, sans redirection, sans bloc de code PowerShell ({ ... } peut exécuter
    n'importe quoi), sans « sort -o » ni fichier de sortie de « uniq » (D54)."""
    # « $( ) » et l'accent grave exécutent une commande imbriquée (relecture passe 2, constat 1).
    if ECRITURE.search(REDIRECTIONS_INOFFENSIVES.sub("", segment)) or any(s in segment for s in ("{", "$(", "`")):
        return False
    mots = c.jetons_texte(segment)
    if not mots:
        return False
    commande = os.path.basename(mots[0].replace("\\", "/")).lower().removesuffix(".exe")
    if commande not in FILTRES_TUYAU:
        return False
    if commande == "sort" and any(
            (m.startswith("-") and not m.startswith("--") and "o" in m)  # -o, -uo, -ro... (options groupées)
            or m.lower().startswith(("--o", "--co", "/o"))  # --output (et abréviations), --compress-program, /o Windows
            for m in mots[1:]):
        return False
    if commande == "uniq" and any(not m.startswith("-") for m in mots[1:]):
        return False  # « uniq entree sortie » écrit dans un fichier
    return True


def execution_de_hook(segment, citees):
    """Lancer un hook (python .claude/hooks/x.py) ne le modifie pas : permis s'il n'y a ni redirection vers un
    fichier, ni -c/-m, et si le seul fichier protégé cité est le dossier des hooks (D54, faux blocage)."""
    if not citees or any(p["chemin"] != ".claude/hooks/**" for p in citees):
        return False
    if ECRITURE.search(REDIRECTIONS_INOFFENSIVES.sub("", segment)):
        return False
    mots = c.jetons_texte(segment)
    if len(mots) < 2:
        return False
    interprete = os.path.basename(mots[0].replace("\\", "/")).lower().removesuffix(".exe")
    if interprete not in INTERPRETEURS or mots[1].startswith("-"):
        return False
    script = c.normaliser_chemin(mots[1])
    return script.endswith(".py") and c.chemin_correspond(script, ".claude/hooks/**")


def dossier_de(protection):
    """Dossier normalisé qui contient (ou est) la protection."""
    motif = c.motif_absolu(protection["chemin"])
    return motif[:-3] if motif.endswith("/**") else motif.rsplit("/", 1)[0]


def joker_sur_dossier_protege(segment, protections):
    """Protections visées par un joker (*, ?, [) dans un dossier protégé : « rm config/seuils_*.json »,
    « find config -name 'seuils*' -delete » (D54, constat 2). La racine du dépôt n'est pas concernée."""
    mots = c.jetons_texte(segment)[1:]
    if not any(JOKERS.search(m) for m in mots):
        return []
    racine = c.normaliser_chemin(c.racine())
    dossiers_vises = []
    for m in mots:
        m = m.replace("\\", "/")
        if m.startswith("-"):
            continue
        if JOKERS.search(m):  # pour « config/seuils_*.json », c'est le dossier « config » qui compte
            if "/" not in m:
                continue
            m = m.rsplit("/", 1)[0]
            if JOKERS.search(m):
                continue
        d = c.normaliser_chemin(m)
        if d != racine:
            dossiers_vises.append(d)
    return [p for p in protections
            if dossier_de(p) != racine
            and any(dossier_de(p) == d or dossier_de(p).startswith(d + "/") for d in dossiers_vises)]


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
        for tuyau in c.tuyaux_commande(entree_outil.get("command", "")):
            # Dans un tuyau, une lecture qui cite un fichier protégé alimente les commandes suivantes :
            # « ls <protégé> | xargs rm » touche le fichier protégé (D54, constat 2).
            citees_en_amont = []
            for segment in tuyau:
                normal, compact = c.texte_normalise(segment), c.texte_compacte(segment)
                citees = [p for p in protections
                          if any(r.lower() in normal or r.lower() in compact for r in p.get("reperes", []))]
                mots = premier_mot_et_suite(segment)
                if len(tuyau) == 1 and mots and mots[0].lower() in CHANGEMENT_DOSSIER:
                    contexte = citees
                    continue
                lecture = (segment_en_lecture(segment) or execution_de_hook(segment, citees + contexte)
                           # Filtre accepté seulement hors d'un dossier protégé (relecture passe 2, constat 1).
                           or (citees_en_amont and not citees and not contexte and filtre_sans_ecriture(segment)))
                if not lecture:
                    touchees.extend(citees + contexte + citees_en_amont)
                    touchees.extend(joker_sur_dossier_protege(segment, protections))
                citees_en_amont += citees
        verdict(touchees, outil)


if __name__ == "__main__":
    c.executer(HOOK, controler)
