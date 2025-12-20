""" 
Админ-команды для Discord Casino Bot.

Совместимо с discord.py 2.3.2 (app_commands).
"""

import logging
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from config import Config
from database import db
from utils.embeds import AdminEmbeds, EmbedBuilder
from utils.constants import MESSAGES, VALIDATION_ERRORS
from utils.validators import Validator, RoleChecker, ValidationError

logger = logging.getLogger(__name__)


def _admin_check(interaction: discord.Interaction) -> bool:
    if not isinstance(interaction.user, discord.Member):
        return False
    return RoleChecker.can_access_admin_commands(interaction.user)


class AdminCog(commands.Cog):
    """Команды администратора"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.CheckFailure):
            await interaction.response.send_message(
                embed=EmbedBuilder.create_error_embed("❌ Доступ запрещён", MESSAGES['access_denied']),
                ephemeral=True,
            )
            return

        logger.error(f"Ошибка app command: {error}")
        if interaction.response.is_done():
            await interaction.followup.send(
                embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(error))),
                ephemeral=True,
            )
        else:
            await interaction.response.send_message(
                embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(error))),
                ephemeral=True,
            )

    @app_commands.command(name="admin_set_balance", description="Установить баланс игроку")
    @app_commands.check(_admin_check)
    @app_commands.describe(user="Игрок", amount="Новый баланс")
    async def admin_set_balance(self, interaction: discord.Interaction, user: discord.User, amount: int):
        try:
            if amount < 0:
                raise ValidationError("Баланс не может быть отрицательным")

            user_data = db.get_user(user.id)
            if not user_data:
                db.create_user(user.id, user.name)

            db.update_user_balance(user.id, amount)

            embed = EmbedBuilder.create_success_embed(
                "✅ Баланс установлен",
                MESSAGES['admin_balance_set'].format(username=user.name, amount=amount),
            )
            await interaction.response.send_message(embed=embed)
            logger.info(f"Админ {interaction.user} установил баланс {amount} для {user}")

        except ValidationError as e:
            await interaction.response.send_message(embed=EmbedBuilder.create_error_embed("❌ Ошибка", str(e)), ephemeral=True)

    @app_commands.command(name="admin_add_balance", description="Добавить баланс игроку")
    @app_commands.check(_admin_check)
    @app_commands.describe(user="Игрок", amount="Сумма (может быть отрицательной)")
    async def admin_add_balance(self, interaction: discord.Interaction, user: discord.User, amount: int):
        try:
            if amount == 0:
                raise ValidationError("Сумма должна быть отличной от нуля")

            user_data = db.get_user(user.id)
            if not user_data:
                db.create_user(user.id, user.name)

            new_balance = db.add_to_user_balance(user.id, amount)
            if new_balance is None:
                await interaction.response.send_message(
                    embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Не удалось обновить баланс"),
                    ephemeral=True,
                )
                return

            embed = EmbedBuilder.create_success_embed(
                "✅ Баланс обновлен",
                MESSAGES['admin_balance_added'].format(username=user.name, amount=amount),
            )
            embed.add_field(name="💰 Новый баланс", value=f"{new_balance:,} 💰", inline=True)

            await interaction.response.send_message(embed=embed)
            logger.info(f"Админ {interaction.user} добавил {amount} к балансу {user}")

        except ValidationError as e:
            await interaction.response.send_message(embed=EmbedBuilder.create_error_embed("❌ Ошибка", str(e)), ephemeral=True)

    @app_commands.command(name="admin_reset_user", description="Сбросить профиль игрока")
    @app_commands.check(_admin_check)
    @app_commands.describe(user="Игрок")
    async def admin_reset_user(self, interaction: discord.Interaction, user: discord.User):
        confirm_embed = EmbedBuilder.create_warning_embed(
            "⚠️ Подтверждение сброса",
            f"Вы уверены, что хотите полностью сбросить профиль игрока **{user.name}**?\n\nЭто действие необратимо!",
        )

        view = ConfirmResetView(interaction.user.id)
        await interaction.response.send_message(embed=confirm_embed, view=view)

        await view.wait()
        if not view.confirmed:
            cancel_embed = EmbedBuilder.create_error_embed("❌ Отменено", "Сброс профиля отменен")
            await interaction.edit_original_response(embed=cancel_embed, view=None)
            return

        db.reset_user(user.id)
        success_embed = EmbedBuilder.create_success_embed(
            "✅ Профиль сброшен",
            MESSAGES['admin_user_reset'].format(username=user.name),
        )
        await interaction.edit_original_response(embed=success_embed, view=None)
        logger.warning(f"Админ {interaction.user} сбросил профиль {user}")

    @app_commands.command(name="admin_role_add", description="Выдать роль игроку")
    @app_commands.check(_admin_check)
    @app_commands.guild_only()
    @app_commands.describe(user="Игрок", role_name="player/helper/admin")
    async def admin_role_add(self, interaction: discord.Interaction, user: discord.User, role_name: str):
        try:
            if not interaction.guild:
                await interaction.response.send_message(
                    embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Команда доступна только на сервере"),
                    ephemeral=True,
                )
                return

            if not Validator.validate_role(role_name):
                raise ValidationError(VALIDATION_ERRORS['invalid_role'])

            role_name_lower = role_name.lower()
            role_name_config = Config.ROLES.get(role_name_lower, role_name)

            target_role = discord.utils.get(interaction.guild.roles, name=role_name_config)
            if not target_role:
                await interaction.response.send_message(
                    embed=EmbedBuilder.create_error_embed("❌ Ошибка", f"Роль '{role_name_config}' не найдена на сервере"),
                    ephemeral=True,
                )
                return

            member = interaction.guild.get_member(user.id)
            if not member:
                await interaction.response.send_message(
                    embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Пользователь не найден на сервере"),
                    ephemeral=True,
                )
                return

            await member.add_roles(target_role)
            embed = EmbedBuilder.create_success_embed(
                "✅ Роль выдана",
                MESSAGES['admin_role_added'].format(username=user.name, role=role_name_config),
            )
            await interaction.response.send_message(embed=embed)

        except ValidationError as e:
            await interaction.response.send_message(embed=EmbedBuilder.create_error_embed("❌ Ошибка", str(e)), ephemeral=True)

    @app_commands.command(name="admin_role_remove", description="Снять роль с игрока")
    @app_commands.check(_admin_check)
    @app_commands.guild_only()
    @app_commands.describe(user="Игрок", role_name="player/helper/admin")
    async def admin_role_remove(self, interaction: discord.Interaction, user: discord.User, role_name: str):
        try:
            if not interaction.guild:
                await interaction.response.send_message(
                    embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Команда доступна только на сервере"),
                    ephemeral=True,
                )
                return

            if not Validator.validate_role(role_name):
                raise ValidationError(VALIDATION_ERRORS['invalid_role'])

            role_name_lower = role_name.lower()
            role_name_config = Config.ROLES.get(role_name_lower, role_name)

            target_role = discord.utils.get(interaction.guild.roles, name=role_name_config)
            if not target_role:
                await interaction.response.send_message(
                    embed=EmbedBuilder.create_error_embed("❌ Ошибка", f"Роль '{role_name_config}' не найдена на сервере"),
                    ephemeral=True,
                )
                return

            member = interaction.guild.get_member(user.id)
            if not member:
                await interaction.response.send_message(
                    embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Пользователь не найден на сервере"),
                    ephemeral=True,
                )
                return

            await member.remove_roles(target_role)
            embed = EmbedBuilder.create_success_embed(
                "✅ Роль снята",
                MESSAGES['admin_role_removed'].format(username=user.name, role=role_name_config),
            )
            await interaction.response.send_message(embed=embed)

        except ValidationError as e:
            await interaction.response.send_message(embed=EmbedBuilder.create_error_embed("❌ Ошибка", str(e)), ephemeral=True)

    @app_commands.command(name="admin_stats", description="Статистика казино")
    @app_commands.check(_admin_check)
    async def admin_stats(self, interaction: discord.Interaction):
        stats = db.get_casino_stats()
        embed = AdminEmbeds.create_admin_stats_embed(stats)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="admin_announce", description="Объявление в канал казино")
    @app_commands.check(_admin_check)
    @app_commands.describe(message="Текст объявления")
    async def admin_announce(self, interaction: discord.Interaction, message: str):
        embed = AdminEmbeds.create_announcement_embed(message, str(interaction.user))
        await interaction.response.send_message(embed=embed)

        if not interaction.guild:
            return

        try:
            # Попытка найти канал по ID, если он настроен в конфиге
            target_channel = None
            if Config.CASINO_CHANNEL_ID > 0:
                target_channel = interaction.guild.get_channel(Config.CASINO_CHANNEL_ID)
            
            # Если канал не найден по ID, пробуем найти по названию
            if not target_channel:
                casino_channels = [
                    ch
                    for ch in interaction.guild.channels
                    if isinstance(ch, discord.TextChannel) and ('casino' in ch.name.lower() or 'казино' in ch.name.lower())
                ]
                target_channel = casino_channels[0] if casino_channels else interaction.channel
            
            if target_channel and isinstance(target_channel, discord.abc.Messageable):
                await target_channel.send(embed=embed)
        except Exception as e:
            logger.error(f"Ошибка при отправке объявления: {e}")

    @app_commands.command(name="admin_reload", description="Перезагрузить расширения бота")
    @app_commands.check(_admin_check)
    async def admin_reload(self, interaction: discord.Interaction):
        confirm_embed = EmbedBuilder.create_warning_embed(
            "⚠️ Подтверждение перезагрузки",
            "Вы уверены, что хотите перезагрузить все расширения бота?",
        )
        view = ConfirmReloadView(interaction.user.id)
        await interaction.response.send_message(embed=confirm_embed, view=view)

        await view.wait()
        if not view.confirmed:
            cancel_embed = EmbedBuilder.create_error_embed("❌ Отменено", "Перезагрузка отменена")
            await interaction.edit_original_response(embed=cancel_embed, view=None)
            return

        extensions = [
            'cogs.events',
            'cogs.player',
            'cogs.games',
            'cogs.games_extended',
            'cogs.admin',
        ]

        reloaded = []
        failed = []
        for ext in extensions:
            try:
                await self.bot.reload_extension(ext)
                reloaded.append(ext)
            except Exception as e:
                failed.append((ext, str(e)))

        try:
            await self.bot.tree.sync()
        except Exception as e:
            logger.error(f"Ошибка синхронизации команд после reload: {e}")

        if failed:
            embed = EmbedBuilder.create_error_embed(
                "⚠️ Частичная перезагрузка",
                "Некоторые расширения не удалось перезагрузить:\n\n" + "\n".join([f"❌ {ext}: {err}" for ext, err in failed]),
            )
        else:
            embed = EmbedBuilder.create_success_embed("✅ Перезагрузка завершена", MESSAGES['admin_reload'])

        if reloaded:
            embed.add_field(name="✅ Перезагружено", value="\n".join([f"• {e}" for e in reloaded]), inline=False)
        if failed:
            embed.add_field(name="❌ Ошибки", value="\n".join([f"• {e}" for e, _ in failed]), inline=False)

        await interaction.edit_original_response(embed=embed, view=None)


class ConfirmResetView(discord.ui.View):
    """Подтверждение сброса пользователя"""

    def __init__(self, admin_id: int):
        super().__init__(timeout=30.0)
        self.admin_id = admin_id
        self.confirmed: Optional[bool] = None

    @discord.ui.button(label="Да, сбросить", style=discord.ButtonStyle.danger, emoji="⚠️")
    async def confirm_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.admin_id:
            await interaction.response.send_message("Это не ваша команда!", ephemeral=True)
            return
        self.confirmed = True
        await interaction.response.defer()
        self.stop()

    @discord.ui.button(label="Отмена", style=discord.ButtonStyle.secondary, emoji="❌")
    async def cancel_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.admin_id:
            await interaction.response.send_message("Это не ваша команда!", ephemeral=True)
            return
        self.confirmed = False
        await interaction.response.defer()
        self.stop()


class ConfirmReloadView(discord.ui.View):
    """Подтверждение перезагрузки"""

    def __init__(self, admin_id: int):
        super().__init__(timeout=30.0)
        self.admin_id = admin_id
        self.confirmed: Optional[bool] = None

    @discord.ui.button(label="Да, перезагрузить", style=discord.ButtonStyle.danger, emoji="🔄")
    async def confirm_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.admin_id:
            await interaction.response.send_message("Это не ваша команда!", ephemeral=True)
            return
        self.confirmed = True
        await interaction.response.defer()
        self.stop()

    @discord.ui.button(label="Отмена", style=discord.ButtonStyle.secondary, emoji="❌")
    async def cancel_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.admin_id:
            await interaction.response.send_message("Это не ваша команда!", ephemeral=True)
            return
        self.confirmed = False
        await interaction.response.defer()
        self.stop()


async def setup(bot: commands.Bot):
    await bot.add_cog(AdminCog(bot))
