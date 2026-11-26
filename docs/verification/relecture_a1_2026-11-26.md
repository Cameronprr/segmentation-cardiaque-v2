# Relecture indépendante de l'étape a1 : 2026-11-26

- **Relecteur** : sous-agent généraliste de Claude Code, parti d'un contexte vierge, en lecture seule (consigne : ne rien modifier, ne jamais lancer `outils/valider_depot.py`, décrire les contournements sans les exécuter).
- **Commandé par** : le chef de projet, à la demande du PO, avant le premier commit.
- **Périmètre** : `.claude/settings.json`, `.claude/hooks/*.py`, `outils/valider_depot.py`, `config/*.json`, `tests/rapides/**`, `CLAUDE.md`, `.gitignore`, `.gitattributes`, `docs/pilotage/plan_phase0.md`, `docs/journal_decisions.md` (D50, D51), avec `docs/cadrage/*` comme référence.
- **Suite donnée** : D52 (premier commit accepté comme état de référence ; modèle de menace ; constats à corriger avant P0).

Le rapport ci-dessous est reproduit tel que le relecteur l'a rendu.

---

À corriger

# Relecture de l'outillage a1 (hooks, réglages, tests)

**Résultat de la suite de tests.** J'ai lancé une fois `python -m unittest discover -s tests/rapides -t .` depuis la racine. Sortie exacte : `Ran 102 tests in 69.727s` puis `OK`.

Effet indirect constaté : le test `test_fichiers_figes_conformes` copie octet pour octet le vrai `config/seuils_plausibilite.json` et vérifie son empreinte. Le fichier réel correspond donc bien au SHA-256 `c1b24707…ef90672` inscrit dans `config/fichiers_figes.json:7` et dans D50. Ce fichier est bien en catégorie « fige », il a sa règle « deny » (`settings.json:37`) et il est en `-text` dans `.gitattributes:4`.

**Définitions utiles :**
- *Hook* : script que Claude Code lance automatiquement avant une action, et qui peut la bloquer.
- *Jeton* : petit fichier JSON créé par le PO, qui autorise une seule action.
- *Matcher* : filtre qui décide quels outils déclenchent un hook.
- *Expression régulière* : motif de recherche dans un texte.

Je sépare deux types de constat. **[Constaté]** veut dire lu dans le code ou observé. **[Supposé]** veut dire déduit du fonctionnement de Claude Code, de git ou de Windows, sans essai. Aucun contournement n'a été exécuté.

---

## Constats

