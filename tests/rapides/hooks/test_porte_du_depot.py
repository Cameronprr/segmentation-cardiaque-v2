"""Tests du hook porte du dépôt (.claude/hooks/porte_depot.py) et de l'outil du PO (outils/valider_depot.py).

Chaque test travaille dans un petit dépôt git temporaire. Mode « auto » dans toutes les entrées.
"""
import datetime
import json
import unittest

from tests.rapides.hooks.outillage import RacineTemporaire, appel, lancer_hook, lancer_validation

HOOK = "porte_depot"
JETON = ".claude/etat/validation_po.json"


class Base(unittest.TestCase):
    def setUp(self):
        self.racine = RacineTemporaire(avec_git=True)
        self.racine.ecrire("README.md", "V2\n")
        self.racine.git("add", "README.md")

    def tearDown(self):
        self.racine.nettoyer()

    def code(self, commande, outil="Bash"):
        code, _, err = lancer_hook(HOOK, self.racine, appel(outil, command=commande))
        self.dernier_message = err
        return code

    def valider(self, action):
        code, sortie, err = lancer_validation(self.racine, action)
        self.assertEqual(code, 0, sortie + err)
        return sortie

    def jeton_existe(self):
        return (self.racine.dossier / JETON).exists()

    def commit_direct(self, message="init"):  # commit fait hors hook, pour préparer les tests de push
        self.racine.git("commit", "-q", "-m", message)

    def consommer(self, commande):
        """Lance le hook d'après l'action (consommer_jeton.py), comme Claude Code après la commande."""
        code, _, _ = lancer_hook("consommer_jeton", self.racine, appel("Bash", command=commande))
        return code


