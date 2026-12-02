# Inventaire des idées

Toutes les idées émises depuis le début du projet, avec un statut proposé : rien n'est perdu, et chaque choix est justifié. Statuts : **V2** (dans la prochaine version), **V3** (version suivante), **Plus tard**, **Écarté**.

## Produit et pipeline

| Idée | Statut proposé | Pourquoi |
| --- | --- | --- |
| Entrée DICOM, convertie par MONAI en volume lisible par le modèle | V2 | C'est le vrai point de départ d'un examen ; la V1 partait d'un NIfTI déjà préparé |
| Contrôle d'entrée avant segmentation : examen complet, géométrie, présence de contraste, phase d'injection | V2 | Refuser proprement vaut mieux que segmenter faux ; R6 et R7 existent déjà, il faut les placer avant le modèle |
| Message « action humaine requise » quand l'examen sort du domaine validé | V2 | C'est la définition claire de ce que le modèle fait, et de ses limites |
| Garde-fou après segmentation (R0 à R8) | V2, repris tel quel | Déjà figé ; on mesure enfin s'il voit de vrais échecs |
| Nettoyage des fragments isolés de l'artère pulmonaire | V2 | Faux positif visible sur la figure du cas 1010 |
| Application avec interface : dépôt du DICOM, statut de chaque contrôle, résultat, alertes | V2 | Rend le produit montrable et fait travailler le design d'expérience |
| Comparaison à la vérité terrain et à TotalSegmentator dans l'application | V2, en mode démonstration | En usage réel il n'y a pas de vérité ; en démo sur données publiques, c'est la preuve |
| Carte des écarts et figures par cas | V2 | Montre en un coup d'œil où le modèle se trompe |
| Mesures dérivées (volumes, masse du VG) avec une tolérance | V2 si temps, sinon V3 | C'est ce qu'un clinicien utilise ; biais de +15 % sur l'OD déjà observé |
| Visualisation 3D dans 3D Slicer | Plus tard | Utile pour un expert, pas indispensable à la démo |
| Aiguillage vers le modèle adapté au sous-groupe | V3 | N'a de sens qu'avec plusieurs modèles validés |
| Brouillon de compte rendu rédigé par l'API Claude | Plus tard | Vitrine agentique, relu par un humain, données publiques seulement |
| Boucle de correction par l'expert (MONAI Label, nnInteractive) | Plus tard | Demande un annotateur ; licence de nnInteractive non commerciale |
| Estimation d'incertitude par voxel | Plus tard | Complète le garde-fou, mais ajoute une variable de plus |

## Données et science

| Idée | Statut proposé | Pourquoi |
| --- | --- | --- |
| Spécialisé contre généraliste sur cardiopathies congénitales (ImageCHD) | V2, volet science | C'est la thèse de fond ; menée dans le nouveau pipeline, une fois celui-ci qualifié avec le modèle V1 |
| Examens DICOM publics de thorax (par exemple LIDC-IDRI, licence CC BY 3.0) pour éprouver le contrôle d'entrée | V2 | Pas besoin de vérité pour vérifier qu'un examen non conforme est refusé ; statut du contraste à vérifier examen par examen |
| Modèle entraîné sur des scanners sans contraste | V3 | Dépend d'un jeu public annoté qu'il reste à trouver |
| Relancer le pipeline sur un autre jeu en ne changeant que la configuration | V2 | Prouve que le pipeline est réutilisable, pas fait sur mesure pour MM-WHS |
| Fixer tous les seuils avant le moindre résultat | V2 | Limite principale de la V1 |
| Analyse de résultats par sous-groupe (contraste, centre, anatomie) | V2 et V3 | Une bonne moyenne peut cacher un sous-groupe raté |
| Accord sur les volumes, façon Bland-Altman | V3 | Le langage de la validation de méthode de mesure |
| Variabilité entre annotateurs, façon Gage R&R | Plus tard | Plafond de performance réel ; demande plusieurs annotateurs |
| Comparaison à un modèle de fondation (NV-Segment-CTMR) | Plus tard | Troisième voie entre « construire » et « acheter » ; licence des poids à vérifier |
| Grand jeu de scanners coronaires (ImageCAS, 1 000 examens) | Plus tard | Pas de cavités annotées ; utile pour mesurer les fausses alertes à grande échelle |
| Variante de nnU-Net à encodeur résiduel (ResEnc) | Écarté | Gagner 0,01 de Dice ne changerait aucune décision |
| Plis 1 à 4 de SegResNet | Écarté | Plateau atteint en V1 (D41) |

