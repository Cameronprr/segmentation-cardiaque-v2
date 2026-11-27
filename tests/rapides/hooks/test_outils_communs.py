"""Tests de .claude/hooks/_commun.py : heures UTC et Paris, chemins Windows, textes."""
import datetime
import os
import sys
import unittest

from tests.rapides.hooks.outillage import HOOKS, RacineTemporaire

sys.path.insert(0, str(HOOKS))
import _commun as c  # noqa: E402

UTC = datetime.timezone.utc


def utc(*args):
    return datetime.datetime(*args, tzinfo=UTC)


class HeureParis(unittest.TestCase):
    """Le piège de la V1 : heures UTC lues comme heures de Paris. Les bascules d'heure sont testées à la minute."""

    def test_hiver_utc_plus_1(self):
        self.assertEqual(c.heure_paris(utc(2026, 11, 25, 21, 0)).isoformat(), "2026-11-25T22:00:00+01:00")

    def test_ete_utc_plus_2(self):
        self.assertEqual(c.heure_paris(utc(2026, 7, 14, 12, 0)).isoformat(), "2026-07-14T14:00:00+02:00")

    def test_bascule_octobre_2026(self):  # dernier dimanche d'octobre 2026 : le 25
        self.assertEqual(c.heure_paris(utc(2026, 10, 25, 0, 59)).isoformat(), "2026-10-25T02:59:00+02:00")
        self.assertEqual(c.heure_paris(utc(2026, 10, 25, 1, 0)).isoformat(), "2026-10-25T02:00:00+01:00")

    def test_bascule_mars_2026(self):  # dernier dimanche de mars 2026 : le 29
        self.assertEqual(c.heure_paris(utc(2026, 3, 29, 0, 59)).isoformat(), "2026-03-29T01:59:00+01:00")
        self.assertEqual(c.heure_paris(utc(2026, 3, 29, 1, 0)).isoformat(), "2026-03-29T03:00:00+02:00")

    def test_autres_annees(self):  # 2027 : 28 mars et 31 octobre
        self.assertEqual(c.heure_paris(utc(2027, 3, 28, 1, 0)).utcoffset(), datetime.timedelta(hours=2))
        self.assertEqual(c.heure_paris(utc(2027, 10, 31, 0, 59)).utcoffset(), datetime.timedelta(hours=2))
        self.assertEqual(c.heure_paris(utc(2027, 10, 31, 1, 0)).utcoffset(), datetime.timedelta(hours=1))

    def test_horodatage_donne_les_deux(self):
        h = c.horodatage(utc(2026, 11, 23, 21, 52, 32))
        self.assertEqual(h, {"utc": "2026-11-23T21:52:32+00:00", "paris": "2026-11-23T22:52:32+01:00"})


class Chemins(unittest.TestCase):
    def setUp(self):
        self.racine = RacineTemporaire()
        os.environ["V2_RACINE"] = str(self.racine.dossier)
        os.environ["V2_TESTS"] = "1"

    def tearDown(self):
        os.environ.pop("V2_RACINE", None)
        os.environ.pop("V2_TESTS", None)
        self.racine.nettoyer()

    def test_formes_windows_equivalentes(self):
        attendu = "/c/users/x/projet/a.json"
        for forme in (r"C:\Users\X\projet\a.json", "C:/Users/X/projet/a.json", "/c/Users/X/projet/a.json",
                      r"c:\users\x\projet\sous\..\a.json"):
            self.assertEqual(c.normaliser_chemin(forme), attendu, forme)

    def test_relatif_a_la_racine(self):
        self.assertEqual(c.normaliser_chemin("config/a.json"),
                         c.normaliser_chemin(str(self.racine.dossier / "config" / "a.json")))

    def test_motif_dossier(self):
        chemin = c.normaliser_chemin(str(self.racine.dossier / ".claude" / "hooks" / "x.py"))
        self.assertTrue(c.chemin_correspond(chemin, ".claude/hooks/**"))
        self.assertFalse(c.chemin_correspond(chemin, ".claude/agents/**"))

    def test_motif_dossier_personnel(self):
        chemin = c.normaliser_chemin(os.path.join(os.path.expanduser("~"), ".claude", "settings.json"))
        self.assertTrue(c.chemin_correspond(chemin, "~/.claude/settings.json"))


class RacineDesTests(unittest.TestCase):
    """D54 (constat 12) : V2_RACINE n'est acceptée qu'avec V2_TESTS=1 et dans le dossier temporaire."""

    def setUp(self):
        self.racine = RacineTemporaire()
        c._V2_RACINE_IGNOREE_SIGNALEE = True  # pas de ligne dans le journal du vrai dépôt pendant les tests

    def tearDown(self):
        os.environ.pop("V2_RACINE", None)
        os.environ.pop("V2_TESTS", None)
        self.racine.nettoyer()

    def test_acceptee_pendant_les_tests(self):
        os.environ["V2_RACINE"], os.environ["V2_TESTS"] = str(self.racine.dossier), "1"
        self.assertEqual(c.racine(), os.path.abspath(str(self.racine.dossier)))

    def test_ignoree_sans_v2_tests(self):
        os.environ["V2_RACINE"] = str(self.racine.dossier)
        self.assertEqual(c.racine(), c._RACINE_REELLE)

    def test_ignoree_hors_du_dossier_temporaire(self):
        os.environ["V2_RACINE"], os.environ["V2_TESTS"] = os.path.expanduser("~"), "1"
        self.assertEqual(c.racine(), c._RACINE_REELLE)


class Tuyaux(unittest.TestCase):
    def test_tuyaux_gardes_ensemble(self):
        self.assertEqual(c.tuyaux_commande("ls a | xargs rm ; cat b && git x || y"),
                         [["ls a", "xargs rm"], ["cat b"], ["git x"], ["y"]])

    def test_jetons_texte_garde_les_chemins_windows(self):
        self.assertEqual(c.jetons_texte(r'Remove-Item ".claude\hooks\*.py" -Force'),
                         ["Remove-Item", r".claude\hooks\*.py", "-Force"])


class Textes(unittest.TestCase):
    def test_compacte_motif_decoupe(self):
        self.assertIn("labelsts", c.texte_compacte('ls "label""sTs"'))
        self.assertIn("labelsts", c.texte_compacte("p = 'label' + 'sTs'"))

    def test_segments(self):
        self.assertEqual(c.segments_commande("cd a && git add . ; git commit -m x | cat"),
                         ["cd a", "git add .", "git commit -m x", "cat"])


if __name__ == "__main__":
    unittest.main()