class Commit(Base):
    def test_sans_jeton(self):
        self.assertEqual(self.code("git commit -m 'x'"), 2)
        self.assertIn("validation du PO", self.dernier_message)

    def test_formes_detournees_sans_jeton(self):
        for commande in ("git -C . commit -m x", "cd sous && git commit -m x", "git -c core.x=y commit -m x",
                         "git --no-pager commit -m x", "/usr/bin/git commit -m x", "git.exe commit -m x"):
            self.assertEqual(self.code(commande), 2, commande)
        self.assertEqual(self.code("git commit -m x", outil="PowerShell"), 2)

    def test_avec_jeton_valide_puis_usage_unique(self):
        sortie = self.valider("commit")
        self.assertIn("README.md", sortie)  # le PO voit ce qu'il valide
        self.assertEqual(self.code("git commit -m 'D50 : plan'"), 0, self.dernier_message)
        # D54 (constat 13) : le jeton reste tant que le commit n'a pas eu lieu...
        self.assertTrue(self.jeton_existe(), "le jeton ne doit pas être consommé avant l'action")
        self.commit_direct("D50 : plan")
        # ... et une fois le commit fait, le même jeton est refusé, même sans le hook de consommation.
        self.assertEqual(self.code("git commit -m 'encore'"), 2)
        self.assertIn("déjà utilisé", self.dernier_message)
        self.assertEqual(self.consommer("git commit -m 'D50 : plan'"), 0)
        self.assertFalse(self.jeton_existe(), "le jeton doit être consommé après le commit constaté")

    def test_commit_en_echec_garde_le_jeton(self):
        self.valider("commit")
        self.assertEqual(self.code("git commit -m x"), 0, self.dernier_message)
        self.assertEqual(self.consommer("git commit -m x"), 0)  # le commit n'a pas eu lieu
        self.assertTrue(self.jeton_existe())

    def test_arguments_hors_liste_blanche(self):  # D54, constat 5
        self.valider("commit")
        for commande in ("git commit -m x README.md", "git commit -m x -- README.md", "git commit -p -m x",
                         "git commit --pathspec-from-file=f -m x", "git -C ../autre commit -m x",
                         "git --git-dir=.git commit -m x", "git --work-tree=. commit -m x",
                         "git commit --allow-empty -m x"):
            self.assertEqual(self.code(commande), 2, commande)
        for commande in ("git commit -m 'a b'", "git commit -q -s -m x", "git commit --cleanup=strip -m x",
                         "git commit -F message.txt", "git commit --message=x"):
            self.assertEqual(self.code(commande), 0, commande + "\n" + self.dernier_message)

    def test_un_seul_commit_par_commande(self):
        self.valider("commit")
        self.assertEqual(self.code("git commit -m x && git commit -m y"), 2)
        self.assertIn("un seul", self.dernier_message)

    def test_git_c_refuse(self):  # D54, constat 1
        for commande in ("git -c diff.external=x diff", "git -c alias.ci=commit ci -m x",
                         "git --config-env=a.b=C status"):
            self.assertEqual(self.code(commande), 2, commande)

    def test_monitor_couvert(self):  # D54, constat 11
        self.assertEqual(self.code("git push origin main", outil="Monitor"), 2)

    def test_git_config_en_ecriture_refuse(self):  # D54, relecture de la maintenance, constat 3
        for commande in ("git config core.hooksPath scripts", "git config alias.ci commit",
                         "git config --global user.name x", "git config --unset user.name", "git config user.name",
                         "git config set user.name x", "git config --add a.b c"):
            self.assertEqual(self.code(commande), 2, commande)
        for commande in ("git config --get user.name", "git config --list", "git config -l",
                         "git config --get-regexp alias", "git config --get-all a.b", "git config get user.name",
                         "git config list"):
            self.assertEqual(self.code(commande), 0, commande + "\n" + self.dernier_message)

    def test_add_force_refuse(self):  # D54, constat 14
        for commande in ("git add -f data/x", "git add --force x", "git add -fA"):
            self.assertEqual(self.code(commande), 2, commande)
        self.assertEqual(self.code("git add -A"), 0)

    def test_contenu_change_apres_validation(self):
        self.valider("commit")
        self.racine.ecrire("ajout.txt", "x")
        self.racine.git("add", "ajout.txt")
        self.assertEqual(self.code("git commit -m x"), 2)
        self.assertIn("a changé", self.dernier_message)

    def test_options_qui_changent_le_contenu(self):
        self.valider("commit")
        for commande in ("git commit -a -m x", "git commit -am x", "git commit --amend -m x",
                         "git commit --no-verify -m x", "git commit -m x --include autre.txt"):
            self.assertEqual(self.code(commande), 2, commande)

    def test_jeton_expire(self):
        self.valider("commit")
        jeton = self.racine.lire_json(JETON)
        jeton["expire_utc"] = (datetime.datetime.now(datetime.timezone.utc)
                               - datetime.timedelta(minutes=1)).isoformat()
        self.racine.ecrire(JETON, json.dumps(jeton))
        self.assertEqual(self.code("git commit -m x"), 2)
        self.assertIn("expiré", self.dernier_message)

    def test_jeton_de_push_ne_vaut_pas_pour_un_commit(self):
        self.commit_direct()
        self.valider("push")
        self.racine.ecrire("a.txt", "x")
        self.racine.git("add", "a.txt")
        self.assertEqual(self.code("git commit -m x"), 2)

    def test_donnees_refusees(self):
        self.racine.ecrire("data/cas.nii.gz", "faux volume")
        self.racine.git("add", "data/cas.nii.gz")
        self.valider("commit")
        self.assertEqual(self.code("git commit -m x"), 2)
        self.assertIn("données", self.dernier_message)

    def test_autres_types_de_donnees_refuses(self):  # D54, constat 14
        for nom in ("modele.pt", "a/poids.pth", "b/volume.h5", "c.zip", "d.tar", "figure.png", "e.mhd", "e.raw"):
            self.racine.git("reset", "-q")
            self.racine.ecrire(nom, "x")
            self.racine.git("add", nom)
            self.valider("commit")
            self.assertEqual(self.code("git commit -m x"), 2, nom)
            self.assertIn("données", self.dernier_message, nom)
            (self.racine.dossier / nom).unlink()

    def test_validation_sans_rien_de_prepare(self):
        self.racine.git("reset", "-q")
        code, sortie, err = lancer_validation(self.racine, "commit")
        self.assertNotEqual(code, 0)
        self.assertFalse(self.jeton_existe())


