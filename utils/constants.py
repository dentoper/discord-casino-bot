"""
Константы для Discord Casino Bot
"""
from config import Config

# Messages
MESSAGES = {
    # General
    'welcome': "Добро пожаловать в Discord Casino! Ваш стартовый баланс: {balance} 💰",
    'not_enough_balance': "Недостаточно монет! Текущий баланс: {balance} 💰, требуется: {required} 💰",
    'minimum_bet': "Минимальная ставка: {min_bet} 💰",
    'cooldown': "Подождите {seconds} секунд перед следующей командой",
    'timeout': "Время ожидания истекло. Команда отменена.",
    'invalid_bet': "Неверная сумма ставки! {error}",
    'user_not_found': "Пользователь не найден!",
    
    # Profile
    'profile_header': "📊 Профиль игрока {username}",
    'balance': "💰 Баланс: {balance} монет",
    'level': "📈 Уровень: {level} ({xp} XP)",
    'rating': "🏆 Рейтинг: {rating}",
    'games_played': "🎮 Всего игр: {total}",
    'wins': "✅ Побед: {wins}",
    'losses': "❌ Поражений: {losses}",
    'win_rate': "📊 Процент побед: {rate}%",
    'net_profit': "💎 Чистый доход: {profit}",
    'last_bonus': "🎁 Последний бонус: {bonus}",
    
    # Daily bonus
    'daily_bonus_received': "🎁 Ежедневный бонус: +{amount} 💰",
    'daily_bonus_cooldown': "⏰ Бонус уже получен! Следующий через: {time}",
    
    # Games - Slots
    'slots_title': "🎰 СЛОТ-МАШИНА",
    'slots_result': "🎰 Результат: {symbols}\n{result}",
    'slots_win': "🎉 ПОБЕДА! Выигрыш: +{amount} 💰",
    'slots_lose': "💸 Проигрыш: -{amount} 💰",
    
    # Games - Dice
    'dice_title': "🎲 КОСТИ",
    'dice_result': "🎲 Результат: {dice}\n{result}",
    'dice_win': "🎉 ПОБЕДА! Выигрыш: +{amount} 💰",
    'dice_lose': "💸 Проигрыш: -{amount} 💰",
    'dice_bet_types': {
        'parity': "Четное/Нечетное",
        'range': "Больше/Меньше 3.5",
        'exact': "Точное число"
    },
    
    # Games - Coin
    'coin_title': "🪙 ПОДБРАСЫВАНИЕ МОНЕТЫ",
    'coin_choice': "Выберите сторону монеты: Орел или Решка",
    'coin_result': "🪙 Результат: {result}\n{outcome}",
    'coin_win': "🎉 ПОБЕДА! Выигрыш: +{amount} 💰",
    'coin_lose': "💸 Проигрыш: -{amount} 💰",
    
    # Games - Blackjack
    'blackjack_title': "🃏 БЛЭКДЖЕК",
    'blackjack_dealer': "💳 Карты дилера: {cards} (Сумма: {total})",
    'blackjack_player': "🧑 Карты игрока: {cards} (Сумма: {total})",
    'blackjack_bust': "💥 Перебор! Вы проиграли.",
    'blackjack_wins': "🎉 ПОБЕДА!",
    'blackjack_loses': "💸 Поражение!",
    'blackjack_blackjack': "🃏 БЛЭКДЖЕК!",
    'blackjack_push': "🤝 Ничья!",
    
    # Games - Roulette
    'roulette_title': "♻️ РУЛЕТКА",
    'roulette_result': "♻️ Выпало: {number} ({color})\n{result}",
    'roulette_win': "🎉 ПОБЕДА! Выигрыш: +{amount} 💰",
    'roulette_lose': "💸 Проигрыш: -{amount} 💰",
    'roulette_bet_types': {
        'number': "Точный номер",
        'color': "Цвет",
        'parity': "Четность",
        'range': "Половина"
    },
    
    # Games - Higher or Lower
    'hol_title': "⬆️⬇️ ВЫШЕ ИЛИ НИЖЕ",
    'hol_current_card': "🃏 Текущая карта: {card}",
    'hol_choice': "Будет ли следующая карта выше или ниже?",
    'hol_result': "🃏 Следующая карта: {card}\n{result}",
    'hol_win': "🎉 ПРАВИЛЬНО! Множитель: {multiplier}x",
    'hol_lose': "💸 НЕПРАВИЛЬНО! Серия прервана.",
    'hol_series_continue': "🎯 Серия продолжается! Текущий множитель: {multiplier}x",
    'hol_series_end': "🏆 Серия завершена! Общий выигрыш: +{amount} 💰",
    
    # Leaderboard
    'leaderboard_header': "🏆 ТОП-{limit} ИГРОКОВ{by_game}",
    'leaderboard_entry': "{pos}. {username} - {value}",
    'leaderboard_overall': " (Общий)",
    'leaderboard_game': " ({game})",
    
    # Admin
    'admin_balance_set': "✅ Баланс пользователя {username} установлен на {amount} 💰",
    'admin_balance_added': "✅ Пользователю {username} добавлено {amount} 💰",
    'admin_user_reset': "✅ Профиль пользователя {username} сброшен",
    'admin_role_added': "✅ Роль {role} выдана пользователю {username}",
    'admin_role_removed': "✅ Роль {role} снята с пользователя {username}",
    'admin_stats_header': "📊 СТАТИСТИКА КАЗИНО",
    'admin_announce': "📢 ОБЪЯВЛЕНИЕ КАЗИНО\n{message}",
    'admin_reload': "✅ Расширения перезагружены",
    'access_denied': "❌ Недостаточно прав доступа!",
    
    # Errors
    'game_error': "❌ Ошибка в игре: {error}",
    'database_error': "❌ Ошибка базы данных: {error}",
    'discord_error': "❌ Ошибка Discord: {error}",
    
    # Help
    'help_header': "🎰 ПОМОЩЬ ПО КОМАНДАМ КАЗИНО",
    'help_player_commands': "👤 КОМАНДЫ ИГРОКА",
    'help_admin_commands': "🔧 КОМАНДЫ АДМИНИСТРАТОРА",
    'help_footer': "💡 Используйте /help [команда] для подробной информации"
}

