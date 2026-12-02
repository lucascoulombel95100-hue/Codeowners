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
| Inventaire des secrets et procédure de remédiation | ✅ | §3.1, §3.2 |
| Secrets externalisés, détection sur 3 niveaux | ✅ | §3.3, §3.4, captures j3-01 à j3-06 |
| Workflows durcis, Dependabot | ✅ | §3.5, §3.6, captures j3-07, j3-08 |
| Pipeline de sécurité bloquant, problèmes détectés | ✅ | §3.7, §3.8, captures j3-09, j3-10 |
| Failles corrigées avec tests de non-régression (échec puis succès) | ✅ | §3.9, captures j3-11, j3-12 |
| Dépendances et image sans vulnérabilité, exception documentée | ✅ | §3.10, §3.11, captures j3-13, j3-14 |
| Matrice de conformité PSSI | ✅ | §3.12 |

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
