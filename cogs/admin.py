"""
Админ-команды для Discord Casino Bot
Управление пользователями, ролями, статистикой и объявлениями
"""
import asyncio
import logging
from typing import Optional, List, Dict, Any

import discord
from discord.ext import commands
from discord import Embed, Color, User, Member, Role

from config import Config
from database import db
from utils.validators import Validator, RoleChecker, ValidationError
from utils.embeds import AdminEmbeds, EmbedBuilder
from utils.constants import MESSAGES, VALIDATION_ERRORS

logger = logging.getLogger(__name__)

class AdminCog(commands.Cog):
    """Коги для администраторских команд"""
    
    def __init__(self, bot):
        self.bot = bot
    
    async def cog_check(self, ctx):
        """Проверка прав администратора"""
        if not isinstance(ctx.author, Member):
            return False
        
        return RoleChecker.can_access_admin_commands(ctx.author)
    
    @commands.slash_command(name="admin", description="Админ-команды")
    async def admin(self, ctx):
        """Основная группа админ-команд"""
        pass
    
    @admin.subcommand(name="set_balance", description="Установить баланс игроку")
    async def admin_set_balance(self, ctx, user: User, amount: int):
        """Установить баланс игроку"""
        try:
            if amount < 0:
                raise ValidationError("Баланс не может быть отрицательным")
            
            # Обновляем баланс
            user_data = db.get_user(user.id)
            if not user_data:
                user_data = db.create_user(user.id, user.name)
            
            db.update_user_balance(user.id, amount)
            
            embed = EmbedBuilder.create_success_embed(
                "✅ Баланс установлен",
                MESSAGES['admin_balance_set'].format(username=user.name, amount=amount)
            )
            
            await ctx.respond(embed=embed)
            logger.info(f"Админ {ctx.author.name} установил баланс {amount} для {user.name}")
            
        except ValidationError as e:
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", str(e)), ephemeral=True)
        except Exception as e:
            logger.error(f"Ошибка при установке баланса: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    @admin.subcommand(name="add_balance", description="Добавить баланс игроку")
    async def admin_add_balance(self, ctx, user: User, amount: int):
        """Добавить баланс игроку"""
        try:
            if amount == 0:
                raise ValidationError("Сумма должна быть отличной от нуля")
            
            # Получаем текущий баланс
            user_data = db.get_user(user.id)
            if not user_data:
                user_data = db.create_user(user.id, user.name)
            
            new_balance = db.add_to_user_balance(user.id, amount)
            if new_balance is None:
                await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Не удалось обновить баланс"), ephemeral=True)
                return
            
            embed = EmbedBuilder.create_success_embed(
                "✅ Баланс обновлен",
                MESSAGES['admin_balance_added'].format(username=user.name, amount=amount)
            )
            embed.add_field(name="💰 Новый баланс", value=f"{new_balance:,} 💰", inline=True)
            
            await ctx.respond(embed=embed)
            logger.info(f"Админ {ctx.author.name} добавил {amount} к балансу {user.name}")
            
        except ValidationError as e:
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", str(e)), ephemeral=True)
        except Exception as e:
            logger.error(f"Ошибка при добавлении баланса: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    @admin.subcommand(name="reset_user", description="Сбросить профиль игрока")
    async def admin_reset_user(self, ctx, user: User):
        """Сброс профиля игрока"""
        try:
            # Подтверждение сброса
            confirm_embed = EmbedBuilder.create_warning_embed(
                "⚠️ Подтверждение сброса",
                f"Вы уверены, что хотите полностью сбросить профиль игрока **{user.name}**?\n\nЭто действие необратимо!"
            )
            
            view = ConfirmResetView(ctx.author.id, user.id, user.name)
            await ctx.respond(embed=confirm_embed, view=view)
            
            # Ждем подтверждения
            await view.wait()
            
            if view.confirmed:
                db.reset_user(user.id)
                
                success_embed = EmbedBuilder.create_success_embed(
                    "✅ Профиль сброшен",
                    MESSAGES['admin_user_reset'].format(username=user.name)
                )
                
                await ctx.edit_original_response(embed=success_embed, view=None)
                logger.warning(f"Админ {ctx.author.name} сбросил профиль {user.name}")
            else:
                cancel_embed = EmbedBuilder.create_error_embed("❌ Отменено", "Сброс профиля отменен")
                await ctx.edit_original_response(embed=cancel_embed, view=None)
            
        except Exception as e:
            logger.error(f"Ошибка при сбросе пользователя: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    @admin.subcommand(name="role_add", description="Выдать роль игроку")
    async def admin_role_add(self, ctx, user: User, role_name: str):
        """Выдать роль игроку"""
        try:
            if not Validator.validate_role(role_name):
                raise ValidationError(VALIDATION_ERRORS['invalid_role'])
            
            if not isinstance(ctx.guild, discord.Guild):
                await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Команда доступна только на сервере"), ephemeral=True)
                return
            
            # Получаем роль по имени
            role_name_lower = role_name.lower()
            if role_name_lower == 'player':
                role_name_config = Config.ROLES['player']
            elif role_name_lower == 'helper':
                role_name_config = Config.ROLES['helper']
            elif role_name_lower == 'admin':
                role_name_config = Config.ROLES['admin']
            else:
                role_name_config = role_name
            
            target_role = discord.utils.get(ctx.guild.roles, name=role_name_config)
            if not target_role:
                await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", f"Роль '{role_name_config}' не найдена на сервере"), ephemeral=True)
                return
            
            # Добавляем роль пользователю
            member = ctx.guild.get_member(user.id)
            if member:
                await member.add_roles(target_role)
                
                embed = EmbedBuilder.create_success_embed(
                    "✅ Роль выдана",
                    MESSAGES['admin_role_added'].format(username=user.name, role=role_name_config)
                )
                
                await ctx.respond(embed=embed)
                logger.info(f"Админ {ctx.author.name} выдал роль {role_name_config} пользователю {user.name}")
            else:
                await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Пользователь не найден на сервере"), ephemeral=True)
            
        except ValidationError as e:
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", str(e)), ephemeral=True)
        except Exception as e:
            logger.error(f"Ошибка при выдаче роли: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    @admin.subcommand(name="role_remove", description="Снять роль с игрока")
    async def admin_role_remove(self, ctx, user: User, role_name: str):
        """Снять роль с игрока"""
        try:
            if not Validator.validate_role(role_name):
                raise ValidationError(VALIDATION_ERRORS['invalid_role'])
            
            if not isinstance(ctx.guild, discord.Guild):
                await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Команда доступна только на сервере"), ephemeral=True)
                return
            
            # Получаем роль по имени
            role_name_lower = role_name.lower()
            if role_name_lower == 'player':
                role_name_config = Config.ROLES['player']
            elif role_name_lower == 'helper':
                role_name_config = Config.ROLES['helper']
            elif role_name_lower == 'admin':
                role_name_config = Config.ROLES['admin']
            else:
                role_name_config = role_name
            
            target_role = discord.utils.get(ctx.guild.roles, name=role_name_config)
            if not target_role:
                await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", f"Роль '{role_name_config}' не найдена на сервере"), ephemeral=True)
                return
            
            # Снимаем роль с пользователя
            member = ctx.guild.get_member(user.id)
            if member:
                await member.remove_roles(target_role)
                
                embed = EmbedBuilder.create_success_embed(
                    "✅ Роль снята",
                    MESSAGES['admin_role_removed'].format(username=user.name, role=role_name_config)
                )
                
                await ctx.respond(embed=embed)
                logger.info(f"Админ {ctx.author.name} снял роль {role_name_config} с пользователя {user.name}")
            else:
                await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Пользователь не найден на сервере"), ephemeral=True)
            
        except ValidationError as e:
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", str(e)), ephemeral=True)
        except Exception as e:
            logger.error(f"Ошибка при снятии роли: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    @admin.subcommand(name="stats", description="Статистика казино")
    async def admin_stats(self, ctx):
        """Общая статистика казино"""
        try:
            # Получаем статистику
            stats = db.get_casino_stats()
            
            # Создаем embed
            embed = AdminEmbeds.create_admin_stats_embed(stats)
            
            await ctx.respond(embed=embed)
            
        except Exception as e:
            logger.error(f"Ошибка при получении статистики: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    @admin.subcommand(name="announce", description="Объявление в канал казино")
    async def admin_announce(self, ctx, message: str):
        """Объявление в канал казино"""
        try:
            # Создаем embed объявления
            embed = AdminEmbeds.create_announcement_embed(message, ctx.author.name)
            
            # Отправляем объявление
            await ctx.respond(embed=embed)
            
            # Также отправляем в общий канал если возможно
            if ctx.guild:
                # Ищем канал с названием "casino" или "казино"
                casino_channels = []
                for channel in ctx.guild.channels:
                    if isinstance(channel, discord.TextChannel):
                        if 'casino' in channel.name.lower() or 'казино' in channel.name.lower():
                            casino_channels.append(channel)
                
                # Отправляем в первый найденный канал или в текущий
                target_channel = casino_channels[0] if casino_channels else ctx.channel
                await target_channel.send(embed=embed)
            
            logger.info(f"Админ {ctx.author.name} сделал объявление: {message}")
            
        except Exception as e:
            logger.error(f"Ошибка при отправке объявления: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    @admin.subcommand(name="reload", description="Перезагрузить расширения бота")
    async def admin_reload(self, ctx):
        """Перезагрузка расширений бота"""
        try:
            # Подтверждение перезагрузки
            confirm_embed = EmbedBuilder.create_warning_embed(
                "⚠️ Подтверждение перезагрузки",
                "Вы уверены, что хотите перезагрузить все расширения бота?"
            )
            
            view = ConfirmReloadView(ctx.author.id)
            await ctx.respond(embed=confirm_embed, view=view)
            
            # Ждем подтверждения
            await view.wait()
            
            if view.confirmed:
                # Перезагружаем расширения
                extensions = ['cogs.games', 'cogs.player', 'cogs.admin', 'cogs.events']
                
                reloaded_extensions = []
                failed_extensions = []
                
                for ext in extensions:
                    try:
                        await self.bot.reload_extension(ext)
                        reloaded_extensions.append(ext)
                    except Exception as e:
                        failed_extensions.append((ext, str(e)))
                        logger.error(f"Ошибка при перезагрузке {ext}: {e}")
                
                # Создаем embed с результатами
                if failed_extensions:
                    embed = EmbedBuilder.create_error_embed(
                        "⚠️ Частичная перезагрузка",
                        f"Некоторые расширения не удалось перезагрузить:\n\n" + 
                        "\n".join([f"❌ {ext}: {error}" for ext, error in failed_extensions])
                    )
                else:
                    embed = EmbedBuilder.create_success_embed(
                        "✅ Перезагрузка завершена",
                        MESSAGES['admin_reload']
                    )
                
                if reloaded_extensions:
                    embed.add_field(
                        name="✅ Перезагружено",
                        value="\n".join([f"• {ext}" for ext in reloaded_extensions]),
                        inline=True
                    )
                
                if failed_extensions:
                    embed.add_field(
                        name="❌ Ошибки",
                        value="\n".join([f"• {ext}" for ext, _ in failed_extensions]),
                        inline=True
                    )
                
                await ctx.edit_original_response(embed=embed, view=None)
                
                logger.info(f"Админ {ctx.author.name} перезагрузил расширения")
            else:
                cancel_embed = EmbedBuilder.create_error_embed("❌ Отменено", "Перезагрузка отменена")
                await ctx.edit_original_response(embed=cancel_embed, view=None)
            
        except Exception as e:
            logger.error(f"Ошибка при перезагрузке: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)

class ConfirmResetView(discord.ui.View):
    """Подтверждение сброса пользователя"""
    
    def __init__(self, admin_id: int, user_id: int, username: str):
        super().__init__(timeout=30.0)
        self.admin_id = admin_id
        self.user_id = user_id
        self.username = username
        self.confirmed = False
    
    @discord.ui.button(label="Да, сбросить", style=discord.ButtonStyle.danger, emoji="⚠️")
    async def confirm_button(self, button: discord.ui.Button, interaction: discord.Interaction):
        if interaction.user.id != self.admin_id:
            await interaction.response.send_message("Это не ваша команда!", ephemeral=True)
            return
        
        self.confirmed = True
        self.stop()
    
    @discord.ui.button(label="Отмена", style=discord.ButtonStyle.secondary, emoji="❌")
    async def cancel_button(self, button: discord.ui.Button, interaction: discord.Interaction):
        if interaction.user.id != self.admin_id:
            await interaction.response.send_message("Это не ваша команда!", ephemeral=True)
            return
        
        self.confirmed = False
        self.stop()

class ConfirmReloadView(discord.ui.View):
    """Подтверждение перезагрузки"""
    
    def __init__(self, admin_id: int):
        super().__init__(timeout=30.0)
        self.admin_id = admin_id
        self.confirmed = False
    
    @discord.ui.button(label="Да, перезагрузить", style=discord.ButtonStyle.danger, emoji="🔄")
    async def confirm_button(self, button: discord.ui.Button, interaction: discord.Interaction):
        if interaction.user.id != self.admin_id:
            await interaction.response.send_message("Это не ваша команда!", ephemeral=True)
            return
        
        self.confirmed = True
        self.stop()
    
    @discord.ui.button(label="Отмена", style=discord.ButtonStyle.secondary, emoji="❌")
    async def cancel_button(self, button: discord.ui.Button, interaction: discord.Interaction):
        if interaction.user.id != self.admin_id:
            await interaction.response.send_message("Это не ваша команда!", ephemeral=True)
            return
        
        self.confirmed = False
        self.stop()

async def setup(bot):
    await bot.add_cog(AdminCog(bot))