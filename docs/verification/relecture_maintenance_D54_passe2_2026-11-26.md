# Relecture indépendante de la deuxième passe de la maintenance D54 : 2026-11-26

- **Relecteur** : sous-agent généraliste de Claude Code, parti d'un contexte vierge, en lecture seule (consigne : ne rien modifier, ne jamais lancer `outils/valider_depot.py`, décrire les contournements sans les exécuter, limites déclarées en D52 hors constats).
- **Commandé par** : le chef de projet, à la demande du PO, avant le commit de la maintenance.
- **Périmètre** : changements faits depuis l'instantané `cc92d7b` (corrections des constats 1, 3, 5 et 6 de `docs/verification/relecture_maintenance_D54_2026-11-26.md`), plus le rapport de cette première relecture.
- **Suite donnée par le PO** (D54) :
  - constat 1 (important) corrigé dans une nouvelle maintenance, avec la correction proposée ;
  - constat 7 corrigé (`fc` retiré des filtres) ;
  - constats 2 à 6 reportés à la prochaine maintenance (`docs/cadrage/inventaire_idees.md`) ;
  - règle d'arrêt : si la relecture du correctif trouve encore un constat important sur les filtres, l'exception des filtres est retirée entièrement.

Le rapport ci-dessous est reproduit tel que le relecteur l'a rendu.

---

**À corriger**

J'ai relu les changements depuis l'instantané `cc92d7b`, en lecture seule. Les constats 1, 3, 5 et 6 sont bien traités, les 2 et 4 sont déclarés comme limites dans D54, et le 7 ainsi que le faux blocage sont reportés dans l'inventaire. Je n'ai rien trouvé hors du périmètre de D54. La passe introduit en revanche une faille, rare mais réelle, dans le filtre accepté en aval d'un tuyau.

Termes utilisés :
- *Hook* : petit script lancé automatiquement avant une action, qui peut la bloquer.
- *Tuyau* (`|`) : envoie le résultat d'une commande à la suivante.
- *Filtre* : commande qui transforme ce qu'elle reçoit (trier, couper, compter).
- *Contexte cd* : dossier protégé dans lequel une commande `cd` précédente a placé la session.

## Constats

**1. Important : un filtre accepté peut écrire dans un dossier protégé après un `cd`** (`.claude/hooks/verrou_figes.py:224-225`, `:108`) [Supposé, établi par lecture du code et non exécuté]
- **Description.** La nouvelle exception (« filtre accepté si des fichiers protégés sont cités plus haut dans le tuyau et aucun dans le filtre lui-même ») ne tient pas compte du contexte cd. Avant cette passe, une commande non reconnue dans ce contexte était bloquée.
- **Ce que le contrôle d'écriture ne voit pas.**
  - Les options d'écriture groupées de `sort` (`-uo`, `-ro`) : seuls `-o…` et `--output` sont repérés.
  - `sort.exe /o` sous Windows.
  - `sort --compress-program=PROG`, qui lance un programme.
  - Les sous-commandes `$( … )` et les accents graves, qui exécutent du code sans accolade.
- **Scénario.** `cd .claude/hooks && cat ../../CLAUDE.md | sort -uo verrou_figes.py` passerait et réécrirait un hook. Même chose après un `cd` vers le dépôt V1. `sort -uo f f` (trier un fichier sur place) est une formule courante. La probabilité reste faible, car il faut à la fois un `cd` vers un dossier protégé et la lecture d'un fichier protégé plus haut dans le tuyau. Mais le `cd` absolu fait partie du modèle de menace : seul le `cd` relatif est une limite déclarée.
- **Correction proposée.**
  - Exiger aussi « pas de contexte cd » (`not contexte`) avant d'accepter le filtre.
  - Refuser `$(` et l'accent grave dans un filtre.
  - Pour `sort`, refuser tout groupe d'options courtes contenant `o`, ainsi que `/o` et `--compress-program`.
  - Ajouter un test.

