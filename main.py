import logging

import asyncpg
import discord
from aiohttp import ClientSession
from discord.ext import commands

from cogs import EXTENSIONS
from config import config


class OneBot(commands.AutoShardedBot):
    """1Bot's AutoShardedBot subclass"""

    logger: logging.Logger
    session: ClientSession
    pool: asyncpg.Pool
    # Global embed colour
    colour = 0xFF7000

    def __init__(self, *args, **kwargs):
        super().__init__(
            *args,
            **kwargs,
            # Prefix for owner-only commands
            command_prefix=commands.when_mentioned,
            help_command=None,
            case_insensitive=True,
            intents=discord.Intents.default(),
            allowed_mentions=discord.AllowedMentions(everyone=False),
            allowed_installs=discord.app_commands.AppInstallationType(
                guild=True, user=True
            ),
            allowed_contexts=discord.app_commands.AppCommandContext(
                guild=True, dm_channel=True, private_channel=True
            ),
        )
        self.logger = logging.getLogger("1bot")

    async def setup_hook(self) -> None:
        self.logger.info("Starting up...")

        if config.get("postgres_dsn"):
            self.pool = await asyncpg.create_pool(config["postgres_dsn"], timeout=30)

        self.session = ClientSession()

        # Load jishaku and cogs
        await self.load_extension("jishaku")
        for extension in EXTENSIONS:
            await self.load_extension(extension)

    async def on_connect(self) -> None:
        self.user: discord.ClientUser
        self.logger.info(
            f"Connected as {self.user} ({self.user.id}), preparing Bot data..."
        )

    async def on_ready(self) -> None:
        self.logger.info("Ready: Client is now fully initialised.")

    async def close(self) -> None:
        self.logger.info("Shutting down.")

        if hasattr(self, "session"):
            await self.session.close()
        if hasattr(self, "pool"):
            await self.pool.close()

        await super().close()


bot = OneBot()

if __name__ == "__main__":
    level = logging.DEBUG if config.get("debug") else logging.WARNING

    # set up logging for libraries
    logging.getLogger("httpx").setLevel(level)  # weird exception for some reason
    loggers = [logging.getLogger(name) for name in logging.root.manager.loggerDict]
    for logger in loggers:
        logger.setLevel(level)

    # debug level to print all logs from the bot itself
    bot.logger.setLevel(logging.DEBUG)

    bot.run(config["token"], root_logger=True)
