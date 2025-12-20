"""
Ког для управления профилем игрока, бонусом, статистикой и лидербордами.

Совместим с discord.py 2.3.2 (app_commands).
"""

import logging
from datetime import datetime
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from config import Config
from database import db
from utils.embeds import ProfileEmbeds, LeaderboardEmbeds, EmbedBuilder
from utils.constants import MESSAGES, VALIDATION_ERRORS
from utils.validators import Validator

logger = logging.getLogger(__name__)


class PlayerCog(commands.Cog):
    """Команды игрока"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="profile", description="Просмотр профиля")
    @app_commands.describe(user="Пользователь (по умолчанию вы)")
    async def profile(self, interaction: discord.Interaction, user: Optional[discord.User] = None):
        """Просмотр профиля игрока"""
        try:
            target_user = user or interaction.user

            user_data = db.get_user(target_user.id)
            if not user_data:
                if target_user.id == interaction.user.id:
                    user_data = db.create_user(interaction.user.id, interaction.user.name)

                    if interaction.guild and isinstance(interaction.user, discord.Member):
                        try:
                            player_role = discord.utils.get(interaction.guild.roles, name=Config.ROLES['player'])
                            if player_role and player_role not in interaction.user.roles:
                                await interaction.user.add_roles(player_role)
                        except Exception as e:
                            logger.warning(f"Не удалось выдать роль Игрок: {e}")

                    welcome_embed = EmbedBuilder.create_success_embed(
                        "🎉 Добро пожаловать в Discord Casino!",
                        MESSAGES['welcome'].format(balance=Config.STARTING_BALANCE),
                    )
                    await interaction.response.send_message(embed=welcome_embed)
                    return

                error_embed = EmbedBuilder.create_error_embed("❌ Ошибка", "Пользователь еще не играл в казино")
                await interaction.response.send_message(embed=error_embed, ephemeral=True)
                return

            stats = db.get_user_stats(target_user.id)
            if not stats:
                await interaction.response.send_message(
                    embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Не удалось загрузить статистику"),
                    ephemeral=True,
                )
                return

            embed = ProfileEmbeds.create_profile_embed(stats)
            await interaction.response.send_message(embed=embed)

        except Exception as e:
            logger.error(f"Ошибка при просмотре профиля: {e}")
            await interaction.response.send_message(
                embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))),
                ephemeral=True,
            )

    @app_commands.command(name="daily_bonus", description="Получить ежедневный бонус")
    async def daily_bonus(self, interaction: discord.Interaction):
        """Получение ежедневного бонуса"""
        try:
            if not db.can_claim_daily_bonus(interaction.user.id):
                user = db.get_user(interaction.user.id)
                if user and user.get('last_bonus'):
                    last_bonus = datetime.fromisoformat(user['last_bonus'])
                    time_diff = datetime.now() - last_bonus
                    remaining_seconds = int(Config.DAILY_BONUS_COOLDOWN - time_diff.total_seconds())
                else:
                    remaining_seconds = Config.DAILY_BONUS_COOLDOWN

                remaining_time = Validator.format_time_remaining(max(0, remaining_seconds))

                embed = EmbedBuilder.create_warning_embed(
                    "⏰ Бонус недоступен",
                    MESSAGES['daily_bonus_cooldown'].format(time=remaining_time),
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

            bonus_amount = db.claim_daily_bonus(interaction.user.id)
            if bonus_amount is None:
                await interaction.response.send_message(
                    embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Не удалось получить бонус"),
                    ephemeral=True,
                )
                return

            user = db.get_user(interaction.user.id)
            new_balance = user['balance'] if user else 0

            embed = EmbedBuilder.create_success_embed(
                "🎁 ЕЖЕДНЕВНЫЙ БОНУС!",
                MESSAGES['daily_bonus_received'].format(amount=bonus_amount),
            )
            embed.add_field(name="💰 Новый баланс", value=f"{new_balance:,} 💰", inline=True)

            await interaction.response.send_message(embed=embed)

        except Exception as e:
            logger.error(f"Ошибка при получении бонуса: {e}")
            await interaction.response.send_message(
                embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))),
                ephemeral=True,
            )

    @app_commands.command(name="leaderboard", description="Таблица лидеров")
    @app_commands.describe(game_type="Тип игры (slots, dice, coin, blackjack, roulette, hol)")
    async def leaderboard(self, interaction: discord.Interaction, game_type: Optional[str] = None):
        """Таблица лидеров"""
        try:
            if game_type and not Validator.validate_game_type(game_type):
                embed = EmbedBuilder.create_error_embed("❌ Ошибка", VALIDATION_ERRORS['invalid_game'])
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return

            normalized_game_type = game_type.lower() if game_type else None
            players = db.get_leaderboard(game_type=normalized_game_type, limit=10)
            embed = LeaderboardEmbeds.create_leaderboard_embed(players, game_type)

            await interaction.response.send_message(embed=embed)

        except Exception as e:
            logger.error(f"Ошибка при получении лидерборда: {e}")
            await interaction.response.send_message(
                embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))),
                ephemeral=True,
            )

    @app_commands.command(name="stats", description="Личная статистика")
    async def stats(self, interaction: discord.Interaction):
        """Подробная личная статистика"""
        try:
            user_data = db.get_user(interaction.user.id)
            if not user_data:
                await interaction.response.send_message(
                    embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Вы еще не играли в казино"),
                    ephemeral=True,
                )
                return

            stats = db.get_user_stats(interaction.user.id)
            if not stats:
                await interaction.response.send_message(
                    embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Не удалось загрузить статистику"),
                    ephemeral=True,
                )
                return

            embed = EmbedBuilder.create_base_embed(
                f"📊 СТАТИСТИКА ИГРОКА {stats['username']}",
                "Подробная статистика по всем играм",
                discord.Color(Config.EMBED_COLORS['info']),
            )

            win_rate = (stats['total_wins'] / stats['total_games'] * 100) if stats['total_games'] > 0 else 0

            embed.add_field(
                name="📈 Общая статистика",
                value=(
                    f"🎮 Всего игр: **{stats['total_games']}**\n"
                    f"✅ Побед: **{stats['total_wins']}**\n"
                    f"❌ Поражений: **{stats['total_losses']}**\n"
                    f"📊 Процент побед: **{win_rate:.1f}%**\n"
                    f"💎 Чистый доход: **{stats['net_profit']:+,}** 💰"
                ),
                inline=True,
            )

            embed.add_field(
                name="🏆 Прогресс",
                value=(
                    f"📊 Уровень: **{stats['level']}**\n"
                    f"⭐ Опыт: **{stats['xp']}** XP\n"
                    f"🏅 Рейтинг: **{stats['rating']}**\n"
                    f"💰 Текущий баланс: **{stats['balance']:,}** 💰"
                ),
                inline=True,
            )

            if stats.get('game_stats'):
                for game_type_key, game_stat in stats['game_stats'].items():
                    profit = game_stat['total_won'] - game_stat['total_bet']
                    embed.add_field(
                        name=f"🎮 {game_type_key.title()}",
                        value=(
                            f"Всего: **{game_stat['total_games']}** игр\n"
                            f"Побед: **{game_stat['wins']}** ({game_stat['win_rate']}%)\n"
                            f"Доход: **{profit:+,}** 💰\n"
                            f"Ставки: **{game_stat['total_bet']:,}** 💰\n"
                            f"Выигрыши: **{game_stat['total_won']:,}** 💰"
                        ),
                        inline=True,
                    )

            embed.set_thumbnail(url=interaction.user.display_avatar.url)
            await interaction.response.send_message(embed=embed)

        except Exception as e:
            logger.error(f"Ошибка при получении статистики: {e}")
            await interaction.response.send_message(
                embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))),
                ephemeral=True,
            )

    @app_commands.command(name="help", description="Помощь по командам")
    async def help_command(self, interaction: discord.Interaction):
        """Помощь по командам казино"""
        try:
            embed = EmbedBuilder.create_help_embed()
            await interaction.response.send_message(embed=embed)
        except Exception as e:
            logger.error(f"Ошибка при показе помощи: {e}")
            await interaction.response.send_message(
                embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))),
                ephemeral=True,
            )

    @app_commands.command(name="casino_help", description="Помощь по казино")
    async def casino_help(self, interaction: discord.Interaction):
        """Альтернативная команда помощи"""
        await self.help_command(interaction)


async def setup(bot: commands.Bot):
    await bot.add_cog(PlayerCog(bot))