# Error messages for validation
VALIDATION_ERRORS = {
    'not_enough_balance': "Недостаточно монет для ставки",
    'minimum_bet': f"Минимальная ставка: {Config.MINIMUM_BET} монет",
    'invalid_amount': "Сумма должна быть положительным числом",
    'invalid_user': "Пользователь не найден",
    'invalid_role': "Неверная роль. Доступные: player, helper, admin",
    'invalid_game': "Неизвестная игра",
    'invalid_bet_type': "Неверный тип ставки",
    'invalid_number': "Число должно быть от 1 до 6",
    'invalid_coin_choice': "Выберите Орел или Решка",
    'invalid_roulette_bet': "Неверная ставка для рулетки",
    'cooldown_active': "Команда на кулдауне"
}

# Emoji mappings
EMOJI_NUMBERS = {
    0: "0️⃣", 1: "1️⃣", 2: "2️⃣", 3: "3️⃣", 4: "4️⃣", 5: "5️⃣", 
    6: "6️⃣", 7: "7️⃣", 8: "8️⃣", 9: "9️⃣", 10: "🔟"
}

EMOJI_COLORS = {
    'red': "🔴",
    'black': "⚫", 
    'green': "🟢"
}

# Card rank to value mapping for blackjack
BLACKJACK_CARD_VALUES = {
    'A': 11, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, 
    '8': 8, '9': 9, '10': 10, 'J': 10, 'Q': 10, 'K': 10
}

# Progress bar segments
PROGRESS_BAR_SEGMENTS = 20
PROGRESS_BAR_FULL = "█"
PROGRESS_BAR_EMPTY = "░"

# Animation constants
ANIMATION_FRAMES = {
    'slots': ["🎰", "🎰", "🎰", "🎰", "🎰", "🎰", "🎰", "🎰"],
    'coin_heads': ["🪙", "🪙", "🪙", "🪙", "🪙"],
    'coin_tails': ["🪙", "🪙", "🪙", "🪙", "🪙"],
    'dice_roll': ["🎲", "🎲", "🎲", "🎲", "🎲", "🎲", "🎲"],
    'roulette_spin': ["♻️", "♻️", "♻️", "♻️", "♻️", "♻️", "♻️", "♻️", "♻️", "♻️"]
}

# Loading animations
LOADING_FRAMES = [
    "⏳",
    "⏳.", 
    "⏳..",
    "⏳...",
    "⏳....",
    "⏳.....",
    "⏳......",
    "⏳.......",
    "⏳........",
    "⏳........."
]

# Success/Error indicators
SUCCESS_EMOJIS = ["🎉", "🎊", "🏆", "✨", "🌟"]
ERROR_EMOJIS = ["💥", "💸", "❌", "😞", "😭"]