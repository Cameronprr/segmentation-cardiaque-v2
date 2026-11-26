# Cadrage V2 : un produit de bout en bout, contrôlé, et la réponse à construire ou acheter

2026-11-24 · @Cameron

La V1 a montré qu'on savait construire et valider une IA de segmentation. La V2 en fait un produit : d'un scanner DICOM à un résultat contrôlé, avec des limites affichées, construit par une équipe d'agents mieux outillée. Sur ce même pipeline, elle tranche la question scientifique : un modèle spécialisé bat-il un généraliste ?

**Trois buts, dans cet ordre :** développer des compétences de PM en IA agentique appliquée à l'imagerie ; disposer d'une vitrine qui argumente pour lancer ce type de projet ; obtenir un produit utilisable et contrôlé, qui lève le goulot d'étranglement de la segmentation dans ses limites. « Utilisable » s'entend pour la recherche et la démonstration, sur données publiques : un usage clinique demanderait un marquage CE.

**Une seule nouveauté à la fois, dans la V2 :** le pipeline est d'abord construit et qualifié avec le modèle V1, qui doit redonner exactement les résultats de la V1. Ensuite seulement, les nouvelles données et le nouveau modèle y sont branchés.

## Problème et ce que la V1 a appris

La segmentation est un goulot d'étranglement de l'analyse d'imagerie cardiaque. Une IA peut le lever, à condition de savoir quand elle se trompe.

