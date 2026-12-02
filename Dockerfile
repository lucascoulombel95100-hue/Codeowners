# ---------- Étape 1 : build ----------
FROM python:3.15-slim AS build

WORKDIR /app

# Dépendances d'abord, pour profiter du cache des couches
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---------- Étape 2 : image finale ----------
FROM python:3.15-slim

ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} \
    VINCITASKS_DB=/tmp/vincitasks.db \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Correctifs de sécurité des paquets système de l'image de base
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# Utilisateur non root
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser

# On ne récupère que les dépendances installées
COPY --from=build /install /usr/local

WORKDIR /app
COPY --chown=10001:10001 . .

USER 10001

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" || exit 1

CMD ["gunicorn", "-b", "0.0.0.0:8000", "wsgi:app"]