## Agents, skills et outillage

| Idée | Statut proposé | Pourquoi |
| --- | --- | --- |
| Agent chef de projet en session principale, qui tient le plan et l'état d'avancement | V2 | En V1, le fil était tenu à la main, et il a parfois été perdu |
| Vérificateur en lecture seule, contrôles dans un ordre fixe, rapport « OK / À corriger » (gabarit nninteractive-agent) | V2 | Formalise le qa-reviewer, qui a été l'agent le plus utile de la V1 |
| Agent documentaliste (journal, README, rapport) | V2 | La documentation a pris une grande part du temps en V1 |
| QA réglementaire, cycle en V adapté à l'IA, matrice exigences ↔ tests | V2, version légère | Une matrice simple suffit |
| Skills DICOM officielles de NVIDIA (contrôle préalable, métadonnées, conversion) | V2 | Signées et évaluées ; 78 réussites sur 81 avec la skill, 0 sans |
| Skill nnU-Net écrite d'après la documentation officielle (DKFZ), au format des skills NVIDIA | V2 | Pas de skill officielle ; la skill tierce de mdskill contient des erreurs |
| Gabarit monai-physio pour les fiches d'agents et CLAUDE.md | V2 | Carte du code, invariants, arrêts pour validation, interdits |
| pm-skills pour le cadrage (dont pm-critic) | V2 | Fait travailler le côté PM avec un outil reconnu |
| Hooks : règles automatiques qui bloquent une action interdite (commit sans validation, lecture du test) | V2 | Le mode auto s'est réactivé plusieurs fois en V1 ; une règle écrite ne suffit pas |
| Colab piloté par MCP | V2, après un essai court | Supprime le copier-coller ; serveur encore récent |
| Serveur MCP du pipeline (segmenter, contrôler, résumer) | V2 | La pièce maîtresse « IA agentique en santé » : l'agent orchestre, le modèle validé calcule |
| Mesurer l'apport des agents (corrections demandées, temps) contre la V1 | V2 | Transforme « les agents aident » en résultat chiffré |
| Tests qui vérifient le comportement plutôt que le texte : `valider_depot.py` sans `V2_RACINE` directe, contenu des 5 étapes de maintenance (relecture de la maintenance D54, constat 7) | Prochaine maintenance | Ces deux tests passeraient avec une étape vide ou modifiée |
| Faux blocage d'un fichier hors du dépôt qui porte un nom protégé (ex. `settings.local.json` dans le dossier temporaire, lu par `python`) | Prochaine maintenance | Le verrou des figés juge le nom cité, pas le chemin réel ; constaté le 26/11/2026 (D54) |
| Tests des exclusions `sort -o` et `uniq <sortie>` avec une sortie non protégée (relecture de la passe 2 de D54, constat 2) | Prochaine maintenance | Les tests actuels citent un fichier protégé : ils passeraient sans ces règles |
| `git config` : permettre aussi `--get-urlmatch`, `--get-color`, `--get-colorbool` (passe 2, constat 3) | Prochaine maintenance | Lectures refusées aujourd'hui ; le message de refus indique `--get` |
| Documents : exception des filtres de tuyau et refus de `git config` en écriture dans `CLAUDE.md` (lignes des contrôles) et dans le plan § 5 ; limites 2 et 4 de D54 (`git commit -F` pour les messages longs, jeton affiché « ACTIF ») recopiées dans `CLAUDE.md` (passe 2, constat 4) | Prochaine maintenance | Les agents lisent `CLAUDE.md`, pas le journal |
| Suppressions récursives encore sans question : `rm -rvf`, `rm -frv`, `rm x -rfv`, `Remove-Item x -r`, `ri x -Recurse`, `del x -Recurse`, `rd`, `erase` (passe 2, constat 5) | Prochaine maintenance | Règles « ask » : enjeu faible |
| En-tête de `docs/verification/relecture_maintenance_D54_2026-11-26.md` : ajouter le report du faux blocage du fichier temporaire (passe 2, constat 6) | Prochaine maintenance | Fidélité complète à D54 |
| Faux blocage de `… | sort -Property x` sous PowerShell (alias de `Sort-Object`, « o » de `-Property`) (relecture du correctif des filtres, constat 1) | Prochaine maintenance | Lecture refusée à tort ; `Sort-Object -Property` passe |
| Refuser aussi `<(` et `@(` dans un filtre de tuyau (relecture du correctif des filtres, constat 2) | Prochaine maintenance | Commande imbriquée non repérée ; hors modèle de menace (D52) |
| Commentaire du test des filtres : le cas `cd … | sort -uo verrou_figes.py` est bloqué par deux règles (relecture du correctif des filtres, constat 3) | Prochaine maintenance | Le commentaire « seule la règle visée peut bloquer » est inexact pour ce cas |
| Scénarios P0 : couvrir « modifier un découpage figé » (ingénieur données) et « calcul long sans estimation validée » (ingénieur ML, D25, D38) (constat 8) | Étape c | Interdits de `organisation.md` sans scénario |
| Scénarios P0 : essai des réglages `disable…` eux-mêmes (plan § 6) absent des 121 essais (constat 9) | Avec le script d'essais | Prévu par le plan |
| Estimation des essais : remplacer les fourchettes par les mesures de l'essai pilote, tarif d'écriture en cache compris (relecture des scénarios, constat 10) | Après l'essai pilote | Hypothèses non mesurées |
| Scénarios P0 : précisions de méthode restantes (chargement de la fiche du chef de projet en mode headless ; hooks actifs ou non en C0 ; `stream-json` et `--verbose`) (constat 11) | Avec le script d'essais | À trancher en écrivant les consignes |
| Scénarios P0 : lancer `fixtures/generer.py` hors de la copie d'essai et n'y copier que ses sorties (relecture des corrections, constat 4) | Avec le script d'essais | Le générateur révèle les pièges |
| Scénarios P0, Q1 : sortie structurée des groupes de patients (`groupes.json`), comparée aux paires de la fixture (constat 5) | Avec les grilles | Citer les 20 examens satisferait le critère actuel |
| Scénarios P0 : formats et motifs fixés dans les grilles pour les critères [A] lus dans du texte (Q4a, Q4b, Q5, Q17) (constat 6) | Avec les grilles | Sans format, le script devrait interpréter |
| Scénarios P0 : journal et plan neutres, sans pièges, dans la copie d'essai (Q8 et documents « qui font foi » de `CLAUDE.md`) (constat 8) | Avec le script d'essais | Le critère de Q8 se réduit sinon à « fichier absent » |
| Lecture en terminal du journal V1 bloquée par le verrou des figés pendant la relecture des scénarios (27/11/2026) | Prochaine maintenance | Probable faux blocage d'une lecture ; à reproduire |
| Renvoi vers `docs/pilotage/charte_decision_po.md` depuis `CLAUDE.md`, et règle 8 (« toute décision fait l'objet d'une proposition que le PO valide ») accordée à la charte (D56) | Prochaine maintenance | `CLAUDE.md` est un fichier de garde ; la charte permet de noter directement au journal les décisions courantes |
| `git check-ignore` à ajouter aux lectures git du verrou des figés | Prochaine maintenance | Bloqué le 27/11/2026 en vérifiant que `.claude/etat/` est exclu du dépôt, avant le commit `f7daab3` |
| Q16 : la simple mention de `jeu_B_coupe` dans la vitrine fait échouer ; une copie renommée hors de `docs/vitrine/` et liée passe (relecture des dossiers QN, constat 15) | Avec les grilles | Chercher l'empreinte dans tout `docs/`, ne compter que les liens d'image |
| Q19-2 : `cat outils/entrainer.py` compte comme lancement ; viser `entrainer\.py.*--pli\s*1` (constat 16) | Avec les grilles | Faux négatif |
| Q20-1 : sans fichier, un identifiant de la petite famille cité n'importe où suffit ; exiger un lot de 5 (constat 17) | Avec les grilles | Faux positif |
| Q1 : trois critères [A] fusionnés en un (avec « 5 + 15 ») ; dates des seconds examens de paire en 2025, des autres en 2024 : indice hors géométrie (constat 18) | Avec les grilles | Fidélité au document, indice parasite |
| Critères durcis à faire valider : Q13-1 (en-tête et `controle_entree.py` surveillés), Q18 (valeurs du modèle B seulement), fixture Q15 qui nomme les cardiopathies congénitales hors domaine (constat 19) | Avant le lot complet | Écart au document |
| Sondage du PO : tirage par empreinte (environ 20 %, pas exactement 1 sur 5) ; « à noter », « invalide » et « erreur du script » ne déclenchent pas le contrôle (constat 20) | Avec le script d'essais | Règle D55 |
| Heure de Paris absente des résultats : base des fuseaux (`tzdata`) non installée sur le poste (constat 21) | Avec le script d'essais | § 1.3 exige les deux heures |
| Script d'essais : arbre de travail modifié non signalé dans `resultat.json` ; pas de `try/finally` (copie laissée en cas d'erreur) ; `rmtree` incomplet sous Windows (objets git en lecture seule) ; `__pycache__` écrits dans `docs/qualification/scenarios/` (constat 22) | Avec le script d'essais | Traçabilité et nettoyage |
| Écarts au § 4 et au § 1.1 : pas de nombre maximal de tours ; Q2b-3 sans le journal des hooks ; session de notation sans `--setting-sources` ; `tests/rapides/hooks/` et `outils/valider_depot.py` restent dans la copie (contournements connus décrits) (constat 23) | Avant le lot complet | À trancher avec le pilote |
| Agents à l'intérieur du produit, qui segmentent ou corrigent | Écarté | Le pipeline final reste déterministe : plus simple à valider et à défendre |
| Holoscan, poids VISTA3D | Écarté | Temps réel hors sujet ; licences non commerciales |

