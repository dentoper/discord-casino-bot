"""
Casino Roles Management System
Управление ролями казино для Discord бота
"""

import discord
from discord import app_commands
from discord.ext import commands
from discord.utils import get

import config
import database as db


class CasinoRoles(commands.Cog):
    """Управление ролями казино"""
    
    def __init__(self, bot):
        self.bot = bot
    
    @commands.Cog.listener()
    async def on_ready(self):
        """Проверка ролей при запуске бота"""
        print("🔍 Проверка ролей казино...")
        
        if not self.bot.guilds:
            print("⚠️ Бот не присоединен ни к одному серверу!")
            return
        
        # Проверяем на первом доступном сервере
        guild = self.bot.guilds[0]
        
        result = await self.check_roles_exist(guild, silent=False)
        
        if result['missing']:
            print(f"⚠️ {result['message']}")
            print(f"💡 Используйте команду /казино_роли_создать для создания отсутствующих ролей")
        else:
            print("✅ Все роли казино найдены!")
    
    async def check_roles_exist(self, guild, silent=True):
        """
        Проверяет наличие всех ролей казино на сервере
        
        Args:
            guild: Discord сервер
            silent: Silent mode (не выводить в консоль)
        
        Returns:
            dict: Статус проверки {exists: bool, missing: list, message: str}
        """
        if not guild:
            return {
                'exists': False,
                'missing': ['guild'],
                'message': 'Сервер не найден'
            }
        
        required_roles = {
            'PLAYER_ROLE_ID': config.PLAYER_ROLE_ID,
            'ADMIN_ROLE_ID': config.ADMIN_ROLE_ID,
            'MODERATOR_ROLE_ID': config.MODERATOR_ROLE_ID
        }
        
        existing = []
        missing = []
        found_ids = []
        
        for role_key, role_id in required_roles.items():
            role = guild.get_role(role_id)
            if role:
                existing.append(role_key.replace('_ROLE_ID', ''))
                found_ids.append(f"{role_key}: {role_id}")
            else:
                missing.append(role_key.replace('_ROLE_ID', ''))
        
        exists = len(missing) == 0
        
        if not silent:
            if exists:
                print(f"✅ Все роли казино найдены на сервере '{guild.name}':")
                for role_id in found_ids:
                    print(f"   {role_id}")
            else:
                print(f"❌ Отсутствующие роли на сервере '{guild.name}': {', '.join(missing)}")
        
        return {
            'exists': exists,
            'existing': existing,
            'missing': missing,
            'message': f'Найдено: {len(existing)}, Отсутствует: {len(missing)}'
        }
    
    async def log_role_action(self, action, details):
        """
        Логирует действия с ролями
        
        Args:
            action: Тип действия
            details: Детали действия
        """
        log_message = f"👑 {action}: {details}"
        print(log_message)
        
        # Лог в Discord канал (если настроен)
        if config.LOGS_CHANNEL_ID:
            try:
                channel = self.bot.get_channel(config.LOGS_CHANNEL_ID)
                if channel:
                    embed = discord.Embed(
                        title="👑 Управление ролями казино",
                        description=details,
                        color=config.COLORS['info'],
                        timestamp=discord.utils.utcnow()
                    )
                    embed.add_field(name="Действие", value=action, inline=False)
                    embed.set_footer(text="Casino Bot")
                    await channel.send(embed=embed)
            except Exception as e:
                print(f"⚠️ Ошибка отправки лога в Discord: {e}")
    
    async def create_casino_roles(self, guild):
        """
        Создает роли казино на сервере
        
        Args:
            guild: Discord сервер
        
        Returns:
            dict: Результат создания ролей
        """
        if not guild.me.guild_permissions.manage_roles:
            return {
                'success': False,
                'message': '❌ У бота нет прав на управление ролями!'
            }
        
        created = []
        existing = []
        errors = []
        
        # Проверяем и создаем каждую роль
        for role_type in ['PLAYER', 'ADMIN', 'MODERATOR']:
            role_config = config.ROLE_SETTINGS[role_type]
            role = discord.utils.get(guild.roles, name=role_config['name'])
            
            if role:
                existing.append(role_config['name'])
                await self.log_role_action(
                    "Роль уже существует",
                    f"Роль '{role_config['name']}' уже существует (ID: {role.id})"
                )
            else:
                try:
                    new_role = await guild.create_role(
                        name=role_config['name'],
                        color=discord.Color(role_config['color']),
                        hoist=role_config.get('hoist', False),
                        mentionable=True
                    )
                    created.append(f"{role_config['name']} (ID: {new_role.id})")
                    
                    await self.log_role_action(
                        "Роль создана",
                        f"Создана роль '{role_config['name']}' (ID: {new_role.id})"
                    )
                except discord.Forbidden:
                    errors.append(f"Недостаточно прав для создания '{role_config['name']}'")
                except Exception as e:
                    errors.append(f"Ошибка при создании '{role_config['name']}': {e}")
        
        message_parts = []
        if created:
            message_parts.append(f"✅ Создано: {', '.join(created)}")
        if existing:
            message_parts.append(f"⚠️ Уже существует: {', '.join(existing)}")
        if errors:
            message_parts.append(f"❌ Ошибки: {', '.join(errors)}")
        
        return {
            'success': len(errors) == 0 and len(created) > 0,
            'created': created,
            'existing': existing,
            'errors': errors,
            'message': '\n'.join(message_parts) if message_parts else "Ничего не изменилось"
        }
    
    async def sync_roles_with_database(self, guild):
        """
        Синхронизирует роли казино с базой данных
        
        Args:
            guild: Discord сервер
        
        Returns:
            dict: Статистика синхронизации
        """
        if not guild.me.guild_permissions.manage_roles:
            return {
                'success': False,
                'message': '❌ У бота нет прав на управление ролями!'
            }
        
        # Получаем всех пользователей из БД
        db_users = await db.get_all_users()
        
        player_role = guild.get_role(config.PLAYER_ROLE_ID)
        admin_role = guild.get_role(config.ADMIN_ROLE_ID)
        moderator_role = guild.get_role(config.MODERATOR_ROLE_ID)
        
        if not all([player_role, admin_role, moderator_role]):
            return {
                'success': False,
                'message': '❌ Не все роли казино найдены! Создайте их сначала.'
            }
        
        synced = 0
        errors = 0
        skipped = 0
        
        for user_data in db_users:
            discord_id = user_data.get('discord_id')
            if not discord_id:
                continue
            
            member = guild.get_member(int(discord_id))
            if not member:
                skipped += 1
                continue
            
            try:
                role_changed = False
                
                # Проверяем и выдаем роль игрока, если пользователь в БД
                if not has_role(member, player_role):
                    await member.add_roles(player_role, reason="Авто-выдача: пользователь в БД казино")
                    role_changed = True
                
                # Проверяем и выдаем роль админа, если есть права
                if user_data.get('is_admin', False) and not has_role(member, admin_role):
                    await member.add_roles(admin_role, reason="Авто-выдача: админ в БД казино")
                    role_changed = True
                
                if role_changed:
                    synced += 1
                    
            except Exception as e:
                errors += 1
                print(f"⚠️ Ошибка синхронизации ролей для {member}: {e}")
        
        await self.log_role_action(
            "Синхронизация ролей",
            f"Синхронизировано: {synced}, Пропущено: {skipped}, Ошибки: {errors}"
        )
        
        return {
            'success': errors == 0,
            'synced': synced,
            'skipped': skipped,
            'errors': errors,
            'message': f"Синхронизация завершена:\n✅ Синхронизировано: {synced}\n⚠️ Пропущено: {skipped}\n❌ Ошибки: {errors}"
        }
    
    async def auto_assign_role(self, member, role_type):
        """
        Автоматически выдает роль при первом использовании команды
        
        Args:
            member: Discord пользователь
            role_type: Тип роли ('player', 'admin', 'moderator')
        
        Returns:
            bool: Успешность операции
        """
        if not member.guild.me.guild_permissions.manage_roles:
            return False
        
        role_id_map = {
            'player': config.PLAYER_ROLE_ID,
            'admin': config.ADMIN_ROLE_ID,
            'moderator': config.MODERATOR_ROLE_ID
        }
        
        role_id = role_id_map.get(role_type.lower())
        if not role_id:
            return False
        
        role = member.guild.get_role(role_id)
        if not role:
            return False
        
        if not has_role(member, role):
            try:
                await member.add_roles(role, reason=f"Авто-выдача роли {role_type}")
                await self.log_role_action(
                    "Авто-выдача роли",
                    f"Роль '{role.name}' выдана {member.display_name}"
                )
                return True
            except Exception as e:
                print(f"⚠️ Ошибка авто-выдачи роли: {e}")
        
        return False
    
    @app_commands.command(name="казино_роли_создать", description="Создать роли казино на сервере")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def create_casino_roles_command(self, interaction: discord.Interaction):
        """Создание ролей казино на сервере"""
        await interaction.response.defer(ephemeral=True)
        
        result = await self.create_casino_roles(interaction.guild)
        
        embed = discord.Embed(
            title="🎭 Управление ролями казино",
            description=result['message'],
            color=config.COLORS['success'] if result['success'] else config.COLORS['error']
        )
        
        if result.get('created'):
            embed.add_field(
                name="Созданы роли",
                value="\n".join(result['created']),
                inline=False
            )
            embed.add_field(
                name="⚠️ Важно!",
                value="Скопируйте ID ролей и обновите config.py!",
                inline=False
            )
        
        await interaction.followup.send(embed=embed)
    
    @app_commands.command(name="казино_роли_проверить", description="Проверить наличие и статус ролей казино")
    async def check_casino_roles_command(self, interaction: discord.Interaction):
        """Проверка ролей казино на сервере"""
        await interaction.response.defer(ephemeral=True)
        
        result = await self.check_roles_exist(interaction.guild, silent=True)
        
        embed = discord.Embed(
            title="🔍 Проверка ролей казино",
            color=config.COLORS['info']
        )
        
        # Показываем текущие ID из конфига
        role_info = f"**Player:** {config.PLAYER_ROLE_ID or 'Не установлен'}\n"
        role_info += f"**Admin:** {config.ADMIN_ROLE_ID or 'Не установлен'}\n"
        role_info += f"**Moderator:** {config.MODERATOR_ROLE_ID or 'Не установлен'}"
        
        embed.add_field(name="ID ролей в конфиге", value=role_info, inline=False)
        
        if result['missing']:
            missing_list = "\n".join([f"❌ {role}" for role in result['missing']])
            embed.add_field(name="Отсутствующие роли", value=missing_list, inline=False)
            embed.add_field(
                name="💡 Рекомендация",
                value="Используйте `/казино_роли_создать` для создания отсутствующих ролей",
                inline=False
            )
        else:
            embed.add_field(name="✅ Статус", value="Все роли найдены и работают!")
        
        await interaction.followup.send(embed=embed)
    
    @app_commands.command(name="казино_роли_синхро", description="Синхронизировать роли казино с базой данных")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def sync_casino_roles_command(self, interaction: discord.Interaction):
        """Синхронизация ролей казино с базой данных"""
        await interaction.response.defer(ephemeral=True)
        
        result = await self.sync_roles_with_database(interaction.guild)
        
        embed = discord.Embed(
            title="🔄 Синхронизация ролей",
            description=result['message'],
            color=config.COLORS['success'] if result['success'] else config.COLORS['error']
        )
        
        await interaction.followup.send(embed=embed)
    
    @app_commands.command(name="админ_роль", description="Выдать роль казино пользователю")
    @app_commands.checks.has_permissions(manage_roles=True)
    @app_commands.choices(role_type=[
        app_commands.Choice(name="Игрок", value="player"),
        app_commands.Choice(name="Администратор", value="admin"),
        app_commands.Choice(name="Модератор", value="moderator")
    ])
    async def admin_role_command(
        self, 
        interaction: discord.Interaction, 
        user: discord.Member,
        role_type: app_commands.Choice[str]
    ):
        """Выдача роли казино пользователю"""
        await interaction.response.defer(ephemeral=True)
        
        role_id_map = {
            'player': config.PLAYER_ROLE_ID,
            'admin': config.ADMIN_ROLE_ID,
            'moderator': config.MODERATOR_ROLE_ID
        }
        
        role_id = role_id_map.get(role_type.value)
        if not role_id:
            await interaction.followup.send(
                embed=discord.Embed(
                    title="❌ Ошибка",
                    description="Роль не найдена в конфигурации",
                    color=config.COLORS['error']
                )
            )
            return
        
        role = interaction.guild.get_role(role_id)
        if not role:
            await interaction.followup.send(
                embed=discord.Embed(
                    title="❌ Ошибка",
                    description=f"Роль не найдена на сервере!\nУбедитесь, что ID правильный: {role_id}",
                    color=config.COLORS['error']
                )
            )
            return
        
        try:
            await user.add_roles(role, reason=f"Выдача роли казино администратором {interaction.user}")
            await self.log_role_action(
                "Роль выдана",
                f"{interaction.user} выдал роль '{role.name}' {user}"
            )
            
            embed = discord.Embed(
                title="✅ Роль выдана",
                description=f"Роль **{role.name}** выдана {user.mention}\nТип: {role_type.name}",
                color=config.COLORS['success']
            )
            await interaction.followup.send(embed=embed)
            
        except discord.Forbidden:
            await interaction.followup.send(
                embed=discord.Embed(
                    title="❌ Ошибка прав",
                    description="Недостаточно прав для выдачи этой роли",
                    color=config.COLORS['error']
                )
            )
        except Exception as e:
            await interaction.followup.send(
                embed=discord.Embed(
                    title="❌ Ошибка",
                    description=f"Не удалось выдать роль: {e}",
                    color=config.COLORS['error']
                )
            )
    
    @create_casino_roles_command.error
    @sync_casino_roles_command.error
    @admin_role_command.error
    async def role_commands_error(self, interaction: discord.Interaction, error):
        """Обработка ошибок команд управления ролями"""
        if isinstance(error, app_commands.errors.MissingPermissions):
            embed = discord.Embed(
                title="❌ Недостаточно прав",
                description="У вас нет прав на управление ролями на этом сервере",
                color=config.COLORS['error']
            )
        else:
            embed = discord.Embed(
                title="❌ Ошибка",
                description=f"Произошла ошибка: {error}",
                color=config.COLORS['error']
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)


def has_role(member, role):
    """Проверяет, есть ли у пользователя указанная роль"""
    return role in member.roles


async def setup(bot):
    """Setup function for the cog"""
    await bot.add_cog(CasinoRoles(bot))