**2. Mineur : deux exclusions ne sont pas prouvées par leur test** (`tests/rapides/hooks/test_verrou_des_figes.py`, nouveau test des filtres) [Constaté]
- **Description.** Les cas `sort -o config/seuils_plausibilite.json` et `uniq - .claude/hooks/b.py` citent eux-mêmes un fichier protégé (repères `seuils_plausibilite` et `.claude/hooks` dans `config/fichiers_figes.json`). Ils sont donc bloqués par la règle générale.
- **Scénario.** Si l'on retire les règles `sort -o` et `uniq` du code (`verrou_figes.py:108-111`), le test passe quand même.
- **Correction proposée.** Tester ces règles avec une sortie non protégée, dans un contexte cd (voir le constat 1).

**3. Mineur : une lecture courante de `git config` est refusée** (`.claude/hooks/porte_depot.py:213-216`) [Constaté, choix volontaire et testé]
- **Description.** `git config user.name` est une lecture pour git, mais la porte la refuse. `--get-urlmatch`, `--get-color` et `--get-colorbool` sont aussi refusés.
- **Atténuation.** Le message de refus donne la forme permise (`--get`), ce qui limite la gêne.
- **Contrôle de l'écriture.** Les écritures courantes sont toutes refusées :
  - `core.hooksPath` (emplacement du dossier des hooks git) et les alias ;
  - `--unset`, `--add`, `set`, `--global`.
- **Mélange lecture et écriture.** Une commande qui combine les deux (`… --get` plus une valeur) est rejetée par git lui-même (« une seule action à la fois »).
- **Correction proposée.** Aucune obligatoire. On peut ajouter `--get-urlmatch` et `--get-color` aux lectures permises.

**4. Mineur : documents de référence incomplets**
- **`CLAUDE.md:49`.** La ligne « Porte du dépôt » ne mentionne pas `git config` en écriture.
- **`CLAUDE.md:48`.** La ligne du verrou des figés dit « toute commande autre qu'une lecture qui… le reçoit par un tuyau », sans l'exception des filtres.
- **`docs/pilotage/plan_phase0.md:86-87` (§ 5).** Les deux mêmes oublis.
- **Limites déclarées 2 et 4.** La recommandation `git commit -F <fichier>` et le jeton affiché « ACTIF » ne figurent que dans le journal D54. Or les agents lisent `CLAUDE.md`, pas le journal.
- **Correction proposée.** Aligner ces passages lors de la même maintenance.

**5. Mineur : il reste des formes de suppression récursive sans question au PO** (`.claude/settings.json:35-56`) [Constaté par lecture des règles]
- **Description.** Les formes listées dans D54 sont bien ajoutées. Restent sans question au PO :
  - `rm -rvf`, `rm -frv` ;
  - `rm x -rfv` (option placée après le fichier) ;
  - `Remove-Item x -r`, `ri x -Recurse`, `del x -Recurse` (option en fin de commande) ;
  - `rd`, `erase`.
- **Enjeu.** Ce sont des règles « ask » (question au PO), pas « deny » (interdiction) : l'enjeu est faible.
- **Correction proposée.** Compléter la liste ou déclarer ces formes comme limite.

**6. Mineur : en-tête du rapport reproduit** (`docs/verification/relecture_maintenance_D54_2026-11-26.md:6-9`) [Constaté]
- **Description.** L'en-tête est fidèle à D54 pour les constats 1 à 7. Il omet le report du « faux blocage d'un fichier hors dépôt au nom protégé », que D54 mentionne.
- **Correction proposée.** Ajouter cette ligne pour être complet.

**7. Mineur, théorique : `fc` figure dans la liste des filtres** (`verrou_figes.py:48`)
- **Description.** Sous PowerShell, `fc` est un alias de `Format-Custom`, qui ne présente aucun risque. Sous Git Bash, c'est la commande interne qui relance l'historique : inerte en mode non interactif, mais ambiguë.

## Tests

`python -m unittest discover -s tests/rapides -t .` : **Ran 135 tests in 198.157s, OK**. C'est conforme au « 135 sur 135 » de D54.

## Ce que je n'ai pas pu vérifier

- Aucun scénario n'a été exécuté réellement. Le constat 1 vient de la lecture du code.
- La correspondance réelle, dans Claude Code, des nouvelles règles « ask » qui ont un `*` au milieu.
- Le comportement de git avec un mélange d'actions dans `git config` : je me fonde sur sa documentation, sans essai.
- Aucune commande n'a été bloquée par un hook pendant cette relecture.
