from sanic import Blueprint, Sanic

from liz_x.views.api import bp as api_routes


def attach(app: Sanic) -> None:
    api = Blueprint.group(api_routes, url_prefix="/api")
    app.blueprint(api)
