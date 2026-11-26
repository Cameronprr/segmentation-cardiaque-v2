"""Tests de cohérence de .claude/settings.json avec les hooks et les listes de protection."""
import json
import re
import unittest

from tests.rapides.hooks.outillage import HOOKS, RACINE_REELLE

REGLAGES = json.loads((RACINE_REELLE / ".claude" / "settings.json").read_text(encoding="utf-8"))
PROTECTIONS = json.loads((RACINE_REELLE / "config" / "fichiers_figes.json").read_text(encoding="utf-8"))["protections"]
HOOKS_DE_CONTROLE = {"verrou_test", "verrou_figes", "porte_depot"}


def groupes(evenement):
    return REGLAGES.get("hooks", {}).get(evenement, [])


def matcher_couvre(matcher, outil):
    if re.fullmatch(r"[\w\s,|-]*", matcher):  # liste exacte (documentation Claude Code, « Matcher »)
        return outil in [m.strip() for m in re.split(r"[|,]", matcher)]
    return re.search(matcher, outil) is not None  # sinon : expression régulière non ancrée


def hooks_pour(evenement, outil):
    noms = []
    for g in groupes(evenement):
        if matcher_couvre(g.get("matcher", ""), outil):
            noms += [re.search(r"hooks/(\w+)\.py", h["command"]).group(1) for h in g["hooks"]]
    return noms


class Reglages(unittest.TestCase):
    def test_modes_desactives(self):
        p = REGLAGES["permissions"]
        self.assertEqual(p.get("disableAutoMode"), "disable")
        self.assertEqual(p.get("disableBypassPermissionsMode"), "disable")
        self.assertEqual(p.get("defaultMode"), "default")

    def test_scripts_des_hooks_existent(self):
        for evenement, liste in REGLAGES["hooks"].items():
            for g in liste:
                for h in g["hooks"]:
                    nom = re.search(r"hooks/(\w+)\.py", h["command"]).group(1)
                    self.assertTrue((HOOKS / f"{nom}.py").exists(), nom)

    def test_hooks_de_controle_en_refus_par_defaut(self):
        for g in groupes("PreToolUse"):
            for h in g["hooks"]:
                nom = re.search(r"hooks/(\w+)\.py", h["command"]).group(1)
                if nom in HOOKS_DE_CONTROLE:
                    self.assertEqual(h.get("onFailure"), "block", nom)

    def test_couverture_des_outils(self):
        attendu = {
            "verrou_test": ["Read", "Grep", "Glob", "Bash", "PowerShell", "mcp__colab__execute_code"],
            "verrou_figes": ["Edit", "Write", "MultiEdit", "NotebookEdit", "Bash", "PowerShell"],
            "porte_depot": ["Bash", "PowerShell"],
        }
        for hook, outils in attendu.items():
            for outil in outils:
                self.assertIn(hook, hooks_pour("PreToolUse", outil), f"{hook} doit couvrir {outil}")

    def test_verrou_test_ne_bloque_pas_l_ecriture(self):
        for outil in ("Write", "Edit"):
            self.assertNotIn("verrou_test", hooks_pour("PreToolUse", outil))

    def test_etat_au_demarrage(self):
        for source in ("startup", "resume", "clear", "compact"):
            self.assertIn("etat_demarrage", hooks_pour("SessionStart", source))

    def test_double_barriere_sur_les_fichiers_non_levables(self):
        """Chaque fichier figé ou de garde non levable a aussi une règle « deny » (active dans tous les modes)."""
        deny = REGLAGES["permissions"]["deny"]
        for p in PROTECTIONS:
            if p["categorie"] in ("fige", "garde", "externe"):
                chemin = p["chemin"]
                if chemin.startswith("/c/"):
                    attendu = "Edit(//c/" + chemin[3:] + ")"
                elif chemin.startswith("~"):
                    attendu = f"Edit({chemin})"
                else:
                    attendu = f"Edit(/{chemin})"
                self.assertIn(attendu.lower(), [d.lower() for d in deny], chemin)

    def test_lecture_du_test_refusee_par_regle(self):
        motifs = json.loads((RACINE_REELLE / "config" / "verrou_test.json").read_text(encoding="utf-8"))
        deny = REGLAGES["permissions"]["deny"]
        for motif in motifs["motifs_chemins"]:
            self.assertIn(f"Read(**/{motif}/**)", deny)

    def test_git_demande_confirmation(self):
        ask = REGLAGES["permissions"]["ask"]
        for regle in ("Bash(git commit *)", "Bash(git push *)", "PowerShell(git commit *)", "PowerShell(git push *)"):
            self.assertIn(regle, ask)


if __name__ == "__main__":
    unittest.main()
