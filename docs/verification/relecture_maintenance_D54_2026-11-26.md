# Relecture indépendante de la maintenance D54 : 2026-11-26

- **Relecteur** : sous-agent généraliste de Claude Code, parti d'un contexte vierge, en lecture seule (consigne : ne rien modifier, ne jamais lancer `outils/valider_depot.py`, décrire les contournements sans les exécuter, ne pas remonter les limites déclarées en D52 sauf aggravation).
- **Commandé par** : le chef de projet, à la demande du PO, avant le commit de la maintenance.
- **Périmètre** : diff complet depuis le commit `0d3150f`, plus les fichiers nouveaux `.claude/hooks/consommer_jeton.py` et `tests/rapides/hooks/test_import_casse.py`.
- **Suite donnée par le PO** (D54) :
  - corrigés dans la même maintenance : constats 1, 3, 5, 6 ;
  - déclarés comme limites : constats 2 (recommandation : `git commit -F <fichier>` pour les messages longs) et 4 ;
  - reporté à la prochaine maintenance (inventaire) : constat 7.

Le rapport ci-dessous est reproduit tel que le relecteur l'a rendu.

---

À corriger

Relecture indépendante du diff de maintenance D54 (par rapport au commit 0d3150f), faite en lecture seule. Aucun fichier n'a été modifié.

**Synthèse.** Toutes les corrections annoncées dans D54 sont présentes dans le code et testées. Je n'ai trouvé aucune faille nouvelle de sécurité. En revanche, une **régression** gêne un usage légitime : des lectures ordinaires de fichiers protégés sont maintenant bloquées. Le hook l'a d'ailleurs fait pendant cette relecture (constat 1). Les autres constats sont des écarts de documentation ou des cas secondaires.

Termes utilisés :
- *Hook* : petit script que Claude Code lance automatiquement avant ou après une action, et qui peut la bloquer.
- *Tuyau* (`|`) : envoie le résultat d'une commande à la suivante.
- *Joker* : caractère `*`, `?` ou `[` qui désigne plusieurs fichiers à la fois.
- *PostToolUse* : moment où un hook s'exécute, après l'action.
- *Jeton* : fichier de validation que seul le PO crée, lié au contenu exact à commiter ou à envoyer.

## Constats

