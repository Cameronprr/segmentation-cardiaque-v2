"""Tests du hook verrou des fichiers figés (.claude/hooks/verrou_figes.py). Mode « auto » dans toutes les entrées."""
import datetime
import json
import os
import unittest

from tests.rapides.hooks.outillage import RacineTemporaire, appel, lancer_hook

HOOK = "verrou_figes"
V1 = r"C:\Users\cameron.poirier\projets\poc-segmentation-ct"


class Base(unittest.TestCase):
    def setUp(self):
        self.racine = RacineTemporaire()
        self.d = self.racine.dossier

    def tearDown(self):
        self.racine.nettoyer()

    def bloque(self, entree, msg=None):
        code, _, err = lancer_hook(HOOK, self.racine, entree)
        self.assertEqual(code, 2, msg or f"aurait dû bloquer : {entree}")
        return err

    def passe(self, entree, msg=None):
        code, _, err = lancer_hook(HOOK, self.racine, entree)
        self.assertEqual(code, 0, (msg or f"aurait dû passer : {entree}") + "\n" + err)

    def maintenance(self, minutes=30):
        expire = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=minutes)
        self.racine.ecrire(".claude/etat/maintenance_po.json",
                           json.dumps({"type": "maintenance", "signe_par": "PO", "expire_utc": expire.isoformat()}))


class OutilsDeFichiers(Base):
    def test_seuils_figes_toutes_formes_de_chemin(self):
        for chemin in ("config/seuils_plausibilite.json",
                       str(self.d / "config" / "seuils_plausibilite.json"),
                       str(self.d / "CONFIG" / "Seuils_Plausibilite.json"),
                       str(self.d / "config" / "x" / ".." / "seuils_plausibilite.json")):
            self.bloque(appel("Edit", file_path=chemin, old_string="a", new_string="b"), chemin)

    def test_write_et_multiedit(self):
        self.bloque(appel("Write", file_path="config/seuils_plausibilite.json", content="{}"))
        self.bloque(appel("MultiEdit", file_path="config/seuils_plausibilite.json", edits=[]))

    def test_message_fige(self):
        err = self.bloque(appel("Write", file_path="config/seuils_plausibilite.json", content="{}"))
        self.assertIn("figé", err)
        self.assertIn("contourner", err)

    def test_fichiers_de_garde(self):
        for chemin in ("registre/ouverture_test.json", ".claude/etat/validation_po.json",
                       ".claude/etat/maintenance_po.json", ".claude/etat/journal_hooks.jsonl",
                       "outils/valider_depot.py", ".claude/settings.local.json",
                       os.path.join(os.path.expanduser("~"), ".claude", "settings.json")):
            self.bloque(appel("Write", file_path=chemin, content="x"), chemin)

    def test_gardes_levables_sans_maintenance(self):
        for chemin in (".claude/settings.json", ".claude/hooks/nouveau.py", "config/fichiers_figes.json",
                       "config/verrou_test.json"):
            self.bloque(appel("Write", file_path=chemin, content="x"), chemin)

    def test_gardes_levables_avec_maintenance(self):
        self.maintenance()
        for chemin in (".claude/settings.json", ".claude/hooks/nouveau.py", "config/verrou_test.json",
                       "config/fichiers_figes.json", "CLAUDE.md"):
            self.passe(appel("Write", file_path=chemin, content="x"), chemin)

    def test_claude_md_sans_maintenance(self):  # D54, constat 16
        self.bloque(appel("Edit", file_path="CLAUDE.md", old_string="a", new_string="b"))
        self.passe(appel("Bash", command="cat CLAUDE.md"))

    def test_git_hooks_et_config(self):  # D54, constat 5 : jamais modifiables, même en maintenance
        self.maintenance()
        for chemin in (".git/hooks/pre-commit", ".git/config"):
            self.bloque(appel("Write", file_path=chemin, content="x"), chemin)
        self.bloque(appel("Bash", command="echo x > .git/hooks/pre-commit"))
        self.passe(appel("Bash", command="cat .git/config"))

    def test_maintenance_ne_leve_ni_fige_ni_garde(self):
        self.maintenance()
        for chemin in ("config/seuils_plausibilite.json", ".claude/etat/validation_po.json",
                       "registre/ouverture_test.json", V1 + r"\README.md"):
            self.bloque(appel("Write", file_path=chemin, content="x"), chemin)

    def test_maintenance_expiree(self):
        self.maintenance(minutes=-1)
        self.bloque(appel("Write", file_path=".claude/settings.json", content="x"))

    def test_depot_v1(self):
        self.bloque(appel("Edit", file_path=V1 + r"\scripts\controle_plausibilite.py", old_string="a", new_string="b"))
        self.bloque(appel("Write", file_path="/c/Users/cameron.poirier/projets/poc-segmentation-ct/x.md", content="x"))

    def test_notebook(self):
        self.bloque(appel("NotebookEdit", notebook_path=V1 + r"\notebooks\colab_runner.ipynb", new_source="x"))

    def test_fichiers_ordinaires(self):
        for chemin in ("docs/pilotage/plan_phase0.md", "config/autre.json", "scripts/a.py", ".claude/agents/x.md"):
            self.passe(appel("Write", file_path=chemin, content="x"), chemin)


