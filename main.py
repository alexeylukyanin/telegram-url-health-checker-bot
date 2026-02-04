import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from bot import bot, dp
from checker import checker
from database import init_db

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


async def main():
    """Main entry point - starts bot and health checker"""
    logger.info("Initializing database...")
    await init_db()
    logger.info("Database initialized")
    
    logger.info("Starting health checker service...")
    # Start health checker in background
    checker_task = asyncio.create_task(checker.start())
    
    logger.info("Starting Telegram bot...")
    # Start bot polling
    try:
        await dp.start_polling(bot)
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        # Stop checker service
        await checker.stop()
        checker_task.cancel()
        try:
            await checker_task
        except asyncio.CancelledError:
            pass
        logger.info("Shutdown complete")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
