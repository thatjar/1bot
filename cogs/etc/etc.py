from __future__ import annotations

import asyncio
import importlib
import subprocess
from typing import TYPE_CHECKING

import discord
from discord.ext import commands, tasks

from config import config

if TYPE_CHECKING:
    from main import OneBot


class Etc(commands.Cog):
    """Cog for owner commands, background tasks, etc. Not for end-user commands/features."""

    def __init__(self, bot: OneBot):
        self.bot = bot
        self.post_stats.start()

    @tasks.loop(hours=6)
    async def post_stats(self):
        """Post guild count to top.gg automatically."""

        if config.get("topgg_token") is None:
            return

        await self.bot.wait_until_ready()
        try:
            async with self.bot.session.post(
                f"https://top.gg/api/bots/{self.bot.user.id}/stats",
                headers={"Authorization": config["topgg_token"]},
                json={"server_count": len(self.bot.guilds)},
            ) as r:
                if r.status != 200:
                    self.bot.logger.error(
                        f"Failed to post guild count to top.gg (status {r.status}):\n{await r.text()}"
                    )
        except Exception as e:  # noqa: BLE001
            self.bot.logger.error(f"Failed to post guild count to top.gg:\n{e}")

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        """Reply to the bot mention with a help message."""

        if message.content == self.bot.user.mention:
            await message.reply(
                f"{self.bot.user.name} uses Application Commands \N{EM DASH} "
                "get started by opening your Apps menu or typing `/` in a channel that allows application commands.\n"
                "-# Check out the [Wiki](https://github.com/thatjar/1bot/wiki) for full documentation.\n",
                suppress_embeds=True,
            )

    @commands.command(aliases=["re"])
    @commands.is_owner()
    async def reload(self, ctx: commands.Context, *, cogs: str | None = None):
        try:
            if not cogs:
                cogs_to_reload = [
                    ext for ext in self.bot.extensions if ext.startswith("cogs.")
                ]
            else:
                cogs_to_reload = [f"cogs.{cog}" for cog in cogs.split()]

            for cog in cogs_to_reload:
                await self.bot.reload_extension(cog)
            await ctx.reply(
                "✅ Reloaded cogs:\n"
                + "\n".join([f"`{cog}`" for cog in cogs_to_reload])
            )
        except commands.ExtensionError as e:
            await ctx.reply(f"❌ {e}")

    @commands.command(aliases=["ri"])
    @commands.is_owner()
    async def reloadimport(self, ctx: commands.Context, module: str):
        try:
            module = importlib.import_module(module)
        except ModuleNotFoundError:
            await ctx.reply(f"❌ Module {module} not found.")
            return

        importlib.reload(module)
        await ctx.reply("✅ Reloaded successfully.")

    @commands.command(aliases=["u", "up"])
    @commands.is_owner()
    async def update(self, ctx: commands.Context, sync: str | None = None):
        # Requires git to be configured on server
        await ctx.reply("Pulling from `origin main`...")

        try:
            # git restore all files to avoid merge conflicts
            restore = await asyncio.create_subprocess_exec(
                "git",
                "restore",
                ".",
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await restore.wait()
            pull = await asyncio.create_subprocess_exec(
                "git",
                "pull",
                "origin",
                "main",
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await pull.wait()
        except subprocess.CalledProcessError as e:
            await ctx.reply(f"❌ {e}")
            return

        await ctx.invoke(self.bot.get_command("reload"))
        if sync is not None and sync.lower() == "sync":
            await ctx.invoke(self.bot.get_command("jsk sync"))

    @commands.command()
    @commands.is_owner()
    async def activity(self, ctx: commands.Context, *, status: str | None = None):
        await self.bot.change_presence(activity=discord.CustomActivity(status))
        await ctx.reply(f"✅ Activity set to `{status}`.")
