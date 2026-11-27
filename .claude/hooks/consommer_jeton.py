"""Hook « consommation du jeton » (PostToolUse : Bash, PowerShell, Monitor). D54, constat 13 de la relecture.

Ce qu'il empêche : perdre un jeton du PO quand l'action n'a pas eu lieu (confirmation refusée, commit en échec).
Avant D54, la porte du dépôt supprimait le jeton avant l'action.

Ce qu'il fait : après une commande, si un jeton de validation existe et que l'action qu'il autorisait a
réellement eu lieu, il supprime le jeton :
  - jeton « commit » : le dernier commit a l'arbre validé ;
  - jeton « push » : origin/<branche courante> pointe sur le commit validé.
Sinon il laisse le jeton : le PO n'a pas à revalider après un échec.

Il ne bloque jamais (il passe après l'action). En cas d'erreur, il l'écrit au journal et sort normalement.
S'il ne tournait pas, la porte du dépôt refuserait quand même un jeton déjà utilisé.
"""
import os
import sys

try:
    sys.path.insert(0, os.path.dirname(__file__))
    import _commun as c  # noqa: E402
    import porte_depot as porte  # noqa: E402
except Exception:
    sys.exit(0)  # après l'action, rien à bloquer ; la porte du dépôt refusera un jeton déjà utilisé

HOOK = "consommer_jeton"


def consommer(entree):
    commande = (entree.get("tool_input") or {}).get("command", "")
    sous_commandes = {a.group(2).lower() for s in c.segments_commande(commande) for a in porte.APPEL_GIT.finditer(s)}
    if not sous_commandes & {"commit", "push"}:
        return
    jeton, _ = c.lire_jeton("validation_po.json")
    if jeton is None:
        return
    if jeton.get("type") == "commit" and porte.arbre_de_head() == jeton.get("arbre"):
        detail = f"commit constaté, arbre {jeton.get('arbre')}"
    elif jeton.get("type") == "push" and porte.ref_distante(porte.git("symbolic-ref", "--short", "HEAD")) == jeton.get("commit"):
        detail = f"push constaté, commit {jeton.get('commit')}"
    else:
        return
    os.remove(c.chemin_jeton("validation_po.json"))
    c.journaliser(HOOK, "jeton_consomme", entree.get("tool_name", "?"), detail)


def main():
    try:
        consommer(c.lire_entree())
    except Exception as e:
        c.journaliser(HOOK, "erreur", "?", f"{type(e).__name__} : {e}")
    sys.exit(0)


if __name__ == "__main__":
    main()
