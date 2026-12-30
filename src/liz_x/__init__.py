import os

from sanic import Sanic
from sanic.log import logger
from tortoise.contrib.sanic import register_tortoise

from liz_x.scheduler import dispatch_reminders, start_scheduler, stop_scheduler
from liz_x.seed import seed_if_needed
from liz_x.urls import attach
from liz_x.utils.tortoise_conf import TORTOISE_ORM, using_postgres


def create_app() -> Sanic:
    app = Sanic("liz-x")
    app.config.FALLBACK_ERROR_FORMAT = "json"
    register_tortoise(app, config=TORTOISE_ORM, generate_schemas=True)
    attach(app)

    @app.before_server_start
    async def boot(app: Sanic):
        await seed_if_needed()
        start_scheduler()
        try:
            sent = await dispatch_reminders()
            logger.info("opening reminder pass sent %s", sent)
        except Exception:
            logger.exception("opening reminder pass failed")
        logger.info("liz-x ready postgres=%s", using_postgres())

    @app.after_server_stop
    async def halt(app: Sanic):
        stop_scheduler()

    return app


def main() -> None:
    app = create_app()
    app.run(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8090")),
        single_process=True,
        motd=False,
        access_log=False,
    )


if __name__ == "__main__":
    main()