class Push(Base):
    def setUp(self):
        super().setUp()
        self.commit_direct()

    def test_sans_jeton(self):
        self.assertEqual(self.code("git push origin main"), 2)

    def test_avec_jeton(self):
        self.valider("push")
        for commande in ("git push origin main", "git push -u origin main", "git push", "git push origin"):
            self.assertEqual(self.code(commande), 0, commande + "\n" + self.dernier_message)
        self.assertTrue(self.jeton_existe(), "D54 : pas de consommation avant l'envoi")
        self.assertEqual(self.consommer("git push origin main"), 0)  # envoi non constaté
        self.assertTrue(self.jeton_existe())
        self.racine.git("update-ref", "refs/remotes/origin/main", "HEAD")  # simule l'envoi réussi
        self.assertEqual(self.code("git push origin main"), 2)
        self.assertIn("déjà utilisé", self.dernier_message)
        self.assertEqual(self.consommer("git push origin main"), 0)
        self.assertFalse(self.jeton_existe())

    def test_force_refuse_meme_avec_jeton(self):
        self.valider("push")
        for commande in ("git push --force origin main", "git push -f origin main",
                         "git push --force-with-lease origin main", "git push origin main --delete",
                         "git push origin main --force"):
            self.assertEqual(self.code(commande), 2, commande)

    def test_refspec_refuse_meme_avec_jeton(self):  # D54, constat 4
        self.valider("push")
        for commande in ("git push origin abc123:main", "git push origin +main", "git push origin :main",
                         "git push origin autre", "git push autre_depot main", "git push origin main autre",
                         "git push --repo=x origin main", "git -C ../autre push origin main"):
            self.assertEqual(self.code(commande), 2, commande)

    def test_head_change_apres_validation(self):
        self.valider("push")
        self.racine.ecrire("b.txt", "x")
        self.racine.git("add", "b.txt")
        self.commit_direct("autre")
        self.assertEqual(self.code("git push origin main"), 2)


class ReservesAuPO(Base):
    def test_operations_reservees(self):
        for commande in ("git tag v2.0", "git tag -d v1.0", "git merge autre", "git rebase main",
                         "git cherry-pick abc", "git revert HEAD", "git pull", "gh pr merge 3",
                         "gh release create v2.0"):
            self.assertEqual(self.code(commande), 2, commande)

    def test_lectures(self):
        for commande in ("git status", "git log --oneline", "git diff --cached", "git tag", "git tag -l",
                         "git add README.md", "echo 'git committee'", "python -m unittest"):
            self.assertEqual(self.code(commande), 0, commande)

    def test_autres_outils_non_concernes(self):
        code, _, _ = lancer_hook(HOOK, self.racine, appel("Read", file_path="README.md"))
        self.assertEqual(code, 0)


class OutilDuPO(Base):
    """outils/valider_depot.py : plafond de la maintenance et annulation (D54, constat 18)."""

    def duree_maintenance(self, minutes):
        self.valider_args("maintenance", "-m", str(minutes))
        jeton = self.racine.lire_json(".claude/etat/maintenance_po.json")
        import datetime as dt
        return (dt.datetime.fromisoformat(jeton["expire_utc"]) - dt.datetime.fromisoformat(jeton["cree_utc"]))

    def valider_args(self, *args):
        code, sortie, err = lancer_validation(self.racine, *args)
        self.assertEqual(code, 0, sortie + err)

    def test_plafond_de_la_maintenance(self):
        self.assertEqual(self.duree_maintenance(500), datetime.timedelta(minutes=120))
        self.assertEqual(self.duree_maintenance(0), datetime.timedelta(minutes=1))
        self.assertEqual(self.duree_maintenance(30), datetime.timedelta(minutes=30))

    def test_annuler_supprime_les_jetons(self):
        self.valider("commit")
        self.valider_args("maintenance")
        self.valider_args("annuler")
        self.assertFalse(self.jeton_existe())
        self.assertFalse((self.racine.dossier / ".claude/etat/maintenance_po.json").exists())


class RefusParDefaut(Base):
    def test_entree_invalide(self):
        code, _, _ = lancer_hook(HOOK, self.racine, brut="pas du json")
        self.assertEqual(code, 2)

    def test_jeton_abime(self):
        self.racine.ecrire(JETON, "{ abîmé")
        self.assertEqual(self.code("git commit -m x"), 2)


if __name__ == "__main__":
    unittest.main()
