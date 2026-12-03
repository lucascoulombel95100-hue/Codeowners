"""VinciTasks : API de gestion de tâches (fil rouge du module CI/CD M1)."""
from flask import Flask

from app.config import Config
from app.db import init_db
from app.routes import bp

# En-têtes de sécurité ajoutés à toutes les réponses (y compris les erreurs 404, 405 et 500).
# Réponses détectées par le scan DAST OWASP ZAP (règles 10021 et 10038).
EN_TETES_SECURITE = {
    # Le navigateur respecte le Content-Type annoncé (pas de « MIME sniffing »)
    "X-Content-Type-Options": "nosniff",
    # Une API JSON ne charge aucune ressource et ne doit jamais être affichée dans un cadre
    # (frame-ancestors, form-action et base-uri n'héritent pas de default-src)
    "Content-Security-Policy": (
        "default-src 'none'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'"
    ),
    # Les données des tâches ne sont conservées par aucun cache (navigateur ou proxy)
    "Cache-Control": "no-store",
    # Protection contre le clickjacking pour les navigateurs anciens
    "X-Frame-Options": "DENY",
    # Aucune URL de l'API n'est transmise à un site tiers
    "Referrer-Policy": "no-referrer",
    # Les réponses ne peuvent pas être chargées par une autre origine
    "Cross-Origin-Resource-Policy": "same-origin",
}


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    init_db(app)
    app.register_blueprint(bp)

    @app.after_request
    def ajouter_en_tetes_securite(reponse):
        for nom, valeur in EN_TETES_SECURITE.items():
            reponse.headers[nom] = valeur
        return reponse

    return app