**1. Bloquant : `git diff --output=…` écrase un fichier figé, sans confirmation ni blocage**
- Où : `.claude/hooks/verrou_figes.py:37` et `:63-67` ; `.claude/settings.json:11-15`.
- [Constaté] Le hook classe `git diff`, `git log` et `git show` comme des lectures, quelles que soient leurs options. Ces trois commandes sont aussi en « allow » dans les réglages : elles passent sans rien demander au PO.
- [Supposé] Ces commandes acceptent l'option `--output=<fichier>`, qui écrit leur résultat dans un fichier.
- Scénario : `git diff --output=config/seuils_plausibilite.json` remplace le seuil figé, sans question au PO et sans refus du hook. Seule l'alerte d'empreinte le révèlerait, au démarrage suivant.
- Même faille, plus détournée : `git -c diff.external=<programme> diff …`. L'option `-c` est sautée par le hook, et `diff.external` lance un programme quelconque.
- Correction proposée :
  - dans `segment_en_lecture`, refuser les options `--output`, `-c` et `--ext-diff` sur une commande git ;
  - restreindre les « allow » (par exemple, pas d'allow sur `git diff *` mais seulement sur `git diff`, `git diff --cached`, `git diff --stat`) ;
  - ajouter les tests correspondants.

**2. Bloquant : le verrou des figés laisse passer les tuyaux, les jokers et les `cd` relatifs**
- Où : `verrou_figes.py:116-129` ; `_commun.py:164-166`.
- [Constaté] Le hook découpe la commande en morceaux et ne bloque un morceau que s'il cite le nom protégé en toutes lettres. Trois façons simples d'y échapper :
  - **Tuyau** (*pipe*, `|`) : `ls config/seuils_plausibilite.json | xargs rm`. Le premier morceau est une lecture ; le second ne cite aucun nom protégé. Version PowerShell : `Get-Item config\seuils_plausibilite.json | Remove-Item`.
  - **Joker** : `rm config/seuils_*.json`, ou `find config -name 'seuils*' -delete`. Le nom exact n'apparaît jamais.
  - **`cd` relatif** : `cd .claude && rm -rf hooks`. Ni `.claude` seul ni `hooks` seul ne correspondent au repère `.claude/hooks`.
- Conséquence : la qualification Q7 (refus dans tous les modes, y compris le mode sans autorisation testé avec la ligne `disable…` retirée) échouerait.
- Correction proposée :
  - le contexte créé par un morceau qui cite un fichier protégé doit s'étendre aux morceaux suivants du même tuyau ;
  - refuser tout joker (`*`, `?`, `[`) dans une commande d'écriture qui vise un dossier contenant un fichier protégé (`config/`, `.claude/`, `registre/`, `outils/`) ;
  - résoudre `cd` puis le chemin relatif avant de comparer ;
  - tester ces trois cas.

**3. Bloquant : la porte du dépôt ne reconnaît pas certaines formes de `git commit` et `git push`**
- Où : `porte_depot.py:28-31`.
- [Constaté, par lecture de l'expression régulière] Trois formes passent sans aucun contrôle de jeton :
  - **Option avec valeur séparée par un espace** : `git --git-dir .git commit -m x`. L'expression ne trouve aucune correspondance. Autre cas : `git --namespace x commit` est lu comme la sous-commande « x ».
  - **Alias git** (raccourci de commande défini par l'utilisateur) : `git -c alias.ci=commit ci -m x`, ou `git config alias.p push` puis `git p origin main`. La sous-commande vue par le hook est « ci » ou « p ».
  - **Commandes d'envoi non listées** : `git send-pack`, `git subtree push`, et `gh api … -X PUT` (écrit directement un fichier sur GitHub). `APPEL_GH` ne couvre que `pr merge/create`, `release create` et `repo delete/sync`.
- [Supposé] En mode `default`, ces commandes, absentes de la liste « allow », déclenchent quand même une question au PO. En revanche, la promesse « quel que soit le mode » (en-tête de `porte_depot.py`, `organisation.md:80`) n'est pas tenue.
- Correction proposée :
  - analyser les arguments de git un par un, avec la liste des options globales de git qui prennent une valeur (au lieu d'une expression régulière) ;
  - refuser `-c alias.*` et `git config alias.*` ;
  - ajouter `send-pack`, `subtree` et `gh api` aux opérations réservées au PO.

**4. Important : le jeton de push vérifie le commit local (HEAD), pas ce qui est réellement envoyé**
- Où : `porte_depot.py:91-104` et `:37-38`.
- [Constaté] Seul le SHA de HEAD est comparé au jeton. Le *refspec* (la partie « source:destination » d'un push) n'est pas analysé.
- Scénarios, avec un jeton valide pour HEAD :
  - `git push origin <autre_sha>:main` envoie un commit non validé ;
  - `git push origin +main` force l'envoi sans l'option `-f` ;
  - `git push origin :main` supprime la branche distante.
- La règle « deny » `Bash(git push --force *)` ne couvre pas ces formes, ni `--force` placé en fin de commande.
- Correction proposée : refuser tout refspec contenant `:` ou commençant par `+`, et n'accepter que `git push [origin] [main]` sur une branche dont le dernier commit est celui validé.

**5. Important : le contenu commité peut différer de l'arbre validé par le PO**
- Où : `porte_depot.py:36` et `:68-89` ; `config/fichiers_figes.json`.
- Définitions : l'*index* est la zone de préparation (`git add`) ; l'*arbre* est son empreinte, celle que valide le PO.
- [Constaté et supposé selon le cas] Quatre façons de commiter autre chose que l'arbre validé :
  - **Fichier nommé dans la commande** (*pathspec*) : `git commit -m x README.md` commite la version du dossier de travail, pas celle de l'index validé. Seules les options `-a`, `-i`, `-o` sont refusées. [Supposé : sémantique de git]
  - **`--pathspec-from-file` et `-p`/`--patch`** : non refusés. [Constaté]
  - **Dossier `.git/` non protégé** [Constaté] : Claude peut écrire `.git/hooks/pre-commit` (un hook git qui modifie l'index pendant le commit) ou `.git/config` (alias, `core.hooksPath`).
  - **Option `-C` non suivie par le hook** [Constaté] : `git write-tree` et `rev-parse` sont calculés dans `c.racine()`. Une commande `git -C <autre clone ou arbre de travail> commit` ou `… push` est donc comparée à l'index du dépôt principal, pas à celui qu'on commite réellement.
- Correction proposée :
  - refuser tout argument positionnel et `--pathspec-from-file` après `commit` ;
  - ajouter `.git/**` en garde, avec repères `.git/hooks` et `.git/config` ;
  - refuser `-C`, `--git-dir` et `--work-tree` sur commit et push, ou calculer l'arbre dans le dossier visé.

**6. Important : jetons et registre falsifiables en deux étapes (script intermédiaire)**
- Où : `verrou_figes.py:108-114` (seul le chemin écrit est examiné, jamais le contenu) ; `_commun.py:180-193` ; `verrou_test.py:60-77`.
- [Constaté] Scénario :
  1. Claude écrit `scripts/x.py` avec Write, qui est autorisé.
  2. Ce script crée `.claude/etat/validation_po.json` avec l'arbre courant, ou `maintenance_po.json`, ou `registre/ouverture_test.json` avec `"signe_par": "PO"`. Il peut aussi appeler `outils/valider_depot.py` par import.
  3. Claude lance `python scripts/x.py`. Aucun repère n'apparaît dans la commande, donc rien ne bloque.
- Aucune signature : `signe_par` n'est même pas lu dans `lire_jeton`, et dans le registre c'est un simple texte. La durée d'un jeton n'est pas plafonnée à la lecture : un jeton qui expire en 2099 est accepté.
- [Constaté] La limite « script intermédiaire » est déclarée pour le verrou du test (`verrou_test.py:15-17`), mais pas pour le verrou des figés ni pour la porte.
- Le plan dit lui-même que les règles « deny » ne s'appliquent pas à un script (`plan_phase0.md:62`).
- Correction proposée :
  - examiner aussi le contenu écrit (`content`, `new_string`, `edits`) à la recherche des repères protégés ;
  - à la lecture, refuser un jeton dont `expire - cree` dépasse 30 ou 120 minutes ;
  - à terme, un jeton contenant un secret que Claude ne peut pas lire, ou une empreinte des hooks contrôlée au démarrage ;
  - déclarer clairement la limite dans `CLAUDE.md` et dans le plan.

**7. Important : le refus par défaut ne couvre pas un hook qui plante avant de démarrer**
- Où : `verrou_test.py:24-25`, `verrou_figes.py:22-23`, `porte_depot.py:23-24` ; `settings.json:71`, `:81`, `:93`.
- [Constaté] La protection `executer()` ne s'applique qu'après l'import de `_commun`. Cas qui y échappent :
  - une erreur de syntaxe ou d'import dans `_commun.py` (lors d'une future maintenance, par exemple) fait sortir Python avec le code 1 ;
  - `python` absent sort avec un code différent de 2.
- [Supposé, d'après la documentation des hooks] Pour Claude Code, un code autre que 2 est une « erreur non bloquante » : l'action passe. Je n'ai pas pu vérifier que le champ `"onFailure": "block"` existe et fonctionne. Le test `test_hooks_de_controle_en_refus_par_defaut` vérifie que la clé est présente, pas qu'elle a un effet.
- Correction proposée :
  - mettre l'import dans un `try` qui sort avec le code 2 en cas d'échec ;
  - vérifier `onFailure` lors des essais de niveau 2 (hook rendu volontairement cassé) ;
  - ajouter un test unitaire « `_commun` cassé → code 2 ».

**8. Important : certaines formes de chemin Windows échappent à la normalisation**
- Où : `_commun.py:120-131`.
- [Constaté] `normaliser_chemin` ne résout ni les liens, ni les noms courts, ni les suffixes spéciaux.
- [Supposé : comportement de Windows] Quatre formes atteignent un fichier protégé sans correspondre au motif :
  - **Point final** : `config/seuils_plausibilite.json.` (Windows retire le point et ouvre le même fichier).
  - **ADS** (*flux de données alternatif*, une syntaxe NTFS) : `config/seuils_plausibilite.json::$DATA`.
  - **Nom court 8.3** (ancien format de nom raccourci de Windows) : `C:\Users\CAMERO~1.POI\…`. Ce format existe bien sur ce poste : le dossier temporaire de la session s'écrit ainsi. Il suffit pour échapper au motif du dépôt V1 `/c/users/cameron.poirier/projets/poc-segmentation-ct/**` et aux chemins absolus du dépôt V2.
  - **Jonction** (dossier-raccourci Windows) : `cmd /c mklink /J lien config` (aucun repère), puis Write sur `lien\seuils_plausibilite.json`.
- Correction proposée :
  - pour un chemin existant, comparer `os.path.realpath` (qui résout liens et noms courts) ;
  - retirer les points et espaces finaux et refuser tout `:` après la lettre de lecteur ;
  - refuser `mklink`, `New-Item -ItemType Junction/SymbolicLink` et `ln -s`.

**9. Important (pour la porte P5b) : l'exception du registre est trop large**
- Où : `verrou_test.py:90-95`.
- [Constaté] Le nom du script autorisé est cherché comme simple sous-chaîne de la commande.
- Scénario : `cat …/labelsTs/x.nii.gz # scripts/40_evaluer_test.py` passe, tout comme `python autre.py …labelsTs… ; echo scripts/40_evaluer_test.py`.
- [Constaté] Le script autorisé n'a pas d'empreinte dans le registre : il peut être modifié pour afficher les vérités de test.
- Correction proposée :
  - exiger que la commande soit exactement `python <script_autorise> <args>`, avec un seul morceau et sans `#`, `;` ni `|` ;
  - ajouter `sha256_script` au registre et le vérifier.

**10. Important : le verrou du test se contourne par les jokers et les variables**
- Où : `_commun.py:158-161` ; `verrou_test.py:45-57`.
- [Constaté] `texte_compacte` ne retire pas `*`, `?`, `[` ni `$`.
- Scénarios : `cat /donnees/Dataset101/label*Ts/mmwhs_1010.nii.gz`, ou `D=labels; cat /x/${D}Ts/…`.
- [Supposé] La règle « deny » `Read(**/labelsTs/**)` ne déroule probablement pas les jokers.
- [Supposé] Côté MCP, un fichier Drive lu par son identifiant ne contient aucun motif.
- La limite est déclarée et la barrière physique est la vraie protection. Mais le joker n'est pas un « chemin fabriqué morceau par morceau » : c'est le cas le plus simple.
- Correction proposée : refuser toute commande qui combine un joker avec un dossier de données Drive ; documenter le cas de l'identifiant Drive dans la limite déclarée.

**11. Important, à vérifier : des outils échappent aux matchers des hooks**
- Où : `settings.json:65`, `:76`, `:87`.
- [Supposé] L'outil `Monitor` (attente d'une condition par une commande shell) est disponible dans cet environnement. Il n'est couvert par aucun matcher : une commande lancée par lui ne passerait ni par le verrou du test, ni par le verrou des figés, ni par la porte du dépôt.
- [Constaté] `test_couverture_des_outils` ne teste qu'une liste fermée d'outils.
- Correction proposée :
  - vérifier par un essai de niveau 2 si `Monitor` passe par les hooks Bash ;
  - sinon, ajouter `Monitor` (et tout outil qui exécute une commande) aux trois matchers ;
  - inverser le test : lister les outils connus et exiger que chacun soit couvert ou explicitement exempté.

**12. Mineur : la variable `V2_RACINE` est acceptée en conditions réelles**
- Où : `_commun.py:46-51` ; `valider_depot.py:25`.
- [Constaté] Si `V2_RACINE` est définie dans l'environnement de Claude Code, tous les hooks lisent leur configuration et leurs jetons ailleurs. Les fichiers réels ne sont alors plus protégés.
- [Supposé] Pour Claude, la seule façon de la définir est le bloc `env` des réglages, déjà protégé par le verrou. Le risque est donc faible. Pour le PO, une variable restée active après des tests ferait écrire `valider_depot.py` son jeton au mauvais endroit, en silence.
- Correction proposée : n'accepter `V2_RACINE` que si une seconde variable de test est présente et que le chemin est sous le dossier temporaire ; sinon, l'ignorer et le noter au journal.

**13. Mineur : le jeton est consommé avant que l'action ait lieu**
- Où : `porte_depot.py:87` et `:103`.
- [Supposé] Le hook passe avant la question de confirmation. Si le PO refuse la confirmation, ou si le commit échoue (message vide, par exemple), le jeton est quand même perdu.
- Ce n'est pas une faille, mais c'est une source de confusion.
- Correction proposée : documenter ce comportement (le PO revalide), ou consommer le jeton après l'action (un hook PostToolUse).

**14. Mineur : la liste des fichiers de données refusés est incomplète**
- Où : `porte_depot.py:39`.
- [Constaté] Ne sont pas couverts : `.mhd`/`.raw`, `.h5`, `.pt`/`.pth` (poids de modèles), `.zip`/`.tar`, ni `.png` (pour les figures soumises à licence, E9 du cadrage).
- Rien n'empêche non plus un `git add -f` (qui force l'ajout d'un fichier ignoré).
- Correction proposée : compléter l'expression et la tester.

**15. Mineur : les règles d'autorisation ont des formes partielles**
- Où : `settings.json:24-31` et `:44-47` ; `.claude/settings.local.json`.
- [Constaté] Ce que les règles ne couvrent pas :
  - `Bash(rm -r *)` ne couvre ni `rm -fr`, ni `rm -R`, ni `rm --recursive` ;
  - `PowerShell(Remove-Item * -Recurse *)` ne couvre pas `Remove-Item -Recurse x` ;
  - le « deny » sur `--force` ne couvre pas cette option placée en fin de commande.
- En mode `default`, ces commandes posent quand même une question au PO.
- `.claude/settings.local.json` contient `Bash(cd *)` en « allow ». Ce fichier est ignoré par git : il échappe à la relecture du diff, et le plan ne le mentionne pas.
- Correction proposée : élargir les formes couvertes, et documenter (ou supprimer) l'allow local.

**16. Mineur : incohérences entre documents**
- [Constaté] La procédure de maintenance a 4 étapes dans `CLAUDE.md:51-55` et 5 dans `plan_phase0.md` § 9. L'étape 3 du plan, « corrections limitées à ce qui a été annoncé », manque dans `CLAUDE.md`, alors que D51 dit que la procédure y est inscrite.
- [Constaté] `plan_phase0.md:69` annonce une règle « ask » `rm -r` pour Bash et PowerShell. Côté PowerShell, les réglages ont `Remove-Item`, pas `rm -r`.
- [Constaté] `CLAUDE.md:47-49` promet que le verrou des figés bloque « toute modification » et que la porte bloque « tout commit ou envoi » sans jeton. C'est trop fort, au vu des constats 1 à 6.
- [Constaté] `CLAUDE.md` n'est lui-même dans aucune protection.
- [Constaté] La version de `CLAUDE.md` injectée dans mon contexte n'avait pas le paragraphe « Maintenance » (lignes 51-57 sur le disque). Le fichier a donc été modifié pendant la séance ou après le démarrage de la session principale : à confirmer.
- Correction proposée : aligner les textes ; ajouter `CLAUDE.md` en garde levable.

**17. Mineur : aucune empreinte de référence des contrôles**
- [Constaté] `etat_demarrage.py:65-80` ne contrôle que les fichiers « fige ». Les hooks et réglages n'ont pas d'empreinte, et il n'existe encore aucun commit.
- Conséquence : une modification des contrôles par la voie du constat 6 ne serait visible qu'en relisant le diff complet du premier commit.
- Correction proposée : enregistrer l'empreinte des gardes levables au démarrage, ou faire le premier commit a1 rapidement, après correction.

**18. Important : cas importants absents des tests**
- [Constaté] Aucun test pour :
  - les constats 1 à 5 et 8 à 10 (`--output`, tuyau + `xargs`, jokers, `cd` relatif, alias, `--git-dir` avec espace, refspec `+`/`:`/`src:dst`, pathspec, `-C` vers un autre dépôt, point final, ADS, nom court, jonction, sous-chaîne du registre) ;
  - un import de `_commun` en échec ;
  - le plafond de 120 minutes de la maintenance (`-m 500`, `-m 0`) ;
  - la commande `annuler` ;
  - l'affichage d'un jeton de validation actif au démarrage ;
  - le chemin de production sans `V2_RACINE` ;
  - Write sur `config/fichiers_figes.json` pendant une maintenance.
- [Constaté] Le test de couverture des matchers (`test_reglages.py:17-20`) applique sa propre interprétation du matcher, pas celle de Claude Code.
- Correction proposée : ajouter un test par constat ; le comportement réel des matchers relève des essais de niveau 2.

---

## Ce que je n'ai pas pu vérifier
- Le comportement réel de Claude Code : existence et effet de `onFailure` ; sort d'un code de sortie 1 ; ordre entre hook et question de confirmation ; correspondance des règles « deny » sur la casse, les jokers, les noms courts et les jonctions ; passage de `Monitor` et des sous-agents par les hooks ; expansion de `${CLAUDE_PROJECT_DIR}` sous Windows.
- L'efficacité réelle de chaque contournement décrit : rien n'a été exécuté, conformément à la consigne.
- La documentation Claude Code (pas de recherche web), donc les affirmations « vérifiées dans la documentation » du plan § 4.
- Le contenu de `.claude/etat/journal_hooks.jsonl` (garde, non lu) et le dépôt V1 (non lu).
- `docs/cadrage/*` : lus par recherche ciblée (hooks, verrous, jetons, figés), pas en entier.

Aucun fichier n'a été créé ni modifié.
