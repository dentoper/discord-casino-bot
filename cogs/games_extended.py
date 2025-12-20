"""
Дополнительный модуль игр.

Ранее в проекте использовались pycord/discord.ext.commands.slash_command и подкоманды.
В discord.py 2.3.2 все slash-команды реализованы через app_commands.

Сейчас все игровые slash-команды реализованы в `cogs/games.py` (команда /play).
Этот модуль оставлен как совместимый extension, чтобы загрузка `cogs.games_extended`
не падала и проект сохранял структуру.
"""

import logging

from discord.ext import commands

logger = logging.getLogger(__name__)


class GamesExtendedCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot


async def setup(bot: commands.Bot):
    await bot.add_cog(GamesExtendedCog(bot))
    logger.info("✅ GamesExtended Cog загружен")