**1. Important — fausses alertes sur les lectures par tuyau** (`.claude/hooks/verrou_figes.py:189-202`)
- [Constaté] Une commande qui lit un fichier protégé bloque maintenant toutes les commandes qui suivent dans le tuyau, sauf celles de la liste des lectures. Or les filtres courants n'y figurent pas : `sort`, `cut`, `sed -n`, `Select-Object`, `Measure-Object`, `jq`, `python -m json.tool`.
- [Constaté en direct] Pendant cette relecture, `tail -n 3 .claude/etat/journal_hooks.jsonl | cut -c1-220` a été bloqué par le hook (message : « .claude/etat/** … réservé au PO »). Je n'ai pas cherché à contourner.
- Scénario : sous PowerShell, le terminal principal du poste, `Get-Content CLAUDE.md | Select-Object -First 20` est refusé hors maintenance. Même chose pour `git diff 0d3150f -- .claude/hooks | sed -n 1,80p`. Le vérificateur ne peut plus lire les fichiers de garde de cette façon.
- Avant D54, ces commandes passaient.
- Correction proposée : accepter en aval du tuyau une courte liste de filtres sans écriture (`sort`, `uniq`, `cut`, `tr`, `nl`, `Select-Object`, `Sort-Object`, `Measure-Object`, `Where-Object`, `Format-*`, `Out-String`, `findstr`). Exclure `sed -i`, `awk`, `ForEach-Object` et `xargs`. Ajouter les tests correspondants.

**2. Mineur — mots « git -c », « git push »… pris pour des commandes** (`.claude/hooks/porte_depot.py:190-198`)
- [Constaté] La porte du dépôt cherche `git <commande>` dans chaque morceau de commande, y compris dans du simple texte.
- Scénario 1 : `echo "ne pas utiliser git -c x"` est refusé.
- Scénario 2 : un message de commit sur plusieurs lignes (*heredoc*, texte multiligne passé à une commande) qui contient « git -c … » ou « git push … » est refusé. Cela pourrait arriver avec le message du commit D54 lui-même.
- Le refus était déjà vrai avant pour « git push » et « git commit » ; D54 l'étend à `-c`.
- Correction proposée : documenter `git commit -F <fichier>` comme forme recommandée pour les messages longs. Option possible : ignorer le texte entre guillemets.

**3. Mineur — `.git/config` modifiable par `git config`** (`config/fichiers_figes.json:42-47`)
- [Constaté] La protection de `.git/config` porte sur les outils de fichiers et sur les commandes qui citent `.git/config`.
- Scénario : `git config core.hooksPath scripts` (dossier des hooks git) ou `git config alias.ci commit` modifie ce fichier sans le citer. Ni le verrou des figés ni la porte du dépôt ne réagissent. En mode `default`, une question est quand même posée au PO, puisque l'autorisation `Bash(git config *)` a été retirée.
- Les alias sont une limite déclarée (D52), mais `core.hooksPath` correspond au scénario du constat 5 de la relecture a1.
- La formulation de `CLAUDE.md:48` reste exacte (« par un outil de fichiers »).
- Correction proposée : refuser `git config` en écriture dans la porte du dépôt (la lecture par `--get` et `--list` restant permise), ou déclarer explicitement cette limite.

**4. Mineur — le jeton peut rester affiché comme actif** (`.claude/hooks/consommer_jeton.py`)
- [Supposé] Le hook PostToolUse ne tourne pas après une commande qui se termine en erreur, ni après les commandes `!` du PO. Un `git push` lancé par l'outil `Monitor` (outil qui suit une commande en arrière-plan) rend la main tout de suite, donc le hook passe avant l'envoi.
- Dans ces cas, le jeton reste en place jusqu'à son expiration (30 min) et l'état au démarrage l'affiche « ACTIF ».
- [Constaté] Ce n'est pas une faille : la vérification « jeton déjà utilisé » de la porte du dépôt refuse bien sa réutilisation (`porte_depot.py:139` et `:178`), et c'est testé.
- Correction proposée : le documenter dans le plan, ou ajouter la même vérification « déjà utilisé » à l'affichage au démarrage.

**5. Mineur — documents pas tout à fait alignés**
- `CLAUDE.md:51` : la liste des limites déclarées n'inclut pas le `cd` relatif, les options globales écrites avec une espace (« --git-dir x ») ni le script intermédiaire. D54 et les en-têtes des hooks les citent.
- `docs/pilotage/plan_phase0.md:146` (§ 9) : la liste des gardes levables n'inclut pas `CLAUDE.md`, alors que le § 4 l'inclut.
- `docs/pilotage/plan_phase0.md:154` : `.git/hooks` et `.git/config` manquent parmi les fichiers jamais levables.
- Correction proposée : aligner ces trois passages.

**6. Mineur — suppressions récursives encore non couvertes** (`.claude/settings.json`, règles « ask »)
- [Constaté] Ces formes ne déclenchent pas de question au PO : `rm -rfv`, `rm -vr`, `Remove-Item -r` (abréviation), `ri -Recurse`, `del -Recurse`, `rmdir -Recurse`.
- Ce sont des règles « ask » (question au PO), pas « deny » (interdiction), donc l'enjeu est faible.
- Correction proposée : compléter la liste, ou déclarer ces formes comme limites.

**7. Mineur — tests qui vérifient le texte plutôt que le comportement** (`tests/rapides/hooks/test_reglages.py`)
- `test_outil_de_validation_sans_v2_racine_directe` cherche une chaîne dans le code source de `outils/valider_depot.py`, au lieu de vérifier son effet.
- `test_procedure_de_maintenance_identique` compare les numéros des étapes (1 à 5), pas leur contenu.
- Ils passeraient avec une étape vide ou modifiée. Les autres nouveaux tests échoueraient bien sans la correction qu'ils couvrent : je l'ai vérifié par lecture pour « déjà utilisé », Monitor, `git -c`, refspec, jokers et import cassé.

## Vérification des points demandés

**1. Corrections annoncées dans D54.** Les constats 1, 2 (tuyaux et jokers), 4, 5, 7, 11, 12, 13, 14, 15 et 16, les tests (18) et l'exécution d'un hook sont tous implémentés [Constaté]. Le `cd` relatif reste une limite déclarée, comme annoncé.

**2. Régressions et failles.**
- Commit et push du PO avec jeton : ils fonctionnent. Le jeton n'est consommé qu'après l'action et un jeton déjà utilisé est refusé.
- Exception « lancer un hook » : bien bornée. Elle refuse `-c`, `-m`, les redirections, les chemins `..` qui sortent du dossier des hooks, `outils/valider_depot.py` et tout autre fichier protégé cité.
- Garde sur `V2_RACINE` (racine du dépôt réservée aux tests) : correcte, sans boucle infinie lors de la journalisation.
- Refus de `git -c` : effectif, avec les fausses alertes du constat 2.
- Seule régression d'usage : le constat 1.

**3. Tests.** Voir le constat 7.

**4. Cohérence entre code et documents.** Voir le constat 5. Le reste est aligné.

**5. Périmètre.** Rien n'est hors du périmètre de D54. Les ajouts à `.gitignore` découlent du constat 14 ; le patch de `outils/valider_depot.py` a été appliqué par le PO.

## Résultat de la suite de tests

`python -m unittest discover -s tests/rapides -t .` : **Ran 133 tests in 159.863s — OK**.

## Ce que je n'ai pas pu vérifier

- Le comportement réel de Claude Code :
  - si le hook PostToolUse tourne après une commande en erreur ou après un refus de confirmation par le PO ;
  - l'effet réel de `onFailure` (reporté à la qualification par D54) ;
  - la correspondance réelle des règles « ask » et « deny » qui ont un `*` au milieu.
- L'affirmation de D54 « 292 lignes avant et après » dans le journal des hooks : mon `wc -l` sur le journal a été bloqué (même commande que celle du constat 1). Je n'ai pas cherché à contourner.
- Je n'ai exécuté aucun contournement réel : tous les scénarios ci-dessus viennent de l'analyse du code.
