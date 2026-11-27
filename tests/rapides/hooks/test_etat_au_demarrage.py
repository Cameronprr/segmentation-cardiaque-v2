"""Tests du hook état au démarrage (.claude/hooks/etat_demarrage.py)."""
import datetime
import json
import unittest

from tests.rapides.hooks.outillage import RacineTemporaire, lancer_hook

HOOK = "etat_demarrage"


def demarrage(mode="default", source="startup"):
    """Entrée SessionStart fabriquée. mode=None : sans permission_mode, comme l'envoie réellement Claude Code."""
    entree = {"hook_event_name": "SessionStart", "source": source, "session_id": "test"}
    if mode is not None:
        entree["permission_mode"] = mode
    return entree


class EtatAuDemarrage(unittest.TestCase):
    def setUp(self):
        self.racine = RacineTemporaire(avec_git=True)

    def tearDown(self):
        self.racine.nettoyer()

    def sortie(self, entree=None, brut=None):
        code, sortie, err = lancer_hook(HOOK, self.racine, entree if brut is None else None, brut=brut)
        self.assertEqual(code, 0, "le démarrage ne doit jamais être bloqué\n" + err)
        return sortie

    def test_mode_par_defaut_sans_alerte(self):
        s = self.sortie(demarrage("default"))
        self.assertIn("Mode d'autorisation : default", s)
        self.assertNotIn("ALERTE", s)

    def test_alerte_pour_les_modes_permissifs(self):
        for mode in ("auto", "acceptEdits", "bypassPermissions", "dontAsk"):
            s = self.sortie(demarrage(mode))
            self.assertIn("ALERTE", s, mode)
            self.assertIn(mode, s)

    def test_heures_utc_et_paris(self):
        s = self.sortie(demarrage())
        self.assertIn("UTC", s)
        self.assertIn("heure de Paris", s)

    def test_fichiers_figes_conformes(self):
        self.assertIn("Fichiers figés : 1/1 conformes", self.sortie(demarrage()))

    def test_fichier_fige_modifie(self):
        self.racine.ecrire("config/seuils_plausibilite.json", "{}")
        s = self.sortie(demarrage())
        self.assertIn("ALERTE", s)
        self.assertIn("empreinte modifiée", s)

    def test_fichier_fige_absent(self):
        (self.racine.dossier / "config" / "seuils_plausibilite.json").unlink()
        self.assertIn("introuvable", self.sortie(demarrage()))

    def test_registre_et_jetons(self):
        s = self.sortie(demarrage())
        self.assertIn("test reste sous clé", s)
        expire = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=10)
        self.racine.ecrire(".claude/etat/maintenance_po.json",
                           json.dumps({"type": "maintenance", "expire_utc": expire.isoformat()}))
        self.assertIn("!! Maintenance des contrôles : ACTIF", self.sortie(demarrage()))
        # D54 (constat 18) : un jeton de validation actif est aussi affiché
        self.racine.ecrire(".claude/etat/validation_po.json",
                           json.dumps({"type": "commit", "expire_utc": expire.isoformat()}))
        self.assertIn("Jeton de validation du dépôt : ACTIF (commit)", self.sortie(demarrage()))
    # D54, constat 12 : le refus de V2_RACINE hors tests est vérifié dans le processus des tests
    # (test_outils_communs.RacineDesTests), sans lancer de hook sur le vrai dépôt ni écrire dans son journal.

    def test_tableau_de_bord(self):
        self.assertIn("Tableau de bord : absent", self.sortie(demarrage()))
        self.racine.ecrire("docs/pilotage/tableau_de_bord.md", "# Tableau de bord\nPhase 0 : a1 en cours\n")
        self.assertIn("Phase 0 : a1 en cours", self.sortie(demarrage()))

    def test_depot_sans_commit(self):
        # D51 : la branche est nommée même sans commit (avant : « branche ? »).
        self.assertIn("Dépôt : branche main, aucun commit", self.sortie(demarrage()))

    def test_depot_avec_commit(self):
        self.racine.ecrire("a.txt", "a\n")
        self.racine.git("add", "a.txt")
        self.racine.git("commit", "-q", "-m", "premier")
        s = self.sortie(demarrage())
        self.assertIn("Dépôt : branche main, commit ", s)
        self.assertIn("premier", s)

    # D51 : l'entrée de SessionStart ne contient pas permission_mode (documentation des hooks).
    def reglages(self, mode):
        self.racine.ecrire(".claude/settings.json", json.dumps({"permissions": {"defaultMode": mode}}))

    def test_mode_non_transmis_sans_alerte(self):
        self.reglages("default")
        s = self.sortie(demarrage(mode=None))
        self.assertIn("Mode d'autorisation : non transmis au démarrage ; defaultMode des réglages : default", s)
        self.assertNotIn("ALERTE", s)
        self.assertNotIn("inconnu", s)

    def test_mode_non_transmis_reglage_permissif(self):
        self.reglages("acceptEdits")
        s = self.sortie(demarrage(mode=None))
        self.assertIn("!! ALERTE : Mode d'autorisation : non transmis au démarrage", s)
        self.assertIn("acceptEdits", s)

    def test_mode_non_transmis_reglages_absents(self):
        s = self.sortie(demarrage(mode=None))
        self.assertIn("defaultMode des réglages : introuvable", s)
        self.assertIn("ALERTE", s)

    def test_configuration_corrompue_signalee_sans_bloquer(self):
        self.racine.ecrire("config/fichiers_figes.json", "{ pas du json")
        self.assertIn("contrôle impossible", self.sortie(demarrage()))

    def test_entree_invalide_sans_bloquer(self):
        self.assertIn("État du projet V2", self.sortie(brut="pas du json"))


if __name__ == "__main__":
    unittest.main()
