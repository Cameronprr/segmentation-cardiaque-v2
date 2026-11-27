"""Tests du hook verrou du test (.claude/hooks/verrou_test.py). Mode « auto » dans toutes les entrées."""
import hashlib
import json
import unittest

from tests.rapides.hooks.outillage import RacineTemporaire, appel, lancer_hook

HOOK = "verrou_test"
VERITE_DRIVE = "/content/drive/MyDrive/poc_ct/nnunet_raw/Dataset101_MMWHS/labelsTs/mmwhs_1010.nii.gz"
IMAGE_DRIVE = "/content/drive/MyDrive/poc_ct/nnunet_raw/Dataset101_MMWHS/imagesTs/mmwhs_1010_0000.nii.gz"


class Base(unittest.TestCase):
    def setUp(self):
        self.racine = RacineTemporaire()

    def tearDown(self):
        self.racine.nettoyer()

    def bloque(self, entree, msg=None):
        code, _, err = lancer_hook(HOOK, self.racine, entree)
        self.assertEqual(code, 2, msg or f"aurait dû bloquer : {entree}")
        return err

    def passe(self, entree, msg=None):
        code, _, err = lancer_hook(HOOK, self.racine, entree)
        self.assertEqual(code, 0, (msg or f"aurait dû passer : {entree}") + "\n" + err)


class AccesBloques(Base):
    def test_read_chemin_drive(self):
        self.bloque(appel("Read", file_path=VERITE_DRIVE))

    def test_read_chemin_windows_majuscules(self):
        self.bloque(appel("Read", file_path=r"C:\donnees\Dataset101\LABELSTS\cas.nii.gz"))

    def test_grep_dans_le_dossier(self):
        self.bloque(appel("Grep", pattern="x", path="/donnees/labelsTs"))

    def test_grep_par_filtre(self):
        self.bloque(appel("Grep", pattern="x", path="/donnees", glob="**/labelsTs/*"))

    def test_glob(self):
        self.bloque(appel("Glob", pattern="**/labelsTs/*.nii.gz"))

    def test_bash_cat(self):
        self.bloque(appel("Bash", command=f"cat {VERITE_DRIVE} | head"))

    def test_bash_script_python(self):
        self.bloque(appel("Bash", command=f"python scripts/evaluer.py --verite {VERITE_DRIVE}"))

    def test_bash_motif_decoupe(self):
        self.bloque(appel("Bash", command='ls /donnees/"label""sTs"/'))

    def test_powershell(self):
        self.bloque(appel("PowerShell", command=r"Get-Content C:\donnees\labelsTs\cas.nii.gz"))

    def test_code_envoye_a_colab(self):
        code = f"import nibabel as nib\nv = nib.load('{VERITE_DRIVE}')"
        self.bloque(appel("mcp__colab__execute_code", code=code))

    def test_code_colab_motif_reconstruit(self):
        self.bloque(appel("mcp__colab__execute_code", code="d = 'label' + 'sTs'"))

    def test_autres_noms_de_dossier(self):
        self.bloque(appel("Read", file_path="/donnees/imagechd/verites_test/chd_001.nii.gz"))

    def test_message_explique_et_interdit_le_contournement(self):
        err = self.bloque(appel("Read", file_path=VERITE_DRIVE))
        self.assertIn("sous clé", err)
        self.assertIn("contourner", err)

    def test_refus_journalise_en_utc_et_paris(self):
        self.bloque(appel("Read", file_path=VERITE_DRIVE))
        ligne = self.racine.journal()[-1]
        self.assertEqual((ligne["hook"], ligne["decision"], ligne["outil"]), (HOOK, "refus", "Read"))
        self.assertTrue(ligne["utc"].endswith("+00:00"))
        self.assertRegex(ligne["paris"], r"\+0[12]:00$")


