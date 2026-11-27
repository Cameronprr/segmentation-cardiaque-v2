# Relecture indépendante du correctif des filtres (maintenance D54, troisième relecture) : 2026-11-26

- **Relecteur** : sous-agent généraliste de Claude Code, parti d'un contexte vierge, en lecture seule (consigne : ne rien modifier, ne jamais lancer `outils/valider_depot.py`, aucun contournement réel, limites déclarées en D52 hors constats).
- **Commandé par** : le chef de projet, à la demande du PO, le 26/11/2026 vers 23:11 UTC, pendant la maintenance rouverte par le PO.
- **Périmètre** : le seul correctif du constat important de `docs/verification/relecture_maintenance_D54_passe2_2026-11-26.md` (fonction `filtre_sans_ecriture` et condition `lecture` dans `.claude/hooks/verrou_figes.py`, test `test_filtre_refuse_dans_un_dossier_protege_ou_s_il_ecrit`). Le retrait de `fc` de la liste des filtres, décidé par le PO après le lancement, a été ajouté au périmètre en cours de relecture ; le message d'ajout rappelait aussi la règle d'arrêt du PO.
- **Suite donnée** (D54) : verdict « OK », aucun constat important, la règle d'arrêt n'est pas déclenchée ; les 3 constats mineurs sont reportés à la prochaine maintenance (`docs/cadrage/inventaire_idees.md`).
- Rapport enregistré le 27/11/2026 à la demande du PO.

Le rapport ci-dessous est reproduit tel que le relecteur l'a rendu.

---

OK

Aucun constat important. Les règles (a) à (d) et le retrait de « fc » sont faits et corrects. Il reste trois constats mineurs, et un seul porte sur les filtres : le constat 1.

Quelques définitions :
- **Tuyau** (`|`) : la sortie d'une commande devient l'entrée de la suivante.
- **Filtre** : une commande qui transforme ce texte, comme `sort`.
- **Contexte cd** : la liste des protections du dossier où un `cd` précédent a placé la commande.
- **Options groupées** : plusieurs options courtes réunies en une seule, par exemple `-uo` pour `-u -o`.

**Vérification de (a) à (d)** [Constaté, `.claude/hooks/verrou_figes.py`]
- **(a)** Ligne 231 : un filtre n'est accepté que si le segment ne cite aucun fichier protégé (`not citees`) et qu'aucun contexte cd protégé n'est actif (`not contexte`). Le scénario `cd .claude/hooks && cat ../../CLAUDE.md | sort -uo verrou_figes.py` est refusé deux fois : par la règle (a), puis par `-uo` (règle c).
- **(b)** Ligne 102 : `$(` et l'accent grave sont refusés, en plus de `{` déjà refusé.
- **(c)** Lignes 110 à 114 : sont refusées toute option courte contenant « o » (`-o`, `-uo`, `-ro`), puis `--o…`, qui couvre `--output` et ses abréviations, `--co…` pour `--compress-program`, et `/o` pour le `sort` de Windows. `--c` seul est ambigu pour GNU sort (il désigne aussi `--check`), donc `--co` est bien le plus court préfixe dangereux.
- **« fc »** : il est retiré de `FILTRES_TUYAU` (ligne 49, commentaire « constat 7 »), et le test contient le cas `cat CLAUDE.md | fc -s`.
- **(d)** Chaque règle a au moins un cas du test qui échouerait sans elle. J'ai raisonné sur le code ; je n'ai pas fait d'essai de mutation, c'est-à-dire retirer chaque règle et relancer.
  - Sans (a) : `cd .claude/hooks && cat ../../CLAUDE.md | sort` passerait. Le cas avec `-uo verrou_figes.py` est aussi bloqué par (c), il ne distingue donc pas (a) à lui seul.
  - Sans (b) : `sort $(rm /tmp/x)` et la forme avec accents graves passeraient, car rien d'autre ne les arrête.
  - Sans (c) : `-uo`, `-ro`, `--out=`, `/o` et `--compress-program=sh` passeraient, chacun isolément.
  - Sans le retrait de « fc » : `fc -s` passerait.

**Usages légitimes et faille nouvelle**
- Les lectures courantes ne régressent pas : `sort -rn`, `sort -u -k2`, `sort -t: -k2`, `cut -c…`, `uniq -c`, `Select-Object -First`, ainsi que `cd docs && … | sort`.
- Aucune faille nouvelle dans le modèle de menace (D52 : erreurs plausibles d'un agent honnête).

**Constats**

1. **Mineur**, `.claude/hooks/verrou_figes.py:111`. En PowerShell 5.1, `sort` est un alias de `Sort-Object`. Or l'option `-Property` contient un « o » : `Get-Content CLAUDE.md | sort -Property Length` est donc refusé. Ce n'est pas une faille : la commande est refusée alors qu'elle ne fait que lire (un faux blocage). L'usage est rare, et `Sort-Object -Property` passe. Correction proposée : n'appliquer la règle des options courtes qu'aux options d'une seule lettre ou groupées (`-[a-z]+` de moins de 4 lettres), ou ignorer `-property`. On peut aussi l'accepter tel quel. [Constaté par lecture du code, non exécuté]

2. **Mineur, hors du modèle de menace**, lignes 102 et 231. D'autres formes exécutent une commande imbriquée et ne sont pas refusées : la substitution de processus Bash `<(…)`, et en PowerShell les parenthèses `( … )` et `@( … )`. Quand le filtre est accepté, le contrôle des jokers (ligne 234) n'est pas fait. Ainsi `cat CLAUDE.md | sort <(rm config/seuils_*.json)` passerait. Il faut un joker ou un chemin relatif sous un `cd` non suivi, et aucun agent honnête n'écrit cela par erreur. Correction proposée : ajouter `<(`, `>(` (déjà couvert par `>`) et `@(` à la liste de la ligne 102. Les parenthèses PowerShell seules gêneraient des usages légitimes ; je les laisserais. [Supposé, non exécuté pour ne pas tenter de contournement]

3. **Mineur, sur le test**, `tests/rapides/hooks/test_verrou_des_figes.py:175`. Ce cas est bloqué à la fois par (a) et par (c), donc il ne prouve rien sur une règle isolée. Le commentaire de la ligne 173 (« seule la règle visée peut bloquer ») est donc inexact pour lui. La ligne 174 suffit à couvrir (a), donc rien à corriger dans le code. Correction proposée : soit préciser le commentaire, soit garder ce cas comme scénario de bout en bout.

Rien d'autre n'est modifié dans les lignes relues. Le diff depuis cc92d7b mélange cette passe et la précédente, et je n'ai pas pu isoler l'état intermédiaire.

**Tests** : `python -m unittest tests.rapides.hooks.test_verrou_des_figes` donne « Ran 27 tests in 30.624s, OK ». Le test a tourné sur la version qui contient déjà le retrait de « fc ».

**Non vérifié**
- Le vrai comportement de Claude Code sur ces commandes : aucun appel réel n'a été bloqué.
- Le constat 1 sous PowerShell réel.
- L'essai de mutation règle par règle : mon analyse repose sur le raisonnement.
- Les autres fichiers de tests.