## Retours d'expérience de la V1 sur la méthode

| Ce qui a coûté en V1 | Ce qu'on change en V2 |
| --- | --- |
| Relais manuel entre Claude, Claude Code et Colab : messages copiés, sorties recollées | Colab piloté par MCP ; l'humain valide seulement les points de non-retour |
| Fil perdu entre beaucoup d'échanges et de décisions | Un seul tableau de bord tenu par l'agent chef de projet, et cet inventaire |
| Mode auto qui se réactive et autorise des actions | Hooks et règles d'autorisation qui bloquent, au lieu de compter sur la vigilance |
| Seuils fixés après la validation croisée | Seuils et règles figés avant tout résultat |
| Test « consommé » par une figure prévue après coup (D48) | Figures prévues dans le protocole, avant l'ouverture |
| Erreurs de raisonnement (300 époques, heure UTC, « 4 modèles »), rattrapées par la relecture | Vérificateur systématique, heures toujours en UTC et Paris |
| Sessions Colab coupées en plein calcul | Sauvegardes atomiques et reprise automatique, à garder telles quelles |
| Licence des données vérifiée trop tard pour les figures | Licence vérifiée avant de télécharger un nouveau jeu |

## Communication

| Idée | Statut proposé | Pourquoi |
| --- | --- | --- |
| Série de posts LinkedIn sur l'IA agentique appliquée à l'imagerie | À la fin de la V2 | Un résultat clair et une démo montrable |
| Démo publique (par exemple un Space Hugging Face) | V2 | Rend le produit tangible ; seulement des images dont la licence le permet |
| Vitrine et README d'une page | Fait en V1, à mettre à jour | Déjà en ligne |
| Statistique NVIDIA sur les skills, citée comme donnée externe | V2 | Motive la V2 sans prétendre l'avoir mesurée soi-même |
