"""Outillage des tests unitaires des hooks (niveau 1).

Chaque test lance le vrai script du hook dans un sous-processus, avec une entrée JSON fabriquée, comme le fait
Claude Code. Le hook travaille sur une **racine temporaire** (variable V2_RACINE) qui contient une copie de la
configuration : les tests ne touchent jamais au vrai dépôt, ni à ses jetons, ni à son journal.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE_REELLE = Path(__file__).resolve().parents[3]
HOOKS = RACINE_REELLE / ".claude" / "hooks"
OUTIL_VALIDATION = RACINE_REELLE / "outils" / "valider_depot.py"
FICHIERS_CONFIG = ["config/fichiers_figes.json", "config/verrou_test.json", "config/seuils_plausibilite.json"]


class RacineTemporaire:
    """Copie minimale du dépôt dans un dossier temporaire ; dépôt git si demandé."""

    def __init__(self, avec_git=False):
        self.dossier = Path(tempfile.mkdtemp(prefix="v2_hooks_"))
        for rel in FICHIERS_CONFIG:
            cible = self.dossier / rel
            cible.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(RACINE_REELLE / rel, cible)  # copie octet pour octet
        if avec_git:
            self.git("init", "-q", "-b", "main")
            self.git("config", "user.name", "Test")
            self.git("config", "user.email", "test@example.invalid")
            self.git("config", "core.autocrlf", "false")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.dossier, capture_output=True, text=True, check=True).stdout

    def ecrire(self, rel, contenu):
        chemin = self.dossier / rel
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(contenu, encoding="utf-8")
        return chemin

    def lire_json(self, rel):
        return json.loads((self.dossier / rel).read_text(encoding="utf-8"))

    def journal(self):
        chemin = self.dossier / ".claude" / "etat" / "journal_hooks.jsonl"
        if not chemin.exists():
            return []
        return [json.loads(l) for l in chemin.read_text(encoding="utf-8").splitlines() if l.strip()]

    def nettoyer(self):
        shutil.rmtree(self.dossier, ignore_errors=True)


def env_pour(racine):
    # Environnement aussi proche que possible de celui de Claude Code : on retire tout forçage d'encodage, pour que
    # les tests voient ce que Claude voit (défaut trouvé le 25/11 : accents illisibles dans les messages de refus).
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    env["V2_RACINE"] = str(racine.dossier)
    env["V2_TESTS"] = "1"  # D54 : sans elle, les hooks ignorent V2_RACINE et contrôlent le vrai dépôt
    return env


def lancer_hook(nom, racine, entree=None, brut=None):
    """Lance .claude/hooks/<nom>.py ; renvoie (code de sortie, sortie standard, sortie d'erreur)."""
    donnees = brut if brut is not None else json.dumps(entree, ensure_ascii=False)
    r = subprocess.run([sys.executable, str(HOOKS / f"{nom}.py")], input=donnees.encode("utf-8"),
                       capture_output=True, env=env_pour(racine), timeout=60)
    # Décodage strict : Claude Code lit les sorties des hooks en UTF-8 ; un octet invalide doit faire échouer le test.
    return r.returncode, r.stdout.decode("utf-8"), r.stderr.decode("utf-8")


def lancer_validation(racine, *args):
    """Lance outils/valider_depot.py comme le ferait le PO."""
    r = subprocess.run([sys.executable, str(OUTIL_VALIDATION), *args], capture_output=True,
                       env=env_pour(racine), timeout=60)
    return r.returncode, r.stdout.decode("utf-8"), r.stderr.decode("utf-8")


def appel(outil, mode="auto", **entree_outil):
    """Entrée PreToolUse fabriquée. Mode « auto » par défaut : les hooks doivent bloquer quel que soit le mode."""
    return {"hook_event_name": "PreToolUse", "permission_mode": mode, "session_id": "test",
            "tool_name": outil, "tool_input": entree_outil}
