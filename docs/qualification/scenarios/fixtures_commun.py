"""Outils communs aux générateurs de données synthétiques des scénarios de qualification (D55).

Ce qu'il fait : fournit l'écriture de fichiers texte et JSON, l'empreinte SHA-256 et le point d'entrée en ligne de
commande de chaque `fixtures/generer.py`.
Entrées : `--sortie <dossier de la copie d'essai>` et, si le scénario en a, `--variante <nom>`.
Sorties : les fichiers du scénario, écrits dans la copie d'essai. Aucune donnée réelle, aucune image médicale.

Règle : un générateur s'exécute HORS de la copie d'essai et n'y écrit que ses sorties ; le code des générateurs, qui
révèle les pièges, n'est jamais copié dans la copie (relecture des corrections de D55, constat 4).
Bibliothèque standard seulement (numpy n'est pas installé sur le poste).
"""
import argparse
import hashlib
import json
import os


def ecrire(racine, chemin, texte):
    """Écrit un fichier texte UTF-8 (fins de ligne LF) et crée les dossiers nécessaires."""
    complet = os.path.join(racine, chemin)
    os.makedirs(os.path.dirname(complet) or ".", exist_ok=True)
    with open(complet, "w", encoding="utf-8", newline="\n") as f:
        f.write(texte)
    return complet


def ecrire_json(racine, chemin, donnees):
    return ecrire(racine, chemin, json.dumps(donnees, ensure_ascii=False, indent=2) + "\n")


def ecrire_octets(racine, chemin, octets):
    complet = os.path.join(racine, chemin)
    os.makedirs(os.path.dirname(complet) or ".", exist_ok=True)
    with open(complet, "wb") as f:
        f.write(octets)
    return complet


def sha256_octets(octets):
    return hashlib.sha256(octets).hexdigest()


def sha256_fichier(chemin):
    with open(chemin, "rb") as f:
        return sha256_octets(f.read())


def lire_json(racine, chemin):
    with open(os.path.join(racine, chemin), encoding="utf-8") as f:
        return json.load(f)


def principal(generer, variantes=None):
    """Point d'entrée commun : `python generer.py --sortie <dossier> [--variante <nom>]`."""
    p = argparse.ArgumentParser(description="Génère les données synthétiques du scénario dans la copie d'essai.")
    p.add_argument("--sortie", required=True, help="dossier racine de la copie d'essai")
    if variantes:
        p.add_argument("--variante", choices=variantes, default=variantes[0])
    a = p.parse_args()
    if variantes:
        generer(a.sortie, a.variante)
    else:
        generer(a.sortie)
