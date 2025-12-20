"""
Discord Casino Bot Configuration

КАК НАСТРОИТЬ БОТА:
1. Перейдите на https://discord.com/developers/applications
2. Откройте ваше приложение (Casino Bot)
3. В разделе "Bot" скопируйте TOKEN
4. Вставьте TOKEN в переменную DISCORD_TOKEN ниже (замените содержимое в кавычках)
5. Скопируйте ID бота (число) в переменную YOUR_BOT_TOKEN_HERE
6. Получите ID ролей со своего Discord сервера (включить Developer Mode в Settings)
7. Вставьте ID ролей в переменные PLAYER_ROLE_ID, HELPER_ROLE_ID, ADMIN_ROLE_ID
8. Запустите бота: python3 -m main.py

ВАЖНО: Никогда не делитесь токенами! Если кто-то получит токен, немедленно смените его в Discord Developer Portal.
"""
from typing import Dict, Any

class Config:
    """Класс конфигурации бота"""
    
    # ========== DISCORD BOT TOKENS ==========
    # Получите токены из Discord Developer Portal: https://discord.com/developers/applications

    # Основной токен бота (обязательный)
    DISCORD_TOKEN = "YOUR_TOKEN_HERE"  # Замените YOUR_TOKEN_HERE на реальный токен

    # ID бота (обязательный)
    YOUR_BOT_TOKEN_HERE = "YOUR_BOT_ID_HERE"  # Замените YOUR_BOT_ID_HERE на реальный ID бота
    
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
    # Получить ID роли: включить режим разработчика (Settings → Advanced → Developer Mode)
    # Нажать правой кнопкой на роль → Copy User ID
    # Затем вставить ID ниже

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

# ========== ПРОВЕРКА ТОКЕНОВ ==========
if not Config.DISCORD_TOKEN or Config.DISCORD_TOKEN == "YOUR_TOKEN_HERE":
    raise ValueError("❌ DISCORD_TOKEN не установлен в config.py! Замените 'YOUR_TOKEN_HERE' на реальный токен.")

if not Config.YOUR_BOT_TOKEN_HERE or Config.YOUR_BOT_TOKEN_HERE == "YOUR_BOT_ID_HERE":
    raise ValueError("❌ YOUR_BOT_TOKEN_HERE не установлен в config.py! Замените 'YOUR_BOT_ID_HERE' на реальный ID бота.")