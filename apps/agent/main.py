"""Main entry point"""
import asyncio

from infrastructure.di.bootstrap import Bootstrap
from infrastructure.logging import get_logger

logger = get_logger(__name__)


async def main():
    bootstrap = Bootstrap()
    server = bootstrap.run()

    await bootstrap.bus.start()
    await bootstrap.harness.start_health_check()
    await bootstrap.scheduler.start()

    logger.info("Keep Reading Agent starting on http://%s:%s", bootstrap.config.host, bootstrap.config.port)
    await server.start()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Shutting down...")
