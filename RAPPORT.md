# Rapport de TP – CI/CD

![CI](https://github.com/lucascoulombel95100-hue/Codeowners/actions/workflows/ci.yml/badge.svg)

| | |
|---|---|
| **Formation** | Mastère DevOps M1 – Sup de Vinci, 2026-2027 |
| **Module** | CI/CD |
| **Auteurs** | Lucas Coulombel et Mathis (« LeBunnysh » sur GitHub), en binôme |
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
- **livrer en continu** : construire une image conteneur, la publier, puis la déployer en recette et en production avec une validation humaine avant la production ;
- **sécuriser la chaîne** : secrets, code, dépendances et image contrôlés à chaque Pull Request ;
- **vérifier et mesurer** : tester l'application en fonctionnement (DAST, IAST), mesurer le pipeline (durées, DORA, SLO) et tirer les leçons d'un échec réel.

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
| Inventaire des secrets et procédure de remédiation | ✅ | §3.1, §3.2 |
| Secrets externalisés, détection sur 3 niveaux | ✅ | §3.3, §3.4, captures j3-01 à j3-06 |
| Workflows durcis, Dependabot | ✅ | §3.5, §3.6, captures j3-07, j3-08 |
| Pipeline de sécurité bloquant, problèmes détectés | ✅ | §3.7, §3.8, captures j3-09, j3-10 |
| Failles corrigées avec tests de non-régression (échec puis succès) | ✅ | §3.9, captures j3-11, j3-12 |
| Dépendances et image sans vulnérabilité, exception documentée | ✅ | §3.10, §3.11, captures j3-13, j3-14 |
| Matrice de conformité PSSI | ✅ | §3.12 |
| DAST OWASP ZAP après chaque déploiement, politique FAIL / WARN / IGNORE justifiée | ✅ | §4.1, captures j4-03, j4-06 |
| En-têtes de sécurité et tests de non-régression (rescan au vert) | ✅ | §4.2, captures j4-04 à j4-06 |
| Test IAST : échec sur le code de départ, succès après correction | ✅ | §4.3, captures j4-01, j4-02 |
| Durées mesurées avant / après, 4 optimisations | ✅ | §4.4 |
| Indicateurs DORA critiqués et SLO proposés | ✅ | §4.5 |
| Analyse d'un échec réel (5 pourquoi) et contrôle ajouté | ✅ | §4.6, captures j4-07 à j4-10 |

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

Deux vulnérabilités présentes dans le code de départ ont été relevées dès le jour 1 ; elles sont désormais détectées automatiquement par Bandit (voir §3.8) :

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

Objectif : démontrer, avant l'audit du RSSI, que le pipeline applique automatiquement la PSSI VinciTasks et en produit la preuve. Le RSSI soupçonnait la présence de secrets et de vulnérabilités dans le code : les deux soupçons sont confirmés ci-dessous.

### 3.1 Inventaire des secrets

**Outils :** `gitleaks git -v` (historique complet, 22 commits) en local et en CI, et `bandit` sur la version d'origine de `app/config.py`.

| Fichier et ligne | Règle gitleaks | Vrai secret ou faux positif ? | Justification |
|---|---|---|---|
| `app/config.py:8` – `SECRET_KEY` | aucune (non détecté) | **Vrai secret** | Clé de signature des sessions Flask : qui la connaît peut forger un cookie de session valide. |
| `app/config.py:9` – `STORAGE_ACCESS_KEY_ID` (`AKIA…`) | `aws-access-token` (CI uniquement) | **Vrai secret** | Identifiant de clé d'accès au stockage au format AWS ; associé à la clé secrète, il donne accès aux données. |
| `app/config.py:10` – `STORAGE_SECRET_ACCESS_KEY` | `generic-api-key` (entropie 5,13) | **Vrai secret** | Clé secrète du stockage : chaîne aléatoire de 40 caractères. |

Aucun faux positif : les trois valeurs sont des identifiants destinés à protéger l'application ou ses données.

**Comparaison des outils :**

| Secret | gitleaks local (8.30.1) | gitleaks CI (action v2) | bandit B105 |
|---|---|---|---|
| `SECRET_KEY` (l. 8) | ❌ | ❌ | ✅ |
| `STORAGE_ACCESS_KEY_ID` (l. 9) | ❌ | ✅ | ❌ |
| `STORAGE_SECRET_ACCESS_KEY` (l. 10) | ✅ | ✅ | ✅ |

**Les deux outils ne trouvent pas les mêmes choses, car ils ne regardent pas la même chose :**
- **bandit (B105)** analyse le **nom des variables** : il réagit aux mots `secret`, `password`, `token`… Il détecte `SECRET_KEY` et `STORAGE_SECRET_ACCESS_KEY`, mais pas `STORAGE_ACCESS_KEY_ID`, dont le nom ne contient aucun de ces mots. Il ne lit que le code actuel.
- **gitleaks** analyse la **valeur** (format connu, entropie) dans **tout l'historique Git**. Il détecte la clé aléatoire, mais pas `vinci-super-secret-key-2026`, trop lisible pour être repérée par l'entropie. La clé `AKIA…` n'est détectée qu'en CI : les règles diffèrent selon la version de l'outil.

**Conclusion :** aucun outil ne trouve les trois secrets seul. Il faut les **combiner**, fixer leur version, et garder la relecture humaine.

### 3.2 Procédure de remédiation (si les secrets étaient réels)

Rédigée avant toute modification du code. La règle **R1** impose une révocation sous **24 heures**.

| Ordre | Action | Pourquoi en premier ou à ce moment |
|---|---|---|
| 1 | **Révoquer immédiatement** les secrets exposés : désactiver la clé de stockage chez le fournisseur, changer `SECRET_KEY`. | Tant que le secret est valide, il est exploitable. Le retirer du code ne suffit pas : il est dans l'historique et a pu être copié. |
| 2 | **Générer de nouveaux secrets** et les stocker dans un coffre dédié (secrets d'environnement GitHub), jamais dans le code. | Rétablir le service sans recréer l'exposition (**R7**). |
| 3 | **Redéployer** l'application avec les nouveaux secrets ; invalider les sessions existantes (changer `SECRET_KEY` les invalide de fait). | Les sessions signées avec l'ancienne clé pourraient avoir été forgées. |
| 4 | **Prévenir** : le RSSI (incident de sécurité tracé), le responsable du service de stockage, l'équipe. Si des données personnelles ont pu être consultées, le DPO, qui évalue l'obligation de notification. | Coordination, traçabilité de l'incident, obligations réglementaires. |
| 5 | **Vérifier l'absence d'usage frauduleux** sur toute la période d'exposition (depuis le commit `df22169` du 30/11/2026) : journaux d'accès du stockage (connexions, IP, volumes téléchargés), journaux applicatifs (sessions anormales), alertes du fournisseur. | Savoir si l'incident est resté potentiel ou s'il y a eu compromission. |
| 6 | **Empêcher la récidive** : pre-commit gitleaks, scan en CI, Push protection (voir 3.4). | Détecter le prochain secret avant qu'il n'atteigne le dépôt. |

**Faut-il réécrire l'historique Git ?** (`git filter-repo`, BFG)

| | |
|---|---|
| **Avantages** | Le secret disparaît du dépôt : les scanners redeviennent propres et un nouveau clone ne le contient plus. |
| **Risques** | Tous les identifiants de commit changent ; il faut un push forcé sur `main`, interdit par nos règles (`Block force pushes`) ; les clones, branches et PR existants deviennent incohérents ; les tags et le lien avec les images déployées (`sha-xxxxxxx`) sont cassés. |
| **Ce que cela ne résout pas** | Le secret a déjà pu être copié : par un clone, un fork, un cache, un artefact de CI ou toute personne ayant eu accès au dépôt. Réécrire l'historique ne le « dés-expose » pas. **Seule la révocation protège réellement.** |

**Décision retenue :** pas de réécriture de l'historique. Les secrets sont considérés comme révoqués, et leurs empreintes sont listées dans `.gitleaksignore` avec leur date de révocation (voir 3.4). La réécriture ne se justifierait que pour des données qui ne peuvent pas être révoquées (par exemple des données personnelles).

### 3.3 Externalisation des secrets

- `app/config.py` : chaque valeur en dur est remplacée par `os.environ.get("NOM", "")`.
- Secret d'environnement `SECRET_KEY` créé dans **Settings › Environments › production**.
- Le secret suit la chaîne : coffre GitHub → `env:` de l'étape de déploiement → `docker run -e SECRET_KEY` → `os.environ.get` dans l'application. Le script ne contient que le **nom** du secret, jamais sa valeur, et GitHub masque la valeur dans les journaux (`***`).
- Les 9 tests passent toujours : sans variable d'environnement, l'application démarre avec une valeur vide.

![Secrets d'environnement production](captures/j3-05-secrets-environnement.png)

![Tests toujours au vert](captures/j3-06-tests-ok.png)

### 3.4 Détection des secrets : trois lignes de défense

| Niveau | Mécanisme | Moment |
|---|---|---|
| Poste du développeur | Hook **pre-commit gitleaks** | Avant le commit |
| Serveur GitHub | **Secret Protection** et **Push protection** | Au moment du push |
| Pipeline | Job **Secrets (gitleaks)** : sur chaque PR, chaque push sur `main`, en manuel et chaque lundi (scan complet) | Après le push |

**Le job échoue-t-il alors que les secrets ont été retirés ?** Sur une PR ou un push, **non** : `gitleaks-action` n'analyse que les **nouveaux commits**, et le secret se trouve dans un ancien commit (`df22169`). En revanche, le **scan complet de l'historique** (déclenchement manuel `workflow_dispatch` ou hebdomadaire `schedule`) **échoue** : retirer un secret du code ne l'efface pas de l'historique Git. Le scan complet en CI a détecté deux secrets (`aws-access-token` ligne 9 et `generic-api-key` ligne 10).

![Scan complet en échec : secrets dans l'historique](captures/j3-01-gitleaks-scan-complet-echec.png)

Les secrets ayant été révoqués, leurs empreintes sont ajoutées à `.gitleaksignore`, avec la date de révocation :

```
# STORAGE_ACCESS_KEY_ID (app/config.py) – révoqué le 2026-12-02
df2216963ce78c811d63a2e9216ffe999b0dbdd7:app/config.py:aws-access-token:9

# STORAGE_SECRET_ACCESS_KEY (app/config.py) – révoqué le 2026-12-02
df2216963ce78c811d63a2e9216ffe999b0dbdd7:app/config.py:generic-api-key:10
```

Seules ces empreintes précises sont ignorées : tout nouveau secret reste détecté.

![Scan après ajout du .gitleaksignore](captures/j3-02-gitleaks-scan-complet-ok.png)

**Pre-commit :** une tentative de commit d'un faux jeton `ghp_…` est refusée (règle `github-pat`) ; gitleaks masque la valeur (`REDACTED`) pour ne pas la recopier dans les journaux.

![Commit refusé par le hook pre-commit](captures/j3-03-pre-commit-refuse.png)

![Secret Protection et Push protection activés](captures/j3-04-secret-protection.png)

### 3.5 Durcissement des workflows

| Mesure | Mise en œuvre | Risque couvert |
|---|---|---|
| Moindre privilège | `permissions: {}` en tête de chaque workflow, puis droits job par job (`contents: read`, `packages: write` pour la publication, `security-events: write` pour Semgrep, `contents: write` pour la release) | Un job ou une action compromise ne peut faire que le strict nécessaire (**R7**). |
| Jeton non conservé | `persist-credentials: false` sur chaque `actions/checkout` | Le jeton Git n'est pas laissé sur le disque du runner, à portée des étapes suivantes. |
| Épinglage par SHA | Toutes les actions des workflows de sécurité, ainsi que `checkout` et `setup-python` partout, sont épinglées sur un SHA de commit vérifié (`git ls-remote`), la version étant en commentaire | Un tag est mobile : son propriétaire, ou un attaquant, peut le déplacer vers du code malveillant (attaque de la chaîne d'approvisionnement). |
| Pas d'injection dans `run:` | Aucun `${{ github.event… }}` dans un `run:` ; les valeurs du pipeline passent par `env:` et sont lues comme des variables du shell | Injection de commandes via du texte contrôlé par un utilisateur (titre de PR, nom de branche…). |

Semgrep a lui-même signalé l'usage de tags mobiles (`mutable-action-tag`) dans le nouveau `security.yml`, en citant la compromission de `trivy-action`. La remarque a été corrigée par épinglage SHA : l'analyse de sécurité s'applique aussi au pipeline.

![Alerte Semgrep sur les tags mobiles](captures/j3-08-semgrep-tag-mobile.png)

### 3.6 Dependabot

`.github/dependabot.yml` surveille chaque semaine trois écosystèmes : `pip`, `github-actions` et `docker`. Dependabot a ouvert 11 PR, qui ne sont pas encore fusionnées :

| Mise à jour | Type | Remarque |
|---|---|---|
| PyYAML 6.0.2 → 6.0.4, Jinja2 3.1.4 → 3.1.6 | Correctif | Faible risque, corrige des vulnérabilités (voir 3.8) |
| Werkzeug 3.0.3 → 3.1.9 | Mineure | Corrige 7 vulnérabilités (voir 3.8) |
| gunicorn 22.0.0 → 27.0.1 | **Majeure** | Changements incompatibles possibles : à tester en recette |
| ruff 0.7.4 → 0.17.6 (dev) | Mineure, gros écart | De nouvelles règles peuvent faire échouer le lint |
| Actions Docker (`build-push`, `setup-buildx`, `login`, `metadata`), `actions/checkout` 4.2.2 → 7.0.1 | Majeures | À valider une par une |
| Image `python` 3.12-slim → 3.15-slim | Majeure | Changement de version de Python : à tester |

Chaque PR Dependabot passe par la CI et le pipeline de sécurité comme une PR humaine, puis par une revue.

![PR ouvertes par Dependabot](captures/j3-07-dependabot-pr.png)

### 3.7 Pipeline de sécurité

`security.yml` est déclenché sur push sur `main`, sur les PR vers `main`, chaque lundi à 6 h et à la demande. Les cinq jobs tournent **en parallèle** :

| Job | Outil | Configuration | Bloquant ? | Règle PSSI |
|---|---|---|---|---|
| Secrets (gitleaks) | gitleaks | Historique complet (`fetch-depth: 0`) | Oui | R1 |
| SAST (Semgrep) | Semgrep (conteneur `semgrep/semgrep`) | `p/python` + `p/owasp-top-ten`, SARIF envoyé dans Security › Code scanning | Non (rapport) | R4 |
| SAST (Bandit) | Bandit | `--severity-level medium` | Oui | R4 |
| SCA (dépendances) | pip-audit + Trivy fs | Trivy : `HIGH,CRITICAL`, `ignore-unfixed` | Oui | R3 |
| Image (Trivy + SBOM) | Trivy image + SBOM CycloneDX | Mêmes seuils ; SBOM archivé **90 jours** | Oui | R5, R6, R10 |

Les étapes de rapport utilisent `if: always()` : même si pip-audit échoue, Trivy s'exécute, et le SBOM est produit même si le scan de l'image échoue. On obtient ainsi **tous** les résultats, pas seulement le premier.

### 3.8 Contrôles obligatoires et problèmes détectés

`Secrets (gitleaks)`, `SAST (Bandit)`, `SCA (dépendances)` et `Image (Trivy + SBOM)` sont ajoutés aux checks obligatoires de `main`, en plus du lint et des tests. Semgrep reste non bloquant, comme le demande l'énoncé.

![Checks obligatoires de main](captures/j3-09-checks-obligatoires.png)

Exécution sur le code actuel : le workflow **échoue**, comme attendu. Aucune PR ne peut plus être fusionnée tant que ces problèmes ne sont pas corrigés : ils le sont dans la branche `fix/securite` (voir 3.9 et 3.10).

![Pipeline de sécurité en échec sur le code actuel](captures/j3-10-securite-echec.png)

**Problèmes détectés :**

| Outil | Règle / identifiant | Fichier / composant | Sévérité | Description |
|---|---|---|---|---|
| Bandit | B608 (CWE-89) | `app/routes.py:71` | Moyenne | Injection SQL : la recherche concatène `q` dans la requête |
| Bandit | B506 (CWE-20) | `app/routes.py:78` | Moyenne | `yaml.load(..., Loader=yaml.Loader)` permet d'instancier des objets arbitraires |
| Bandit | B104 (CWE-605) | `wsgi.py:6` | Moyenne | Écoute sur toutes les interfaces, avec `debug=True` |
| pip-audit | PYSEC-2026-2151 | Flask 3.0.3 | Non affichée par l'outil | Corrigé en 3.1.3 |
| pip-audit | PYSEC-2026-1860, -2044, -2045, -2046, -2320, -3417, -4312 | Werkzeug 3.0.3 | Non affichée par l'outil | 7 vulnérabilités, corrigées au plus tard en 3.1.9 |
| pip-audit | PYSEC-2026-1471, -1472, -1475 | Jinja2 3.1.4 | Non affichée par l'outil | 3 vulnérabilités, corrigées en 3.1.6 |
| pip-audit | PYSEC-2026-1872, -1873, -2275 | requests 2.31.0 | Non affichée par l'outil | 3 vulnérabilités, corrigées en 2.33.0 |
| Trivy image | CVE-2026-124851 | `libzstd1` 1.5.7+dfsg-1 (image de base Debian 13) | **Haute** | Divulgation d'informations ; corrigé en 1.5.7+dfsg-1+deb13u1 |

Soit **3 anomalies de code**, **14 vulnérabilités uniques** dans 4 dépendances Python, et **1 vulnérabilité haute** dans l'image de base.

**Analyse :**
- Les outils sont **complémentaires** : Bandit vise le **code**, pip-audit et Trivy fs les **dépendances**, Trivy image le **système** de l'image.
- **pip-audit et Trivy fs divergent** sur `requirements.txt` : 14 vulnérabilités pour pip-audit, 0 pour Trivy au seuil HIGH/CRITICAL. pip-audit remonte toutes les sévérités, depuis sa propre base. Les deux sont utiles, mais le **seuil** de blocage doit être défini explicitement.
- La vulnérabilité de l'image ne vient pas du code mais de l'**image de base** : elle se corrige en reconstruisant sur une base à jour.
- Dependabot propose déjà les montées de version qui corrigent une grande partie des vulnérabilités de dépendances.

Les alertes Semgrep sont consultables dans **Security › Code scanning**.

### 3.9 Remédiation du code et tests de non-régression

Branche `fix/securite`. Méthode imposée : **le test d'abord**. On constate qu'il échoue sur l'ancien code, puis on corrige et on constate qu'il passe. Les tests sont dans `tests/test_security.py`.

| Faille | Test de non-régression | Correction |
|---|---|---|
| Injection SQL (B608) | `?q=' OR '1'='1` ne doit renvoyer **aucune** tâche | Requête paramétrée : `WHERE title LIKE ?` avec `(f"%{q}%",)` ; `q` est transmis comme donnée, jamais interprété comme du SQL |
| Désérialisation YAML (B506) | Un document `!!python/object/apply:os.system` doit être refusé (**400**) | `yaml.safe_load`, qui n'instancie que des types simples ; erreur YAML ou document qui n'est pas une liste → 400 |
| Serveur de développement (B104) | Pas de `debug=True` ni d'écoute sur `0.0.0.0` dans `wsgi.py` | `host="127.0.0.1"`, debug activé seulement si `FLASK_DEBUG=1` |

Deux tests de contrôle vérifient que la correction ne casse pas l'usage normal : une recherche légitime et l'import d'une liste YAML simple.

**Avant correction : 4 échecs, 2 succès.** L'injection renvoie bien la tâche « Tâche confidentielle », et l'import YAML malveillant est accepté (201).

![Tests de sécurité en échec sur l'ancien code](captures/j3-11-tests-securite-echec.png)

**Après correction : 6 succès sur 6**, l'ensemble de la suite passe (15 tests), et Bandit ne remonte plus aucune anomalie (`No issues identified`).

![Tests de sécurité au vert après correction](captures/j3-12-tests-securite-succes.png)

Le conteneur reste servi par gunicorn sur `0.0.0.0:8000` : c'est voulu, l'exposition étant contrôlée par Docker. Seul le serveur de développement Flask est concerné par B104.

### 3.10 Mise à jour des dépendances

| Paquet | Avant | Après | Vulnérabilités corrigées |
|---|---|---|---|
| Flask | 3.0.3 | 3.1.3 | 1 |
| Werkzeug | 3.0.3 | 3.1.9 | 7 |
| Jinja2 | 3.1.4 | 3.1.6 | 3 |
| requests | 2.31.0 | 2.33.0 | 3 |
| PyYAML | 6.0.2 | 6.0.4 | – (version proposée par Dependabot) |
| gunicorn | 22.0.0 | 22.0.0 | – (aucune vulnérabilité ; la version 27 est une montée majeure, à valider en recette) |

Les versions retenues sont celles indiquées par pip-audit et proposées par les PR Dependabot. Les 15 tests passent toujours avec ces versions.

**Image de base :** la vulnérabilité `CVE-2026-124851` (`libzstd1`) disposait d'un correctif Debian. Le `Dockerfile` applique désormais les mises à jour de sécurité du système dans l'image finale (`apt-get upgrade`, puis nettoyage du cache apt), avant le passage à l'utilisateur non root.

**Résultat :** `pip-audit` ne trouve plus aucune vulnérabilité, et Trivy ne trouve plus aucune vulnérabilité haute ou critique corrigeable, ni dans le système de l'image ni dans les paquets Python.

![pip-audit sans vulnérabilité](captures/j3-14-pip-audit-propre.png)

![Trivy : image sans vulnérabilité haute ou critique](captures/j3-13-trivy-image-propre.png)

### 3.11 Exception documentée (`.trivyignore`)

Après correction, aucune vulnérabilité ne reste sans correctif applicable : **aucune vulnérabilité réelle n'est ignorée**. Le fichier `.trivyignore` contient une exception **fictive et commentée**, pour démontrer le format exigé par la règle **R8** :

```
# Identifiant   : CVE-2026-00000
# Composant     : libexemple (image de base Debian)
# Justification : aucun correctif publié par Debian ; la fonction vulnérable n'est pas
#                 appelée par VinciTasks ; surveillance hebdomadaire par le scan planifié.
# Validé par    : RSSI VinciTasks (validation fictive), le 2026-12-02
# Expiration    : 2027-01-01 (30 jours)
# CVE-2026-00000 exp:2027-01-01
```

La syntaxe `exp:` de Trivy fait **expirer automatiquement** l'exception : passé la date, la vulnérabilité redevient bloquante. La limite de 30 jours est ainsi appliquée par l'outil, et pas seulement par la procédure.

### 3.12 Matrice de conformité PSSI

| Règle | Contrôle automatisé | Où dans le pipeline | Preuve produite | Limite ou risque résiduel |
|---|---|---|---|---|
| **R1** Aucun secret dans le code ni l'historique ; révocation sous 24 h | gitleaks (historique complet), pre-commit gitleaks, Secret Protection et Push protection | Poste du développeur ; push ; `security.yml` › `secrets` sur chaque PR, chaque push et chaque lundi | Commit refusé ; push refusé ; rapport SARIF gitleaks ; `.gitleaksignore` daté | Les détecteurs ont des **faux négatifs** (§3.1) ; la **révocation sous 24 h** reste une procédure humaine, non automatisée |
| **R2** Revue par une personne distincte et approbation tracée avant déploiement | Ruleset : PR obligatoire, 1 approbation, revue CODEOWNERS, pas d'auto-approbation ; environnement `production` avec reviewer obligatoire | GitHub (règles de `main`) ; `cd.yml` › `deploy-production` | Historique des PR et des revues ; journal des approbations de déploiement | Le propriétaire du dépôt a pu approuver lui-même des déploiements en production (§ Écarts) ; garantie complète seulement avec *Prevent self-review* et sans contournement administrateur |
| **R3** Aucune vulnérabilité haute ou critique corrigeable en production | pip-audit, Trivy fs, Trivy image (`HIGH,CRITICAL`, `ignore-unfixed`) ; Dependabot | `security.yml` › `sca` et `image` (checks obligatoires) ; PR Dependabot hebdomadaires | Journaux des jobs ; PR Dependabot ; check bloquant | Une CVE publiée **après** le déploiement n'est vue qu'au prochain scan (hebdomadaire) ; l'image déjà en production n'est pas rescannée en continu |
| **R4** Analyse de sécurité à chaque modification, anomalies moyennes ou plus bloquantes | Bandit `--severity-level medium` (bloquant) ; Semgrep `p/python` + `p/owasp-top-ten` (rapport) | `security.yml` › `bandit` et `sast`, sur chaque PR | Check Bandit ; alertes Semgrep dans Security › Code scanning | Semgrep **n'est pas bloquant** : une anomalie moyenne qu'il serait seul à voir ne bloque pas ; Bandit ne couvre que le Python |
| **R5** Image minimale, non root, analysée avant publication | Trivy image ; `Dockerfile` (`python:3.12-slim`, `USER 10001`, multi-stage) | `security.yml` › `image` sur chaque PR, avant la fusion qui déclenche la publication | Check Image ; test `docker exec … id` (jour 2) | Le scan porte sur l'image construite en PR et non sur celle publiée par `cd.yml` (même `Dockerfile`, mais build distinct) ; aucune vérification automatique du non-root (à ajouter) |
| **R6** SBOM produit et conservé pour chaque version | Trivy, format CycloneDX | `security.yml` › `image`, artefact `sbom-cyclonedx` | Fichier `sbom.cdx.json` archivé | SBOM produit dans `security.yml`, **pas** dans le job de release : il n'est pas attaché à chaque version publiée. Proposition : générer le SBOM dans `cd.yml` et l'ajouter aux assets de la release |
| **R7** Moindre privilège, secrets dans un coffre | `permissions: {}` puis droits par job ; `persist-credentials: false` ; actions épinglées par SHA ; secrets d'environnement GitHub | Tous les workflows ; Settings › Environments | Fichiers de workflow (revus) ; secrets masqués dans les journaux | Pas de contrôle automatique empêchant de réintroduire des droits trop larges (proposition : règle Semgrep ou outil `zizmor`) |
| **R8** Dérogation justifiée, validée par le RSSI, 30 jours maximum | `.trivyignore` avec `exp:` ; `.gitleaksignore` commenté | `security.yml` (lu par Trivy et gitleaks) ; revue CODEOWNERS des fichiers | Fichiers d'exception versionnés et datés | La **validation RSSI** n'est qu'un commentaire ; `.gitleaksignore` n'a pas d'expiration automatique. Proposition : rendre le RSSI code owner de ces fichiers |
| **R9** Tests de sécurité dynamiques en recette avant production | **Non couverte** | – | – | **Non couverte.** Proposition : ajouter un job DAST (OWASP ZAP, scan de base) sur l'application déployée en recette, entre `deploy-recette` et `deploy-production` (objet du jour 4) |
| **R10** Journaux et preuves conservés 90 jours | Rétention des artefacts `retention-days: 90` (SBOM) | `security.yml` › `image` | Artefacts horodatés ; historique des runs | Les autres artefacts (rapports JUnit, SARIF) gardent la rétention par défaut ; la conservation des journaux de runs dépend du paramètre du dépôt. Proposition : régler la rétention à 90 jours dans Settings › Actions et exporter les preuves vers un stockage dédié |

**Synthèse :** 9 règles sur 10 sont couvertes, au moins partiellement, par un contrôle automatisé ; **R9 n'est pas couverte**. Les principaux risques résiduels sont humains (révocation, validation RSSI, approbation par une personne distincte) ou liés à la temporalité des scans (vulnérabilités publiées après le déploiement).

### 3.13 Bilan Jour 3

| Règle PSSI | Avant | Après |
|---|---|---|
| R1 – Aucun secret dans le code ni l'historique | 3 secrets en dur | Secrets externalisés et révoqués ; détection sur 3 niveaux |
| R3 – Pas de vulnérabilité haute ou critique corrigeable | Non contrôlé ; 14 vulnérabilités dans les dépendances, 1 haute dans l'image | Contrôle bloquant ; dépendances et image corrigées (0 vulnérabilité) |
| R4 – Analyse de sécurité à chaque modification | Aucune ; 3 anomalies moyennes | Semgrep + Bandit à chaque PR, Bandit bloquant ; anomalies corrigées et couvertes par des tests |
| R5 – Image minimale, non root, analysée | Minimale et non root (jour 2) | Analysée par Trivy avant publication |
| R6 – SBOM par version | Absent | SBOM CycloneDX produit à chaque exécution |
| R7 – Moindre privilège, secrets en coffre | Partiel | `permissions: {}`, droits par job, secrets d'environnement |
| R8 – Dérogations encadrées | Aucun cadre | `.trivyignore` avec expiration automatique (format démontré) |
| R9 – Tests dynamiques en recette | Non couverte | Non couverte – proposée pour le jour 4 (DAST) |
| R10 – Preuves conservées 90 jours | Partiel | SBOM archivé 90 jours |

**Difficultés rencontrées :**

| Problème | Cause | Résolution |
|---|---|---|
| Scan gitleaks vert sur PR malgré des secrets dans l'historique | Seuls les nouveaux commits sont analysés sur PR et push | Ajout d'un scan complet manuel et hebdomadaire |
| Déploiement : `exec: "-e": executable file not found` | `-e SECRET_KEY` placé **après** l'image dans `docker run` (interprété comme la commande) | Options avant l'image, image en dernier |
| Production : `invalid reference format` | Argument `"..."` laissé dans `cd.yml` | Référence par digest restaurée |
| Job Image en échec en 2 s | Tag `0.28.0` inexistant (les tags de trivy-action sont préfixés `v`) | Épinglage sur un SHA vérifié |
| Fichiers non pris en compte | `dependabot.yml.yml`, `pull_request_template.md.save` | Renommage |

## Jour 4 – DAST, non-régression, performance du pipeline

Le jour 4 vérifie l'application **en fonctionnement** (DAST), verrouille les corrections par des **tests** (non-régression, IAST), **mesure** le pipeline (durées, DORA, SLO) et analyse un **échec réel** de la semaine.

### 4.1 Analyse dynamique (DAST) avec OWASP ZAP

Le workflow `.github/workflows/dast.yml` lance un scan **OWASP ZAP baseline** (exploration de l'API et analyse passive de chaque réponse).

| Élément | Choix | Justification |
|---|---|---|
| Déclenchement | `workflow_run` à la fin du workflow **CD** sur `main` ; `workflow_dispatch` ; chaque nuit à 02:30 UTC | Tester exactement la version qui vient d'être déployée ; relance manuelle ; détecter les nouvelles règles ZAP sans attendre un déploiement |
| Condition | Après un CD : seulement s'il a **réussi** et s'il a été lancé par un **push** (jamais par une PR) | Ne pas scanner une version qui n'est pas en production ; ne jamais exécuter de code non relu (voir l'alerte Semgrep ci-dessous) |
| Cible | Image construite à partir du commit déployé (`workflow_run.head_sha`), démarrée sur le runner ; une tâche est créée avant le scan | La recette du TP est un conteneur éphémère sur le runner : le DAST reconstruit la même image. La tâche évite d'analyser une liste vide |
| Politique | `zap-rules.tsv` : `FAIL`, `WARN` ou `IGNORE` par règle, avec une justification affichée dans le journal | Décision explicite, versionnée et relue en PR |
| Preuves | Tableau des alertes dans le résumé du run (`scripts/resume_zap.py`) ; rapports HTML et JSON archivés **90 jours** | PSSI R10 ; lecture du résultat sans télécharger l'artefact |
| Durcissement | `permissions: contents: read`, `persist-credentials: false`, actions épinglées par SHA, `timeout-minutes: 15`, `concurrency` | Même niveau que les autres workflows (jour 3) |

**Scan avant correction** (DAST #1, capture j4-03) : lancé automatiquement **4 s** après la fin du CD #19 (commit `1feec00`), durée **1 min 14 s**, **en échec** : 5 alertes, dont une règle `FAIL`. Chaque alerte a reçu une décision justifiée ; toute alerte nouvelle reste `WARN` par défaut (visible, non bloquante) jusqu'à décision.

| Règle ZAP | Alerte (risque) | Réponses concernées | Décision : scan #1 → politique corrigée | Justification (PSSI R9) |
|---|---|---|---|---|
| 10021 | `X-Content-Type-Options` absent (faible) | `/tasks` | `FAIL` → `FAIL` | Correctif d'un seul en-tête ; la règle reste bloquante pour empêcher toute régression |
| 10038 | CSP absente (moyen) | `/`, `/sitemap.xml` : pages 404 HTML de Flask | `WARN` → **`FAIL`** | Risque XSS sur les pages HTML ; une fois `default-src 'none'` en place, la règle devient bloquante pour verrouiller le correctif |
| 90004 | `Cross-Origin-Resource-Policy` absent (faible) | `/tasks` | `WARN` (défaut) → `WARN` | Corrigé (`same-origin`) ; non bloquante car la règle couvre aussi COEP/COOP, sans objet pour une API JSON ; la régression est couverte par `tests/test_en_tetes.py` |
| 10063 | `Permissions-Policy` absent (faible) | `/`, `/robots.txt`, `/sitemap.xml` : pages 404 | `WARN` (défaut) → `WARN` | **Risque accepté** : seules les pages d'erreur HTML sont concernées et l'API n'utilise aucune fonctionnalité du navigateur ; à réévaluer si l'API sert un jour du HTML |
| 10049 | Contenu stockable en cache (informatif) | 4 réponses | `IGNORE` → `IGNORE` | Information, pas une vulnérabilité ; après correctif, `no-store` est le comportement attendu |

Le run signale aussi que `actions/checkout` et `actions/upload-artifact` ciblent Node.js 20, désormais déprécié : leur mise à jour est proposée par Dependabot (PR #25) et fait partie des prochaines étapes.

**Une alerte Semgrep a bloqué notre propre PR.** À l'ouverture de la PR #38, Semgrep a signalé `workflow-run-target-code-checkout` sur `dast.yml` : un workflow `workflow_run` qui récupère le code du run déclencheur peut exécuter le code d'une PR externe avec les secrets du dépôt (attaque *pwn request*). La règle « conversations résolues » du ruleset a bloqué la fusion jusqu'à une décision. Analyse : le workflow **CD** ne se déclenche que sur un push vers `main` et `workflow_run` est filtré sur `main` ; le commit analysé a donc déjà été relu et fusionné, et le job DAST n'a ni secret ni droit d'écriture. Décision : alerte rejetée comme **faux positif**, avec justification. Dans la PR suivante, la garantie est rendue explicite dans le code (`github.event.workflow_run.event == 'push'`) et l'exception est documentée sur la ligne concernée (`# nosemgrep:` + commentaire), comme une dérogation PSSI R8 : visible, justifiée et relue.

### 4.2 Correction et non-régression : en-têtes de sécurité

Les en-têtes sont ajoutés par un hook `@app.after_request` déclaré dans `create_app` (`app/__init__.py`). Déclaré sur l'application et non sur le blueprint, il s'applique **à toutes les réponses**, y compris les erreurs 404, 405 et 500 produites par Flask, que ZAP analyse aussi (`robots.txt`, `sitemap.xml`).

| En-tête | Valeur | Protection |
|---|---|---|
| `X-Content-Type-Options` | `nosniff` | Le navigateur respecte le `Content-Type` annoncé (pas de *MIME sniffing*) |
| `Content-Security-Policy` | `default-src 'none'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'` | Une API JSON ne charge aucune ressource, ne s'affiche jamais dans un cadre et ne soumet aucun formulaire |
| `Cache-Control` | `no-store` | Les données des tâches ne sont conservées par aucun cache |
| `X-Frame-Options` | `DENY` | Clickjacking, pour les navigateurs anciens |
| `Referrer-Policy` | `no-referrer` | Aucune URL de l'API transmise à un site tiers |
| `Cross-Origin-Resource-Policy` | `same-origin` | Les réponses ne peuvent pas être chargées par une autre origine |

**Démarche TDD.** `tests/test_en_tetes.py` vérifie ces en-têtes sur **8 réponses** de natures différentes : 200, 201, 400, 404 applicative, 404 produite par Flask (page HTML), 405. Écrit avant le correctif, il échoue sur les 8 cas (capture j4-04) ; après le correctif, les 8 cas passent et la suite complète aussi (capture j4-05).

**Rescan** (DAST #2, capture j4-06) : lancé automatiquement après le CD #20, **succès** en 1 min 12 s. Les alertes 10021, 10038 et 90004 ont disparu ; il reste **10063** `Permissions-Policy` (`WARN`, risque accepté et justifié) et **10049**, devenue « Non-Storable Content » (`IGNORE`) : c'est justement la preuve que `no-store` est appliqué. Une fois le correctif en place, la politique `zap-rules.tsv` est durcie : 10038 passe de `WARN` à `FAIL` pour verrouiller la CSP, 90004 et 10063 reçoivent une décision explicite au lieu du `WARN` par défaut. La CSP déclare aussi `form-action` et `base-uri`, qui n'héritent pas de `default-src` : aucune alerte 10055 (CSP incomplète) n'apparaît.

**Défense en profondeur :** le DAST détecte après le déploiement ; le test d'en-têtes, exécuté par la CI (check obligatoire), bloque une régression **dès la Pull Request**.

### 4.3 IAST : test de sécurité instrumenté

**Principe.** Le test remplace la connexion SQLite par une **sonde** qui intercepte chaque appel à `execute()`, le « puits » SQL. Chaque entrée envoyée par le test contient un **marqueur** (`ZZTAINTZZ`). Si le marqueur apparaît dans le **texte** de la requête, et non dans les paramètres liés, la donnée utilisateur a traversé l'application jusqu'au SQL sans paramétrage : l'injection est possible et le test échoue. On observe ainsi le flux réel *requête HTTP → code → requête SQL*, à l'exécution.

**Preuves.**

| Code testé | Résultat | Détail |
|---|---|---|
| Code de départ (`df22169`, via `git switch --detach`) | ❌ 1 échec sur 3 (capture j4-01) | La recherche exécute `SELECT * FROM tasks WHERE title LIKE '%ZZTAINTZZ%'` : la saisie est concaténée dans la requête |
| Code corrigé (jour 3) | ✅ 3 réussites sur 3 (capture j4-02) | `WHERE title LIKE ?` : le marqueur voyage dans un paramètre lié |

**Ce que l'IAST ne voit pas dans VinciTasks.**

| Faille du code de départ | Détectée ? | Pourquoi |
|---|---|---|
| Injection SQL dans la recherche | ✅ Oui | Puits instrumenté, marqueur visible dans le texte SQL |
| Désérialisation YAML dangereuse (`yaml.load`) | ❌ Non | Seul le puits SQL est sondé ; le marqueur arrive ensuite dans un paramètre lié, le test passe |
| Secrets en dur (`config.py`) | ❌ Non | Aucun flux de données : c'est une propriété du code source (gitleaks, jour 3) |
| `debug=True` et écoute sur `0.0.0.0` (`wsgi.py`) | ❌ Non | Configuration, et les tests n'exécutent pas `wsgi.py` (Bandit, jour 3) |
| En-têtes de sécurité absents | ❌ Non | Propriété de la réponse HTTP (DAST, §4.1) |
| Dépendances vulnérables | ❌ Non | Relève de la SCA (pip-audit, Trivy) |
| Chemins non exercés par les tests | ❌ Non | L'IAST ne voit que ce que les tests exécutent : sa portée dépend de la couverture |
| Marqueur transformé (encodage, troncature) | ⚠️ Faux négatif possible | La détection repose sur la présence exacte du marqueur |

Les quatre familles sont complémentaires : **SAST** (code), **SCA** (dépendances), **DAST** (application vue de l'extérieur), **IAST** (flux observé de l'intérieur).

### 4.4 Performance du pipeline

**Mesures avant optimisation** (API GitHub Actions, du 1er au 3 décembre, durée entre le démarrage et la fin de l'exécution) :

| Workflow | Exécutions | Durée médiane | Étape la plus longue |
|---|---|---|---|
| CI | 77 | 31 s | Lint **puis** tests (`needs: lint`) : les deux phases s'enchaînent |
| Sécurité (pipeline complet) | 19 | 48 s (37 à 136 s) | Semgrep : démarrage du conteneur et envoi SARIF (jusqu'à 56 s) |
| CD | 18 | ≈ 60 s de calcul + attente d'approbation (de 2 min à 21 h) | Build et publication de l'image (≈ 30 s) |
| DAST | 1 | 72 s (job) | Démarrage de ZAP et exploration (`zap-baseline.py`) |

**Optimisations appliquées et gains mesurés :**

| Workflow | Durée avant | Optimisation | Durée après |
|---|---|---|---|
| CI | 31 s (77 exécutions) | Lint et tests **en parallèle** (suppression de `needs: lint`) ; `timeout-minutes: 10` | **20 s** en médiane sur 7 exécutions (−35 %) ; **15 à 17 s** quand les runners sont libres (PR #39, `main`), 30 à 38 s pendant la rafale de 5 PR Dependabot simultanées |
| Sécurité | 48 s ; une analyse obsolète va à son terme (ex. #41 et #42 en parallèle sur la PR du rapport J3) | `concurrency` + `cancel-in-progress` ; `timeout-minutes` par job | 43 s par exécution (7 exécutions) : inchangé, comme attendu ; une analyse obsolète est désormais annulée : le gain porte sur les minutes de runner, pas sur la durée |
| CD | ≈ 60 s + une demande d'approbation, **même pour un commit de documentation** | `paths-ignore` (`**/*.md`, `captures/**`, `docs/**`) ; `timeout-minutes` | **0 s** pour un commit de documentation : ni build, ni déploiement, ni approbation (vérifiable à la fusion de la PR de ce rapport : seuls CI et Sécurité s'exécutent) |
| DAST | 72 s (DAST #1) | Hérite du `paths-ignore` du CD ; scan **nocturne** ; `timeout-minutes: 15` | 68 s par exécution (DAST #2) ; **0 s** pour un commit de documentation ; une régression est vue sous 24 h, même sans déploiement |

**Arbitrages :**

- **Lint et tests en parallèle.** Le jour 1 privilégiait l'échec rapide (`needs: lint`). La mesure montre que l'enchaînement retarde **chaque** PR, alors qu'un échec de lint est rare : le surcoût d'un test inutile (≈ 25 s de runner) est préférable à l'attente systématique.
- **`paths-ignore` réservé au CD.** CI et Sécurité portent des **checks obligatoires** : un workflow ignoré ne publie aucun statut et la PR resterait bloquée « en attente ». Si besoin, il faudrait filtrer au niveau des jobs (un job sauté compte comme réussi).
- **`timeout-minutes`.** Sans limite, un job bloqué (ZAP qui ne répond plus, par exemple) consomme jusqu'à **6 h** de runner ; il est désormais arrêté après 10 à 15 min.
- **Optimisation écartée : cache de couches Docker (`type=gha`) dans le job Image de Sécurité.** Il exige `setup-buildx-action`, qui prend 8 à 9 s dans le CD, pour un build de 8 à 11 s : gain nul, voire négatif, sur une image de cette taille. Le CD l'utilise déjà (19 à 47 % du build servi par le cache).

### 4.5 Indicateurs DORA et SLO

Sortie du script `scripts/dora.py --jours 7` (non modifié), le 3 décembre 2026 à 11 h 22 :

```text
=== Indicateurs DORA sur 7 jours ===
Fréquence de déploiement : 11, soit 1.57 par jour
Délai de mise en production : médiane 4.7 min
Taux d'échec des changements : 33 % (1 rollback(s))
Temps de restauration (rollback) : médiane 0.4 min

=== Performance de la CI (76 exécutions) ===
Durée médiane : 0.5 min, p95 : 0.9 min
Taux de succès : 93 %
SLO 95 % des CI < 10 min : respecté
```

> Le script interroge GitHub via la CLI `gh`. Dans notre environnement d'exécution, `gh` n'étant pas authentifié, il a été remplacé par une passerelle minimale qui renvoie les mêmes champs depuis l'API REST publique du dépôt : les données et le calcul sont identiques.

**Critique des hypothèses :**

| Indicateur | Hypothèse du script | Biais constaté | Correction proposée |
|---|---|---|---|
| Fréquence de déploiement | 1 déploiement = 1 CD réussi | Les CD déclenchés par les tags `v1.0.0` et `v1.1.0` redéploient un commit déjà en production : 3 des 11 déploiements sont des doublons. Les rollbacks, qui sont aussi des déploiements, ne sont pas comptés | Compter les mises en production d'un **digest différent** |
| Délai de mise en production | Date du commit → fin du CD réussi | La date retenue est celle du **commit de fusion**, pas du premier commit de la PR : le délai est sous-estimé. Il inclut en revanche l'attente d'approbation (21 h pour le CD #9), que la médiane masque | Partir du premier commit de la PR ; distinguer temps machine et attente humaine |
| Taux d'échec des changements | CD en échec + rollbacks, rapportés aux CD terminés | Les 4 échecs sont des **erreurs de pipeline** (3 arrêtées en recette) et non des incidents de production ; le rollback était un exercice ; les CD annulés sont exclus | Ne compter que les mises en production qui ont dégradé le service (incident, rollback, correctif urgent) |
| Temps de restauration | Durée du workflow de rollback | 0,4 min = exécution seule ; ignore la détection et la décision. Mesuré de la décision au test de fumée (jour 2) : **1 min 47** | Mesurer de la détection (alerte) au retour à la normale |
| Performance de la CI | Création → fin de chaque exécution | Inclut la file d'attente ; mélange PR, `main` et Dependabot | Séparer par type d'événement |
| SLO de la CI | 95 % des CI < 10 min | Trop lâche : avec un p95 de 0,9 min, une dérive ne serait visible qu'après une multiplication par 10 | Voir ci-dessous |

La fenêtre de 7 jours couvre une période atypique (TP : de nombreuses fusions en peu de temps) ; les valeurs ne sont pas représentatives d'un rythme de production.

**SLO proposés :**

| Service | SLI | Objectif | Fenêtre | Budget d'erreur |
|---|---|---|---|---|
| Retour développeur (CI) | Durée des exécutions CI sur PR | 95 % < 2 min | 7 jours glissants | 5 % des exécutions (mesuré : p95 = 0,9 min) |
| Livraison | Délai fusion → production, **hors attente d'approbation** | 90 % < 10 min | 30 jours | 10 % des déploiements |
| API en production | Sonde `/health` répondant 200 (chaque minute) | 99,5 % | 30 jours | 3 h 36 min d'indisponibilité par mois |
| Vulnérabilités | Vulnérabilité HIGH/CRITICAL corrigeable présente en production | 0 au-delà de 7 jours | Continue | – |

Le budget d'erreur sert de règle de décision : tant qu'il n'est pas consommé, on livre ; s'il est épuisé, on priorise la fiabilité.

### 4.6 Analyse d'un échec réel : le CD #14 en production

**Symptôme** (capture j4-09). Le 2 décembre, le job **« Déploiement production »** du CD #14 échoue : `docker: invalid reference format`, code 125. La recette était verte et la mise en production avait été approuvée ; la relance donne le même résultat. Le journal montre `bash scripts/deploy.sh production "..."` : docker reçoit trois points de suspension au lieu de la référence de l'image.

**Composant défaillant :** la configuration du pipeline (`cd.yml`, job `deploy-production`), et non le code de l'application.

**Chronologie (2 décembre, heure de Paris) :**

| Heure | Événement |
|---|---|
| 13:39 | Commit `9768e69` (externalisation des secrets) : la ligne de déploiement production devient `deploy.sh production "..."` |
| 13:56 → 14:29 | CD #10 à #12 : échec **en recette** (`-e SECRET_KEY` placé après l'image, capture j4-10) ; la production n'est jamais atteinte |
| 14:33 | CD #13 : recette verte, production jamais approuvée |
| 15:14 | CD #14 : recette verte, production approuvée → `invalid reference format` ; relance à 15:17, même échec |
| 15:38 | CD #15 (PR #22) : référence `"$IMAGE_REF"` restaurée, production verte |

Le pipeline de production est resté bloqué **24 minutes** (15:14 → 15:38) ; le défaut était latent depuis **1 h 35** (13:39 → 15:14).

**Les 5 pourquoi :**

1. **Pourquoi le déploiement en production a-t-il échoué ?** `docker run` a reçu `...` comme nom d'image.
2. **Pourquoi `...` ?** Lors de l'externalisation des secrets, la ligne de déploiement production a été réécrite à partir d'un exemple abrégé ; le texte de remplacement est resté.
3. **Pourquoi l'erreur n'a-t-elle pas été arrêtée avant la fusion ?** Le workflow CD ne s'exécute qu'après la fusion ; la revue n'a pas relevé la ligne ; `deploy.sh` ne vérifie pas ses entrées.
4. **Pourquoi n'est-elle apparue que 1 h 35 plus tard ?** Les CD précédents échouaient déjà en recette à cause d'un autre défaut : un défaut en masquait un autre.
5. **Pourquoi la recette, verte au CD #13, n'a-t-elle rien prouvé ?** Les jobs recette et production **dupliquent** leurs étapes : la recette n'exécute pas la même ligne que la production.

**Cause racine :** une logique de déploiement **dupliquée** entre recette et production, et un script de déploiement **sans validation d'entrée**. L'erreur humaine (copie d'un exemple) n'a rencontré aucun contrôle avant la production. Aggravant : `deploy.sh` supprimait le conteneur en place **avant** d'échouer ; sur un vrai serveur, la production aurait été coupée.

**Correctif :** `"$IMAGE_REF"` (commit `f55333d`, PR #22).

**Contrôle ajouté (jour 4) :**

- `scripts/deploy.sh` valide ses entrées **avant toute action** : environnement `recette` ou `production`, image de notre registre `ghcr.io` désignée par digest `@sha256:<64 caractères>` (déploiement) ou par version `X.Y.Z` (retour arrière). Sinon : message explicite et code 2, sans toucher au conteneur en place.
- `tests/test_deploy.py` (8 cas, exécutés par la CI obligatoire) : `...`, chaîne vide, tag mobile `latest`, digest tronqué, autre registre, environnement inconnu → refusés ; digest et version → acceptés (docker est remplacé par un faux exécutable). Avant le correctif : 6 échecs (capture j4-07) ; après : 8 réussites (capture j4-08).

**Amélioration proposée :** un seul workflow de déploiement réutilisable (`workflow_call`), paramétré par l'environnement, pour que la recette exécute exactement le code de la production.

### 4.7 Matrice de conformité PSSI – mise à jour

| Règle | Évolution au jour 4 | Couverture |
|---|---|---|
| **R2** Revue distincte | Les PR #38 et #39 ont été approuvées par Mathis, mais les mises en production des CD #19 et #20 l'ont été par le propriétaire du dépôt, auteur des PR : l'écart du jour 2 persiste tant que *Prevent self-review* n'est pas activé sur l'environnement `production` et que Mathis n'en est pas relecteur | Partielle |
| **R4** Analyse à chaque modification | Semgrep, pourtant non bloquant, a bloqué la PR #38 via la résolution obligatoire des conversations : la décision (faux positif) est tracée | Couverte |
| **R8** Dérogations | Nouvelle dérogation `nosemgrep` justifiée et relue ; comme `.gitleaksignore`, elle n'expire pas automatiquement | Partielle |
| **R9** Tests dynamiques en recette | **Désormais couverte** : DAST ZAP après chaque CD réussi et chaque nuit, bloquant sur les règles `FAIL` ; non-régression des en-têtes en CI. Limite : le scan s'exécute **après** la production (déclenchement `workflow_run`). Proposition : appeler le DAST (`workflow_call`) entre `deploy-recette` et `deploy-production` | Partielle → couverte après la proposition |
| **R10** Preuves 90 jours | Rapports ZAP HTML et JSON archivés 90 jours ; résumé dans chaque run | Partielle (journaux et rapports JUnit à la rétention par défaut) |

### 4.8 Bilan Jour 4

| Objectif | Avant | Après |
|---|---|---|
| Tests dynamiques (R9) | Aucun | DAST ZAP après chaque déploiement et chaque nuit, politique justifiée, rapports 90 jours |
| En-têtes de sécurité | Absents | 6 en-têtes sur toutes les réponses, 8 tests de non-régression |
| Injection SQL | Corrigée au jour 3 (tests fonctionnels) | Prouvée par un test IAST, en échec sur le code de départ |
| Déploiement | Entrées non vérifiées, conteneur supprimé avant l'échec | Entrées validées avant toute action, 8 tests |
| Performance | Mesurée ponctuellement | Mesurée, optimisée (4 leviers) et suivie par des SLO |

**Difficultés rencontrées :**

| Problème | Cause | Résolution |
|---|---|---|
| Fusion de la PR #38 bloquée | Alerte Semgrep sur `dast.yml` + conversations obligatoires | Analyse : faux positif ; rejet justifié ; garde `push` et exception documentée |
| `gh` non authentifié pour le script DORA | Environnement d'exécution | Passerelle vers l'API REST publique, mêmes données |
| Avertissement « Node.js 20 is deprecated » dans le DAST | `actions/checkout` et `actions/upload-artifact` épinglées sur des versions ciblant Node.js 20 | Mise à jour proposée par Dependabot (PR #25), à valider avec les checks |
| La recette n'existe que pendant le job CD | Conteneur éphémère sur le runner du CD | Le DAST reconstruit l'image du commit déployé et la démarre sur son propre runner |

**Prochaines étapes :** DAST entre recette et production (`workflow_call`) ; `zap-api-scan` à partir d'une spécification OpenAPI (le scan de base ne découvre que `/tasks`) ; image ZAP et actions Docker épinglées par digest ; déploiement factorisé ; SBOM attaché à chaque release ; temps de restauration mesuré depuis la détection.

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
| j3-01 | `j3-01-gitleaks-scan-complet-echec.png` | Scan complet gitleaks en échec (secrets dans l'historique) |
| j3-02 | `j3-02-gitleaks-scan-complet-ok.png` | Scan gitleaks après .gitleaksignore |
| j3-03 | `j3-03-pre-commit-refuse.png` | Commit d'un faux jeton refusé par pre-commit |
| j3-04 | `j3-04-secret-protection.png` | Secret Protection et Push protection |
| j3-05 | `j3-05-secrets-environnement.png` | Secrets de l'environnement production |
| j3-06 | `j3-06-tests-ok.png` | Tests au vert après externalisation |
| j3-07 | `j3-07-dependabot-pr.png` | PR ouvertes par Dependabot |
| j3-08 | `j3-08-semgrep-tag-mobile.png` | Alerte Semgrep sur les tags d'actions mobiles |
| j3-09 | `j3-09-checks-obligatoires.png` | Checks obligatoires de main |
| j3-10 | `j3-10-securite-echec.png` | Pipeline de sécurité en échec sur le code actuel |
| j3-11 | `j3-11-tests-securite-echec.png` | Tests de non-régression en échec sur l'ancien code |
| j3-12 | `j3-12-tests-securite-succes.png` | Tests de non-régression au vert après correction |
| j3-13 | `j3-13-trivy-image-propre.png` | Trivy : image sans vulnérabilité haute ou critique |
| j3-14 | `j3-14-pip-audit-propre.png` | pip-audit sans vulnérabilité |
| j4-01 | `j4-01-iast-echec-code-depart.png` | Test IAST en échec sur le code de départ (`df22169`) |
| j4-02 | `j4-02-iast-succes-code-corrige.png` | Test IAST au vert sur le code corrigé |
| j4-03 | `j4-03-dast-avant-echec.png` | DAST #1 : 5 alertes, échec sur la règle FAIL |
| j4-04 | `j4-04-en-tetes-tdd-rouge.png` | Test des en-têtes écrit avant le correctif : 8 échecs |
| j4-05 | `j4-05-en-tetes-tdd-vert.png` | Après le correctif : 8 réussites, en-têtes visibles |
| j4-06 | `j4-06-dast-apres-succes.png` | DAST après correctif : aucune règle FAIL |
| j4-07 | `j4-07-deploy-controle-rouge.png` | Tests de `deploy.sh` avant le contrôle : 6 cas invalides acceptés |
| j4-08 | `j4-08-deploy-controle-vert.png` | Après le contrôle : 8 réussites, `...` refusé |
| j4-09 | `j4-09-incident-cd14-production.png` | Symptôme de l'incident : CD #14, `invalid reference format` |
| j4-10 | `j4-10-incident-cd12-recette-masque.png` | CD #12 : l'échec en recette qui masquait le défaut |
