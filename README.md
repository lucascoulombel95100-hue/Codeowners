![CI](https://github.com/lucascoulombel95100-hue/vincitasks/actions/workflows/ci.yml/badge.svg)

# VinciTasks

API de gestion de tâches utilisée comme fil rouge du module **CI/CD – M1** (Mastère DevOps, Sup de Vinci 2026-2027).

## Lancer en local

```bash
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest                           # tests
ruff check .                     # analyse de style
python wsgi.py                   # API sur http://localhost:8000
```

## Points d'entrée

| Méthode | Route | Rôle |
|---|---|---|
| GET | /health | État et version de l'application |
| GET | /tasks | Liste des tâches |
| POST | /tasks | Crée une tâche `{"title": "..."}` |
| GET | /tasks/<id> | Détail d'une tâche |
| POST | /tasks/<id>/done | Marque une tâche comme terminée |
| GET | /tasks/search?q= | Recherche par titre |
| POST | /tasks/import | Import YAML d'une liste de titres |
# Codeowners
## Jour 1 – Règles de contribution

### Règles activées sur la branche `main` (ruleset)

| Règle | Risque couvert |
|---|---|
| Require a pull request before merging | Empêche de pousser directement sur `main` du code qui n'a été ni relu ni testé. |
| Required approvals : 1 | Garantit qu'une deuxième personne valide chaque changement, donc moins d'erreurs et de code malveillant qui passent inaperçus. |
| Require review from Code Owners | Oblige le responsable d'une zone sensible (ex. `.github/workflows/`) à valider les changements qui la touchent. |
| Require approval of the most recent reviewable push | Empêche l'auteur du dernier push de valider son propre travail, ce qui évite l'auto-approbation. |
| Dismiss stale approvals on new commits | Évite qu'un commit ajouté après l'approbation soit fusionné sans avoir été relu. |
| Block force pushes | Empêche de réécrire l'historique, donc de perdre des commits ou d'effacer des traces. |
| Restrict deletions | Empêche de supprimer la branche `main` par erreur ou volontairement. |
| Bypass list vide | Aucun compte, administrateur compris, ne peut contourner les règles. |

### Fichiers de contribution

- **CODEOWNERS** : désigne automatiquement les relecteurs selon les fichiers modifiés.
- **Modèle de Pull Request** : impose de décrire le besoin, les tests et l'impact sécurité de chaque changement.

### Capture – Étape 4

![PR avec revue du binôme](captures/etape4-revue-pr.png)