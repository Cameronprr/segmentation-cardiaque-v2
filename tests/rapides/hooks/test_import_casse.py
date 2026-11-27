"""D54 (constat 7) : un hook de contrôle dont le module commun ne se charge pas doit bloquer (code 2).

On rend « _commun » impossible à importer sans copier ni modifier aucun fichier : sys.modules["_commun"] = None
avant d'exécuter le vrai script du hook, ce qui fait échouer « import _commun » (ImportError).
"""
import json
import subprocess
import sys
import unittest

from tests.rapides.hooks.outillage import HOOKS, RacineTemporaire, appel, env_pour

LANCEUR = ("import runpy, sys; sys.modules['_commun'] = None; sys.argv = [sys.argv[1]]; "
           "runpy.run_path(sys.argv[0], run_name='__main__')")


class ImportCasse(unittest.TestCase):
    def setUp(self):
        self.racine = RacineTemporaire()

    def tearDown(self):
        self.racine.nettoyer()

    def lancer(self, nom, entree):
        r = subprocess.run([sys.executable, "-c", LANCEUR, str(HOOKS / f"{nom}.py")],
                           input=json.dumps(entree).encode("utf-8"), capture_output=True,
                           env=env_pour(self.racine), timeout=60)
        return r.returncode, r.stderr.decode("utf-8")

    def test_hooks_de_controle_bloquent(self):
        for nom, entree in (("verrou_test", appel("Read", file_path="docs/a.md")),
                            ("verrou_figes", appel("Write", file_path="docs/a.md", content="x")),
                            ("porte_depot", appel("Bash", command="git status"))):
            code, err = self.lancer(nom, entree)
            self.assertEqual(code, 2, nom + "\n" + err)
            self.assertIn("module commun des hooks illisible", err, nom)

    def test_consommation_ne_bloque_jamais(self):
        code, _ = self.lancer("consommer_jeton", appel("Bash", command="git commit -m x"))
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
