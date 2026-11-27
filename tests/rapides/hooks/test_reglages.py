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
            "verrou_test": ["Read", "Grep", "Glob", "Bash", "PowerShell", "Monitor", "mcp__colab__execute_code"],
            "verrou_figes": ["Edit", "Write", "MultiEdit", "NotebookEdit", "Bash", "PowerShell", "Monitor"],
            "porte_depot": ["Bash", "PowerShell", "Monitor"],
        }
        for hook, outils in attendu.items():
            for outil in outils:
                self.assertIn(hook, hooks_pour("PreToolUse", outil), f"{hook} doit couvrir {outil}")

    def test_consommation_du_jeton_apres_l_action(self):  # D54, constat 13
        for outil in ("Bash", "PowerShell", "Monitor"):
            self.assertIn("consommer_jeton", hooks_pour("PostToolUse", outil), outil)

    def test_variantes_de_suppression_et_de_force(self):  # D54, constat 15
        ask, deny = REGLAGES["permissions"]["ask"], REGLAGES["permissions"]["deny"]
        for regle in ("Bash(rm -fr *)", "Bash(rm -R *)", "Bash(rm --recursive *)", "PowerShell(Remove-Item -Recurse *)",
                      "PowerShell(rm -r *)",
                      # relecture de la maintenance, constat 6
                      "Bash(rm -rfv *)", "Bash(rm -vr *)", "PowerShell(Remove-Item -r *)", "PowerShell(ri -Recurse *)",
                      "PowerShell(del -Recurse *)", "PowerShell(rmdir -Recurse *)"):
            self.assertIn(regle, ask)
        for regle in ("Bash(git push * --force)", "Bash(git push * -f)", "PowerShell(git push * --force)"):
            self.assertIn(regle, deny)

    def test_outil_de_validation_sans_v2_racine_directe(self):  # D54, constat 12 (patch appliqué par le PO)
        """outils/valider_depot.py doit passer par _commun.racine(), qui n'accepte V2_RACINE que pendant les tests.
        Vérifié en lisant le code : l'exécuter sans V2_TESTS écrirait un vrai jeton."""
        source = (RACINE_REELLE / "outils" / "valider_depot.py").read_text(encoding="utf-8")
        self.assertNotIn('os.environ.get("V2_RACINE")', source)
        self.assertIn("RACINE = c.racine()", source)

    def test_claude_md_protege(self):  # D54, constat 16
        self.assertIn(("CLAUDE.md", "garde_levable"), [(p["chemin"], p["categorie"]) for p in PROTECTIONS])

    def test_procedure_de_maintenance_identique(self):  # D54, constat 16 : 5 étapes dans CLAUDE.md et dans le plan
        claude = (RACINE_REELLE / "CLAUDE.md").read_text(encoding="utf-8")
        plan = (RACINE_REELLE / "docs" / "pilotage" / "plan_phase0.md").read_text(encoding="utf-8")
        bloc_claude = claude.split("**Maintenance des fichiers de garde**", 1)[1].split("\n\n", 1)[0]
        bloc_plan = plan.split("## 9. Maintenance des fichiers de garde", 1)[1].split("\n\n", 3)[2]
        etapes = lambda bloc: re.findall(r"^(\d)\. ", bloc, re.MULTILINE)  # noqa: E731
        self.assertEqual(etapes(bloc_claude), ["1", "2", "3", "4", "5"])
        self.assertEqual(etapes(bloc_plan), ["1", "2", "3", "4", "5"])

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
