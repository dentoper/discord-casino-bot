"""
Коги для управления профилем игрока, статистикой и лидербордами
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any

import discord
from discord.ext import commands
from discord import Embed, Color, User, Member

from config import Config
from database import db
from utils.validators import Validator, RoleChecker, ValidationError
from utils.embeds import ProfileEmbeds, LeaderboardEmbeds, EmbedBuilder
from utils.constants import MESSAGES

logger = logging.getLogger(__name__)

class PlayerCog(commands.Cog):
    """Коги для управления профилем и статистикой игрока"""
    
    def __init__(self, bot):
        self.bot = bot
    
    @commands.slash_command(name="profile", description="Просмотр профиля")
    async def profile(self, ctx, user: Optional[User] = None):
        """Просмотр профиля игрока"""
        try:
            target_user = user or ctx.author
            
            # Получаем данные пользователя
            user_data = db.get_user(target_user.id)
            if not user_data:
                if target_user == ctx.author:
                    # Создаем профиль для себя
                    user_data = db.create_user(ctx.author.id, ctx.author.name)
                    
                    # Выдаем роль "Игрок" если пользователь на сервере
                    if isinstance(ctx.author, Member):
                        try:
                            player_role = discord.utils.get(ctx.guild.roles, name=Config.ROLES['player'])
                            if player_role:
                                await ctx.author.add_roles(player_role)
                        except Exception as e:
                            logger.warning(f"Не удалось выдать роль Игрок: {e}")
                    
                    welcome_embed = EmbedBuilder.create_success_embed(
                        "🎉 Добро пожаловать в Discord Casino!",
                        MESSAGES['welcome'].format(balance=Config.STARTING_BALANCE)
                    )
                    await ctx.respond(embed=welcome_embed)
                    return
                else:
                    await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Пользователь еще не играл в казино"))
                    return
            
            # Получаем подробную статистику
            stats = db.get_user_stats(target_user.id)
            if not stats:
                await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Не удалось загрузить статистику"))
                return
            
            # Создаем embed профиля
            embed = ProfileEmbeds.create_profile_embed(stats)
            
            await ctx.respond(embed=embed)
            
        except Exception as e:
            logger.error(f"Ошибка при просмотре профиля: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    @commands.slash_command(name="daily_bonus", description="Получить ежедневный бонус")
    async def daily_bonus(self, ctx):
        """Получение ежедневного бонуса"""
        try:
            # Проверяем возможность получения бонуса
            if not db.can_claim_daily_bonus(ctx.author.id):
                user = db.get_user(ctx.author.id)
                last_bonus = datetime.fromisoformat(user['last_bonus'])
                time_diff = datetime.now() - last_bonus
                remaining_seconds = Config.DAILY_BONUS_COOLDOWN - time_diff.total_seconds()
                
                remaining_time = Validator.format_time_remaining(int(remaining_seconds))
                
                embed = EmbedBuilder.create_warning_embed(
                    "⏰ Бонус недоступен",
                    MESSAGES['daily_bonus_cooldown'].format(time=remaining_time)
                )
                await ctx.respond(embed=embed, ephemeral=True)
                return
            
            # Получаем бонус
            bonus_amount = db.claim_daily_bonus(ctx.author.id)
            if bonus_amount is None:
                await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Не удалось получить бонус"), ephemeral=True)
                return
            
            # Обновляем баланс
            user = db.get_user(ctx.author.id)
            new_balance = user['balance'] + bonus_amount
            
            embed = EmbedBuilder.create_success_embed(
                "🎁 ЕЖЕДНЕВНЫЙ БОНУС!",
                MESSAGES['daily_bonus_received'].format(amount=bonus_amount)
            )
            embed.add_field(name="💰 Новый баланс", value=f"{new_balance:,} 💰", inline=True)
            
            await ctx.respond(embed=embed)
            
        except Exception as e:
            logger.error(f"Ошибка при получении бонуса: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    @commands.slash_command(name="leaderboard", description="Таблица лидеров")
    async def leaderboard(self, ctx, game_type: Optional[str] = None):
        """Таблица лидеров"""
        try:
            # Проверяем валидность типа игры
            if game_type and not Validator.validate_game_type(game_type):
                embed = EmbedBuilder.create_error_embed("❌ Ошибка", VALIDATION_ERRORS['invalid_game'])
                await ctx.respond(embed=embed, ephemeral=True)
                return
            
            # Получаем данные лидерборда
            players = db.get_leaderboard(game_type=game_type, limit=10)
            
            # Создаем embed
            embed = LeaderboardEmbeds.create_leaderboard_embed(players, game_type)
            
            await ctx.respond(embed=embed)
            
        except Exception as e:
            logger.error(f"Ошибка при получении лидерборда: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    @commands.slash_command(name="stats", description="Личная статистика")
    async def stats(self, ctx):
        """Подробная личная статистика"""
        try:
            # Получаем данные пользователя
            user_data = db.get_user(ctx.author.id)
            if not user_data:
                await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Вы еще не играли в казино"), ephemeral=True)
                return
            
            # Получаем подробную статистику
            stats = db.get_user_stats(ctx.author.id)
            if not stats:
                await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Не удалось загрузить статистику"), ephemeral=True)
                return
            
            # Создаем embed с подробной статистикой
            embed = EmbedBuilder.create_base_embed(
                f"📊 СТАТИСТИКА ИГРОКА {stats['username']}",
                "Подробная статистика по всем играм",
                Color(Config.EMBED_COLORS['info'])
            )
            
            # Основная информация
            win_rate = (stats['total_wins'] / stats['total_games'] * 100) if stats['total_games'] > 0 else 0
            
            embed.add_field(
                name="📈 Общая статистика",
                value=f"""🎮 Всего игр: **{stats['total_games']}**
