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
        for chemin in (".claude/settings.json", ".claude/hooks/nouveau.py", "config/verrou_test.json"):
            self.passe(appel("Write", file_path=chemin, content="x"), chemin)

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
