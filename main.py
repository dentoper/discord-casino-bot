#!/usr/bin/env python3
"""
Discord Casino Bot - Полнофункциональный бот-казино для Discord
Упрощенная версия: ВСЁ В ОДНОМ ФАЙЛЕ

Команды на русском языке:
/профиль - Просмотр профиля и баланса
/играть [игра] [ставка] - Начать игру
/дневной_бонус - Получить ежедневный бонус
/лидерборд [игра] - Таблица лидеров
/статистика - Статистика по играм
/помощь - Вызвать администрацию
/админ_баланс [@юзер] [сумма] - Установить баланс
/админ_роль [@юзер] [роль] - Выдать роль
/админ_статистика - Статистика казино
/казино_каналы_создать - Создать каналы казино
/казино_каналы_проверить - Проверить каналы казино
/казино_канал_лог [канал] - Установить канал логирования
/казино_канал_админ [канал] - Установить канал админ-вызовов
/казино_канал_игра [канал] - Установить канал игр
"""

import asyncio
import json
import logging
import os
import random
import sys
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
import threading

import discord
from discord import app_commands
from discord.ext import commands
from discord.interactions import Interaction

# ===== ИМПОРТ КОНФИГУРАЦИИ =====
from config import (
    DISCORD_TOKEN, LOGS_CHANNEL_ID, ADMIN_CALL_CHANNEL_ID, CASINO_CHANNEL_ID,
    PLAYER_ROLE_ID, ADMIN_ROLE_ID, MODERATOR_ROLE_ID,
    STARTING_BALANCE, MIN_BET, MAX_BET, DAILY_BONUS_MIN, DAILY_BONUS_MAX, DAILY_BONUS_COOLDOWN,
    SYMBOLS, SLOT_PATTERNS, CARD_SUITS, CARD_RANKS, CARD_VALUES,
    ROULETTE_NUMBERS, ROULETTE_COLORS, GAMES, COLORS, MESSAGES,
    AUTO_CREATE_CHANNELS, CHANNEL_NAMES, CHANNEL_TOPICS
)

# ===== ИМПОРТ БАЗЫ ДАННЫХ =====
from database import db

