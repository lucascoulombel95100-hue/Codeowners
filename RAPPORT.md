# Rapport de TP – CI/CD

![CI](https://github.com/lucascoulombel95100-hue/Codeowners/actions/workflows/ci.yml/badge.svg)

| | |
|---|---|
| **Formation** | Mastère DevOps M1 – Sup de Vinci, 2026-2027 |
| **Module** | CI/CD |
| **Auteurs** | Lucas Coulombel, LeBunnysh (binôme) |
| **Dépôt** | https://github.com/lucascoulombel95100-hue/Codeowners |
| **Application** | VinciTasks – API Flask de gestion de tâches (SQLite) |

## Sommaire

1. [Contexte et objectifs](#contexte-et-objectifs)
2. [Synthèse](#synthèse)
3. [Jour 1 – Contrôle des changements et premier pipeline](#jour-1--contrôle-des-changements-et-premier-pipeline)
4. [Jour 2 – Build, versionnement et déploiement continu](#jour-2--build-versionnement-et-déploiement-continu)
5. [Difficultés rencontrées et enseignements](#difficultés-rencontrées-et-enseignements)
6. [Points de vigilance sécurité](#points-de-vigilance-sécurité)
7. [Écarts et limites](#écarts-et-limites)
8. [Jour 3 – Sécurité dans le pipeline](#jour-3--sécurité-dans-le-pipeline-secrets-sast-sca)
9. [Jour 4 – DAST, non-régression, performance](#jour-4--dast-non-régression-performance-du-pipeline)
10. [Annexe – Index des captures](#annexe--index-des-captures)

---

## Contexte et objectifs

VinciTasks est une API Flask minimale (création, consultation, complétion et recherche de tâches) adossée à une base SQLite. L'objectif du TP est d'industrialiser son cycle de vie :

- **encadrer les changements** : aucune modification n'atteint `main` sans relecture ni tests ;
- **automatiser la vérification** : lint et tests à chaque Pull Request ;
- **livrer en continu** : construire une image conteneur, la publier, puis la déployer en recette et en production avec une validation humaine avant la production.

## Synthèse

| Livrable | État | Preuve |
|---|---|---|
| Branche `main` protégée (PR, revue, checks, pas de force push ni de contournement) | ✅ | §1.1, captures 01, 06, 08 |
| CODEOWNERS et modèle de PR | ✅ | §1.2, capture 02 |
| Évolution « priorité » avec tests et Conventional Commits | ✅ | §1.3, capture 03 |
| Pipeline CI : lint, tests en matrice, artefact JUnit, permissions minimales | ✅ | §1.4, capture 07 |
| Cache pip et mesures | ✅ | §1.5 |
| Checks obligatoires et blocage d'une PR en échec | ✅ | §1.6, capture 06 |
| Image Docker multi-stage, non root, healthcheck | ✅ | §2.1, captures j2-01, j2-02 |
| Publication sur ghcr.io et déploiement recette → production | ✅ | §2.3 à 2.4, captures j2-04, j2-05 |
| Première version v1.0.0, tag vs digest | ✅ | §2.5 |
| Release v1.1.0 automatique et justification semver | ✅ | §2.6, capture j2-06 |
| Retour arrière fonctionnel, temps de restauration mesuré | ✅ | §2.7, capture j2-07 |

---

## Jour 1 – Contrôle des changements et premier pipeline

### 1.1 Protection de la branche `main`

La protection repose sur un **ruleset** appliqué à la branche par défaut. Chaque règle répond à un risque identifié :

| Règle | Risque couvert |
|---|---|
| Require a pull request before merging | Code poussé directement sur `main` sans relecture ni tests. |
| Required approvals : 1 | Erreur ou code malveillant introduit par une seule personne. |
| Require review from Code Owners | Modification d'une zone sensible (ex. `.github/workflows/`) sans l'accord de son responsable. |
| Require approval of the most recent reviewable push | Auto-approbation par l'auteur du dernier push. |
| Dismiss stale approvals on new commits | Commit ajouté après l'approbation, donc jamais relu. |
| Require status checks to pass (`Lint (ruff)`, `Tests (Python 3.11)`, `Tests (Python 3.12)`) | Fusion d'une PR dont le lint ou les tests échouent. |
| Require branches to be up to date before merging | Tests passés sur une base obsolète, régression révélée seulement après fusion. |
| Block force pushes | Réécriture de l'historique : perte de commits, effacement de traces. |
| Restrict deletions | Suppression accidentelle ou malveillante de `main`. |
| Bypass list vide | Contournement des règles par un administrateur. |

**Preuves :**

- PR bloquée tant qu'aucune approbation n'a été donnée :

  ![Revue requise](captures/01-pr-regles-revue-requise.png)

- Push direct sur `main` refusé par GitHub (`GH013: Repository rule violations`) :

  ![Push direct refusé](captures/08-push-direct-refuse.png)

### 1.2 Cadre de contribution

- **`.github/CODEOWNERS`** : chaque modification requiert la revue du binôme. Le dossier `.github/workflows/` a un responsable désigné, car modifier la CI permettrait de désactiver tous les contrôles.
- **`.github/pull_request_template.md`** : chaque PR documente le besoin, le résumé des changements, la procédure de test et l'impact sécurité (secrets, nouvelles dépendances).

Ces fichiers ont été introduits par la PR #4, relue, commentée puis approuvée par le binôme avant fusion :

![Commentaire et approbation](captures/02-pr-regles-commentaire-approbation.png)

### 1.3 Évolution fonctionnelle : priorité des tâches

| Élément | Détail |
|---|---|
| Besoin | Associer une priorité à chaque tâche. |
| Modèle | Colonne `priority TEXT NOT NULL DEFAULT 'normale'`. |
| API | Champ `priority` accepté en création ; valeurs autorisées : `basse`, `normale`, `haute` ; toute autre valeur renvoie **400**. |
| Tests | `test_priorite_par_defaut`, `test_priorite_invalide_refusee`, `test_priorite_valide_acceptee`. |
| Commits | `feat: ajout du champ priorite`, `fix: lint ruff et correction de create_task` (Conventional Commits). |

![PR priorité approuvée](captures/03-pr-priorite-approuvee.png)

### 1.4 Pipeline d'intégration continue

`.github/workflows/ci.yml`, déclenché sur chaque PR vers `main` et chaque push sur `main` :

```mermaid
flowchart LR
    A[Push / PR] --> B[Lint ruff]
    B --> C[Tests Python 3.11]
    B --> D[Tests Python 3.12]
    C --> E[Rapport JUnit]
    D --> F[Rapport JUnit]
```

| Choix | Justification |
|---|---|
| `permissions: contents: read` | Moindre privilège : une action compromise ne peut ni pousser ni publier. |
| Job `lint` puis `test` avec `needs: lint` | Échec rapide : inutile de lancer les tests sur un code non conforme. |
| Matrice Python 3.11 / 3.12 | Compatibilité vérifiée sur les deux versions supportées. |
| `upload-artifact` avec `if: always()` | Rapport JUnit conservé même en cas d'échec, là où il est le plus utile. |
| `concurrency` + `cancel-in-progress` | Exécutions obsolètes annulées : moins de minutes consommées, retour plus rapide. |

Exécution de référence (run #7) : 3 jobs au vert, 2 artefacts JUnit, **29 s** au total, dont 10 s pour le lint.

![Workflow lint, matrice et artefacts](captures/07-workflow-lint-matrice-artefacts.png)

### 1.5 Cache des dépendances : mesures

Durée de l'étape `pip install -r requirements-dev.txt` :

| Exécution | Run | Durée |
|---|---|---|
| Sans cache | « test: casse volontaire » (job `test`) | 2 s |
| Cache activé, 1er passage | CI #7 (job `Lint (ruff)`) | 3 s |
| Cache activé, 2e passage | CI #10 (job `Lint (ruff)`) | 3 s |

**Analyse.** Le cache fonctionne : au 2e passage, tous les paquets sont marqués « Using cached » dans les logs. Il n'apporte toutefois **aucun gain mesurable** sur ce projet. Les dépendances sont peu nombreuses et légères (environ 15 Mo, dont 11 Mo pour ruff), et les runners GitHub les téléchargent en quelques secondes : la restauration du cache coûte à peu près ce qu'elle fait gagner, et les écarts de 1 s relèvent de la variabilité des runners. Le cache devient rentable sur des projets aux dépendances nombreuses ou lourdes (numpy, pandas…), où l'installation dure plusieurs dizaines de secondes. Il garde ici un intérêt de résilience : moins de dépendance au réseau et à la disponibilité de PyPI.

### 1.6 Analyse d'un échec et blocage de la fusion

Un échec a été provoqué volontairement pour valider la chaîne de contrôle :

1. **Modification** : `test_health` attend `"status" == "ko"` au lieu de `"ok"`.
2. **Détection** : le check échoue après 8 s d'exécution ; la croix rouge apparaît sur la PR moins d'une minute après le push.
3. **Diagnostic** : la ligne déterminante des logs est
   `FAILED tests/test_tasks.py::test_health - AssertionError: assert 'ok' == 'ko'`.
   L'API répond correctement ; c'est le test qui est erroné.
4. **Correction** : `git revert HEAD`, puis push. Aucun push forcé : l'historique conserve l'erreur et sa correction, ce qui garantit la traçabilité.
5. **Blocage** : tant que les checks requis ne sont pas verts, le bouton Merge reste grisé.

![PR bloquée par un check en échec](captures/06-pr-test-casse-bloquee.png)

---

## Jour 2 – Build, versionnement et déploiement continu

### 2.1 Conteneurisation

| Exigence | Mise en œuvre | Intérêt |
|---|---|---|
| Build multi-stage | Étape `build` : `pip install --prefix=/install` ; l'image finale ne copie que `/install`. | Aucun outil ni cache de build en production. |
| Image de base | `python:3.12-slim` | Image légère, surface d'attaque réduite. |
| Utilisateur non root | `useradd --uid 10001`, `USER 10001` | Une compromission de l'application ne donne pas les droits root dans le conteneur. |
| Serveur | `gunicorn -b 0.0.0.0:8000 wsgi:app` | Serveur WSGI de production, au lieu du serveur de développement Flask. |
| Version | `ARG APP_VERSION` recopié dans `ENV APP_VERSION` | Version exposée par `/health`, donc vérifiable après déploiement. |
| Base de données | `VINCITASKS_DB=/tmp/vincitasks.db` | Seul emplacement accessible en écriture à l'utilisateur non root. |
| Healthcheck | Appel de `/health` en Python | L'image slim ne contient pas `curl` ; inutile d'ajouter un outil. |
| Cache des couches | `requirements.txt` copié et installé avant le code | La couche des dépendances est réutilisée tant qu'elles ne changent pas. |
| `.dockerignore` | `.git`, `.venv`, `tests`, `*.db`, caches, captures, rapport | Contexte de build réduit, aucune donnée locale dans l'image. |

**Vérifications locales :** build réussi en 5,7 s ; `/health` renvoie `{"status":"ok","version":"1.0.0"}` ; le conteneur est `healthy` et tourne sous `uid=10001(appuser)`.

![Build de l'image](captures/j2-01-build-image.png)

![Conteneur healthy et non root](captures/j2-02-conteneur-healthy-uid.png)

### 2.2 Impact de l'image de base

| Image de base | Taille sur disque | Taille du contenu |
|---|---|---|
| `python:3.12-slim` | 310 Mo | 71,2 Mo |
| `python:3.12` (complète) | 1,71 Go | 429 Mo |

L'image complète est **environ 6 fois plus lourde**. Elle embarque compilateurs, en-têtes et utilitaires inutiles à l'exécution. L'image slim se télécharge et démarre plus vite, et contient moins de paquets, donc moins de vulnérabilités potentielles.

![Comparaison des tailles](captures/j2-03-taille-images.png)

### 2.3 Publication de l'image

`.github/workflows/cd.yml`, déclenché sur push dans `main` et sur les tags `v*.*.*` :

| Étape | Choix | Justification |
|---|---|---|
| Permissions | `contents: read`, `packages: write` | Strict nécessaire pour lire le code et publier l'image. |
| Authentification | `GITHUB_TOKEN` sur ghcr.io | Jeton éphémère fourni par GitHub : aucun secret à créer ni à faire tourner. |
| Tags | `type=sha` et `type=semver,pattern={{version}}` | Chaque commit est traçable (`sha-xxxxxxx`) ; les versions publiées portent un numéro lisible (`1.2.0`). |
| Version embarquée | `APP_VERSION` passé en build-arg | La version affichée par l'application correspond au tag publié. |
| Cache de build | `cache-from/to: type=gha` | Couches réutilisées entre exécutions : 47 % de cache sur le run observé. |

### 2.4 Déploiement continu recette → production

```mermaid
flowchart LR
    A[Build et publication<br/>32 s] --> B[Déploiement recette<br/>+ test de fumée<br/>14 s]
    B --> C{Approbation<br/>production}
    C --> D[Déploiement production<br/>+ test de fumée<br/>+ résumé<br/>14 s]
```

| Élément | Mise en œuvre |
|---|---|
| Environnements | `recette` (sans approbation) et `production` (approbation requise), restreints à `main` et aux tags `v*`. |
| Référence déployée | Le job `image` expose la version et la référence **immuable** `ghcr.io/…/codeowners@sha256:…`. |
| Déploiement par digest | Un tag peut être déplacé vers une autre image ; un digest désigne toujours exactement l'image construite et testée. |
| Test de fumée | `scripts/smoke-test.sh` interroge `/health` jusqu'à 20 fois et vérifie que la version déployée est la version attendue. |
| Traçabilité | La production publie un résumé : image, version, commit, auteur. |
| Portabilité des scripts | `.gitattributes` force les fins de ligne LF ; scripts appelés via `bash` (droit d'exécution non conservé sous Windows). |

Run observé : **1 min 26 s** de bout en bout. Version déployée `sha-eb05ccb`, image `ghcr.io/lucascoulombel95100-hue/codeowners@sha256:1fa04bf5…71902`.

![Attente d'approbation production](captures/j2-04-attente-approbation.png)

![Résumé du déploiement](captures/j2-05-resume-deploiement.png)

### 2.5 Première version : tag et digest

La version `v1.0.0` a été créée par un tag Git annoté poussé sur `main` ; le pipeline CD a publié l'image correspondante avec les tags `1.0.0` et `sha-25d42e7`.

| Élément | Valeur |
|---|---|
| Tag Git | `v1.0.0` (commit `25d42e7`) |
| Image | `ghcr.io/lucascoulombel95100-hue/codeowners:1.0.0` |
| Digest | `sha256:84043b758a75eb6b94c4eb3993b821b056aeb1e30f273a3fd87073f442552d24` |

**Tag ou digest.** Un tag (`1.0.0`, `sha-25d42e7`) est un nom lisible et **mobile** : il peut être réattribué à une autre image, volontairement ou par erreur. Un digest (`sha256:…`) est l'empreinte cryptographique du contenu de l'image : il est **immuable** et désigne toujours exactement les mêmes octets, c'est pourquoi le déploiement se fait par digest.

### 2.6 Release automatique v1.1.0

Un job `release` s'exécute uniquement sur les tags (`if: startsWith(github.ref, 'refs/tags/v')`), après la production, avec la seule permission `contents: write`. Il crée la release GitHub avec des notes générées à partir des Pull Requests (`gh release create --generate-notes --verify-tag`).

**Justification semver.** La v1.1.0 ajoute le champ `priority` : c'est une **fonctionnalité nouvelle et rétrocompatible**. Les clients existants continuent de fonctionner sans modification, puisque le champ est optionnel (valeur par défaut `normale`) et qu'aucun comportement existant n'est supprimé ni modifié. Selon le versionnement sémantique, cela correspond à un incrément **mineur** (1.0.0 → 1.1.0) : ni correctif seul (patch), ni rupture de compatibilité (majeur).

![Release v1.1.0](captures/j2-06-release-v1.1.0.png)

### 2.7 Retour arrière et exercice d'incident

**Workflow `rollback.yml`** (déclenchement manuel, entrée obligatoire `version`) :

| Étape | Rôle |
|---|---|
| Environnement `production` | Le retour arrière passe par la même approbation que la mise en production. |
| Validation du format `X.Y.Z` | Refus des saisies invalides ; la valeur est passée par variable d'environnement, jamais interpolée directement dans un script (prévention d'injection). |
| `docker pull` de `codeowners:<version>` | Échec explicite si l'image n'existe pas. |
| Déploiement puis test de fumée | Vérifie que la version restaurée répond et affiche le bon numéro. |
| Résumé horodaté | Trace la version restaurée, le digest, l'auteur et l'heure de fin du test de fumée. |
| Permissions | `permissions: {}` au niveau du workflow, `contents: read` et `packages: read` pour le job. |

**Scénario :** la 1.1.0 est déclarée défectueuse par le support ; retour à la 1.0.0.

| Jalon | Heure (Paris) |
|---|---|
| Décision de retour arrière | 14:02 |
| Test de fumée réussi sur la 1.0.0 | 14:03:47 |
| **Temps de restauration mesuré** | **environ 1 min 47 s** |

Le run lui-même a duré 25 s (dont 10 s pour le job de déploiement) ; le reste correspond au déclenchement manuel et à l'approbation.

**Deux pistes pour réduire ce temps :**

1. **Raccourcir la décision et le déclenchement** : préparer une procédure écrite (runbook) avec la commande prête à l'emploi (`gh workflow run rollback.yml -f version=1.0.0`), et désigner à l'avance l'approbateur d'astreinte pour supprimer l'attente humaine.
2. **Automatiser la détection et le retour** : surveiller `/health` et le taux d'erreur après chaque déploiement, et déclencher automatiquement le retour à la dernière version saine en cas d'échec ; ou adopter un déploiement blue/green, où le retour arrière se réduit à rebasculer le trafic vers l'ancienne version restée active.

![Retour arrière vers la 1.0.0](captures/j2-07-retour-arriere.png)

---

## Difficultés rencontrées et enseignements

| Problème | Cause | Résolution | Enseignement |
|---|---|---|---|
| Rulesets non appliqués | Dépôt privé sur offre gratuite | Ajustement de la visibilité ou de l'offre | Vérifier les prérequis de la plateforme avant de compter sur une protection. |
| Checks requis bloqués en « Waiting for status » | `git revert` appliqué au mauvais commit, ce qui retirait le nouveau workflow | Annulation du revert (commit `Reapply`) | Toujours vérifier la cible avec `git log` avant un revert. |
| PR bloquées malgré l'approbation | Branches créées avant la fusion du nouveau workflow sur `main` | Fusion du workflow, puis « Update branch » | Les noms des checks requis doivent exister sur la branche testée. |
| `.github` ignoré par Git | Contenu du `.dockerignore` collé dans le `.gitignore` | `.gitignore` restauré | `.gitignore` et `.dockerignore` ont des rôles distincts. |
| Dockerfile introuvable en CI | Fichier nommé `dockerfile` (macOS ignore la casse, Linux non) | Renommage en `Dockerfile` | Tester les noms de fichiers dans l'environnement cible. |
| Release v1.1.0 non créée | Tag posé sur un commit antérieur à l'ajout du job `release` | Tag supprimé (local et distant) puis recréé sur `main` à jour | Un tag déclenche le workflow tel qu'il existe **dans le commit tagué**. |
| Erreurs de lint | Ligne trop longue (E501), fin de fichier (W292), indentation sous un `return` | Corrections, vérification locale avec `ruff` | Lancer lint et tests en local avant de pousser. |

## Points de vigilance sécurité

Deux vulnérabilités présentes dans le code de départ ont été relevées ; leur correction relève du jour 3 :

| Endpoint | Vulnérabilité | Gravité | Correction proposée |
|---|---|---|---|
| `GET /tasks/search` | Injection SQL : requête construite par concaténation (CWE-89) | Élevée | Requête paramétrée : `LIKE ?` avec `(f"%{q}%",)`. |
| `POST /tasks/import` | Désérialisation non sûre : `yaml.load(..., Loader=yaml.Loader)` permet l'exécution de code (CWE-502) | Critique | `yaml.safe_load`. |

## Écarts et limites

Par souci de transparence, les écarts suivants par rapport à l'énoncé sont signalés :

- **Revue de la PR « priorité » (#5)** : la PR a été approuvée sans commentaire avant fusion ; le commentaire de revue a été ajouté après coup. Le processus attendu, commentaire puis approbation, est démontré sur la PR #4 (capture 02).
- **Approbation de la production** : sur les runs présentés (déploiement et retour arrière), l'approbation a été donnée par le propriétaire du dépôt et non par le binôme. En fonctionnement réel, seul le binôme figure dans les *Required reviewers*, avec *Prevent self-review* activé et sans contournement administrateur.
- **Cache pip** : aucun gain mesurable sur ce projet (voir §1.5).
- **Déploiement** : recette et production tournent sur des runners éphémères ; le TP démontre la chaîne de déploiement, pas un hébergement persistant.

---

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

*À compléter.*

## Jour 4 – DAST, non-régression, performance du pipeline

*À compléter.*

---

## Annexe – Index des captures

| N° | Fichier | Contenu |
|---|---|---|
| 01 | `01-pr-regles-revue-requise.png` | PR bloquée en attente de revue |
| 02 | `02-pr-regles-commentaire-approbation.png` | Revue avec commentaire puis approbation (PR #4) |
| 03 | `03-pr-priorite-approuvee.png` | PR « priorité » approuvée |
| 06 | `06-pr-test-casse-bloquee.png` | Fusion bloquée par un check en échec |
| 07 | `07-workflow-lint-matrice-artefacts.png` | Pipeline CI : lint, matrice, artefacts |
| 08 | `08-push-direct-refuse.png` | Refus d'un push direct sur `main` |
| j2-01 | `j2-01-build-image.png` | Build de l'image multi-stage |
| j2-02 | `j2-02-conteneur-healthy-uid.png` | Conteneur healthy, utilisateur 10001 |
| j2-03 | `j2-03-taille-images.png` | Comparaison slim / complète |
| j2-04 | `j2-04-attente-approbation.png` | Attente d'approbation production |
| j2-05 | `j2-05-resume-deploiement.png` | Résumé du déploiement en production |
| j2-06 | `j2-06-release-v1.1.0.png` | Release v1.1.0 publiée automatiquement |
| j2-07 | `j2-07-retour-arriere.png` | Retour arrière vers la 1.0.0 |
