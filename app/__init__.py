import os
from flask import Flask
from prometheus_flask_exporter import PrometheusMetrics
from app.models import init_db


def create_app(test_config=None):
    app = Flask(__name__)
    app.secret_key = os.environ.get("SECRET_KEY", "dev-attendance-secret-key")

    if test_config:
        app.config.update(test_config)

    db_path = app.config.get("DATABASE_PATH")
    init_db(db_path)

    if not app.config.get("TESTING"):
        PrometheusMetrics(app, group_by="endpoint")

    from app.routes import main_bp
    app.register_blueprint(main_bp)

    return app
