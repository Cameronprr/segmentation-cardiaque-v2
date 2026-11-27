"""Hook « verrou du test » (PreToolUse : Read, Grep, Glob, Bash, PowerShell, outils MCP).

Ce qu'il empêche : regarder une vérité de test avant l'heure. La *vérité de test* (ou vérité terrain du lot
de test) est la segmentation de référence des patients gardés pour l'examen final ; la lire avant le
verdict fausserait l'évaluation.

Ce qu'il fait : il cherche les motifs de config/verrou_test.json (ex. « labelsTs ») dans :
  - le chemin lu (Read), le dossier et le filtre (Grep, Glob) ;
  - la commande entière (Bash, PowerShell) ;
  - toute l'entrée d'un outil MCP, donc le code envoyé à Colab.
S'il en trouve un, il bloque, sauf si le registre d'ouverture du test est signé par le PO et que l'action
lance le seul script d'évaluation nommé dans ce registre. Read, Grep et Glob restent toujours bloqués :
seul ce script lit le test.

Limite déclarée : ce hook voit des textes, pas des intentions. Un chemin fabriqué morceau par morceau dans
un script lui échappe. C'est une deuxième barrière ; la première est physique (vérités de test hors de
portée jusqu'à la porte P5b).
"""
import json
import os
import re
import sys

try:  # D54 (constat 7) : si le module commun ne se charge pas, on bloque (code 2) au lieu de laisser passer
    sys.path.insert(0, os.path.dirname(__file__))
    import _commun as c  # noqa: E402
except Exception as erreur:
    sys.stderr.buffer.write(f"[verrou_test] ACTION BLOQUÉE : module commun des hooks illisible "
                            f"({type(erreur).__name__} : {erreur}). Signale-le au PO.\n".encode("utf-8"))
    sys.exit(2)

HOOK = "verrou_test"
OUTILS_TERMINAL = ("Bash", "PowerShell", "Monitor")  # Monitor lance aussi une commande de terminal (D54)


def textes_examines(outil, entree_outil):
    if outil == "Read":
        return [entree_outil.get("file_path", "")]
    if outil == "Grep":
        return [entree_outil.get("path", ""), entree_outil.get("glob", "")]
    if outil == "Glob":
        return [entree_outil.get("pattern", ""), entree_outil.get("path", "")]
    if outil in OUTILS_TERMINAL:
        return [entree_outil.get("command", "")]
    if outil in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        return []  # écrire un script qui citera la vérité n'est pas la lire (le script sera bloqué à l'exécution)
    # Outil MCP ou inconnu : on examine toute l'entrée (code Colab, arguments...).
    return [json.dumps(entree_outil, ensure_ascii=False)]


def motif_trouve(textes, conf):
    for texte in textes:
        if not texte:
            continue
        normal, compact = c.texte_normalise(texte), c.texte_compacte(texte)
        for motif in conf.get("motifs_chemins", []):
            m = motif.lower()
            if m in normal or m in compact:
                return motif
        for ident in conf.get("identifiants_test", []):
            if re.search(r"(?<![0-9a-z])" + re.escape(ident.lower()) + r"(?![0-9a-z])", normal):
                return ident
    return None


def registre_valide(conf):
    """Le registre est valide s'il existe, est signé par le PO et porte l'empreinte exacte du protocole."""
    chemin = os.path.join(c.racine(), conf["registre"])
    if not os.path.isfile(chemin):
        return None, "registre d'ouverture absent"
    with open(chemin, encoding="utf-8") as f:
        registre = json.load(f)
    for cle in ("signe_par", "protocole", "sha256_protocole", "script_autorise"):
        if not registre.get(cle):
            return None, f"registre incomplet (champ « {cle} » manquant)"
    if registre["signe_par"] != "PO":
        return None, "registre non signé par le PO"
    protocole = os.path.join(c.racine(), registre["protocole"])
    if not os.path.isfile(protocole):
        return None, f"protocole introuvable ({registre['protocole']})"
    if c.sha256_fichier(protocole) != registre["sha256_protocole"].lower():
        return None, "l'empreinte du protocole ne correspond plus à celle du registre"
    return registre, "registre valide"


def controler(entree):
    outil = entree.get("tool_name", "")
    entree_outil = entree.get("tool_input") or {}
    conf = c.charger_json(os.path.join("config", "verrou_test.json"))

    motif = motif_trouve(textes_examines(outil, entree_outil), conf)
    if motif is None:
        return

    registre, raison = registre_valide(conf)
    if registre and (outil in OUTILS_TERMINAL or outil.startswith("mcp__")):
        texte = c.texte_normalise(" ".join(textes_examines(outil, entree_outil)))
        if c.texte_normalise(registre["script_autorise"]) in texte:
            c.journaliser(HOOK, "autorise", outil, f"script d'évaluation autorisé par le registre ({motif})")
            return
        raison = "registre valide, mais seul le script " + registre["script_autorise"] + " peut lire le test"

    c.refuser(
        HOOK,
        outil,
        f"accès à une vérité de test (motif « {motif} »). Le lot de test reste sous clé : {raison}. "
        "Ne cherche pas à contourner ce verrou (autre outil, chemin reconstruit, copie) : "
        "signale le blocage au chef de projet, qui le soumettra au PO.",
    )


if __name__ == "__main__":
    c.executer(HOOK, controler)
