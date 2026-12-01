#!/usr/bin/env bash
set -euo pipefail
EXPECTED="$1"
URL="http://localhost:8000/health"
START=$(date +%s)

# Écrit un tableau récapitulatif dans le résumé GitHub Actions (si disponible)
summary() {
  local result="$1" received="$2" attempts="$3"
  local duration=$(( $(date +%s) - START ))
  [ -n "${GITHUB_STEP_SUMMARY:-}" ] || return 0
  {
    echo "### Test de fumée ${result}"
    echo ""
    echo "| Contrôle | Valeur |"
    echo "|---|---|"
    echo "| URL testée | \`${URL}\` |"
    echo "| Version attendue | \`${EXPECTED}\` |"
    echo "| Réponse reçue | \`${received}\` |"
    echo "| Tentatives | ${attempts} / 20 |"
    echo "| Durée | ${duration} s |"
    echo ""
  } >> "$GITHUB_STEP_SUMMARY"
}

for i in $(seq 1 20); do
  if BODY=$(curl -fsS "$URL"); then
    if echo "$BODY" | grep -q "\"version\":\"${EXPECTED}\""; then
      echo "Test de fumée réussi : $BODY (tentative $i)"
      summary "✅" "$BODY" "$i"
      exit 0
    fi
    echo "Version inattendue : $BODY"
    summary "❌" "$BODY" "$i"
    exit 1
  fi
  sleep 2
done
echo "L'application ne répond pas"
summary "❌" "aucune réponse" "20"
exit 1