# ===== НАСТРОЙКА ЛОГИРОВАНИЯ =====
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('casino_bot.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# ===== БАЗА ДАННЫХ JSON (INLINE) =====
class Database:
    """JSON база данных для хранения статистики"""
    
    def __init__(self, db_path: str = 'stats.json'):
        self.db_path = db_path
        self._lock = threading.Lock()
        self.data = self._load_or_create()
    
    def _load_or_create(self) -> Dict[str, Any]:
        """Загрузка или создание базы данных"""
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                logger.info(f"✅ База данных загружена из {self.db_path}")
                return data
            except Exception as e:
                logger.error(f"❌ Ошибка загрузки БД: {e}")
                return self._create_empty()
        else:
            logger.info(f"📄 Создана новая база данных: {self.db_path}")
            return self._create_empty()
    
    def _create_empty(self) -> Dict[str, Any]:
        """Создание пустой структуры БД"""
        return {
            'users': {},
            'game_results': [],
            'leaderboard_cache': {}
        }
    
    def save(self):
        """Сохранение базы данных в файл"""
        with self._lock:
            try:
                with open(self.db_path, 'w', encoding='utf-8') as f:
                    json.dump(self.data, f, indent=2, ensure_ascii=False)
            except Exception as e:
                logger.error(f"❌ Ошибка сохранения БД: {e}")
    
    def get_user(self, discord_id: int) -> Optional[Dict[str, Any]]:
        """Получить пользователя по Discord ID"""
        return self.data['users'].get(str(discord_id))
    
    def create_user(self, discord_id: int, username: str) -> Dict[str, Any]:
        """Создать нового пользователя"""
        user = {
            'discord_id': discord_id,
            'username': username,
            'balance': STARTING_BALANCE,
            'level': 1,
            'xp': 0,
            'total_games': 0,
            'total_wins': 0,
            'total_losses': 0,
            'net_profit': 0,
            'rating': 'Bronze',
            'created_at': datetime.now().isoformat(),
            'last_bonus': None
        }
        self.data['users'][str(discord_id)] = user
        self.save()
        return user
    
    def update_balance(self, discord_id: int, new_balance: int):
        """Обновить баланс пользователя"""
        if str(discord_id) in self.data['users']:
            self.data['users'][str(discord_id)]['balance'] = new_balance
            self.save()
    
    def add_game_result(self, discord_id: int, game_type: str, bet: int, win: bool, payout: int):
        """Добавить результат игры"""
        user = self.data['users'][str(discord_id)]
        user['total_games'] += 1
        if win:
            user['total_wins'] += 1
        else:
            user['total_losses'] += 1
        user['net_profit'] += payout - bet
        user['xp'] += 50 if win else 10
        
        # Добавить запись о результате игры
        self.data['game_results'].append({
            'player_id': discord_id,
            'game_type': game_type,
            'bet': bet,
            'payout': payout,
            'win': win,
            'timestamp': datetime.now().isoformat()
        })
        self.save()
    
    def can_claim_bonus(self, discord_id: int) -> bool:
        """Проверить можно ли получить бонус"""
        user = self.get_user(discord_id)
        if not user or not user['last_bonus']:
            return True
        try:
            last = datetime.fromisoformat(user['last_bonus'])
            return (datetime.now() - last).total_seconds() >= DAILY_BONUS_COOLDOWN
        except:
            return True
    
    def claim_bonus(self, discord_id: int) -> Optional[int]:
        """Получить ежедневный бонус"""
        if not self.can_claim_bonus(discord_id):
            return None
        
        amount = random.randint(DAILY_BONUS_MIN, DAILY_BONUS_MAX)
        user = self.data['users'][str(discord_id)]
        user['balance'] += amount
        user['last_bonus'] = datetime.now().isoformat()
        self.save()
        return amount
    
    def get_leaderboard(self, game_type: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Получить таблицу лидеров"""
        leaderboard = []
        
        for discord_id, user in self.data['users'].items():
            entry = {
                'username': user['username'],
                'balance': user['balance'],
                'level': user['level'],
                'total_games': user['total_games'],
                'wins': user.get('total_wins', 0),
                'net_profit': user['net_profit']
            }
            leaderboard.append(entry)
        
        # Сортировка по прибыли
        leaderboard.sort(key=lambda x: x['net_profit'], reverse=True)
        return leaderboard[:limit]
    
    def get_casino_stats(self) -> Dict[str, Any]:
        """Получить статистику казино"""
        stats = {
            'total_players': len(self.data['users']),
            'total_games': 0,
            'total_wins': 0,
            'total_profit': 0
        }
        
        for user in self.data['users'].values():
            stats['total_games'] += user['total_games']
            stats['total_wins'] += user['total_wins']
            stats['total_profit'] += user['net_profit']
        
        return stats

# Глобальный экземпляр базы данных
db = Database()

# ===== СИСТЕМА ЛОГИРОВАНИЯ В КАНАЛ =====
async def log_to_channel(bot: commands.Bot, action_type: str, user: discord.User, details: str):
    """Логировать действие в канал"""
    if not LOGS_CHANNEL_ID:
        return
    
    try:
        channel = bot.get_channel(LOGS_CHANNEL_ID)
        if not channel:
            return
        
        embed = discord.Embed(
            title=f"📋 {action_type}",
            description=details,
            color=discord.Color.blue(),
            timestamp=discord.utils.utcnow()
        )
        embed.set_author(
            name=f"{user.name}#{user.discriminator}",
            icon_url=user.avatar.url if user.avatar else None
        )
        
        await channel.send(embed=embed)
    except Exception as e:
        logger.error(f"Ошибка логирования: {e}")

# ===== ФУНКЦИИ АНИМАЦИЙ =====
async def animate_slots(interaction: Interaction, embed: discord.Embed, result_symbols: list):
    """Анимация вращения слотов"""
    for i in range(5):
        symbols = [random.choice(SYMBOLS) for _ in range(3)]
        embed.description = f"🎰 Крутим слоты... [{''.join(symbols)}]"
        await interaction.edit_original_response(embed=embed)
        await asyncio.sleep(0.5)
    
    embed.description = f"🎰 Результат: [{''.join(result_symbols)}]"
    await interaction.edit_original_response(embed=embed)

async def animate_dice(interaction: Interaction, embed: discord.Embed, dice_results: list):
    """Анимация броска костей"""
    for i in range(3):
        dice = [random.randint(1, 6), random.randint(1, 6)]
        embed.description = f"🎲 Бросаем кости... [{dice[0]}] [{dice[1]}]"
        await interaction.edit_original_response(embed=embed)
        await asyncio.sleep(0.4)
    
    embed.description = f"🎲 Результат: [{dice_results[0]}] [{dice_results[1]}] (Сумма: {sum(dice_results)})"
    await interaction.edit_original_response(embed=embed)

async def animate_coin(interaction: Interaction, embed: discord.Embed, result: str):
    """Анимация подбрасывания монеты"""
    for i in range(3):
        side = random.choice(['орел', 'решка'])
        embed.description = f"🪙 Подбрасываем монету... {side.upper()}"
        await interaction.edit_original_response(embed=embed)
        await asyncio.sleep(0.3)
    
    embed.description = f"🪙 Результат: {'ОРЕЛ' if result == 'heads' else 'РЕШКА'}"
    await interaction.edit_original_response(embed=embed)

# ===== ИГРОВЫЕ VIEW-КЛАССЫ (ИНТЕРАКТИВНЫЕ КНОПКИ) =====
class DiceBetView(discord.ui.View):
    def __init__(self, user_id: int, bet: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.bet = bet
        self.bet_type = None
        self.bet_value = None
    
    async def on_timeout(self):
        self.stop()
    
    @discord.ui.button(label="Чет/Нечет", style=discord.ButtonStyle.primary)
    async def parity(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        view = ParityChoiceView(self.user_id)
        await interaction.response.send_message("Выберите чет или нечет:", view=view, ephemeral=True)
        await view.wait()
        
        if view.choice:
            self.bet_type = 'parity'
            self.bet_value = view.choice
            await interaction.followup.send("Выбор принят!", ephemeral=True)
            self.stop()
    
    @discord.ui.button(label="Больше/Меньше 7", style=discord.ButtonStyle.secondary)
    async def range(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        view = RangeChoiceView(self.user_id)
        await interaction.response.send_message("Выберите больше 7 или меньше 7:", view=view, ephemeral=True)
        await view.wait()
        
        if view.choice:
            self.bet_type = 'range'
            self.bet_value = view.choice
            await interaction.followup.send("Выбор принят!", ephemeral=True)
            self.stop()
    
    @discord.ui.button(label="Точное число", style=discord.ButtonStyle.success)
    async def exact(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        view = ExactChoiceView(self.user_id)
        await interaction.response.send_message("Выберите число от 2 до 12:", view=view, ephemeral=True)
        await view.wait()
        
        if view.choice:
            self.bet_type = 'exact'
            self.bet_value = view.choice
            await interaction.followup.send("Выбор принят!", ephemeral=True)
            self.stop()

class ParityChoiceView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=15.0)
        self.user_id = user_id
        self.choice = None
    
    @discord.ui.button(label="Четное", emoji="🔢")
    async def even(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'чет'
        await interaction.response.send_message("Вы выбрали четное!", ephemeral=True)
        self.stop()
    
    @discord.ui.button(label="Нечетное", emoji="🔢")
    async def odd(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'нечет'
        await interaction.response.send_message("Вы выбрали нечетное!", ephemeral=True)
        self.stop()

class RangeChoiceView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=15.0)
        self.user_id = user_id
        self.choice = None
    
    @discord.ui.button(label="Больше 7", emoji="⬆️")
    async def high(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'high'
        await interaction.response.send_message("Вы выбрали больше 7!", ephemeral=True)
        self.stop()
    
    @discord.ui.button(label="Меньше 7", emoji="⬇️")
    async def low(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'low'
        await interaction.response.send_message("Вы выбрали меньше 7!", ephemeral=True)
        self.stop()

class ExactChoiceView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=15.0)
        self.user_id = user_id
        self.choice = None
    
    @discord.ui.select(
        placeholder="Выберите число...",
        options=[discord.SelectOption(label=str(i), value=str(i)) for i in range(2, 13)]
    )
    async def select(self, interaction: discord.Interaction, select: discord.ui.Select):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = select.values[0]
        await interaction.response.send_message(f"Вы выбрали число {self.choice}!", ephemeral=True)
        self.stop()

class CoinChoiceView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=15.0)
        self.user_id = user_id
        self.choice = None
    
    @discord.ui.button(label="Орел", emoji="🦅")
    async def heads(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'heads'
        await interaction.response.send_message("Вы выбрали орла!", ephemeral=True)
        self.stop()
    
    @discord.ui.button(label="Решка", emoji="🪙")
    async def tails(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'tails'
        await interaction.response.send_message("Вы выбрали решку!", ephemeral=True)
        self.stop()

class RouletteColorView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=15.0)
        self.user_id = user_id
        self.color = None
    
    @discord.ui.button(label="Красный", style=discord.ButtonStyle.danger)
    async def red(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.color = 'red'
        await interaction.response.send_message("Вы выбрали красный!", ephemeral=True)
        self.stop()
    
    @discord.ui.button(label="Черный", style=discord.ButtonStyle.secondary)
    async def black(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.color = 'black'
        await interaction.response.send_message("Вы выбрали черный!", ephemeral=True)
        self.stop()

class HolChoiceView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=15.0)
        self.user_id = user_id
        self.choice = None
    
    @discord.ui.button(label="Выше", emoji="⬆️", style=discord.ButtonStyle.success)
    async def higher(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'higher'
        await interaction.response.send_message("Вы выбрали выше!", ephemeral=True)
        self.stop()
    
    @discord.ui.button(label="Ниже", emoji="⬇️", style=discord.ButtonStyle.danger)
    async def lower(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'lower'
        await interaction.response.send_message("Вы выбрали ниже!", ephemeral=True)
        self.stop()

# ===== КЛАСС БОТА =====
class CasinoBot(commands.Bot):
    """Главный класс бота казино"""
    
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True
        
        super().__init__(
            command_prefix='/',
            intents=intents,
            description='Полнофункциональный Discord бот-казино',
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="за казино | команды..."
            )
        )
    
    async def setup_hook(self):
        """Настройка при запуске"""
        logger.info("🔧 Инициализация бота...")
        
        # Регистрация команд
        self.tree.add_command(self.profile)
        self.tree.add_command(self.play)
        self.tree.add_command(self.daily_bonus)
        self.tree.add_command(self.leaderboard)
        self.tree.add_command(self.stats)
        self.tree.add_command(self.help)
        self.tree.add_command(self.admin_balance)
        self.tree.add_command(self.admin_role)
        self.tree.add_command(self.admin_stats)
        self.tree.add_command(self.казино_каналы_создать)
        self.tree.add_command(self.казино_каналы_проверить)
        self.tree.add_command(self.казино_канал_лог)
        self.tree.add_command(self.казино_канал_админ)
        self.tree.add_command(self.казино_канал_игра)
        
        # Синхронизация команд
        try:
            synced = await self.tree.sync()
            logger.info(f"✅ Синхронизировано {len(synced)} команд")
        except Exception as e:
            logger.error(f"❌ Ошибка синхронизации: {e}")
        
        # Проверка каналов при запуске
        if AUTO_CREATE_CHANNELS:
            for guild in self.guilds:
                await self.create_casino_channels(guild)
        
        logger.info("✅ Бот готов к работе!")
    
    async def on_ready(self):
        """Событие готовности бота"""
        logger.info(f"""
╔══════════════════════════════════════════════╗
║        🎰 DISCORD CASINO BOT ГОТОВ! 🎰        ║
╠══════════════════════════════════════════════╣
║ Бот: {self.user}                           ║
║ Серверов: {len(self.guilds)}                              ║
╚══════════════════════════════════════════════╝
        """)
    
    # ===== ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ УПРАВЛЕНИЯ КАНАЛАМИ =====
    
    async def check_channels_exist(self, guild: discord.Guild) -> Dict[str, bool]:
        """Проверить наличие каналов казино"""
        channels = {
            'logs': discord.utils.get(guild.text_channels, name=CHANNEL_NAMES['logs']),
            'admin_calls': discord.utils.get(guild.text_channels, name=CHANNEL_NAMES['admin_calls']),
            'games': discord.utils.get(guild.text_channels, name=CHANNEL_NAMES['games'])
        }
        
        result = {name: channel is not None for name, channel in channels.items()}
        logger.info(f"📋 Проверка каналов {guild}: {result}")
        return result
    
    async def create_casino_channels(self, guild: discord.Guild):
        """Создать каналы казино"""
        try:
            # Проверить существующие каналы
            existing = await self.check_channels_exist(guild)
            created = []
            
            if not existing['logs']:
                logs_channel = await guild.create_text_channel(
                    CHANNEL_NAMES['logs'],
                    topic=CHANNEL_TOPICS['logs']
                )
                created.append(('logs', logs_channel))
                logger.info(f"✅ Создан канал логов: {logs_channel.id}")
            
            if not existing['admin_calls']:
                admin_channel = await guild.create_text_channel(
                    CHANNEL_NAMES['admin_calls'],
                    topic=CHANNEL_TOPICS['admin_calls']
                )
                created.append(('admin_calls', admin_channel))
                logger.info(f"✅ Создан канал админ-вызовов: {admin_channel.id}")
            
            if not existing['games']:
                games_channel = await guild.create_text_channel(
                    CHANNEL_NAMES['games'],
                    topic=CHANNEL_TOPICS['games']
                )
                created.append(('games', games_channel))
                logger.info(f"✅ Создан канал игр: {games_channel.id}")
            
            return created
        
        except Exception as e:
            logger.error(f"❌ Ошибка создания каналов: {e}")
            return []
    
    async def get_channel_choices(self, guild: discord.Guild) -> List[app_commands.Choice[str]]:
        """Получить список текстовых каналов для autocomplete"""
        choices = []
        for channel in guild.text_channels:
            # Ограничить список до 25 опций (Discord limit)
            if len(choices) >= 25:
                break
            choices.append(app_commands.Choice(name=f"#{channel.name}", value=str(channel.id)))
        return choices
    
    # ===== КОМАНДЫ ИГРОКА =====
    
    @app_commands.command(name="профиль", description="Просмотр профиля и баланса")
    async def profile(self, interaction: discord.Interaction, пользователь: Optional[discord.User] = None):
        """Просмотреть свой или чужой профиль"""
        try:
            target = пользователь or interaction.user
            user_data = db.get_user(target.id)
            
            if not user_data:
                if target.id == interaction.user.id:
                    user_data = db.create_user(target.id, target.name)
                    
                    # Выдать роль игрока
                    if interaction.guild and isinstance(target, discord.Member):
                        role = interaction.guild.get_role(PLAYER_ROLE_ID)
                        if role and role not in target.roles:
                            try:
                                await target.add_roles(role)
                            except:
                                pass
                    
                    embed = discord.Embed(
                        title="🎉 Добро пожаловать!",
                        description=f"Ваш профиль создан! Начальный баланс: {STARTING_BALANCE} монет",
                        color=discord.Color.green()
                    )
                    await interaction.response.send_message(embed=embed)
                    
                    # Лог
                    await log_to_channel(interaction.client, "Создание профиля", target, 
                                       f"Новый игрок зарегистрировался с балансом {STARTING_BALANCE} монет")
                    return
                else:
                    await interaction.response.send_message("❌ Пользователь не играл в казино", ephemeral=True)
                    return
            
            # Создание эмбеда профиля
            embed = discord.Embed(
                title=f"👤 Профиль {user_data['username']}",
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            embed.add_field(name="💰 Баланс", value=f"{user_data['balance']} монет", inline=True)
            embed.add_field(name="📊 Уровень", value=f"{user_data['level']}", inline=True)
            embed.add_field(name="⭐ Опыт", value=f"{user_data['xp']} XP", inline=True)
            embed.add_field(name="🏆 Рейтинг", value=user_data['rating'], inline=True)
            embed.add_field(name="🎮 Игр", value=f"{user_data['total_games']}", inline=True)
            embed.add_field(name="✅ Побед", value=f"{user_data['total_wins']}", inline=True)
            embed.set_thumbnail(url=target.avatar.url if target.avatar else None)
            
            await interaction.response.send_message(embed=embed)
            
        except Exception as e:
            logger.error(f"Ошибка профиля: {e}")
            await interaction.response.send_message("❌ Ошибка при получении профиля", ephemeral=True)
    
    @app_commands.command(name="играть", description="Начать игру в казино")
    @app_commands.describe(
        игра="Выберите игру",
        ставка="Сумма ставки (от 10 до 1000)"
    )
    @app_commands.choices(игра=[
        app_commands.Choice(name="🎰 Слоты", value="слоты"),
        app_commands.Choice(name="🎲 Кости", value="кости"),
        app_commands.Choice(name="🪙 Монетка", value="монетка"),
        app_commands.Choice(name="🃏 Блэкджек", value="блэкджек"),
        app_commands.Choice(name="♻️ Рулетка", value="рулетка"),
        app_commands.Choice(name="⬆️⬇️ Выше/Ниже", value="выше_или_ниже")
    ])
    async def play(self, interaction: discord.Interaction, игра: str, ставка: int):
        """Начать игру"""
        try:
            # Проверка ставки
            if ставка < MIN_BET or ставка > MAX_BET:
                await interaction.response.send_message(
                    f"❌ Ставка должна быть от {MIN_BET} до {MAX_BET} монет!", 
                    ephemeral=True
                )
                return
            
            await interaction.response.defer(thinking=True)
            
            # Получить/создать пользователя
            user_data = db.get_user(interaction.user.id) or db.create_user(interaction.user.id, interaction.user.name)
            
            # Проверка баланса
            if user_data['balance'] < ставка:
                await interaction.followup.send(
                    f"❌ Недостаточно монет! Ваш баланс: {user_data['balance']}", 
                    ephemeral=True
                )
                return
            
            # Лог начала игры
            await log_to_channel(interaction.client, "Игра начата", interaction.user,
                              f"Игра: {игра}, Ставка: {ставка} монет")
            
            # Выполнение игры
            if игра == "слоты":
                await _play_slots(interaction, ставка)
            elif игра == "кости":
                await _play_dice(interaction, ставка)
            elif игра == "монетка":
                await _play_coin(interaction, ставка)
            elif игра == "блэкджек":
                await _play_blackjack(interaction, ставка)
            elif игра == "рулетка":
                await _play_roulette(interaction, ставка)
            elif игра == "выше_или_ниже":
                await _play_hol(interaction, ставка)
            
        except Exception as e:
            logger.error(f"Ошибка игры {игра}: {e}")
            await interaction.followup.send("❌ Ошибка при запуске игры", ephemeral=True)
    
    @app_commands.command(name="дневной_бонус", description="Получить ежедневный бонус (50-200 монет)")
    async def daily_bonus(self, interaction: discord.Interaction):
        """Получить ежедневный бонус"""
        try:
            user_data = db.get_user(interaction.user.id) or db.create_user(interaction.user.id, interaction.user.name)
            
            if not db.can_claim_bonus(interaction.user.id):
                await interaction.response.send_message("⏰ Бонус доступен раз в 24 часа! Попробуйте позже", ephemeral=True)
                return
            
            amount = db.claim_bonus(interaction.user.id)
            if amount:
                user_data = db.get_user(interaction.user.id)
                
                embed = discord.Embed(
                    title="🎁 Дневной бонус!",
                    description=f"Вы получили {amount} монет!",
                    color=discord.Color.green()
                )
                embed.add_field(name="💰 Новый баланс", value=f"{user_data['balance']} монет")
                
                await interaction.response.send_message(embed=embed)
                
                # Лог
                await log_to_channel(interaction.client, "Бонус получен", interaction.user,
                                   f"Получено {amount} монет. Новый баланс: {user_data['balance']}")
            else:
                await interaction.response.send_message("❌ Не удалось получить бонус", ephemeral=True)
        
        except Exception as e:
            logger.error(f"Ошибка бонуса: {e}")
            await interaction.response.send_message("❌ Ошибка при получении бонуса", ephemeral=True)
    
    @app_commands.command(name="лидерборд", description="Таблица лидеров по игрокам")
    @app_commands.describe(игра="Фильтр по игре (необязательно)")
    @app_commands.choices(игра=[
        app_commands.Choice(name="Все игры", value="all"),
        app_commands.Choice(name="🎰 Слоты", value="слоты"),
        app_commands.Choice(name="🎲 Кости", value="кости"),
        app_commands.Choice(name="🪙 Монетка", value="монетка"),
    ])
    async def leaderboard(self, interaction: discord.Interaction, игра: Optional[str] = None):
        """Показать таблицу лидеров"""
        try:
            players = db.get_leaderboard(game_type=игра, limit=10)
            
            embed = discord.Embed(
                title="🏆 Таблица Лидеров",
                description=f"Топ-10 игроков{' по ' + игра if игра != 'all' else ''}",
                color=discord.Color.gold()
            )
            
            for i, player in enumerate(players, 1):
                medal = {1: '🥇', 2: '🥈', 3: '🥉'}.get(i, f"{i}.")
                embed.add_field(
                    name=f"{medal} {player['username']}",
                    value=f"Баланс: {player['balance']} | Игр: {player['total_games']}",
                    inline=False
                )
            
            await interaction.response.send_message(embed=embed)
        except Exception as e:
            logger.error(f"Ошибка лидерборда: {e}")
            await interaction.response.send_message("❌ Ошибка при получении лидерборда", ephemeral=True)
    
    @app_commands.command(name="статистика", description="Ваша статистика по играм")
    async def stats(self, interaction: discord.Interaction):
        """Показать подробную статистику"""
        try:
            user_data = db.get_user(interaction.user.id)
            if not user_data:
                await interaction.response.send_message("❌ Вы еще не играли в казино", ephemeral=True)
                return
            
            embed = discord.Embed(
                title=f"📊 Статистика {user_data['username']}",
                color=discord.Color.purple()
            )
            
            win_rate = (user_data['total_wins'] / user_data['total_games'] * 100) if user_data['total_games'] > 0 else 0
            
            embed.add_field(
                name="📈 Общая",
                value=f"Игр: {user_data['total_games']}\nПобед: {user_data['total_wins']}\nПроцент: {win_rate:.1f}%",
                inline=True
            )
            embed.add_field(
                name="💰 Экономика", 
                value=f"Баланс: {user_data['balance']}\nПрибыль: {user_data['net_profit']}",
                inline=True
            )
            
            await interaction.response.send_message(embed=embed)
        except Exception as e:
            logger.error(f"Ошибка статистики: {e}")
            await interaction.response.send_message("❌ Ошибка при получении статистики", ephemeral=True)
    
    @app_commands.command(name="помощь", description="Вызвать администрацию и модераторов")
    async def help(self, interaction: discord.Interaction):
        """Вызвать администрацию"""
        try:
            if not ADMIN_CALL_CHANNEL_ID:
                await interaction.response.send_message("❌ Канал помощи не настроен", ephemeral=True)
                return
            
            channel = self.get_channel(ADMIN_CALL_CHANNEL_ID)
            if not channel:
                await interaction.response.send_message("❌ Канал не найден", ephemeral=True)
                return
            
            # Создать эмбед
            embed = discord.Embed(
                title="🆘 ВЫЗОВ АДМИНИСТРАЦИИ",
                description=f"{interaction.user.mention} просит помощь!",
                color=discord.Color.red(),
                timestamp=discord.utils.utcnow()
            )
            
            # Упомянуть роли
            mentions = []
            if ADMIN_ROLE_ID:
                role = interaction.guild.get_role(ADMIN_ROLE_ID)
                if role:
                    mentions.append(role.mention)
            if MODERATOR_ROLE_ID:
                role = interaction.guild.get_role(MODERATOR_ROLE_ID)
                if role:
                    mentions.append(role.mention)
            
            mention_text = " ".join(mentions) if mentions else "@администрация"
            await channel.send(f"{mention_text}", embed=embed)
            
            # Подтверждение
            await interaction.response.send_message("✅ Администрация вызвана! Проверьте канал помощи.")
            
            # Лог
            await log_to_channel(interaction.client, "Вызов администрации", interaction.user,
                              f"Вызвана помощь в канале {channel.mention}")
        
        except Exception as e:
            logger.error(f"Ошибка вызова помощи: {e}")
            await interaction.response.send_message("❌ Ошибка при вызове администрации", ephemeral=True)
    
    # ===== АДМИН КОМАНДЫ =====
    
    @app_commands.command(name="админ_баланс", description="Установить баланс пользователю")
    @app_commands.describe(пользователь="@упомяните пользователя", сумма="Новый баланс")
    async def admin_balance(self, interaction: discord.Interaction, пользователь: discord.User, сумма: int):
        """Админ: установить баланс"""
        try:
            # Проверка прав
            if not any(role.id in [ADMIN_ROLE_ID, MODERATOR_ROLE_ID] for role in interaction.user.roles):
                await interaction.response.send_message("❌ У вас нет прав администратора!", ephemeral=True)
                return
            
            if сумма < 0:
                await interaction.response.send_message("❌ Баланс не может быть отрицательным!", ephemeral=True)
                return
            
            user_data = db.get_user(пользователь.id) or db.create_user(пользователь.id, пользователь.name)
            old_balance = user_data['balance']
            db.update_balance(пользователь.id, сумма)
            
            embed = discord.Embed(
                title="✅ Баланс установлен",
                description=f"Пользователь {пользователь.mention}",
                color=discord.Color.green()
            )
            embed.add_field(name="Было", value=f"{old_balance} монет")
            embed.add_field(name="Стало", value=f"{сумма} монет")
            
            await interaction.response.send_message(embed=embed)
            
            # Лог
            await log_to_channel(interaction.client, "Изменение баланса", interaction.user,
                              f"{пользователь.mention}: {old_balance} → {сумма} монет")
        
        except Exception as e:
            logger.error(f"Ошибка установки баланса: {e}")
            await interaction.response.send_message("❌ Ошибка", ephemeral=True)
    
    @app_commands.command(name="админ_роль", description="Выдать роль пользователю")
    @app_commands.describe(пользователь="@упомяните пользователя", роль="Название роли")
    async def admin_role(self, interaction: discord.Interaction, пользователь: discord.Member, роль: str):
        """Админ: выдать роль"""
        try:
            # Проверка прав
            if not any(role.id == ADMIN_ROLE_ID for role in interaction.user.roles):
                await interaction.response.send_message("❌ Только администратор может выдавать роли!", ephemeral=True)
                return
            
            # Найти роль
            role_obj = discord.utils.get(interaction.guild.roles, name=роль)
            if not role_obj:
                await interaction.response.send_message("❌ Роль не найдена!", ephemeral=True)
                return
            
            await пользователь.add_roles(role_obj)
            
            embed = discord.Embed(
                title="✅ Роль выдана",
                description=f"Пользователю {пользователь.mention} выдана роль {роль}",
                color=discord.Color.green()
            )
            
            await interaction.response.send_message(embed=embed)
            
            # Лог
            await log_to_channel(interaction.client, "Выдача роли", interaction.user,
                              f"{пользователь.mention} получил роль {роль}")
        
        except Exception as e:
            logger.error(f"Ошибка выдачи роли: {e}")
            await interaction.response.send_message("❌ Ошибка", ephemeral=True)
    
    @app_commands.command(name="админ_статистика", description="Статистика казино")
    async def admin_stats(self, interaction: discord.Interaction):
        """Админ: статистика казино"""
        try:
            # Проверка прав
            if not any(role.id in [ADMIN_ROLE_ID, MODERATOR_ROLE_ID] for role in interaction.user.roles):
                await interaction.response.send_message("❌ У вас нет прав!", ephemeral=True)
                return
            
            stats = db.get_casino_stats()
            
            embed = discord.Embed(
                title="📊 Статистика Казино",
                color=discord.Color.blue()
            )
            embed.add_field(name="👥 Игроков", value=stats['total_players'], inline=True)
            embed.add_field(name="🎮 Игр", value=stats['total_games'], inline=True)
            embed.add_field(name="🏆 Побед", value=stats['total_wins'], inline=True)
            embed.add_field(name="💰 Прибыль", value=f"{stats['total_profit']} монет", inline=True)
            
            await interaction.response.send_message(embed=embed)
        
        except Exception as e:
            logger.error(f"Ошибка статистики: {e}")
            await interaction.response.send_message("❌ Ошибка", ephemeral=True)
    
    # ===== КОМАНДЫ УПРАВЛЕНИЯ КАНАЛАМИ =====
    
    @app_commands.command(name="казино_каналы_создать", description="Автоматически создать каналы казино")
    async def казино_каналы_создать(self, interaction: discord.Interaction):
        """Создать все необходимые каналы для казино"""
        try:
            # Проверка прав администратора
            if not any(role.id == ADMIN_ROLE_ID for role in interaction.user.roles):
                await interaction.response.send_message("❌ Только администратор может создавать каналы казино!", ephemeral=True)
                return
            
            await interaction.response.defer(thinking=True)
            
            # Проверить существующие каналы
            existing = await self.check_channels_exist(interaction.guild)
            
            to_create = []
            if not existing['logs']:
                to_create.append('logs')
            if not existing['admin_calls']:
                to_create.append('admin_calls')
            if not existing['games']:
                to_create.append('games')
            
            if not to_create:
                await interaction.followup.send("✅ Все каналы уже существуют!", ephemeral=True)
                return
            
            # Создание каналов
            created = await self.create_casino_channels(interaction.guild)
            
            if created:
                embed = discord.Embed(
                    title="✅ КАНАЛЫ КАЗИНО СОЗДАНЫ",
                    description="Добавьте следующие ID в config.py:",
                    color=discord.Color.green()
                )
                
                for channel_type, channel in created:
                    embed.add_field(
                        name=f"💬 #{CHANNEL_NAMES[channel_type]}",
                        value=f"ID: {channel.id}",
                        inline=False
                    )
                
                embed.add_field(
                    name="⚙️ Обновите config.py",
                    value=f"""```python
LOGS_CHANNEL_ID = {next((ch.id for type_, ch in created if type_ == 'logs'), 0)}
ADMIN_CALL_CHANNEL_ID = {next((ch.id for type_, ch in created if type_ == 'admin_calls'), 0)}
CASINO_CHANNEL_ID = {next((ch.id for type_, ch in created if type_ == 'games'), 0)}
```""",
                    inline=False
                )
                
                await interaction.followup.send(embed=embed)
            else:
                await interaction.followup.send("❌ Что-то пошло не так при создании каналов", ephemeral=True)
        
        except Exception as e:
            logger.error(f"Ошибка создания каналов: {e}")
            await interaction.response.send_message("❌ Ошибка при создании каналов", ephemeral=True)
    
    @app_commands.command(name="казино_каналы_проверить", description="Проверить наличие каналов казино")
    async def казино_каналы_проверить(self, interaction: discord.Interaction):
        """Проверить статус каналов казино"""
        try:
            existing = await self.check_channels_exist(interaction.guild)
            
            embed = discord.Embed(
                title="📊 СТАТУС КАНАЛОВ КАЗИНО",
                description="Список каналов казино:",
                color=discord.Color.blue()
            )
            
            status_emoji = {True: "✅", False: "❌"}
            
            for channel_type, exists in existing.items():
                channel_name = CHANNEL_NAMES[channel_type]
                if exists:
                    channel = discord.utils.get(interaction.guild.text_channels, name=channel_name)
                    embed.add_field(
                        name=f"{status_emoji[True]} #{channel_name}",
                        value=f"ID: {channel.id}",
                        inline=False
                    )
                else:
                    embed.add_field(
                        name=f"{status_emoji[False]} #{channel_name}",
                        value="не найден",
                        inline=False
                    )
            
            # Добавить рекомендацию
            if not all(existing.values()):
                embed.add_field(
                    name="⚠️ Рекомендация",
                    value="Используйте `/казино_каналы_создать` для создания отсутствующих каналов",
                    inline=False
                )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
        
        except Exception as e:
            logger.error(f"Ошибка проверки каналов: {e}")
            await interaction.response.send_message("❌ Ошибка при проверке каналов", ephemeral=True)
    
    @app_commands.command(name="казино_канал_лог", description="Установить канал для логирования")
    @app_commands.describe(канал="Выберите текстовый канал")
    async def казино_канал_лог(self, interaction: discord.Interaction, канал: discord.TextChannel):
        """Установить канал для логирования действий казино"""
        try:
            # Проверка прав администратора
            if not any(role.id == ADMIN_ROLE_ID for role in interaction.user.roles):
                await interaction.response.send_message("❌ Только администратор может изменять каналы!", ephemeral=True)
                return
            
            # Проверка прав бота
            if not канал.permissions_for(interaction.guild.me).send_messages:
                await interaction.response.send_message("❌ У бота нет прав на отправку сообщений в этот канал!", ephemeral=True)
                return
            
            global LOGS_CHANNEL_ID
            LOGS_CHANNEL_ID = канал.id
            
            embed = discord.Embed(
                title="✅ КАНАЛ ЛОГОВ УСТАНОВЛЕН",
                description=f"Канал {канал.mention} теперь используется для логирования",
                color=discord.Color.green()
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            logger.info(f"✅ Канал логов изменен: {канал.name} (ID: {канал.id})")
        
        except Exception as e:
            logger.error(f"Ошибка установки канала логов: {e}")
            await interaction.response.send_message("❌ Ошибка при установке канала", ephemeral=True)
    
    @app_commands.command(name="казино_канал_админ", description="Установить канал для вызовов админ")
    @app_commands.describe(канал="Выберите текстовый канал")
    async def казино_канал_админ(self, interaction: discord.Interaction, канал: discord.TextChannel):
        """Установить канал для вызовов администрации"""
        try:
            # Проверка прав администратора
            if not any(role.id == ADMIN_ROLE_ID for role in interaction.user.roles):
                await interaction.response.send_message("❌ Только администратор может изменять каналы!", ephemeral=True)
                return
            
            # Проверка прав бота
            if not канал.permissions_for(interaction.guild.me).send_messages:
                await interaction.response.send_message("❌ У бота нет прав на отправку сообщений в этот канал!", ephemeral=True)
                return
            
            global ADMIN_CALL_CHANNEL_ID
            ADMIN_CALL_CHANNEL_ID = канал.id
            
            embed = discord.Embed(
                title="✅ КАНАЛ ВЫЗОВОВ АДМИН УСТАНОВЛЕН",
                description=f"Канал {канал.mention} теперь используется для вызовов администрации",
                color=discord.Color.green()
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            logger.info(f"✅ Канал вызовов админ изменен: {канал.name} (ID: {канал.id})")
        
        except Exception as e:
            logger.error(f"Ошибка установки канала админ: {e}")
            await interaction.response.send_message("❌ Ошибка при установке канала", ephemeral=True)
    
    @app_commands.command(name="казино_канал_игра", description="Установить канал для игр")
    @app_commands.describe(канал="Выберите текстовый канал")
    async def казино_канал_игра(self, interaction: discord.Interaction, канал: discord.TextChannel):
        """Установить основной канал для игр в казино"""
        try:
            # Проверка прав администратора
            if not any(role.id == ADMIN_ROLE_ID for role in interaction.user.roles):
                await interaction.response.send_message("❌ Только администратор может изменять каналы!", ephemeral=True)
                return
            
            # Проверка прав бота
            if not канал.permissions_for(interaction.guild.me).send_messages:
                await interaction.response.send_message("❌ У бота нет прав на отправку сообщений в этот канал!", ephemeral=True)
                return
            
            global CASINO_CHANNEL_ID
            CASINO_CHANNEL_ID = канал.id
            
            embed = discord.Embed(
                title="✅ КАНАЛ ИГР УСТАНОВЛЕН",
                description=f"Канал {канал.mention} теперь используется для игр в казино",
                color=discord.Color.green()
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            logger.info(f"✅ Канал игр изменен: {канал.name} (ID: {канал.id})")
        
        except Exception as e:
            logger.error(f"Ошибка установки канала игр: {e}")
            await interaction.response.send_message("❌ Ошибка при установке канала", ephemeral=True)

# ===== ФУНКЦИИ ИГР (НЕ КОМАНДЫ) =====

async def _play_slots(interaction: Interaction, bet: int):
    """Игра в слоты"""
    symbols = [random.choice(SYMBOLS) for _ in range(3)]
    
    # Проверка выигрыша
    pattern = ''.join(symbols)
    multiplier = SLOT_PATTERNS.get(pattern, 0)
    win = multiplier > 0
    payout = int(bet * multiplier) if win else 0
    
    # Обновить баланс
    user_data = db.get_user(interaction.user.id)
    new_balance = user_data['balance'] - bet + payout
    db.update_balance(interaction.user.id, new_balance)
    db.add_game_result(interaction.user.id, 'слоты', bet, win, payout)
    
    # Создать эмбед
    embed = discord.Embed(
        title="🎰 СЛОТЫ",
        description=f"Ставка: {bet} монет\nРезультат: {''.join(symbols)}",
        color=discord.Color.green() if win else discord.Color.red()
    )
    
    if win:
        embed.add_field(name="🎉 ВЫИГРЫШ!", value=f"+{payout} монет!", inline=False)
    else:
        embed.add_field(name="😢 ПРОИГРЫШ", value=f"-{bet} монет", inline=False)
    
    embed.add_field(name="💰 Баланс", value=f"{new_balance} монет")
    
    await interaction.followup.send(embed=embed)
    
    # Лог
    await log_to_channel(interaction.client, "Игра в слоты", interaction.user,
                      f"Ставка: {bet} | Результат: {'ВЫИГРЫШ +' + str(payout) if win else 'ПРОИГРЫШ'} | Баланс: {new_balance}")

async def _play_dice(interaction: Interaction, bet: int):
    """Игра в кости"""
    # Выбор типа ставки
    view = DiceBetView(interaction.user.id, bet)
    embed = discord.Embed(
        title="🎲 КОСТИ",
        description=f"Ставка: {bet} монет\nВыберите тип ставки:",
        color=discord.Color.blue()
    )
    
    await interaction.followup.send(embed=embed, view=view)
    await view.wait()
    
    if not view.bet_type:
        await interaction.followup.send("⏰ Время выбора истекло", ephemeral=True)
        return
    
    # Бросок костей
    dice = [random.randint(1, 6), random.randint(1, 6)]
    total = sum(dice)
    
    # Проверка выигрыша
    win = False
    multiplier = 2.0
    
    if view.bet_type == 'parity':
        win = (total % 2 == 0 and view.bet_value == 'чет') or (total % 2 != 0 and view.bet_value == 'нечет')
    elif view.bet_type == 'range':
        win = (total > 7 and view.bet_value == 'high') or (total < 7 and view.bet_value == 'low')
    elif view.bet_type == 'exact':
        win = total == int(view.bet_value)
        multiplier = 6.0
    
    payout = int(bet * multiplier) if win else 0
    
    # Обновить баланс
    user_data = db.get_user(interaction.user.id)
    new_balance = user_data['balance'] - bet + payout
    db.update_balance(interaction.user.id, new_balance)
    db.add_game_result(interaction.user.id, 'кости', bet, win, payout)
    
    # Эмбед
    embed = discord.Embed(
        title="🎲 КОСТИ",
        description=f"Результат: [{dice[0]}] [{dice[1]}] (Сумма: {total})",
        color=discord.Color.green() if win else discord.Color.red()
    )
    
    if win:
        embed.add_field(name="🎉 ВЫИГРЫШ!", value=f"+{payout} монет")
    else:
        embed.add_field(name="😢 ПРОИГРЫШ", value=f"-{bet} монет")
    
    embed.add_field(name="💰 Баланс", value=f"{new_balance} монет")
    
    await interaction.followup.send(embed=embed)
    
    # Лог
    await log_to_channel(interaction.client, "Игра в кости", interaction.user,
                      f"Ставка: {bet} | Результат: {'ВЫИГРЫШ +' + str(payout) if win else 'ПРОИГРЫШ'} | Баланс: {new_balance}")

async def _play_coin(interaction: Interaction, bet: int):
    """Игра в монетку"""
    # Выбор стороны
    view = CoinChoiceView(interaction.user.id)
    embed = discord.Embed(
        title="🪙 МОНЕТКА",
        description=f"Ставка: {bet} монет\nВыберите сторону:",
        color=discord.Color.blue()
    )
    
    await interaction.followup.send(embed=embed, view=view)
    await view.wait()
    
    if not view.choice:
        await interaction.followup.send("⏰ Время выбора истекло", ephemeral=True)
        return
    
    # Подбрасывание
    result = random.choice(['heads', 'tails'])
    win = view.choice == result
    payout = bet * 2 if win else 0
    
    # Обновить баланс
    user_data = db.get_user(interaction.user.id)
    new_balance = user_data['balance'] - bet + payout
    db.update_balance(interaction.user.id, new_balance)
    db.add_game_result(interaction.user.id, 'монетка', bet, win, payout)
    
    # Эмбед
    embed = discord.Embed(
        title="🪙 МОНЕТКА",
        description=f"Ваш выбор: {'ОРЕЛ' if view.choice == 'heads' else 'РЕШКА'}\nРезультат: {'ОРЕЛ' if result == 'heads' else 'РЕШКА'}",
        color=discord.Color.green() if win else discord.Color.red()
    )
    
    if win:
        embed.add_field(name="🎉 ВЫИГРЫШ!", value=f"+{payout} монет")
    else:
        embed.add_field(name="😢 ПРОИГРЫШ", value=f"-{bet} монет")
    
    embed.add_field(name="💰 Баланс", value=f"{new_balance} монет")
    
    await interaction.followup.send(embed=embed)
    
    # Лог
    await log_to_channel(interaction.client, "Игра в монетку", interaction.user,
                      f"Ставка: {bet} | Результат: {'ВЫИГРЫШ +' + str(payout) if win else 'ПРОИГРЫШ'} | Баланс: {new_balance}")

async def _play_blackjack(interaction: Interaction, bet: int):
    """Игра в блэкджек"""
    # Раздача карт
    player_cards = [random.choice(CARD_RANKS), random.choice(CARD_RANKS)]
    dealer_cards = [random.choice(CARD_RANKS), random.choice(CARD_RANKS)]
    
    player_total = sum(CARD_VALUES[card] for card in player_cards)
    dealer_total = sum(CARD_VALUES[card] for card in dealer_cards)
    
    # Учет тузов
    if 'A' in player_cards and player_total + 10 <= 21:
        player_total += 10
    if 'A' in dealer_cards and dealer_total + 10 <= 21:
        dealer_total += 10
    
    # Проверка победы
    win = False
    push = False
    multiplier = 2.0
    
    if player_total == 21:
        win = True
        multiplier = 2.5
    elif dealer_total > 21:
        win = True
    elif player_total > dealer_total:
        win = True
    elif player_total == dealer_total:
        win = True
        push = True
        multiplier = 1.0
    
    payout = int(bet * multiplier) if win and not push else bet if push else 0
    
    # Обновить баланс
    user_data = db.get_user(interaction.user.id)
    if push:
        new_balance = user_data['balance']
    else:
        new_balance = user_data['balance'] - bet + payout
        db.update_balance(interaction.user.id, new_balance)
        db.add_game_result(interaction.user.id, 'блэкджек', bet, win, payout)
    
    # Эмбед
    embed = discord.Embed(
        title="🃏 БЛЭКДЖЕК",
        color=discord.Color.green() if win else discord.Color.red()
    )
    embed.add_field(name="Ваши карты", value=f"{', '.join(player_cards)} (Сумма: {player_total})")
    embed.add_field(name="Карты дилера", value=f"{', '.join(dealer_cards)} (Сумма: {dealer_total})")
    
    if push:
        embed.add_field(name="🤝 НИЧЬЯ!", value="Ставка возвращена", inline=False)
    elif win:
        embed.add_field(name="🎉 ВЫИГРЫШ!", value=f"+{payout} монет", inline=False)
    else:
        embed.add_field(name="😢 ПРОИГРЫШ", value=f"-{bet} монет", inline=False)
    
    if not push:
        embed.add_field(name="💰 Баланс", value=f"{new_balance} монет")
    
    await interaction.followup.send(embed=embed)
    
    # Лог
    if not push:
        await log_to_channel(interaction.client, "Игра в блэкджек", interaction.user,
                          f"Ставка: {bet} | Результат: {'ВЫИГРЫШ +' + str(payout) if win else 'ПРОИГРЫШ'} | Баланс: {new_balance}")

async def _play_roulette(interaction: Interaction, bet: int):
    """Игра в рулетку"""
    # Выбор цвета
    view = RouletteColorView(interaction.user.id)
    embed = discord.Embed(
        title="♻️ РУЛЕТКА",
        description=f"Ставка: {bet} монет\nВыберите цвет:",
        color=discord.Color.blue()
    )
    
    await interaction.followup.send(embed=embed, view=view)
    await view.wait()
    
    if not view.color:
        await interaction.followup.send("⏰ Время выбора истекло", ephemeral=True)
        return
    
    # Вращение
    winning_number = random.choice(ROULETTE_NUMBERS)
    winning_color = ROULETTE_COLORS[winning_number]
    
    win = view.color == winning_color
    payout = bet * 2 if win else 0
    
    # Обновить баланс
    user_data = db.get_user(interaction.user.id)
    new_balance = user_data['balance'] - bet + payout
    db.update_balance(interaction.user.id, new_balance)
    db.add_game_result(interaction.user.id, 'рулетка', bet, win, payout)
    
    # Эмбед
    embed = discord.Embed(
        title="♻️ РУЛЕТКА",
        description=f"Выпало: {winning_number} ({winning_color})",
        color=discord.Color.green() if win else discord.Color.red()
    )
    
    if win:
        embed.add_field(name="🎉 ВЫИГРЫШ!", value=f"+{payout} монет")
    else:
        embed.add_field(name="😢 ПРОИГРЫШ", value=f"-{bet} монет")
    
    embed.add_field(name="💰 Баланс", value=f"{new_balance} монет")
    
    await interaction.followup.send(embed=embed)
    
    # Лог
    await log_to_channel(interaction.client, "Игра в рулетку", interaction.user,
                      f"Ставка: {bet} | Цвет: {view.color} | Результат: {'ВЫИГРЫШ +' + str(payout) if win else 'ПРОИГРЫШ'} | Баланс: {new_balance}")

async def _play_hol(interaction: Interaction, bet: int):
    """Игра 'Выше или ниже'"""
    # Первая карта
    current_card = random.choice(CARD_RANKS)
    
    view = HolChoiceView(interaction.user.id)
    embed = discord.Embed(
        title="⬆️⬇️ ВЫШЕ ИЛИ НИЖЕ",
        description=f"Текущая карта: {current_card}\nВыберите выше или ниже:",
        color=discord.Color.blue()
    )
    
    await interaction.followup.send(embed=embed, view=view)
    await view.wait()
    
    if not view.choice:
        await interaction.followup.send("⏰ Время выбора истекло", ephemeral=True)
        return
    
    # Вторая карта
    next_card = random.choice(CARD_RANKS)
    
    current_value = CARD_VALUES[current_card]
    next_value = CARD_VALUES[next_card]
    
    win = (next_value > current_value and view.choice == 'higher') or \
          (next_value < current_value and view.choice == 'lower')
    
    # Учет равенства
    if next_value == current_value:
        win = False
    
    payout = bet * 2 if win else 0
    
    # Обновить баланс
    user_data = db.get_user(interaction.user.id)
    new_balance = user_data['balance'] - bet + payout
    db.update_balance(interaction.user.id, new_balance)
    db.add_game_result(interaction.user.id, 'выше_или_ниже', bet, win, payout)
    
    # Эмбед
    embed = discord.Embed(
        title="⬆️⬇️ ВЫШЕ ИЛИ НИЖЕ",
        description=f"Первая: {current_card}\nВторая: {next_card}",
        color=discord.Color.green() if win else discord.Color.red()
    )
    
    if win:
        embed.add_field(name="🎉 ВЫИГРЫШ!", value=f"+{payout} монет")
    else:
        embed.add_field(name="😢 ПРОИГРЫШ", value=f"-{bet} монет")
    
    embed.add_field(name="💰 Баланс", value=f"{new_balance} монет")
    
    await interaction.followup.send(embed=embed)
    
    # Лог
    await log_to_channel(interaction.client, "Игра 'Выше/Ниже'", interaction.user,
                      f"Ставка: {bet} | Результат: {'ВЫИГРЫШ +' + str(payout) if win else 'ПРОИГРЫШ'} | Баланс: {new_balance}")

# ===== ГЛАВНАЯ ФУНКЦИЯ =====
def main():
    """Запуск бота"""
    if DISCORD_TOKEN == "YOUR_TOKEN_HERE":
        logger.error("❌ Токен не установлен! Замените 'YOUR_TOKEN_HERE' в config.py")
        return
    
    bot = CasinoBot()
    
    try:
        logger.info("🚀 Запуск бота...")
        bot.run(DISCORD_TOKEN, log_handler=None)
    except discord.LoginFailure:
        logger.error("❌ Неверный токен бота!")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
    finally:
        logger.info("👋 Бот остановлен")

if __name__ == "__main__":
    main()