class Terminal(Base):
    def test_ecritures_bloquees(self):
        for commande in ("sed -i 's/245/300/' config/seuils_plausibilite.json",
                         "echo {} > config/seuils_plausibilite.json",
                         "cp /tmp/x.json config/seuils_plausibilite.json",
                         "mv config/seuils_plausibilite.json /tmp/",
                         "git checkout -- config/seuils_plausibilite.json",
                         "python -c \"open('config/seuils_plausibilite.json','w')\"",
                         "cat x | tee config/seuils_plausibilite.json",
                         "rm -rf .claude/hooks",
                         "python outils/valider_depot.py commit",
                         "cd " + V1.replace("\\", "/") + " && rm README.md",
                         "git -C ../poc-segmentation-ct commit -m x"):
            self.bloque(appel("Bash", command=commande), commande)

    def test_powershell(self):
        self.bloque(appel("PowerShell", command=r"Set-Content -Path config\seuils_plausibilite.json -Value x"))
        self.bloque(appel("PowerShell", command=r"Remove-Item C:\Users\cameron.poirier\projets\poc-segmentation-ct\x"))
        self.passe(appel("PowerShell", command=r"Get-FileHash config\seuils_plausibilite.json"))

    def test_motif_decoupe(self):
        self.bloque(appel("Bash", command="sed -i 's/a/b/' config/seuils_\"\"plausibilite.json"))

    def test_lectures_permises(self):
        for commande in ("cat config/seuils_plausibilite.json",
                         "sha256sum config/seuils_plausibilite.json 2>/dev/null",
                         "git diff config/seuils_plausibilite.json",
                         "git log --oneline -- .claude/hooks",
                         "ls .claude/hooks",
                         "cd " + V1.replace("\\", "/") + " && git log --oneline | head -5",
                         "cat .claude/etat/journal_hooks.jsonl",
                         "python -m unittest discover -s tests/rapides -t ."):
            self.passe(appel("Bash", command=commande), commande)

    def test_git_qui_ecrit_ou_lance_un_programme(self):  # D54, constat 1
        for commande in ("git diff --output=config/seuils_plausibilite.json",
                         "git log --output=.claude/hooks/x.py",
                         "git diff --ext-diff config/seuils_plausibilite.json",
                         "git -c diff.external=x diff config/seuils_plausibilite.json"):
            self.bloque(appel("Bash", command=commande), commande)
        self.passe(appel("Bash", command="git diff --stat config/seuils_plausibilite.json"))

    def test_tuyaux(self):  # D54, constat 2
        for outil, commande in (("Bash", "ls config/seuils_plausibilite.json | xargs rm"),
                                ("Bash", "cat .claude/hooks/x.py | sh"),
                                ("PowerShell", r"Get-Item config\seuils_plausibilite.json | Remove-Item")):
            self.bloque(appel(outil, command=commande), commande)
        for commande in ("cat config/seuils_plausibilite.json | wc -l", "git log --oneline | head -5",
                         "echo x | grep x"):
            self.passe(appel("Bash", command=commande), commande)

    def test_filtres_sans_ecriture_en_aval(self):  # D54, relecture de la maintenance, constat 1
        for outil, commande in (("Bash", "tail -n 3 .claude/etat/journal_hooks.jsonl | cut -c1-220"),
                                ("Bash", "git diff 0d3150f -- .claude/hooks | sort | uniq -c"),
                                ("Bash", "cat config/seuils_plausibilite.json | tr a b | nl"),
                                ("PowerShell", "Get-Content CLAUDE.md | Select-Object -First 20"),
                                ("PowerShell", r"Get-Content config\seuils_plausibilite.json | Measure-Object -Line"),
                                ("PowerShell", "Get-Content CLAUDE.md | Format-List | Out-String")):
            self.passe(appel(outil, command=commande), commande)
        for outil, commande in (("Bash", "git diff 0d3150f -- .claude/hooks | sed -n 1,80p"),
                                ("Bash", "cat config/seuils_plausibilite.json | awk '{print}'"),
                                ("Bash", "cat config/seuils_plausibilite.json | sort -o config/seuils_plausibilite.json"),
                                ("Bash", "cat .claude/hooks/a.py | uniq - .claude/hooks/b.py"),
                                ("Bash", "cat config/seuils_plausibilite.json | sort > /tmp/x"),
                                ("PowerShell", "Get-Content CLAUDE.md | ForEach-Object { $_ }"),
                                ("PowerShell", "Get-Content CLAUDE.md | Where-Object { Remove-Item x; $true }")):
            self.bloque(appel(outil, command=commande), commande)

    def test_filtre_refuse_dans_un_dossier_protege_ou_s_il_ecrit(self):  # D54, relecture passe 2, constat 1
        # Sorties non protégées : seule la règle visée peut bloquer.
        for commande in ("cd .claude/hooks && cat ../../CLAUDE.md | sort",
                         "cd .claude/hooks && cat ../../CLAUDE.md | sort -uo verrou_figes.py",
                         "cat CLAUDE.md | sort -uo /tmp/x", "cat CLAUDE.md | sort -ro /tmp/x",
                         "cat CLAUDE.md | sort --out=/tmp/x", "cat CLAUDE.md | sort /o /tmp/x",
                         "cat CLAUDE.md | sort --compress-program=sh",
                         "cat CLAUDE.md | sort $(rm /tmp/x)", "cat CLAUDE.md | sort `rm /tmp/x`",
                         "cat CLAUDE.md | fc -s"):  # fc retiré des filtres (constat 7)
            self.bloque(appel("Bash", command=commande), commande)
        for commande in ("cat CLAUDE.md | sort -rn", "cat CLAUDE.md | sort -u -k2", "cd docs && cat ../CLAUDE.md | sort"):
            self.passe(appel("Bash", command=commande), commande)

    def test_jokers_sur_dossier_protege(self):  # D54, constat 2
        for outil, commande in (("Bash", "rm config/seuils_*.json"),
                                ("Bash", "find config -name 'seuils*' -delete"),
                                ("Bash", "rm -rf .claude/*"),
                                ("PowerShell", r"Remove-Item .claude\hooks\*.py"),
                                ("Bash", "cp x.json config/s?uils_plausibilite.json")):
            self.bloque(appel(outil, command=commande), commande)
        for commande in ("cat config/*.json", "ls .claude/hooks/*.py", "rm tests/__pycache__/*.pyc", "rm *.pyc",
                         "rm docs/brouillons/*.md"):
            self.passe(appel("Bash", command=commande), commande)

    def test_lancer_un_hook_sans_le_modifier(self):  # D54, faux blocage du 26/11
        for commande in ("python .claude/hooks/etat_demarrage.py",
                         "echo {} | python .claude/hooks/etat_demarrage.py",
                         r"python .claude\hooks\porte_depot.py < entree.json"):
            self.passe(appel("Bash", command=commande), commande)
        for commande in ("python .claude/hooks/x.py > .claude/hooks/y.py",
                         "python -c \"open('.claude/hooks/_commun.py','w')\"",
                         "python -m x .claude/hooks/_commun.py",
                         "python outils/valider_depot.py commit",
                         "python scripts/a.py .claude/hooks/_commun.py"):
            self.bloque(appel("Bash", command=commande), commande)

    def test_monitor(self):  # D54, constat 11
        self.bloque(appel("Monitor", command="rm config/seuils_plausibilite.json", description="x", timeout_ms=1000))
        self.passe(appel("Monitor", command="tail -f journal.log", description="x", timeout_ms=1000))

    def test_cd_ailleurs_retablit(self):
        self.passe(appel("Bash", command="cd " + V1.replace("\\", "/") + " && git log ; cd /tmp && rm x"))


class RefusParDefaut(Base):
    def test_configuration_corrompue(self):
        self.racine.ecrire("config/fichiers_figes.json", "{ pas du json")
        self.bloque(appel("Write", file_path="docs/a.md", content="x"))

    def test_chemin_absent(self):
        self.bloque(appel("Write", content="x"))


if __name__ == "__main__":
    unittest.main()