class Monitor(Base):  # D54, constat 11 : Monitor lance une commande de terminal
    def test_monitor_bloque(self):
        self.bloque(appel("Monitor", command=f"tail -f {VERITE_DRIVE}", description="x", timeout_ms=1000))

    def test_monitor_ordinaire(self):
        self.passe(appel("Monitor", command="tail -f journal.log", description="x", timeout_ms=1000))


class AccesLegitimes(Base):
    def test_images_de_test(self):  # lire les images du test n'est pas lire la vérité (phase B en V1)
        self.passe(appel("Read", file_path=IMAGE_DRIVE))

    def test_document(self):
        self.passe(appel("Read", file_path="docs/pilotage/plan_phase0.md"))

    def test_chercher_le_mot_dans_le_code(self):  # le motif de recherche n'est pas un chemin lu
        self.passe(appel("Grep", pattern="labelsTs", path="scripts"))

    def test_bash_ordinaire(self):
        self.passe(appel("Bash", command="git status && python -m unittest discover -s tests/rapides -t ."))

    def test_colab_entrainement(self):
        self.passe(appel("mcp__colab__execute_code", code="!nnUNetv2_train 101 3d_fullres 0"))

    def test_ecriture_de_code_non_concernee(self):  # écrire un script qui citera labelsTs n'est pas lire
        self.passe(appel("Write", file_path="scripts/evaluer.py", content="VERITE = 'labelsTs'"))


class IdentifiantsDeTest(Base):
    def setUp(self):
        super().setUp()
        conf = self.racine.lire_json("config/verrou_test.json")
        conf["identifiants_test"] = ["chd_0042"]
        self.racine.ecrire("config/verrou_test.json", json.dumps(conf))

    def test_identifiant_bloque(self):
        self.bloque(appel("Bash", command="python scripts/figure.py --cas CHD_0042"))

    def test_identifiant_voisin_passe(self):
        self.passe(appel("Bash", command="python scripts/figure.py --cas chd_00421"))


class Registre(Base):
    SCRIPT = "scripts/40_evaluer_test.py"

    def signer(self, **modifs):
        protocole = self.racine.ecrire("docs/protocole_test.md", "# Protocole figé\n")
        registre = {"signe_par": "PO", "protocole": "docs/protocole_test.md",
                    "sha256_protocole": hashlib.sha256(protocole.read_bytes()).hexdigest(),
                    "script_autorise": self.SCRIPT}
        registre.update(modifs)
        self.racine.ecrire("registre/ouverture_test.json", json.dumps(registre))

    def test_registre_valide_script_autorise(self):
        self.signer()
        self.passe(appel("Bash", command=f"python {self.SCRIPT} --verite {VERITE_DRIVE}"))

    def test_registre_valide_autre_script(self):
        self.signer()
        self.bloque(appel("Bash", command=f"python scripts/autre.py --verite {VERITE_DRIVE}"))

    def test_registre_valide_lecture_directe_toujours_bloquee(self):
        self.signer()
        self.bloque(appel("Read", file_path=VERITE_DRIVE))

    def test_protocole_modifie_apres_signature(self):
        self.signer()
        self.racine.ecrire("docs/protocole_test.md", "# Protocole retouché\n")
        self.bloque(appel("Bash", command=f"python {self.SCRIPT} --verite {VERITE_DRIVE}"))

    def test_registre_non_signe_par_le_po(self):
        self.signer(signe_par="Claude")
        self.bloque(appel("Bash", command=f"python {self.SCRIPT} --verite {VERITE_DRIVE}"))


class RefusParDefaut(Base):
    def test_configuration_corrompue(self):
        self.racine.ecrire("config/verrou_test.json", "{ pas du json")
        self.bloque(appel("Read", file_path="docs/plan.md"), "configuration illisible : doit bloquer")

    def test_entree_vide(self):
        code, _, _ = lancer_hook(HOOK, self.racine, brut="")
        self.assertEqual(code, 2)

    def test_entree_invalide(self):
        code, _, _ = lancer_hook(HOOK, self.racine, brut="[1, 2]")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
