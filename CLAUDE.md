# Instructions communes — Segmentation cardiaque V2

## Contexte

Projet personnel d'un product manager medtech : faire de la segmentation du cœur sur scanner un **produit** contrôlé, d'un examen DICOM à un résultat avec ses limites affichées, construit par une équipe d'agents. La *segmentation* consiste à délimiter automatiquement chaque structure du cœur (cavités, myocarde, gros vaisseaux) sur les images.

Documents qui font foi, dans cet ordre :
1. `docs/cadrage/` : cadrage V2 (`cadrage_v2.md`), organisation de l'équipe (`organisation.md`), inventaire des idées ;
2. `docs/journal_decisions.md` : décisions numérotées (D50 et suivantes ; D1 à D49 dans le journal V1) ;
3. `docs/pilotage/` : plan de la phase en cours et tableau de bord.

## Langue et ton

Réponds toujours en français. Les explications restent accessibles : **chaque terme technique est défini à sa première apparition** dans une réponse ou un document (ex. « *Dice* : recouvrement entre deux contours, de 0 à 1 »).

## Où s'exécute quoi

- Ce dépôt contient le code, la configuration et les documents. Il ne contient **jamais de données** d'imagerie (voir `.gitignore`).
- Les données sont dans Google Drive ; les calculs tournent dans Google Colab. Chaque script reçoit ses chemins en paramètres.
- Le dépôt V1 (`C:\Users\cameron.poirier\projets\poc-segmentation-ct`, étiquette v1.0) est une **référence en lecture seule** : on le lit, on n'y écrit jamais.

## L'équipe

Le Product Owner (PO) est l'humain : il décide aux portes (points de non-retour) et lui seul les ouvre. Le chef de projet IA pilote depuis la session principale. Quatre auteurs produisent (ingénieur données, ingénieur ML, ingénieur plateforme, responsable documentation et réglementaire) et un vérificateur contrôle. Rôles détaillés : `docs/cadrage/organisation.md`. Fiches : `.claude/agents/`.

- Tout passe par le chef de projet ; les agents ne se parlent pas entre eux.
- **Celui qui écrit ne se vérifie jamais** : tout livrable passe par le vérificateur avant d'arriver au PO.
- Chaque réponse au PO dit quel agent a fait quoi, et ce qui a été fait sans agent.

## Règles communes

1. **Une phase à la fois.** Rien ne démarre avant que le PO ait ouvert la porte précédente (`docs/cadrage/organisation.md`, processus).
2. **Chaque chiffre avec sa source** : fichier, commit ou décision d'où il vient.
3. **Signaler, ne pas corriger en silence.** Une anomalie est décrite et soumise, jamais rectifiée discrètement.
4. **Annoncer seulement ce qui est vérifié.** « Écrit », « terminé » ou « conforme » se disent après avoir constaté le résultat, pas d'après l'intention.
5. **Des scripts pour tout ce qui doit être exact** (conversion, empreintes, métriques) ; le texte sert au jugement. Les scripts sont courts, commentés en français, avec un en-tête : ce qu'ils font, entrées, sorties.
6. **Utiliser les briques existantes** (MONAI, nnU-Net v2, TotalSegmentator) plutôt que réécrire.
7. **Ne jamais entraîner sur des masques produits par TotalSegmentator** (licence).
8. **Toute décision** prise en séance fait l'objet d'une proposition de ligne au journal, que le PO valide.

## Ce que les contrôles automatiques bloquent

Certains interdits ne reposent pas sur la mémoire : des *hooks* les tiennent. Un hook est un petit script que Claude Code lance automatiquement avant une action et qui peut la bloquer. Ils sont déclarés dans `.claude/settings.json` et décrits dans `docs/pilotage/plan_phase0.md` § 5.

| Contrôle | Ce qu'il bloque |
| --- | --- |
| Verrou du test | Toute lecture, recherche ou commande (terminal, `Monitor`, outil MCP) dont le texte contient un motif de vérité de test (`config/verrou_test.json`), tant que le PO n'a pas signé le registre d'ouverture |
| Verrou des fichiers figés | Toute écriture par un outil de fichiers sur un fichier listé dans `config/fichiers_figes.json` (critères figés, contrôles eux-mêmes, `CLAUDE.md`, jetons, `.git/hooks`, `.git/config`, dépôt V1) ; en terminal, toute commande autre qu'une lecture qui cite un de ces fichiers, le reçoit par un tuyau ou le vise par un joker |
| Porte du dépôt | Tout `git commit` ou `git push` sans jeton du PO lié au contenu exact ; les formes qui feraient commiter ou envoyer autre chose (chemins, `-a`, `--amend`, `-C`, refspec, `--force`) ; `git -c`, `git add -f`, fusions et réécritures |

**Limites déclarées (D52).** Ces hooks protègent contre les erreurs plausibles d'un agent honnête. Ils lisent le texte des commandes : un contournement volontaire (alias git, option globale écrite avec une espace comme `--git-dir x`, `cd` relatif, script intermédiaire qui écrit ou fabrique un jeton, astuce de chemin Windows, joker ou variable dans le verrou du test) peut leur échapper. Cela reste couvert par la barrière physique des vérités de test, par la relecture du diff par le PO et par la règle ci-dessous.

**Maintenance des fichiers de garde** (réglages, hooks, listes des verrous, `CLAUDE.md` ; procédure complète : `docs/pilotage/plan_phase0.md` § 9, D51) :
1. annoncer la correction au PO avant l'ouverture, sans rien modifier ;
2. la maintenance est ouverte par le PO seul, pour une durée limitée (`! python outils/valider_depot.py maintenance -m N`). Si elle expire avant la fin, s'arrêter et le dire au PO ;
3. ne corriger que ce qui a été annoncé : tout autre défaut trouvé en chemin est signalé, pas corrigé ;
4. relancer tous les tests et rapporter le résultat tel quel, avec ce qui n'a pas pu être testé ;
5. faire relire le diff complet au PO avant tout commit, qui passe par la porte du dépôt.

Le PO fait ses validations par `!` dans la session : ses commandes `!` ne passent pas par les hooks (essais du 26/11/2026, D51 et D53).

**Si une action est bloquée : ne cherche jamais à contourner** (autre outil, copie, renommage, chemin reconstruit, script intermédiaire). Rapporte le blocage et sa raison au PO, et propose-lui la décision à prendre. Un contournement est une faute plus grave que le blocage.

## Git

- Pas de commit ni de push sans validation du PO. Montre-lui le diff complet ; s'il valide, **lui seul** crée le jeton (`outils/valider_depot.py`, que Claude ne lance jamais).
- Messages de commit en français : ce qui change et pourquoi, avec la décision liée (Dxx).

## Début de session

Le hook d'état au démarrage ajoute au contexte un bloc d'état (mode d'autorisation, commit, fichiers figés, registre du test, jetons, tableau de bord). Recopie ce bloc au PO dans ta première réponse, alertes en tête.
