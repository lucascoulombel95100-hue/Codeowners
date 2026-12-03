"""Non-régression DAST : en-têtes de sécurité HTTP présents sur toutes les réponses.

Le scan OWASP ZAP signalait leur absence (règles 10021 et 10038). Les tests couvrent
les réponses normales, les erreurs applicatives et les erreurs produites par Flask.
"""

import pytest

EN_TETES_ATTENDUS = {
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-store",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Resource-Policy": "same-origin",
}

REQUETES = [
    ("get", "/health", None, 200),
    ("get", "/tasks", None, 200),
    ("post", "/tasks", {"title": "Tâche"}, 201),
    ("post", "/tasks", {}, 400),
    ("get", "/tasks/search?q=test", None, 200),
    ("get", "/tasks/9999", None, 404),
    ("get", "/route-inexistante", None, 404),
    ("delete", "/tasks", None, 405),
]


@pytest.mark.parametrize("methode, url, corps, statut", REQUETES)
def test_en_tetes_de_securite(client, methode, url, corps, statut):
    reponse = getattr(client, methode)(url, json=corps)
    assert reponse.status_code == statut
    for nom, valeur in EN_TETES_ATTENDUS.items():
        assert reponse.headers.get(nom) == valeur, f"{nom} absent ou incorrect sur {url}"
    csp = reponse.headers.get("Content-Security-Policy", "")
    assert "default-src 'none'" in csp, f"CSP absente ou trop permissive sur {url}"
    assert "frame-ancestors 'none'" in csp, f"CSP sans frame-ancestors sur {url}"
