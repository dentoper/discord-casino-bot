"""
Конфигурация Discord Casino Bot
"""
import os
from typing import Dict, Any
from dotenv import load_dotenv

# Загружаем переменные окружения из .env файла
load_dotenv()

class Config:
    """Класс конфигурации бота"""
    
    # Discord Bot Token
    DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
    
    # Bot Settings
    COMMAND_PREFIX = '/'
    BOT_DESCRIPTION = 'Полнофункциональный Discord бот-казино с играми и системой ролей'
    
    # Database
    DATABASE_PATH = 'stats.json'
    
    # Game Settings
    STARTING_BALANCE = 500
    MINIMUM_BET = 10
    
    # Level limits
    LEVEL_LIMITS = {
        1: 1000,      # Bronze
        2: 2500,      # Silver  
        3: 5000,      # Gold
        4: 10000      # Platinum
    }
    
    # Daily bonus
    DAILY_BONUS_MIN = 50
    DAILY_BONUS_MAX = 200
    DAILY_BONUS_COOLDOWN = 24 * 60 * 60  # 24 hours in seconds
    
    # Role names
    ROLES = {
        'player': 'Игрок',
        'helper': 'Помощник', 
        'admin': 'Администратор'
    }
    
    # Rating thresholds (XP required)
    RATING_THRESHOLDS = {
        'Bronze': 0,
        'Silver': 1000,
        'Gold': 5000,
        'Platinum': 15000
    }
    
    # XP per game win/lose
    XP_REWARD = {
        'win': 50,
        'lose': 10
    }
    
    # Game types
    GAME_TYPES = [
        'slots', 'dice', 'coin', 'blackjack', 'roulette', 'hol'
    ]
    
    # Colors for embeds
    EMBED_COLORS = {
        'success': 0x00ff00,    # Green
        'error': 0xff0000,      # Red
        'info': 0x0099ff,       # Blue
        'warning': 0xffff00,    # Yellow
        'casino': 0xff6600      # Orange
    }
    
    # Command cooldown in seconds
    COMMAND_COOLDOWN = 3
    
    # Animation timings
    ANIMATION_TIMINGS = {
        'slots': [0.7] * 10,           # 10 frames
        'coin': [0.5] * 5,             # 5 frames
        'dice': [0.4] * 7,             # 7 frames
        'roulette': [0.6] * 10         # 10 frames
    }
    
    # Slot symbols and multipliers
    SLOT_SYMBOLS = {
        '🍒': 2,     # Cherry - lowest
        '🍊': 3,     # Orange
        '🍋': 4,     # Lemon
        '🍌': 5,     # Watermelon
        '⭐': 10,    # Star
        '💎': 20     # Diamond - highest
    }
    
    # Card suits and ranks
    CARD_SUITS = ['♠️', '♥️', '♦️', '♣️']
    CARD_RANKS = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']
    
    # Roulette wheel
    ROULETTE_NUMBERS = list(range(37))  # 0-36
    ROULETTE_COLORS = {
        0: 'green',
        1: 'red', 2: 'black', 3: 'red', 4: 'black', 5: 'red', 6: 'black',
        7: 'red', 8: 'black', 9: 'red', 10: 'black', 11: 'black', 12: 'red',
        13: 'black', 14: 'red', 15: 'black', 16: 'red', 17: 'black', 18: 'red',
        19: 'red', 20: 'black', 21: 'red', 22: 'black', 23: 'red', 24: 'black',
        25: 'red', 26: 'black', 27: 'red', 28: 'black', 29: 'black', 30: 'red',
        31: 'black', 32: 'red', 33: 'black', 34: 'red', 35: 'black', 36: 'red'
    }
    
    # ========== РОЛИ DISCORD ==========
    # Получить ID роли: нажмите на роль в Discord сервере → копировать ID (включить режим разработчика)
    
    # ID роли "Игрок" (выдается всем при первом взаимодействии)
    PLAYER_ROLE_ID = 0  # Замените 0 на реальный ID роли
    
    # ID роли "Помощник" (VIP игроки с повышенными лимитами)
    HELPER_ROLE_ID = 0  # Замените 0 на реальный ID роли
    
    # ID роли "Администратор" (полный контроль над ботом)
    ADMIN_ROLE_ID = 0  # Замените 0 на реальный ID роли
    
    # ID канала для объявлений казино
    CASINO_CHANNEL_ID = 0  # Замените 0 на реальный ID канала
    
    # ID сервера (гилдии) где работает бот
    GUILD_ID = 0  # Замените 0 на реальный ID сервера (опционально)

# Проверка что токены загружены
if not Config.DISCORD_TOKEN:
    raise ValueError("❌ DISCORD_TOKEN не установлен в .env файле!")

# Дополнительные токены (если используются)
YOUR_BOT_TOKEN_HERE = os.getenv('YOUR_BOT_TOKEN_HERE')
if not YOUR_BOT_TOKEN_HERE:
    print("⚠️  YOUR_BOT_TOKEN_HERE не установлен в .env файле (опционально)")