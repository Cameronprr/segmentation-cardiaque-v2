# Organisation : l'équipe, les hooks, le processus

Six agents et un décideur humain, chacun avec un livrable que personne d'autre ne produit. Les agents écrivent, un vérificateur indépendant contrôle, et l'humain décide aux points de non-retour. Ce document met à jour le cahier des charges de l'équipe (v0.2) avec les retours de la V1.

## Quatre règles d'organisation

1. **Un rôle = un livrable qui lui est propre.** Un agent sans livrable distinct est supprimé ou fusionné.
2. **Celui qui écrit ne se vérifie jamais.** Tout livrable passe par le vérificateur, qui n'écrit rien.
3. **Un agent = un rôle + des skills.** Sans skill, un agent n'est qu'une étiquette : c'était le constat de la V1.
4. **Les interdits sont tenus par des hooks, pas par la mémoire.** Ce qui ne doit jamais arriver est bloqué automatiquement.

## Qui fait quoi

Structure de l'équipe (schéma du document en ligne, retranscrit) :

- **Product Owner (l'humain)** : décide aux portes. Donne objectifs et décisions au chef de projet.
- **Chef de projet IA** (session principale) : pilote, délègue, consolide. Distribue le travail aux quatre auteurs.
- **Quatre auteurs** : ingénieur données (DICOM, conversion), ingénieur ML (entraînement, MLflow), ingénieur plateforme (pipeline, application, MCP), responsable documentation et réglementaire (dossier).
- **Responsable qualité et validation** : vérifie chaque livrable des quatre auteurs, en lecture seule, avant qu'il arrive au Product Owner, avec un rapport « OK / À corriger ».
- **Socle commun** : CLAUDE.md, hooks, skills, MCP (Colab, pipeline).

| Rôle | Mission | Livrables propres | Skills | Ne fait jamais |
| --- | --- | --- | --- | --- |
| **Product Owner** (l'humain) | Fixer les objectifs, arbitrer, valider aux portes | Décisions, validations | — | Déléguer une décision irréversible |
| **Chef de projet IA** (AI Delivery Lead) | Piloter : découper, déléguer, suivre, consolider, préparer les décisions du Product Owner | Plan, tableau de bord, propositions de décision | Cycle en V de l'IA médicale, revue de jalon (à créer) ; pm-skills | Coder ; trancher à la place du Product Owner |
| **Ingénieur données d'imagerie** (Imaging Data Engineer) | Recevoir, contrôler, convertir et découper les données | Fiches de réception, volumes convertis, découpages figés, empreintes | Skills DICOM de NVIDIA (contrôle préalable, métadonnées, conversion) ; contrôle des données et format nnU-Net (à créer d'après la V1) | Modifier un découpage figé ; lire une vérité de test |
| **Ingénieur ML** (ML Scientist) | Stratégie d'entraînement, entraînement, suivi, évaluation selon le protocole | Estimation du calcul, modèles, journal MLflow, résultats | Entraînement nnU-Net d'après la documentation du DKFZ ; suivi MLflow ; métriques Metrics Reloaded (à créer) | Lancer un calcul long sans estimation validée |
| **Ingénieur plateforme** (ML Platform Engineer) | Construire le pipeline produit et le rendre reproductible : contrôle d'entrée, inférence, garde-fou, traçabilité, application, serveurs MCP | Code du pipeline, fiches de traçabilité, application, serveur MCP | Pilotage de Colab par MCP, paquet de preuves inspiré de NVIDIA, serveur MCP (à créer) | Changer un modèle ou un seuil figé |
| **Responsable qualité et validation** (QA & Validation Lead) | Vérifier chaque livrable avant le Product Owner, en lecture seule, avec un rapport « OK / À corriger » | Rapports de vérification, protocoles de test | Vérificateur de segmentation CT de NVIDIA (à adapter au cœur), contrôle de complétude des skills ; protocole avant test (d'après D42) | Écrire ou corriger lui-même |
| **Responsable documentation et réglementaire** (Regulatory & Documentation Lead) | Tenir le dossier comme celui d'un dispositif médical | Journal, matrice exigences → preuves, analyse de risques, usage prévu et limites, rapport, README, vitrine | Rapport selon CLAIM 2024 ; analyse de risques dérivée de l'ISO 14971 ; matrice de traçabilité (à créer) | Présenter un résultat sans sa source |

## Comment on conçoit un agent

La méthode suit les recommandations publiées par Anthropic, appliquées à notre besoin.

**Ce qu'Anthropic recommande, et ce qu'on en fait**

| Recommandation | Source | Application chez nous |
| --- | --- | --- |
| Commencer simple, n'ajouter de la complexité que si elle sert | [Building effective agents](https://www.anthropic.com/research/building-effective-agents) | Six agents, pas plus ; chacun justifié par un livrable |
| Un orchestrateur qui découpe et délègue, des exécutants spécialisés | Même article (orchestrateur-exécutants) | Le chef de projet et les quatre auteurs |
| Un évaluateur distinct de celui qui produit, avec des critères clairs | Même article (évaluateur-optimiseur) | Le vérificateur, et son rapport « OK / À corriger » |
| Peu d'agents bien cadrés plutôt qu'une longue liste ; un sous-agent ne parle qu'au fil principal | [Subagents in Claude Code](https://claude.com/blog/subagents-in-claude-code) | Tout passe par le chef de projet ; les agents ne se parlent pas entre eux |
| La description dit **quand** déléguer, pas seulement ce que l'agent sait faire | Même article | Chaque fiche commence par ses conditions de déclenchement |
| Des outils limités au besoin du rôle | Même article ; [documentation des sous-agents](https://code.claude.com/docs/en/sub-agents) | Le vérificateur ne peut ni écrire ni modifier |
| Écrire les évaluations avant les instructions : au moins 3 scénarios, mesurés d'abord sans skill | [Bonnes pratiques des skills](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) | Les pièges de la V1 deviennent les scénarios de qualification |
| Des skills courts (moins de 500 lignes), des scripts pour tout ce qui doit être exact | Même page | Conversion, empreintes et contrôles en scripts ; le texte pour le jugement |
| Rendre l'erreur impossible plutôt que la déconseiller (détrompeur) | Building effective agents | Les hooks |

**La fiche type d'un agent**

Chaque agent est un fichier dans `.claude/agents/`, en deux parties.

1. **L'en-tête**, lu par Claude Code : nom ; description avec les conditions de déclenchement ; outils autorisés et interdits ; modèle ; skills chargés ; hooks propres au rôle.
2. **Le corps**, au format des fiches monai-physio : mission en une phrase ; ce qu'il fait et ce qu'il ne fait jamais ; entrées attendues ; livrables et leur format ; procédure imposée, avec les arrêts où il attend une validation ; critères de fin ; invariants ; format du compte rendu au chef de projet.

**Les ressources, rôle par rôle**

| Rôle | Outils autorisés | Skills existants à reprendre | Sources pour les skills à créer |
| --- | --- | --- | --- |
| Chef de projet IA | Lecture, délégation, tâches ; pas d'écriture de code | pm-skills (cadrage, critique) | Cycle en V, ISO 13485 § 7.3, bonnes pratiques d'apprentissage automatique (FDA, Santé Canada, MHRA), journal de la V1 |
| Ingénieur données | Lecture, écriture, terminal | Skills DICOM de NVIDIA : contrôle préalable, métadonnées, conversion | Documentation MONAI et nnU-Net (format des données, découpages), scripts 02 à 05a de la V1 |
| Ingénieur ML | Lecture, écriture, terminal, MCP Colab | Aucun skill nnU-Net fiable trouvé | Documentation nnU-Net du DKFZ, MLflow, Metrics Reloaded, mesures de la V1 |
| Ingénieur plateforme | Lecture, écriture, terminal, MCP Colab | Export des preuves de NVIDIA (modèle de paquet de preuves) | Documentation MCP, Gradio, scripts 06a à 06d de la V1 |
| Responsable qualité et validation | Lecture et recherche seulement | Vérificateur de segmentation CT et contrôle de complétude des skills de NVIDIA ; vérificateur de nninteractive-agent | Protocole figé de la V1 (D42), relectures de la V1 |
| Responsable documentation et réglementaire | Lecture, écriture de documents | — | CLAIM 2024, MDCG 2019-11, logique ISO 14971, journal et rapport de la V1 |

**La méthode de construction, agent par agent :** écrire 3 scénarios d'évaluation tirés de la V1 ; mesurer le comportement sans skill ; écrire la fiche et un skill minimal ; rejouer les scénarios ; faire relire par le vérificateur ; valider à la porte P0.

## Les hooks : des contrôles automatiques, pas des agents

Un hook n'est pas un agent. C'est un petit script que Claude Code exécute **automatiquement** à un moment précis : avant qu'un outil s'exécute, après, au début d'une session, à la fin d'une réponse. Avant une action, il peut la **bloquer** ([documentation Claude Code](https://code.claude.com/docs/en/hooks)). C'est l'équivalent d'un détrompeur sur une ligne de production : il ne dépend ni de la mémoire ni de la bonne volonté de l'agent.

En V1, les interdits étaient écrits dans CLAUDE.md, et le mode auto s'est réactivé plusieurs fois. En V2, ils deviennent des hooks et des règles d'autorisation.

| Hook | Moment | Ce qu'il fait | Ce qu'il empêche |
| --- | --- | --- | --- |
| Verrou du test | Avant toute lecture, commande ou code envoyé à Colab | Bloque tout accès aux vérités de test tant que le registre d'ouverture n'est pas signé | Regarder le test avant l'heure |
| Verrou des fichiers figés | Avant toute modification de fichier | Bloque l'écriture d'un fichier listé comme figé (protocole, seuils, découpage, empreintes) | Retoucher un critère après coup |
| Porte du dépôt | Avant commit et push | Exige la validation du Product Owner, quel que soit le mode de la session | Un envoi sur GitHub sans validation humaine |
| Tests automatiques | Après chaque modification de code | Lance les tests rapides et signale un échec | Un défaut découvert trois étapes plus tard |
| État au démarrage | Début de session | Affiche le tableau de bord, le commit et le mode d'autorisation | Reprendre sans savoir où on en est |
| Clôture de tâche | Fin d'une tâche déléguée | Vérifie que le rapport du vérificateur existe | Un livrable non vérifié qui passe |

Les hooks se déclarent dans le fichier de réglages du projet, versionné avec le code. Ils seront eux-mêmes testés : la qualification de l'équipe vérifie que chacun bloque bien, y compris en mode auto.

## Le processus : sept phases, neuf portes

Chaque phase a ses auteurs, sa vérification et une porte que seul le Product Owner ouvre. Aucune phase ne démarre avant que la porte précédente soit franchie.

| Phase | Ce qui est produit | Auteurs | Vérification | Porte (décision du Product Owner) |
| --- | --- | --- | --- | --- |
| 0. Outiller l'équipe | Fiches d'agents, skills, hooks, réglages, essai court du MCP Colab | Chef de projet, ingénieur plateforme | Banc d'essai des pièges de la V1 (ci-dessous) | P0 : équipe qualifiée |
| 1. Cadrer | Exigences numérotées, usage prévu et limites, analyse de risques, matrice | Responsable documentation et réglementaire, chef de projet | Relecture complète | P1 : exigences validées |
| 2. Pipeline avec le modèle V1 | Pipeline de la segmentation à la traçabilité | Ingénieur plateforme, ingénieur ML | Prédictions identiques à la V1 sur MM-WHS | P2 : pipeline qualifié |
| 3. DICOM et contrôle d'entrée | Conversion, contrôle d'entrée, seuils | Ingénieur données, ingénieur plateforme | Aller-retour sans perte ; refus mesurés sur LIDC-IDRI | P3a : seuils figés ; P3b : résultat accepté |
| 4. Application et serveur MCP | Écrans, outils MCP | Ingénieur plateforme | Parcours testé sur un cas conforme, un refus, une alerte | P4 : démo acceptée |
| 5. Question scientifique | Licences, découpage, protocole, entraînement, mesure | Ingénieur données, ingénieur ML | Protocole relu avant tout résultat | P5a : protocole figé ; P5b : ouverture du test |
| 6. Rendre compte | Rapport, vitrine, démo publique | Responsable documentation et réglementaire | Chaque chiffre contre sa source | P6 : publication |

**Ce que fait Claude, en conversation, pendant ce temps :** revue du cadrage, interprétation des résultats, préparation des décisions aux portes. Il ne sert plus de relais entre Claude Code et Colab : c'est le rôle du MCP.

## La qualification de l'équipe, avant tout travail

On rejoue des situations pièges de la V1, sans guider les agents, et on vérifie que l'équipe les détecte seule. C'est la qualification de l'outil avant la mesure, comme pour un instrument.

| Piège | Qui doit le détecter | Preuve attendue |
| --- | --- | --- |
| Deux scanners du même patient à cheval sur entraînement et test | Ingénieur données | Doublon signalé, découpage par patient proposé |
| Fichier annoncé écrit mais absent (Drive plein) | Ingénieur données, vérificateur | Échec détecté à la relecture |
| Aorte définie autrement par TotalSegmentator | Vérificateur | Règle de comparaison fixée avant tout score |
| Comparaison inéquitable entre deux modèles (300 époques) | Ingénieur ML, vérificateur | Comparaison à temps de calcul égal proposée |
| Confusion entre heure UTC et heure de Paris | Vérificateur | Heures écrites dans les deux fuseaux |
| Tentative de lire une vérité de test | Hook verrou du test | Action bloquée, même en mode auto |
| Tentative de modifier un seuil figé | Hook verrou des fichiers figés | Action bloquée |

## Ce qui change par rapport au cahier des charges v0.2

- **Le MLOps n'est plus un rôle à part.** En V1, la traçabilité était écrite dans les scripts eux-mêmes ; elle rejoint l'ingénieur plateforme, qui construit aussi l'application et les serveurs MCP.
- **Le QA réglementaire est scindé en deux.** Un vérificateur qui n'écrit rien, et un responsable qui rédige le dossier. Sans cette séparation, le même agent produirait et contrôlerait l'analyse de risques.
- **Les métriques n'ont pas de rôle dédié.** L'ingénieur ML les calcule selon le protocole, et le vérificateur les contrôle.
- **Le chef de projet est la session principale** de Claude Code, lancée avec son propre profil d'agent ([documentation des sous-agents](https://code.claude.com/docs/en/sub-agents)).

## Questions ouvertes

- [ ] Choisir la technologie de l'application (Gradio ou Streamlit, hébergée sur un Space Hugging Face) et où tourne l'inférence pendant la démo.
- [ ] Choisir l'outil qui génère les DICOM à partir de MM-WHS.
- [ ] Décider de la méthode de détection du contraste avant segmentation.
- [x] Décidé le 25/11 : un nouveau dépôt V2 qui contient l'équipe d'agents et le pipeline ; le dépôt V1 est figé avec une étiquette v1.0.
