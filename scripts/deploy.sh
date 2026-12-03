#!/usr/bin/env bash
set -euo pipefail
ENV_NAME="${1:-}"; IMAGE="${2:-}"

# Contrôle ajouté après l'incident du CD #14 (référence d'image « ... » en production) :
# les entrées sont validées AVANT de supprimer le conteneur en place.
if [[ ! "${ENV_NAME}" =~ ^(recette|production)$ ]]; then
  echo "::error::Environnement invalide : '${ENV_NAME}' (attendu : recette ou production)" >&2
  exit 2
fi
# Image de notre registre, par digest (déploiement CD) ou par version X.Y.Z (retour arrière)
if [[ ! "${IMAGE}" =~ ^ghcr\.io/[a-z0-9._/-]+(@sha256:[0-9a-f]{64}|:[0-9]+\.[0-9]+\.[0-9]+)$ ]]; then
  echo "::error::Référence d'image invalide : '${IMAGE}' (attendu : ghcr.io/...@sha256:<digest> ou ghcr.io/...:X.Y.Z)" >&2
  exit 2
fi

echo "Déploiement de ${IMAGE} sur ${ENV_NAME}"
docker rm -f "vincitasks-${ENV_NAME}" >/dev/null 2>&1 || true
docker run -d --name "vincitasks-${ENV_NAME}" -p 8000:8000 -e SECRET_KEY "${IMAGE}"
