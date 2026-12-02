"""Tests de non-régression des failles de sécurité détectées au jour 3."""
import ast
from pathlib import Path

WSGI = Path(__file__).resolve().parent.parent / "wsgi.py"


def test_recherche_injection_sql_ne_renvoie_rien(client):
    """B608 : une injection classique ne doit pas contourner le filtre LIKE."""
    client.post("/tasks", json={"title": "Tâche confidentielle"})
    resp = client.get("/tasks/search", query_string={"q": "' OR '1'='1"})
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_recherche_normale_fonctionne_toujours(client):
    """La correction ne doit pas casser la recherche légitime."""
    client.post("/tasks", json={"title": "Configurer la CI"})
    resp = client.get("/tasks/search", query_string={"q": "CI"})
    assert [t["title"] for t in resp.get_json()] == ["Configurer la CI"]


def test_import_yaml_refuse_les_objets_python(client):
    """B506 : un document YAML qui instancie un objet Python doit être refusé."""
    payload = "!!python/object/apply:os.system ['true']"
    resp = client.post("/tasks/import", data=payload)
    assert resp.status_code == 400


def test_import_yaml_valide_fonctionne_toujours(client):
    """Une liste YAML simple reste importée."""
    resp = client.post("/tasks/import", data="- Tâche A\n- Tâche B\n")
    assert resp.status_code == 201
    assert resp.get_json()["imported"] == 2


def _appels_run():
    arbre = ast.parse(WSGI.read_text())
    return [
        n for n in ast.walk(arbre)
        if isinstance(n, ast.Call) and getattr(n.func, "attr", None) == "run"
    ]


def test_serveur_dev_sans_debug():
    """Pas de debug=True dans le serveur de développement."""
    for appel in _appels_run():
        for kw in appel.keywords:
            assert not (
                kw.arg == "debug"
                and isinstance(kw.value, ast.Constant)
                and kw.value.value is True
            )


def test_serveur_dev_pas_sur_toutes_les_interfaces():
    """B104 : le serveur de développement n'écoute pas sur 0.0.0.0."""
    assert "0.0.0.0" not in WSGI.read_text()
