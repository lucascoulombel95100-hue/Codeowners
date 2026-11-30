# Rapport de TP – CI/CD M1

![CI](https://github.com/lucascoulombel95100-hue/Codeowners/actions/workflows/ci.yml/badge.svg)

Nom(s) : Lucas Coulombel – LeBunnysh (binôme)
Dépôt : https://github.com/lucascoulombel95100-hue/Codeowners

## Jour 1 – Contrôle des changements et premier pipeline

### Règles de protection choisies et justification

Ruleset appliqué à la branche `main` :

| Règle | Risque couvert |
|---|---|
| Require a pull request before merging | Empêche de pousser directement sur `main` du code ni relu ni testé. |
| Required approvals : 1 | Une seconde personne valide chaque changement (erreurs, code malveillant). |
| Require review from Code Owners | Le responsable d'une zone sensible (ex. `.github/workflows/`) doit valider les changements qui la touchent. |
| Require approval of the most recent reviewable push | Celui qui a poussé en dernier ne peut pas approuver son propre travail. |
| Dismiss stale approvals on new commits | Un commit ajouté après l'approbation ne peut pas être fusionné sans nouvelle relecture. |
| Require status checks to pass (`Lint (ruff)`, `Tests (Python 3.11)`, `Tests (Python 3.12)`) | Impossible de fusionner une PR dont le lint ou les tests échouent. |
| Require branches to be up to date before merging | Les tests ont tourné sur le code tel qu'il sera après fusion, pas sur une base obsolète. |
| Block force pushes | Empêche la réécriture de l'historique (perte de commits, effacement de traces). |
| Restrict deletions | Empêche la suppression accidentelle ou malveillante de `main`. |
| Bypass list vide | Personne, administrateur compris, ne peut contourner les règles. |

PR bloquée tant qu'aucune approbation n'a été donnée :

![Revue requise](captures/01-pr-regles-revue-requise.png)

### Preuve du refus de push direct (capture)

![Push direct refusé](captures/08-push-direct-refuse.png)

### CODEOWNERS et modèle de Pull Request

- **`.github/CODEOWNERS`** : toute modification demande la revue du binôme ; `.github/workflows/` est réservé à un responsable unique, car modifier la CI peut désactiver tous les contrôles.
- **`.github/pull_request_template.md`** : chaque PR décrit le besoin, les changements, la façon de tester et l'impact sécurité (secrets, dépendances).

Ajoutés via la PR #4 `chore/regles-contribution`, relue et commentée par le binôme avant approbation et fusion :

![Commentaire et approbation](captures/02-pr-regles-commentaire-approbation.png)

### PR « priorité »

- Ajout d'un champ `priority` (`basse`, `normale`, `haute`, défaut `normale`) ; une valeur invalide renvoie une erreur 400.
- Commits au format Conventional Commits : `feat: ajout du champ priorite`, `fix: lint ruff et correction de create_task`.
- Tests ajoutés : `test_priorite_par_defaut`, `test_priorite_invalide_refusee`, `test_priorite_valide_acceptee`.
- Revue : le binôme a approuvé la PR ; le commentaire de revue a été ajouté après la fusion (oubli corrigé). La revue avec commentaire avant approbation a bien été appliquée sur la PR #4 (voir capture 02).

![PR priorité approuvée](captures/03-pr-priorite-approuvee.png)

### Workflow GitHub Actions

`.github/workflows/ci.yml` :

- `permissions: contents: read` : moindre privilège, une action compromise ne peut rien pousser.
- Job `Lint (ruff)` puis job `Tests` avec `needs: lint` : on ne lance pas les tests si le code ne passe pas le lint.
- Matrice Python 3.11 et 3.12 : l'application est vérifiée sur les deux versions.
- Rapport JUnit archivé avec `actions/upload-artifact@v4` et `if: always()` : disponible même (surtout) en cas d'échec.
- `concurrency` + `cancel-in-progress` : une exécution obsolète est annulée quand un nouveau commit arrive sur la même branche.

Exécution #7 : 3 jobs au vert, 2 artefacts JUnit, durée totale 29 s (lint 10 s).

![Workflow lint, matrice et artefacts](captures/07-workflow-lint-matrice-artefacts.png)

### Durée du pipeline avant / après cache

Étape `pip install -r requirements-dev.txt` :

| Exécution | Run | `pip install` |
|---|---|---|
| Sans cache | test: casse volontaire (job `test`) | 2 s |
| Cache, 1er passage | CI #7 (job `Lint (ruff)`) | 3 s |
| Cache, 2e passage | CI #10 (job `Lint (ruff)`) | 3 s |

**Analyse :** le cache fonctionne (tous les paquets apparaissent en « Using cached » dans les logs), mais il n'apporte pas de gain mesurable ici. Le projet n'a qu'une vingtaine de dépendances légères (environ 15 Mo, dont 11 Mo pour ruff), que les runners GitHub téléchargent très vite : restaurer le cache prend à peu près le temps qu'il fait gagner, et les écarts de 1 s relèvent de la variabilité des runners. Le cache devient rentable sur des projets aux dépendances nombreuses ou lourdes (pandas, numpy…), où l'installation prend plusieurs dizaines de secondes. Il reste utile ici pour réduire la dépendance au réseau et à la disponibilité de PyPI.

### Analyse de l'échec (test cassé volontairement)

- `test_health` modifié pour attendre `"status" == "ko"`.
- Le check `CI / test` échoue après 8 s d'exécution ; la croix rouge apparaît sur la PR moins d'une minute après le push.
- Ligne de cause dans les logs : `FAILED tests/test_tasks.py::test_health - AssertionError: assert 'ok' == 'ko'`. C'est le test qui est faux, pas l'application.
- Correction par `git revert HEAD` (jamais de push forcé : l'historique garde la trace de l'erreur et de sa correction), retour au vert.

La PR en échec ne peut pas être fusionnée, le bouton Merge est grisé :

![PR bloquée par un check en échec](captures/06-pr-test-casse-bloquee.png)

### Difficultés rencontrées

- **Rulesets sur dépôt privé** : GitHub n'applique les rulesets d'un dépôt privé qu'avec une offre payante ; une fois ce point réglé, les règles sont bien appliquées (voir captures 01 et 06).
- **Mauvais `git revert`** : le revert a annulé le commit du nouveau workflow au lieu du test cassé ; les checks requis restaient en attente (« Waiting for status to be reported »). Corrigé en annulant le revert (commit `Reapply`).
- **Checks requis absents d'une branche** : une branche créée avant l'ajout du nouveau workflow restait bloquée ; résolu avec « Update branch » après fusion du workflow sur `main`.
- **Lint** : ligne trop longue (E501) et fin de fichier manquante (W292) corrigées ; une ligne mal indentée sous un `return` rendait `priority` indéfini.
- **Indentation YAML** du workflow à corriger (étapes et bloc `with:`).

### Points de vigilance relevés dans le code

- `/tasks/search` : requête SQL par concaténation, donc injection SQL possible. Correction : `LIKE ?` paramétré.
- `/tasks/import` : `yaml.load(..., Loader=yaml.Loader)` peut exécuter du code. Correction : `yaml.safe_load`.

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
