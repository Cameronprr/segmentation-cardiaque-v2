"""Outils communs aux hooks de la V2.

Un *hook* est un petit script que Claude Code lance automatiquement à un moment précis (avant un outil,
au début d'une session...). Avant un outil, il peut le bloquer : il sort avec le code 2 et écrit la raison
sur la sortie d'erreur, que Claude lit.

Principe de ce module : **refus par défaut**. Toute erreur imprévue dans un hook de contrôle se termine par
un blocage (code 2), jamais par un laisser-passer. Un hook qui plante ne doit pas ouvrir la porte.

Bibliothèque standard seulement (pas de jq, pas de paquet à installer). Python 3.12 testé.
"""
import datetime
import fnmatch
import hashlib
import json
import os
import posixpath
import re
import sys
import tempfile
import traceback

# ---------------------------------------------------------------------------
# Encodage des sorties : toujours UTF-8 (D51)
# ---------------------------------------------------------------------------
# Sous Windows, quand la sortie est un tuyau (cas des hooks et de la commande « ! »), Python écrit dans
# l'encodage local (cp1252) : « é » devient l'octet 0xE9, que Claude Code, qui lit en UTF-8, affiche « � ».
# On force donc UTF-8 dès l'import de ce module. Tous les hooks l'importent, ainsi que
# outils/valider_depot.py : la correction vaut pour eux sans modifier ce dernier (fichier de garde non levable).


def forcer_utf8():
    for flux in (sys.stdout, sys.stderr):
        try:
            flux.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):  # flux remplacé ou déjà fermé : on le laisse tel quel
            pass


forcer_utf8()

# ---------------------------------------------------------------------------
# Racine du dépôt
# ---------------------------------------------------------------------------


_RACINE_REELLE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_V2_RACINE_IGNOREE_SIGNALEE = False


def _sous_dossier_temporaire(chemin):
    """Vrai si le chemin est dans le dossier temporaire du système (chemins réels : liens et noms courts résolus)."""
    tmp = os.path.normcase(os.path.realpath(tempfile.gettempdir()))
    cible = os.path.normcase(os.path.realpath(chemin))
    return cible.startswith(tmp + os.sep)


def racine():
    """Racine du dépôt : deux dossiers au-dessus de ce fichier.

    V2_RACINE (racine temporaire des tests unitaires) n'est acceptée que si V2_TESTS=1 est aussi défini et que le
    dossier est dans le dossier temporaire du système (D54, constat 12 de la relecture). Sinon elle est ignorée et
    le fait est noté au journal : une variable oubliée ne doit jamais déplacer les contrôles hors du vrai dépôt."""
    global _V2_RACINE_IGNOREE_SIGNALEE
    env = os.environ.get("V2_RACINE")
    if env:
        if os.environ.get("V2_TESTS") == "1" and _sous_dossier_temporaire(env):
            return os.path.abspath(env)
        if not _V2_RACINE_IGNOREE_SIGNALEE:
            _V2_RACINE_IGNOREE_SIGNALEE = True
            journaliser("commun", "v2_racine_ignoree", "?", f"V2_RACINE={env} ignorée (hors tests)")
    return _RACINE_REELLE


def charger_json(chemin_relatif):
    with open(os.path.join(racine(), chemin_relatif), encoding="utf-8") as f:
        return json.load(f)


def sha256_fichier(chemin):
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Heures : toujours UTC et Paris (piège de la V1 : heures UTC lues comme heures de Paris)
# ---------------------------------------------------------------------------
# Python n'a pas la base des fuseaux horaires sur ce poste (zoneinfo sans tzdata) : on applique la règle
# européenne. Heure d'été (UTC+2) du dernier dimanche de mars à 01:00 UTC au dernier dimanche d'octobre à
# 01:00 UTC ; heure d'hiver (UTC+1) le reste de l'année.


def _dernier_dimanche(annee, mois):
    if mois == 12:
        dernier_jour = datetime.date(annee, 12, 31)
    else:
        dernier_jour = datetime.date(annee, mois + 1, 1) - datetime.timedelta(days=1)
    return dernier_jour - datetime.timedelta(days=(dernier_jour.weekday() - 6) % 7)


def heure_paris(instant_utc):
    """Convertit un datetime UTC (avec fuseau) en heure de Paris (avec son décalage)."""
    instant_utc = instant_utc.astimezone(datetime.timezone.utc)
    annee = instant_utc.year
    debut_ete = datetime.datetime.combine(_dernier_dimanche(annee, 3), datetime.time(1), datetime.timezone.utc)
    fin_ete = datetime.datetime.combine(_dernier_dimanche(annee, 10), datetime.time(1), datetime.timezone.utc)
    decalage = 2 if debut_ete <= instant_utc < fin_ete else 1
    return instant_utc.astimezone(datetime.timezone(datetime.timedelta(hours=decalage)))


def maintenant_utc():
    return datetime.datetime.now(datetime.timezone.utc)


def horodatage(instant_utc=None):
    instant_utc = instant_utc or maintenant_utc()
    return {
        "utc": instant_utc.isoformat(timespec="seconds"),
        "paris": heure_paris(instant_utc).isoformat(timespec="seconds"),
    }


def lire_instant(texte):
    """Lit une date ISO écrite par un hook ou par outils/valider_depot.py (toujours en UTC)."""
    instant = datetime.datetime.fromisoformat(texte)
    if instant.tzinfo is None:
        raise ValueError(f"date sans fuseau : {texte}")
    return instant


