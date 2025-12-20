#!/usr/bin/env python3
"""
Discord Casino Bot - Главный файл запуска
Полнофункциональный Discord бот-казино с играми и системой ролей
"""
import asyncio
import logging
import sys
from datetime import datetime

import discord
from discord.ext import commands

# Импортируем конфигурацию
from config import Config
from cogs.events import StartupChecks

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('casino_bot.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

class CasinoBot(commands.Bot):
    """Главный класс бота казино"""
    
    def __init__(self):
        # Настройка intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True
        
        super().__init__(
            command_prefix=Config.COMMAND_PREFIX,
            case_insensitive=True,
            intents=intents,
            description=Config.BOT_DESCRIPTION,
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="за казино | /help"
            ),
            status=discord.Status.online
        )
        
        self.startup_time = datetime.now()
        
    async def setup_hook(self):
        """Настройка при запуске бота"""
        logger.info("🔧 Настройка бота...")
        
        # Проверяем зависимости
        if not await StartupChecks.check_dependencies():
            logger.error("❌ Не все зависимости установлены!")
            sys.exit(1)
        
        # Проверяем токен
        if not await StartupChecks.check_token():
            logger.error("❌ Токен бота не настроен!")
            sys.exit(1)
        
        # Проверяем базу данных
        if not await StartupChecks.check_database():
            logger.error("❌ Ошибка подключения к базе данных!")
            sys.exit(1)
        
        # Загружаем расширения
        await self.load_extensions()

        # Синхронизируем slash-команды
        try:
            synced = await self.tree.sync()
            logger.info(f"✅ Slash-команды синхронизированы: {len(synced)}")
        except Exception as e:
            logger.error(f"❌ Ошибка синхронизации slash-команд: {e}")
            raise

        logger.info("✅ Настройка бота завершена")
    
    async def load_extensions(self):
        """Загрузка всех расширений (cogs)"""
        extensions = [
            'cogs.events',
            'cogs.player', 
            'cogs.games',
            'cogs.games_extended',
            'cogs.admin'
        ]
        
        for extension in extensions:
            try:
                await self.load_extension(extension)
                logger.info(f"✅ Загружено: {extension}")
            except Exception as e:
                logger.error(f"❌ Ошибка загрузки {extension}: {e}")
                raise
    
    async def on_ready(self):
        """Событие готовности бота"""
        logger.info(f"""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║            🎰 DISCORD CASINO BOT - ГОТОВ! 🎰                 ║
║                                                              ║
╠══════════════════════════════════════════════════════════════╣
║ Бот: {self.user}                                          ║
║ ID: {self.user.id}                                                      ║
║ Серверов: {len(self.guilds)}                                                     ║
║ Пользователей: {len(self.users)}                                                   ║
║ Время запуска: {self.startup_time.strftime('%Y-%m-%d %H:%M:%S')}                 ║
║ Префикс команд: {Config.COMMAND_PREFIX}                                          ║
║                                                              ║
║ 🎮 ДОСТУПНЫЕ ИГРЫ:                                         ║
║ 🎰 Слоты | 🎲 Кости | 🪙 Монетка                         ║
║ 🃏 Блэкджек | ♻️ Рулетка | ⬆️⬇️ Выше/Ниже              ║
║                                                              ║
║ 💰 ЭКОНОМИКА:                                             ║
║ Стартовый баланс: {Config.STARTING_BALANCE} 💰 | Мин. ставка: {Config.MINIMUM_BET} 💰         ║
║ Ежедневный бонус: {Config.DAILY_BONUS_MIN}-{Config.DAILY_BONUS_MAX} 💰                               ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
        """)
        
        # Обновляем статус каждые 5 минут
        self.loop.create_task(self.update_status())
    
    async def on_guild_join(self, guild):
        """Событие присоединения к серверу"""
        logger.info(f"🚀 Бот присоединился к серверу: {guild.name} (ID: {guild.id})")
        
        # Отправляем приветственное сообщение
        try:
            welcome_embed = discord.Embed(
                title="🎰 Добро пожаловать в Discord Casino!",
                description="Бот успешно подключен и готов к работе!\n\n"
                           "Используйте `/help` для просмотра всех команд.",
                color=discord.Color.green()
            )
            
            welcome_embed.add_field(
                name="🎮 Доступные игры",
                value="🎰 **Слоты** - вращайте барабаны\n"
                     "🎲 **Кости** - угадайте результат\n"
                     "🪙 **Монетка** - орел или решка\n"
                     "🃏 **Блэкджек** - 21 очко\n"
                     "♻️ **Рулетка** - классическая игра\n"
                     "⬆️⬇️ **Выше/Ниже** - угадай карту",
                inline=True
            )
            
            welcome_embed.add_field(
                name="💰 Экономика",
                value=f"💳 **Стартовый баланс:** {Config.STARTING_BALANCE:,} 💰\n"
                     f"⚖️ **Мин. ставка:** {Config.MINIMUM_BET} 💰\n"
                     f"🎁 **Ежедневный бонус:** {Config.DAILY_BONUS_MIN}-{Config.DAILY_BONUS_MAX} 💰",
                inline=True
            )
            
            welcome_embed.add_field(
                name="🏆 Система ролей",
                value="👤 **Игрок** - базовые команды\n"
                     "🤝 **Помощник** - повышенные лимиты\n"
                     "⚙️ **Администратор** - полный доступ",
                inline=True
            )
            
            welcome_embed.set_footer(text="Discord Casino Bot • /help для справки")
            welcome_embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1127497844045803570.png")
            
            # Ищем подходящий канал
            target_channel = None
            for channel in guild.channels:
                if isinstance(channel, discord.TextChannel):
                    if any(name in channel.name.lower() for name in ['general', 'welcome', 'info', 'общий']):
                        target_channel = channel
                        break
            
            if not target_channel:
                for channel in guild.channels:
                    if isinstance(channel, discord.TextChannel):
                        target_channel = channel
                        break
            
            if target_channel:
                await target_channel.send(embed=welcome_embed)
                
        except Exception as e:
            logger.error(f"Ошибка при отправке приветствия на сервер {guild.name}: {e}")
    
    async def on_command_error(self, ctx: commands.Context, error: commands.CommandError):
        """Глобальный обработчик ошибок prefix-команд.

        Slash-команды реализованы через app_commands и обрабатываются отдельно.
        """

        # Игнорируем ошибки отмены пользователем
        if isinstance(error, commands.CommandOnCooldown):
            await ctx.send(f"⏰ Команда на кулдауне. Попробуйте через {error.retry_after:.1f} сек.")
            return

        if isinstance(error, commands.CommandNotFound):
            return

        if isinstance(error, commands.MissingPermissions):
            await ctx.send("❌ Недостаточно прав для выполнения команды!")
            return

        if isinstance(error, commands.UserInputError):
            await ctx.send(f"❌ Неверные параметры команды: {str(error)}")
            return

        logger.error(f"Ошибка в команде {ctx.command}: {error}")

        try:
            error_embed = discord.Embed(
                title="❌ Произошла ошибка",
                description="Попробуйте позже или обратитесь к администратору.",
                color=discord.Color.red(),
            )
            await ctx.send(embed=error_embed)
        except Exception:
            pass
    
    async def update_status(self):
        """Обновление статуса бота"""
        status_messages = [
            f"за казино | /help | {len(self.guilds)} серверов",
            f"в {len(self.users)} игроков | /help",
            f"🎰 {len(self.guilds)} серверов | /help",
            "помощь: /help | игры: /play"
        ]
        
        i = 0
        while True:
            try:
                activity = discord.Activity(
                    type=discord.ActivityType.watching,
                    name=status_messages[i % len(status_messages)]
                )
                await self.change_presence(activity=activity)
                await asyncio.sleep(300)  # Обновляем каждые 5 минут
                i += 1
            except Exception as e:
                logger.error(f"Ошибка при обновлении статуса: {e}")
                await asyncio.sleep(60)  # При ошибке ждем минуту
    
    def run_bot(self):
        """Запуск бота"""
        try:
            logger.info("🚀 Запуск Discord Casino Bot...")
            self.run(Config.DISCORD_TOKEN, log_handler=None)
        except discord.LoginFailure:
            logger.error("❌ Неверный токен бота! Проверьте настройки в config.py")
        except Exception as e:
            logger.error(f"❌ Критическая ошибка при запуске: {e}")
            sys.exit(1)

def main():
    """Главная функция"""
    try:
        # Создаем и запускаем бота
        bot = CasinoBot()
        bot.run_bot()
        
    except KeyboardInterrupt:
        logger.info("🛑 Получен сигнал прерывания. Завершение работы...")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        sys.exit(1)
    finally:
        logger.info("👋 Discord Casino Bot остановлен")

if __name__ == "__main__":
    main()