La V1 (MM-WHS, 20 scanners d'adultes) a appris quatre choses :

- **Le modèle maison atteint le niveau du marché**, sans le dépasser : TotalSegmentator fait jeu égal sur les structures qu'il couvre.
- **Ce match nul s'explique par le terrain.** Des cœurs d'adultes plutôt standards sont la zone de confort d'un modèle généraliste.
- **Le garde-fou n'a pas été éprouvé.** Le test ne contenait aucun vrai échec du pipeline principal.
- **Les 5 patients de test sont consommés.** Ils ne peuvent plus servir d'examen « jamais vu » : la V2 a besoin de nouvelles données.

**Hypothèse centrale de la V2 :** sur des cœurs à l'anatomie inhabituelle, un modèle entraîné sur ce type de cœurs fait nettement mieux qu'un modèle généraliste, et un modèle qui ne les a jamais vus échoue d'une façon que le garde-fou détecte.

## Le produit V2 : de bout en bout

Le produit ne cherche pas à tout segmenter : il segmente ce qu'il sait faire, et rend la main dès qu'un examen sort de ses limites.

Parcours d'un examen (schéma du document en ligne, retranscrit) :

1. Dépôt du scanner DICOM : l'application confirme la réception.
2. Conversion en volume (MONAI) : série, orientation, espacement vérifiés.
3. Contrôle d'entrée : contraste, phase, champ de vue conformes ?
   - Non conforme → **Action humaine requise** : pas de segmentation, la raison est affichée à l'utilisateur.
4. Segmentation : nnU-Net ; TotalSegmentator en mode démo.
5. Garde-fou R0 à R8 : le contour est-il plausible ?
   - Alerte → **Action humaine requise** : contour livré, marqué « à vérifier », règle en cause indiquée.
6. Résultat dans l'application : contours, volumes, alertes, comparaison.

Deux portes ramènent à l'humain : avant la segmentation (examen non conforme) et après (contour suspect). En mode démonstration, sur données publiques, l'application affiche aussi la vérité terrain et TotalSegmentator à côté du résultat ; en usage réel, il n'y a pas de vérité.

**Les limites affichées dès la V2** : scanner cardiaque injecté, phase artérielle habituelle, cœur d'adulte à l'anatomie proche de MM-WHS. Tout le reste est hors domaine tant qu'un modèle n'a pas été validé dessus.

**Les briques du pipeline, et qui en répond**

| Étape | Ce qu'elle fait techniquement | Ce qu'elle produit | Auteur | Contrôle |
| --- | --- | --- | --- | --- |
| 1. Réception | Lit le dossier DICOM, choisit la série scanner, signale les données personnelles dans les en-têtes | Fiche de réception | Ingénieur données | Skills NVIDIA de contrôle préalable et de métadonnées |
| 2. Conversion | Convertit la série en volume en unités Hounsfield, orientation standard (MONAI) | Volume NIfTI + empreinte | Ingénieur données | Aller-retour DICOM ↔ NIfTI sans perte |
| 3. Contrôle d'entrée | Vérifie modalité, série complète, champ couvrant le cœur, présence de contraste | « Conforme » ou « action humaine requise » + raison | Ingénieur plateforme | Seuils figés avant l'essai ; essai sur LIDC-IDRI |
| 4. Segmentation | Ensemble nnU-Net (5 modèles) + post-traitement ; TotalSegmentator en mode démo | Masques des 7 structures | Ingénieur ML | Qualification : égal à la V1 sur MM-WHS |
| 5. Garde-fou | Règles R0 à R8 de la V1, sans retouche | Alertes avec la règle en cause | Ingénieur plateforme | Seuils figés (empreinte V1) |
| 6. Traçabilité | Écrit versions, empreintes, contrôles passés, date | Fiche de traçabilité par examen | Ingénieur plateforme | Relue par le vérificateur |
| 7. Restitution | Application : statut de chaque étape, contours, volumes, alertes ; serveur MCP pour les agents | Écrans et outils MCP | Ingénieur plateforme | Parcours testé sur 3 cas types |

**Point de conception à trancher en phase 3 :** détecter le contraste *avant* la segmentation. L'en-tête DICOM le signale parfois, mais pas toujours. L'alternative est de mesurer la densité du sang dans l'aorte après une localisation rapide. R7 le fait aujourd'hui, mais après la segmentation.

## Objectifs et hors périmètre

| N° | Volet | Objectif | Comment on saura que c'est atteint |
| --- | --- | --- | --- |
| O1 | Produit | Un pipeline de bout en bout : DICOM en entrée, résultat contrôlé en sortie | Avec le modèle V1, il redonne exactement les prédictions de la V1 ; un examen non conforme est refusé avec un message clair |
| O2 | Produit | Des limites affichées : tout examen hors du domaine validé revient à un humain | Examens sans contraste ou incomplets refusés, mesuré sur des DICOM publics |
| O3 | Produit | Une application qui montre chaque étape, le résultat et les alertes | Parcours complet testé sur des cas conformes et non conformes |
| O4 | Science | Trancher « spécialisé contre généraliste » sur des cœurs à l'anatomie inhabituelle | Conclusion selon une règle fixée avant l'essai, sur au moins 20 patients jamais vus : vérité, TotalSegmentator, nnU-Net spécialisé |
| O5 | Science | Prouver que le garde-fou attrape de vrais échecs | Modèle V1 appliqué aux nouvelles données ; échecs graves signalés et fausses alertes mesurés |
| O6 | Agents | Une équipe d'agents mieux outillée, connectée par MCP | Chef de projet, vérificateur, skills, hooks, Colab piloté ; corrections et temps comparés à la V1 |

**Hors périmètre de la V2**

- **Tout usage clinique.** La V2 reste une recherche sur données publiques.
- **Battre l'état de l'art.** Le but est de tester une hypothèse produit, pas de gagner un classement.
- **De nouvelles architectures de modèle.** nnU-Net reste le modèle maison ; changer de modèle brouillerait la comparaison.
- **L'IRM.** Le scanner seul, pour garder une seule variable nouvelle : l'anatomie.
- **Toute donnée non publique.** Rien d'un employeur ni d'un hôpital dans le projet.

## Données

Le jeu principal envisagé est **ImageCHD** : 110 scanners de cardiopathies congénitales (16 types), annotés sur les mêmes 7 structures que MM-WHS ([Xu et al.](https://ar5iv.labs.arxiv.org/html/2101.10799)). Une étude récente montre que les modèles entraînés ailleurs s'y effondrent : nnU-Net passe de 0,77 à 0,51 de Dice ([Vijesh et al. 2026](https://arxiv.org/pdf/2609.17068)). C'est le terrain qu'il faut pour départager spécialisé et généraliste.

| Jeu | À quoi il sert | Phase | Format, licence | Ce qui reste à vérifier |
| --- | --- | --- | --- | --- |
| MM-WHS, 20 scanners d'adultes | Qualifier le nouveau pipeline : avec le modèle V1, il doit redonner exactement les prédictions de la V1 | 2 | NIfTI ; accord d'utilisation signé | Rien : déjà en place. Ses 5 cas de test ne servent plus à conclure |
| DICOM générés à partir de MM-WHS | Tester la conversion : DICOM puis volume doit redonner le volume d'origine, à l'identique | 3 | Fabriqués par nous, jamais publiés | Outil de génération à choisir |
| LIDC-IDRI, scanners de thorax | Éprouver le contrôle d'entrée : examens sans contraste ou hors champ refusés ; pas besoin de vérité | 3 | DICOM ; CC BY 3.0 ([fiche TCIA](https://wiki.cancerimagingarchive.net/x/rgAe)) | Statut du contraste examen par examen ; échantillon de 20 à 30 examens |
| ImageCHD, 110 scanners de cardiopathies congénitales | Entraîner le modèle spécialisé (environ 90) ; tester les modèles (au moins 20, équilibrés par type) | 5 | 7 structures comme MM-WHS ([Xu et al.](https://ar5iv.labs.arxiv.org/html/2101.10799)) | Licence, format, âge des patients, conventions d'annotation |
| TotalSegmentator (modèle) | Référence généraliste, appliquée telle quelle | 2 à 5 | Licence via variable sécurisée (D21) | Absence d'ImageCHD dans ses données d'entraînement |

**Point à vérifier avant tout calcul :** si TotalSegmentator a vu ImageCHD pendant son entraînement, la comparaison serait faussée en sa faveur. Il faudra aussi relever l'âge des patients : des cœurs d'enfants changent à la fois l'anatomie et la taille, deux variables à ne pas confondre.

## Utilisateurs et histoires utilisateur

Trois profils, par ordre de priorité. Aucun n'a encore été interrogé : ces histoires sont des hypothèses à confronter à de vrais utilisateurs.

**L'expert qui prépare l'analyse** (radiologue, cardiologue imageur, ingénieur d'application)

- En tant qu'expert, je veux un contour automatique des 7 structures en quelques minutes, pour ne corriger qu'à la marge.
- En tant qu'expert, je veux être averti quand le scanner sort du domaine validé (sans contraste, anatomie inhabituelle), pour ne pas faire confiance à un contour faux.
- En tant qu'expert, je veux un refus clair si la série DICOM est incomplète ou mal choisie, plutôt qu'un résultat dégradé.

**Le décideur produit**

- En tant que décideur, je veux savoir si entraîner un modèle sur un type de patients précis vaut l'investissement, pour choisir entre construire et acheter.

**Le responsable qualité**

- En tant que responsable qualité, je veux que chaque résultat porte la version du modèle et la liste des contrôles passés, pour tracer chaque décision.

## Exigences

Les P0 suffisent à répondre aux objectifs O1 et O2. Tout le reste peut glisser sans casser la V2.

| N° | Exigence | Critère d'acceptation | Priorité |
| --- | --- | --- | --- |
| E1 | Découper ImageCHD par patient, avec un test d'au moins 20 patients, équilibré par type de cardiopathie | Aucun patient à la fois en entraînement et en test ; empreinte du découpage au journal avant tout entraînement | P0 |
| E2 | Figer le protocole et la règle de comparaison avant l'entraînement | Protocole scellé ; règle proposée : le spécialisé gagne si son Dice médian dépasse de plus de 0,02 celui du généraliste et s'il est meilleur sur au moins 70 % des patients | P0 |
| E3 | Comparer trois modèles sur le même test : TotalSegmentator tel quel, le modèle V1 tel quel, un nnU-Net entraîné sur ImageCHD | Mêmes cas, mêmes métriques, même protocole pour les trois | P0 |
| E4 | Appliquer le garde-fou V1 sans le retoucher | Seuils inchangés (empreinte V1) ; part des échecs graves signalés et fausses alertes mesurées | P0 |
| E5 | Ouvrir le test une seule fois | Registre d'ouverture ; écarts déclarés avant l'ouverture | P0 |
| E6 | Accepter une série DICOM en entrée, avec contrôle d'entrée | Même contour qu'à partir du NIfTI équivalent ; refus clair si la série est incomplète ou sans contraste | P1 |
| E7 | Supprimer les petits fragments isolés de l'artère pulmonaire | Règle de nettoyage choisie sur l'entraînement, jamais sur le test | P1 |
| E8 | Ajouter un agent chef de projet et des skills dédiées (nnU-Net, DICOM) | Corrections demandées par la relecture comptées et comparées à la V1 | P1 |
| E9 | Figures par cas avec carte des écarts | Produites seulement si la licence des données l'autorise | P1 |
| E10 | Aiguillage à l'entrée vers le modèle validé pour le sous-groupe | À cadrer après O1 : il n'a de sens que si un modèle spécialisé gagne | P2 |
| E11 | Mesures cliniques (volumes, masse du VG) contre une tolérance | Tolérance définie avec un expert avant la mesure | P2 |
| E12 | Recalibrer le garde-fou sur les nouvelles données | Seulement après la mesure de E4, et sur l'entraînement | P2 |

**Exigences du volet produit**

| N° | Exigence | Critère d'acceptation | Priorité |
| --- | --- | --- | --- |
| P1 | Lire une série DICOM et la convertir avec MONAI | Orientation et espacement conservés ; série incomplète refusée avec un message clair | P0 |
| P2 | Qualifier le nouveau pipeline avec le modèle V1 | Prédictions identiques à celles de la V1 sur les 20 cas MM-WHS (empreintes ou écart nul) | P0 |
| P3 | Contrôle d'entrée avant segmentation : contraste, phase, champ de vue | Seuils figés avant l'essai ; sur des DICOM publics sans contraste, 100 % des examens refusés | P0 |
| P4 | Garde-fou R0 à R8 appliqué à chaque résultat | Règle en cause affichée avec chaque alerte | P0 |
| P5 | Chaque résultat porte sa traçabilité | Version du modèle, empreinte de l'entrée, contrôles passés, date | P0 |
| P6 | Application : dépôt, statut de chaque étape, résultat, alertes | Parcours testé sur un cas conforme, un cas refusé et un cas en alerte | P1 |
| P7 | Mode démonstration : vue côte à côte avec la vérité et TotalSegmentator, carte des écarts | Seulement sur des données dont la licence permet l'affichage | P1 |
| P8 | Serveur MCP du pipeline (segmenter, contrôler, résumer) | Un agent obtient un résultat et ses alertes sans accès direct aux fichiers | P1 |
| P9 | Relancer le pipeline sur un autre jeu en ne changeant que la configuration | Aucune ligne de code modifiée entre MM-WHS et le nouveau jeu | P1 |

Les exigences E1 à E12 ci-dessus forment le volet science.

## Plan d'expérience

Trois modèles prédisent les mêmes patients de test, et chacun répond à une question différente.

Plan d'expérience (schéma du document en ligne, retranscrit) :

- ImageCHD (110 scanners) : entraînement (environ 90 patients) → **S**, nnU-Net spécialisé entraîné sur ImageCHD.
- Test (20 patients ou plus, ouvert une fois) : prédit par les 3 modèles, **S**, **T** (TotalSegmentator, généraliste, tel quel) et **V1** (modèle MM-WHS, qui n'a jamais vu ces cœurs).
- O1, qui gagne ? S contre T, sur les mêmes patients, règle figée.
- O2, alertes justes ? Échecs de V1 signalés par le garde-fou, fausses alertes comptées.

S contre T répond à « construire ou acheter ». V1, qui n'a jamais vu de cardiopathie congénitale, devrait échouer sur certains cas : c'est là que le garde-fou doit prouver qu'il voit les échecs.

## Volet plateforme : MCP et API

Un second volet, séparé de la question scientifique, outille le projet avec les briques de l'IA agentique. Principe tenu depuis la V1 : **les agents orchestrent, le modèle validé calcule, l'humain décide aux points de non-retour.**

| Brique | Ce qu'elle apporte | Garde-fou | Priorité |
| --- | --- | --- | --- |
| Colab piloté par MCP | Claude Code lance et surveille lui-même les calculs, sans copier-coller | Ouverture du test, commits et suppression de runtime restent soumis à validation humaine | P1 |
| Serveur MCP du pipeline | Expose « segmenter un scanner », « contrôler la plausibilité » et « résumer un cas » à n'importe quel agent | Les outils renvoient les alertes du garde-fou avec chaque résultat ; aucun outil ne modifie un modèle | P1 |
| Script sur l'API Claude | Un agent appelle le serveur et rédige un brouillon de compte rendu par cas, alertes en tête | Brouillon seulement, relu par un humain ; données publiques uniquement | P2 |

**Contraintes connues.** Le connecteur MCP de l'API Claude n'accepte que des serveurs distants en HTTPS, en bêta, et n'est pas éligible HIPAA ([documentation](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector)) : acceptable sur données publiques, exclu sur données de patients. Le serveur MCP de Colab est récent ([annonce Google, mars 2026](https://developers.googleblog.com/en/announcing-the-colab-mcp-server-connect-any-ai-agent-to-google-colab/)) ; sa maturité est à tester sur un essai court avant d'en dépendre.

**Hors périmètre :** aucun modèle de langage ne produit ni ne corrige un contour ; il ne fait qu'appeler le pipeline et mettre en forme ses résultats.

## Indicateurs de succès

Les cibles sont des hypothèses, à figer dans le protocole avant l'entraînement.

| Indicateur | Ce qu'il mesure | Cible proposée |
| --- | --- | --- |
| Écart de Dice médian, spécialisé moins généraliste | La réponse à O1 | Conclusion selon la règle E2, quelle qu'elle soit |
| Pire cas de chaque modèle | La robustesse, que la médiane cache | Rapporté par modèle et par type de cardiopathie |
| Échecs graves signalés par le garde-fou | La promesse de sécurité | Au moins 90 % des structures à Dice < 0,50 signalées |
| Fausses alertes | La confiance de l'utilisateur | Mesurées et rapportées ; seuil acceptable à discuter avec un expert |
| Résultats par sous-groupe | Les angles morts | Chaque type de cardiopathie rapporté séparément, même avec peu de cas |
| Corrections demandées par la relecture | L'apport de l'agent chef de projet et des skills | Comparées à la V1, sans cible chiffrée |

**Le résultat le plus utile peut être négatif.** Si le spécialisé ne gagne pas, même sur des cœurs inhabituels, alors acheter un outil généraliste est la bonne décision. La V2 doit pouvoir conclure dans les deux sens.

## Questions ouvertes, risques et phasage

**Questions bloquantes, à régler avant tout calcul**

- [x] **Licence d'ImageCHD.** Le dépôt des auteurs n'a pas de fichier de licence : il demande seulement de citer l'article (MICCAI 2020) et renvoie vers Kaggle. Usage de recherche avec citation : raisonnable. Affichage d'images : non précisé, à demander par e-mail aux auteurs avant toute publication.
- [x] **Format et contenu.** 110 scanners de 512 × 512 × 129 à 357 voxels, voxels de 0,25 × 0,25 × 0,5 mm. Étiquettes numérotées autrement que MM-WHS (1 VG, 2 VD, 3 OG, 4 OD, 5 myocarde, 6 aorte, 7 AP), plus d'autres étiquettes à ignorer : une table de correspondance est nécessaire. Format de fichier à confirmer au téléchargement.
- [x] **Âge des patients : point critique.** De 1 mois à 40 ans, **surtout entre 1 mois et 2 ans**. La V2 compare donc des modèles sur des cœurs de nourrissons malformés : l'anatomie et la taille changent en même temps. La conclusion devra être formulée pour cette population, pas pour « l'anatomie inhabituelle » en général.
- [x] **Conventions d'annotation.** Un seul radiologue par image (équipe de quatre), 1 à 1,5 h par image. L'étendue de l'aorte et de l'AP n'est pas définie dans l'article : à examiner sur 2 cas d'entraînement, comme en V1.
- [ ] **TotalSegmentator a-t-il vu ImageCHD, ou MM-WHS ?** Inconnu. Son README dit seulement que le modèle des cavités est entraîné « sur d'autres petits jeux de données » non nommés. À demander à son auteur ; sinon, à déclarer comme limite, y compris pour la comparaison de la V1.

**Questions non bloquantes**

- [ ] Une source publique de séries DICOM cardiaques pour E6
- [ ] Un expert prêt à donner un avis sur les tolérances et les fausses alertes

**Risques**

| Risque | Effet | Parade |
| --- | --- | --- |
| Licence d'ImageCHD restrictive | Pas de V2 sur ce jeu | Chercher un autre jeu de cœurs pathologiques avant de démarrer |
| TotalSegmentator a déjà vu ImageCHD | Comparaison faussée | Le vérifier d'abord ; sinon, le déclarer comme limite |
| Trop peu de cas par type de cardiopathie | Résultats par sous-groupe peu fiables | Les rapporter quand même, sans conclure |
| Budget de calcul : 5 entraînements d'environ 8 h | Environ 80 unités Colab, à confirmer selon la taille des images | Un essai court d'abord pour mesurer la durée d'une époque, comme en V1 |
| Relâcher la rigueur pour aller plus vite | Résultat non défendable | Garder les règles de la V1 : protocole figé, ouverture unique, journal |

**Phasage**

1. **Outiller l'équipe** : agent chef de projet, vérificateur, skills DICOM et nnU-Net, hooks, essai court du MCP Colab. Pendant ce temps : vérifier les licences et formats des nouveaux jeux.
2. **Construire et qualifier le pipeline avec le modèle V1** : il doit redonner exactement les résultats de la V1 (P2). Rien d'autre ne change.
3. **Ajouter le contrôle d'entrée et le DICOM** : seuils figés, puis essai sur des DICOM publics conformes et non conformes.
4. **Construire l'application et le serveur MCP** du pipeline.
5. **Mener la question scientifique dans ce pipeline** : découpage et protocole figés, entraînement du nnU-Net spécialisé, puis vérité, TotalSegmentator, nnU-Net spécialisé et modèle V1 sur le même test, ouvert une fois.
6. **Rendre compte** : rapport, vitrine, démo, puis publication.

## Sources

- [Xu et al., ImageCHD : jeu de 110 scanners de cardiopathies congénitales](https://ar5iv.labs.arxiv.org/html/2101.10799)
- [Vijesh et al. 2026, évaluation hors distribution de la segmentation des cardiopathies congénitales](https://arxiv.org/pdf/2609.17068)
- [Segmentation des sous-structures cardiaques sur scanners avec et sans contraste (arXiv 2505.10855)](https://arxiv.org/pdf/2505.10855v3)
- [Rapport de validation V1](https://github.com/Cameronprr/poc-segmentation-ct/blob/main/docs/rapport_validation_v1.md)
