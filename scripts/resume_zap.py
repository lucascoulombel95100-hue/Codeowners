#!/usr/bin/env python3
"""Résume un rapport JSON d'OWASP ZAP en tableau Markdown (résumé du job GitHub Actions).

Usage : python3 scripts/resume_zap.py zap-rapport.json zap-rules.tsv >> "$GITHUB_STEP_SUMMARY"
"""

import json
import sys
from pathlib import Path


def decisions(fichier_regles):
    """Associe chaque identifiant de règle ZAP à sa décision (FAIL, WARN, IGNORE)."""
    regles = {}
    for ligne in Path(fichier_regles).read_text(encoding="utf-8").splitlines():
        if ligne.strip() and not ligne.startswith("#"):
            champs = ligne.split("\t")
            regles[champs[0]] = champs[1]
    return regles


def main(rapport, fichier_regles):
    print("## Rapport DAST – OWASP ZAP (scan de base)\n")
    if not Path(rapport).exists():
        print("Rapport absent : le scan n'a pas abouti (voir le journal du job).")
        return
    regles = decisions(fichier_regles)
    contenu = json.loads(Path(rapport).read_text(encoding="utf-8"))
    alertes = [a for site in contenu.get("site", []) for a in site.get("alerts", [])]
    if not alertes:
        print("Aucune alerte.")
        return
    print("| Règle | Alerte | Risque (confiance) | Occurrences | Décision | Exemples d'URL |")
    print("|---|---|---|---|---|---|")
    for a in sorted(alertes, key=lambda a: -int(a.get("riskcode", 0))):
        instances = a.get("instances", [])
        urls = ", ".join(sorted({i.get("uri", "") for i in instances})[:3])
        decision = regles.get(a.get("pluginid"), "WARN (par défaut)")
        print(
            f"| {a.get('pluginid')} | {a.get('name', a.get('alert'))} | {a.get('riskdesc')} "
            f"| {a.get('count', len(instances))} | {decision} | {urls} |"
        )


if __name__ == "__main__":
    main(*sys.argv[1:3])
