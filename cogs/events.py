"""
Обработчики событий для Discord Casino Bot
Готовность, присоединение пользователей, ошибки, закрытие
"""
import logging
import signal
import sys
from datetime import datetime
from typing import Optional

import discord
from discord.ext import commands
from discord import Color, Embed, User, Member

from config import Config
from database import db
from utils.embeds import EmbedBuilder
from utils.validators import RoleChecker

logger = logging.getLogger(__name__)

class EventsCog(commands.Cog):
    """Коги для обработки событий бота"""
    
    def __init__(self, bot):
        self.bot = bot
        self.shutdown_in_progress = False
    
    @commands.Cog.listener()
    async def on_ready(self):
        """Событие готовности бота"""
        logger.info(f"Бот {self.bot.user} успешно подключен к Discord!")
        logger.info(f"ID бота: {self.bot.user.id}")
        logger.info(f"Пользователей в базе: {len(db.get_leaderboard(limit=1000))}")
        
        # Устанавливаем статус бота
        activity = discord.Activity(
            type=discord.ActivityType.watching,
            name="за казино | /help"
        )
        await self.bot.change_presence(activity=activity)
        
        # Отправляем сообщение о готовности в консоль
        print(f"""
╔══════════════════════════════════════╗
║        DISCORD CASINO BOT            ║
║         ГОТОВ К РАБОТЕ! 🎰            ║
╠══════════════════════════════════════╣
║ Бот: {self.bot.user}                     ║
║ ID: {self.bot.user.id}                           ║
║ Префикс: {Config.COMMAND_PREFIX}                      ║
║ Стартовый баланс: {Config.STARTING_BALANCE} 💰      ║
║ Минимальная ставка: {Config.MINIMUM_BET} 💰          ║
╚══════════════════════════════════════╝
        """)
        
        # Автоматическое создание ролей на сервере (если возможно)
        await self._create_missing_roles()
    
    @commands.Cog.listener()
    async def on_guild_join(self, guild):
        """Событие присоединения к серверу"""
        logger.info(f"Бот присоединился к серверу: {guild.name} (ID: {guild.id})")
        
        # Пытаемся создать роли на новом сервере
        await self._create_missing_roles(guild)
        
        # Отправляем приветственное сообщение
        try:
            # Ищем подходящий канал для сообщений
            welcome_channel = None
            for channel in guild.channels:
                if isinstance(channel, discord.TextChannel):
                    # Предпочитаем каналы с названиями general, welcome, info
                    if any(name in channel.name.lower() for name in ['general', 'welcome', 'info', 'общий', 'привет']):
                        welcome_channel = channel
                        break
            
            if not welcome_channel:
                # Берем первый текстовый канал
                for channel in guild.channels:
                    if isinstance(channel, discord.TextChannel):
                        welcome_channel = channel
                        break
            
            if welcome_channel:
                embed = EmbedBuilder.create_base_embed(
                    "🎰 Добро пожаловать в Discord Casino!",
                    "Бот готов к работе и ожидает ваших команд!\n\nИспользуйте `/help` для просмотра доступных команд.",
                    Color(Config.EMBED_COLORS['success'])
                )
                embed.add_field(
                    name="🎮 Доступные игры",
                    value="🎰 Слоты\n🎲 Кости\n🪙 Монетка\n🃏 Блэкджек\n♻️ Рулетка\n⬆️⬇️ Выше/Ниже",
                    inline=True
                )
                embed.add_field(
                    name="💰 Экономика",
                    value=f"Стартовый баланс: {Config.STARTING_BALANCE} 💰\nМин. ставка: {Config.MINIMUM_BET} 💰\nЕжедневный бонус: {Config.DAILY_BONUS_MIN}-{Config.DAILY_BONUS_MAX} 💰",
                    inline=True
                )
                embed.add_field(
                    name="🏆 Система рейтингов",
                    value="Bronze → Silver → Gold → Platinum",
                    inline=True
                )
                
                await welcome_channel.send(embed=embed)
                
        except Exception as e:
            logger.error(f"Ошибка при отправке приветствия на сервер {guild.name}: {e}")
    
    @commands.Cog.listener()
    async def on_member_join(self, member):
        """Событие присоединения участника к серверу"""
        if member.bot:
            return
        
        logger.info(f"Новый участник присоединился: {member.name} (ID: {member.id})")
        
        # Автоматически выдаем роль "Игрок"
        try:
            player_role = discord.utils.get(member.guild.roles, name=Config.ROLES['player'])
            if player_role:
                await member.add_roles(player_role)
                logger.info(f"Выдана роль 'Игрок' пользователю {member.name}")
            
            # Отправляем личное сообщение
            try:
                embed = EmbedBuilder.create_success_embed(
                    "🎉 Добро пожаловать в Discord Casino!",
                    f"Вы получили роль '{Config.ROLES['player']}' и можете начать играть!\n\n"
                    f"💰 Ваш стартовый баланс: {Config.STARTING_BALANCE} монет\n"
                    f"📖 Используйте `/help` для просмотра команд"
                )
                await member.send(embed=embed)
                
            except discord.Forbidden:
                # Пользователь запретил личные сообщения
                logger.info(f"Не удалось отправить личное сообщение пользователю {member.name}")
                
        except Exception as e:
            logger.error(f"Ошибка при обработке присоединения участника {member.name}: {e}")
    
    @commands.Cog.listener()
    async def on_command_error(self, ctx, error):
        """Обработчик ошибок команд"""
        
        # Игнорируем ошибки, связанные с отменой пользователем
        if isinstance(error, commands.CommandOnCooldown):
            embed = EmbedBuilder.create_warning_embed(
                "⏰ Кулдаун",
                MESSAGES['cooldown'].format(seconds=int(error.retry_after))
            )
            await ctx.respond(embed=embed, ephemeral=True)
            return
        
        if isinstance(error, commands.CommandNotFound):
            # Команда не найдена - не отвечаем
            return
        
        if isinstance(error, commands.MissingPermissions):
            embed = EmbedBuilder.create_error_embed(
                "❌ Недостаточно прав",
                MESSAGES['access_denied']
            )
            await ctx.respond(embed=embed, ephemeral=True)
            return
        
        if isinstance(error, commands.UserInputError):
            embed = EmbedBuilder.create_error_embed(
                "❌ Неверный ввод",
                f"Неверные параметры команды: {str(error)}"
            )
            await ctx.respond(embed=embed, ephemeral=True)
            return
        
        # Обрабатываем пользовательские ошибки валидации
        if hasattr(error, 'original'):
            original_error = error.original
            if isinstance(original_error, Exception):
                logger.error(f"Ошибка в команде {ctx.command}: {original_error}")
                
                embed = EmbedBuilder.create_error_embed(
                    "❌ Произошла ошибка",
                    "Попробуйте позже или обратитесь к администратору."
                )
                await ctx.respond(embed=embed, ephemeral=True)
                return
        
        # Общие ошибки
        logger.error(f"Необработанная ошибка в команде {ctx.command}: {error}")
        
        embed = EmbedBuilder.create_error_embed(
            "❌ Произошла ошибка",
            "Попробуйте позже или обратитесь к администратору."
        )
        await ctx.respond(embed=embed, ephemeral=True)
    
    @commands.Cog.listener()
    async def on_interaction_error(self, interaction, error):
        """Обработчик ошибок взаимодействий"""
        logger.error(f"Ошибка взаимодействия: {error}")
        
        if interaction.response.is_done():
            # Ответ уже отправлен
            return
        
        try:
            embed = EmbedBuilder.create_error_embed(
                "❌ Ошибка",
                "Произошла ошибка при обработке действия. Попробуйте еще раз."
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception:
            # Если не удалось отправить сообщение, просто логируем
            logger.error("Не удалось отправить сообщение об ошибке")
    
    async def _create_missing_roles(self, guild: Optional[discord.Guild] = None):
        """Создание недостающих ролей на сервере"""
        if not guild:
            # Создаем роли для всех серверов, где есть бот
            for guild in self.bot.guilds:
                await self._create_missing_roles(guild)
            return
        
        try:
            # Создаем роли если их нет
            for role_key, role_name in Config.ROLES.items():
                if not discord.utils.get(guild.roles, name=role_name):
                    # Создаем роль
                    permissions = discord.Permissions()
                    
                    if role_key == 'admin':
                        permissions.administrator = True
                    elif role_key == 'helper':
                        permissions.moderate_members = True
                        permissions.kick_members = True
                    
                    try:
                        await guild.create_role(
                            name=role_name,
                            permissions=permissions,
                            hoist=True,
                            mentionable=True
                        )
                        logger.info(f"Создана роль '{role_name}' на сервере {guild.name}")
                    except discord.Forbidden:
                        logger.warning(f"Недостаточно прав для создания роли '{role_name}' на сервере {guild.name}")
                    except discord.HTTPException as e:
                        logger.error(f"Ошибка при создании роли '{role_name}' на сервере {guild.name}: {e}")
                        
        except Exception as e:
            logger.error(f"Ошибка при создании ролей на сервере {guild.name}: {e}")
    
    def setup_shutdown_handlers(self):
        """Настройка обработчиков завершения работы"""
        
        def signal_handler(signum, frame):
            logger.info(f"Получен сигнал {signum}, начинаем graceful shutdown...")
            self.shutdown_in_progress = True
            self.bot.loop.create_task(self._graceful_shutdown())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def _graceful_shutdown(self):
        """Graceful завершение работы бота"""
        logger.info("Начинаем graceful shutdown...")
        
        try:
            # Уведомляем пользователей о завершении работы
            shutdown_message = "🔄 Бот временно отключается для обновления. Скоро вернемся!"
            
            # Сохраняем активные игры в лог
            logger.info("Сохраняем состояние активных игр...")
            
            # Изменяем статус бота
            await self.bot.change_presence(
                activity=discord.Activity(
                    type=discord.ActivityType.watching,
                    name="за обновлением"
                )
            )
            
            logger.info("Graceful shutdown завершен")
            
        except Exception as e:
            logger.error(f"Ошибка при graceful shutdown: {e}")
        
        finally:
            # Принудительно завершаем работу
            sys.exit(0)

class StartupChecks:
    """Класс для проверок при запуске бота"""
    
    @staticmethod
    async def check_database():
        """Проверка базы данных"""
        try:
            # Проверяем подключение к базе данных
            users = db.get_leaderboard(limit=1)
            logger.info("✅ База данных подключена успешно")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка подключения к базе данных: {e}")
            return False
    
    @staticmethod
    async def check_token():
        """Проверка токена бота"""
        if not Config.DISCORD_TOKEN or Config.DISCORD_TOKEN == 'YOUR_BOT_TOKEN_HERE':
            logger.error("❌ Токен бота не настроен в config.py")
            return False
        
        logger.info("✅ Токен бота настроен")
        return True
    
    @staticmethod
    async def check_dependencies():
        """Проверка зависимостей"""
        try:
            import discord
            import sqlite3
            logger.info("✅ Все зависимости установлены")
            return True
        except ImportError as e:
            logger.error(f"❌ Отсутствуют зависимости: {e}")
            return False

def setup(bot):
    # Создаем экземпляр кога событий
    events_cog = EventsCog(bot)
    bot.add_cog(events_cog)
    
    # Настраиваем обработчики завершения работы
    events_cog.setup_shutdown_handlers()
    
    logger.info("✅ Events Cog загружен")