# ---------------------------------------------------------------------------
# Chemins et textes
# ---------------------------------------------------------------------------
# Sous Windows, un même fichier s'écrit C:\Users\x, C:/Users/x ou /c/Users/x, avec ou sans majuscules.
# Tout est ramené à une seule forme : /c/users/x (barres obliques, minuscules).


def normaliser_chemin(chemin, base=None):
    p = os.path.expanduser(str(chemin).strip().strip('"').strip("'"))
    p = p.replace("\\", "/")
    m = re.match(r"^([a-zA-Z]):/?(.*)$", p)
    if m:
        p = "/" + m.group(1).lower() + "/" + m.group(2)
    elif not p.startswith("/"):
        p = normaliser_chemin(base if base is not None else racine()) + "/" + p
    p = posixpath.normpath(p)
    if p.startswith("//"):
        p = p[1:]
    return p.lower()


def motif_absolu(motif):
    """Motif d'un fichier de configuration -> motif absolu normalisé (relatif = relatif à la racine)."""
    if motif.startswith("~") or motif.startswith("/") or re.match(r"^[a-zA-Z]:", motif):
        base_motif = motif
    else:
        base_motif = os.path.join(racine(), motif)
    suffixe = ""
    if base_motif.endswith("/**"):
        base_motif, suffixe = base_motif[:-3], "/**"
    return normaliser_chemin(base_motif) + suffixe


def chemin_correspond(chemin_normalise, motif):
    m = motif_absolu(motif)
    if m.endswith("/**"):
        dossier = m[:-3]
        return chemin_normalise == dossier or chemin_normalise.startswith(dossier + "/")
    return fnmatch.fnmatchcase(chemin_normalise, m)


def texte_normalise(texte):
    return str(texte).replace("\\", "/").lower()


def texte_compacte(texte):
    """Retire guillemets, accents graves, '+', '^' et espaces : 'label''sTs' ou "label" + "sTs" -> labelsts.
    Parade simple contre un motif découpé ; elle ne prétend pas arrêter un contournement délibéré."""
    return re.sub(r"[\"'`+^\s]", "", texte_normalise(texte))


def segments_commande(commande):
    """Découpe une commande composée (&&, ||, ;, |, retour à la ligne) en commandes simples."""
    return [s.strip() for s in re.split(r"&&|\|\||[;|\n]", str(commande)) if s.strip()]


def tuyaux_commande(commande):
    """Comme segments_commande, mais garde les tuyaux ensemble : liste de tuyaux, chacun liste de commandes simples.
    « ls a | xargs rm ; cat b » -> [["ls a", "xargs rm"], ["cat b"]] (D54, constat 2 de la relecture)."""
    tuyaux = []
    for bloc in re.split(r"&&|\|\||[;\n]", str(commande)):
        morceaux = [s.strip() for s in bloc.split("|") if s.strip()]
        if morceaux:
            tuyaux.append(morceaux)
    return tuyaux


def jetons_texte(segment):
    """Mots d'une commande sans interpréter les barres obliques inverses (chemins Windows conservés)."""
    return [m.strip("\"'") for m in re.findall(r'"[^"]*"|\'[^\']*\'|\S+', str(segment))]

# ---------------------------------------------------------------------------
# Jetons du Product Owner (créés par outils/valider_depot.py, jamais par Claude)
# ---------------------------------------------------------------------------

DOSSIER_ETAT = os.path.join(".claude", "etat")


def chemin_jeton(nom):
    return os.path.join(racine(), DOSSIER_ETAT, nom)


def lire_jeton(nom):
    """Renvoie (jeton, raison). Jeton None si absent, illisible ou expiré."""
    chemin = chemin_jeton(nom)
    if not os.path.isfile(chemin):
        return None, "aucun jeton"
    try:
        with open(chemin, encoding="utf-8") as f:
            jeton = json.load(f)
        expire = lire_instant(jeton["expire_utc"])
    except Exception as e:  # jeton abîmé : on le considère comme absent
        return None, f"jeton illisible ({e})"
    if maintenant_utc() >= expire:
        return None, f"jeton expiré depuis {jeton['expire_utc']}"
    return jeton, "valide"


# ---------------------------------------------------------------------------
# Journal et décisions
# ---------------------------------------------------------------------------


def journaliser(hook, decision, outil, detail):
    """Ajoute une ligne au journal des hooks. Un échec d'écriture du journal ne change pas la décision."""
    try:
        dossier = os.path.join(racine(), DOSSIER_ETAT)
        os.makedirs(dossier, exist_ok=True)
        ligne = {"hook": hook, "decision": decision, "outil": outil, "detail": detail, **horodatage()}
        with open(os.path.join(dossier, "journal_hooks.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(ligne, ensure_ascii=False) + "\n")
    except Exception:
        pass


def refuser(hook, outil, raison):
    journaliser(hook, "refus", outil, raison)
    print(f"[{hook}] ACTION BLOQUÉE : {raison}", file=sys.stderr)
    sys.exit(2)


def lire_entree():
    """Lit l'entrée JSON que Claude Code envoie au hook. Entrée vide ou invalide -> exception (donc refus)."""
    brut = sys.stdin.buffer.read().decode("utf-8")
    entree = json.loads(brut)
    if not isinstance(entree, dict):
        raise ValueError("entrée du hook : objet JSON attendu")
    return entree


def executer(hook, fonction):
    """Lance un hook de contrôle en refus par défaut : toute exception imprévue bloque l'action."""
    try:
        entree = lire_entree()
        fonction(entree)
    except SystemExit:
        raise
    except Exception:
        detail = traceback.format_exc(limit=3)
        refuser(hook, "?", "erreur interne du hook, action refusée par prudence. Signale-le au PO.\n" + detail)
    sys.exit(0)
