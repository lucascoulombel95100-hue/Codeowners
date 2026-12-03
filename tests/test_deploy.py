"""Contrôle ajouté après l'incident du CD #14 : deploy.sh refuse une entrée invalide.

En production, la référence d'image « ... » (texte d'exemple recopié) avait été passée
à docker run. Le script valide désormais ses entrées avant de toucher au conteneur en place.
"""

import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "deploy.sh"
IMAGE = "ghcr.io/lucascoulombel95100-hue/codeowners"
DIGEST = "sha256:" + "a" * 64


def deployer(environnement, reference):
    return subprocess.run(
        ["bash", str(SCRIPT), environnement, reference], capture_output=True, text=True
    )


@pytest.mark.parametrize(
    "reference",
    [
        "...",  # le cas réel du CD #14
        "",
        f"{IMAGE}:latest",  # tag mobile
        f"{IMAGE}@sha256:38c3d1be",  # digest tronqué
        f"docker.io/autre/image@{DIGEST}",  # autre registre
    ],
    ids=["points-de-suspension", "vide", "tag-mobile", "digest-tronque", "autre-registre"],
)
def test_reference_image_invalide_refusee(reference):
    resultat = deployer("production", reference)
    assert resultat.returncode == 2
    assert "Référence d'image invalide" in resultat.stderr


def test_environnement_invalide_refuse():
    resultat = deployer("prod", f"{IMAGE}@{DIGEST}")
    assert resultat.returncode == 2
    assert "Environnement invalide" in resultat.stderr


@pytest.fixture
def faux_docker(tmp_path, monkeypatch):
    """Remplace docker par un script qui journalise ses arguments (aucun conteneur lancé)."""
    journal = tmp_path / "docker.log"
    script = tmp_path / "docker"
    script.write_text(f'#!/usr/bin/env bash\necho "$@" >> "{journal}"\n')
    script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    return journal


@pytest.mark.parametrize(
    "reference", [f"{IMAGE}@{DIGEST}", f"{IMAGE}:1.0.0"], ids=["digest-cd", "version-rollback"]
)
def test_reference_valide_acceptee(faux_docker, reference):
    resultat = deployer("production", reference)
    assert resultat.returncode == 0, resultat.stderr
    assert reference in faux_docker.read_text()