✅ Побед: **{stats['total_wins']}**
❌ Поражений: **{stats['total_losses']}**
📊 Процент побед: **{win_rate:.1f}%**
💎 Чистый доход: **{stats['net_profit']:+,}** 💰""",
                inline=True
            )
            
            embed.add_field(
                name="🏆 Прогресс",
                value=f"""📊 Уровень: **{stats['level']}**
⭐ Опыт: **{stats['xp']}** XP
🏅 Рейтинг: **{stats['rating']}**
💰 Текущий баланс: **{stats['balance']:,}** 💰""",
                inline=True
            )
            
            # Статистика по играм
            if 'game_stats' in stats and stats['game_stats']:
                for game_type, game_stat in stats['game_stats'].items():
                    game_name = game_type.title()
                    profit = game_stat['total_won'] - game_stat['total_bet']
                    
                    embed.add_field(
                        name=f"🎮 {game_name}",
                        value=f"""Всего: **{game_stat['total_games']}** игр
Побед: **{game_stat['wins']}** ({game_stat['win_rate']}%)
Доход: **{profit:+,}** 💰
Ставки: **{game_stat['total_bet']:,}** 💰
Выигрыши: **{game_stat['total_won']:,}** 💰""",
                        inline=True
                    )
            
            embed.set_thumbnail(url=ctx.author.display_avatar.url)
            
            await ctx.respond(embed=embed)
            
        except Exception as e:
            logger.error(f"Ошибка при получении статистики: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    @commands.slash_command(name="help", description="Помощь по командам")
    async def help_command(self, ctx):
        """Помощь по командам казино"""
        try:
            embed = EmbedBuilder.create_help_embed()
            await ctx.respond(embed=embed)
            
        except Exception as e:
            logger.error(f"Ошибка при показе помощи: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    @commands.slash_command(name="casino_help", description="Помощь по казино")
    async def casino_help(self, ctx):
        """Альтернативная команда помощи"""
        await self.help_command(ctx)

async def setup(bot):
    await bot.add_cog(PlayerCog(bot))