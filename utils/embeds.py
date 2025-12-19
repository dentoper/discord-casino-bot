"""
Красивые embeds для Discord Casino Bot
"""
from typing import Optional, Dict, Any, List
from discord import Embed, Color, User, Member
from discord.ui import View, Button
from config import Config
from utils.constants import MESSAGES, EMOJI_NUMBERS, EMOJI_COLORS, PROGRESS_BAR_SEGMENTS, PROGRESS_BAR_FULL, PROGRESS_BAR_EMPTY

class EmbedBuilder:
    """Класс для создания красивых embeds"""
    
    @staticmethod
    def create_base_embed(title: str, description: str = "", color: Optional[Color] = None) -> Embed:
        """Создание базового embed"""
        embed = Embed(
            title=title,
            description=description,
            color=color or Color(Config.EMBED_COLORS['casino'])
        )
        embed.set_footer(text="Discord Casino Bot", icon_url="https://cdn.discordapp.com/emojis/1127497844045803570.png")
        return embed
    
    @staticmethod
    def create_success_embed(title: str, description: str = "", **kwargs) -> Embed:
        """Создание embed для успешных действий"""
        embed = EmbedBuilder.create_base_embed(title, description, Color(Config.EMBED_COLORS['success']))
        embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1127497844045803570.png")
        return embed
    
    @staticmethod
    def create_error_embed(title: str, description: str = "", **kwargs) -> Embed:
        """Создание embed для ошибок"""
        embed = EmbedBuilder.create_base_embed(title, description, Color(Config.EMBED_COLORS['error']))
        embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1127497844045803570.png")
        return embed
    
    @staticmethod
    def create_info_embed(title: str, description: str = "", **kwargs) -> Embed:
        """Создание информационного embed"""
        embed = EmbedBuilder.create_base_embed(title, description, Color(Config.EMBED_COLORS['info']))
        embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1127497844045803570.png")
        return embed
    
    @staticmethod
    def create_warning_embed(title: str, description: str = "", **kwargs) -> Embed:
        """Создание embed для предупреждений"""
        embed = EmbedBuilder.create_base_embed(title, description, Color(Config.EMBED_COLORS['warning']))
        embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1127497844045803570.png")
        return embed

class ProfileEmbeds:
    """Embeds для профиля игрока"""
    
    @staticmethod
    def create_profile_embed(user_data: Dict[str, Any]) -> Embed:
        """Создание embed профиля игрока"""
        username = user_data['username']
        balance = user_data['balance']
        level = user_data['level']
        xp = user_data['xp']
        rating = user_data['rating']
        total_games = user_data['total_games']
        total_wins = user_data['total_wins']
        total_losses = user_data['total_losses']
        net_profit = user_data['net_profit']
        
        # Расчет процента побед
        win_rate = (total_wins / total_games * 100) if total_games > 0 else 0
        
        # Прогресс до следующего уровня
        next_level_xp = (level) * 1000
        xp_progress = f"{xp}/{next_level_xp} XP"
        progress_bar = ProfileEmbeds._create_progress_bar(xp, next_level_xp)
        
        # Выбор цвета по рейтингу
        rating_colors = {
            'Bronze': 0xCD7F32,
            'Silver': 0xC0C0C0,
            'Gold': 0xFFD700,
            'Platinum': 0xE5E4E2
        }
        
        embed = EmbedBuilder.create_base_embed(
            f"📊 Профиль игрока {username}",
            f"🏆 Рейтинг: **{rating}**",
            Color(rating_colors.get(rating, 0xCD7F32))
        )
        
        # Основная информация
        embed.add_field(
            name="💰 Баланс",
            value=f"{balance:,} монет",
            inline=True
        )
        
        embed.add_field(
            name="📈 Уровень", 
            value=f"{level} ({xp_progress})\n{progress_bar}",
            inline=True
        )
        
        embed.add_field(
            name="🎮 Статистика игр",
            value=f"Всего: **{total_games}**\nПобед: **{total_wins}**\nПоражений: **{total_losses}**\nПобеда: **{win_rate:.1f}%**",
            inline=True
        )
        
        embed.add_field(
            name="💎 Финансы",
            value=f"Чистый доход: **{net_profit:+,}** 💰",
            inline=True
        )
        
        # Статистика по играм
        if 'game_stats' in user_data:
            game_stats_text = ""
            for game_type, stats in user_data['game_stats'].items():
                game_name = game_type.title()
                game_stats_text += f"**{game_name}:** {stats['wins']}/{stats['total_games']} ({stats['win_rate']}%)\n"
            
            if game_stats_text:
                embed.add_field(
                    name="🎯 Статистика по играм",
                    value=game_stats_text,
                    inline=False
                )
        
        # Последний бонус
        if user_data.get('last_bonus'):
            embed.add_field(
                name="🎁 Последний бонус",
                value=user_data['last_bonus'][:19],  # Обрезаем до даты и времени
                inline=True
            )
        
        embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1127497844045803570.png")
        
        return embed
    
    @staticmethod
    def _create_progress_bar(current: int, maximum: int, length: int = 15) -> str:
        """Создание ASCII прогресс-бара"""
        if maximum == 0:
            return "░" * length
        
        filled = int((current / maximum) * length)
        bar = "█" * filled + "░" * (length - filled)
        
        return f"[{bar}]"

class GameEmbeds:
    """Embeds для игр"""
    
    @staticmethod
    def create_slots_embed(bet_amount: int, symbols: List[str], won: bool, win_amount: int = 0) -> Embed:
        """Создание embed для слотов"""
        symbols_text = " | ".join(symbols)
        
        if won:
            title = "🎰 СЛОТЫ - ПОБЕДА!"
            description = f"🎰 Результат:\n\n{symbols_text}\n\n🎉 Вы выиграли {win_amount:,} 💰!"
            color = Color(Config.EMBED_COLORS['success'])
        else:
            title = "🎰 СЛОТЫ - ПРОИГРЫШ"
            description = f"🎰 Результат:\n\n{symbols_text}\n\n💸 Вы проиграли {bet_amount:,} 💰"
            color = Color(Config.EMBED_COLORS['error'])
        
        embed = EmbedBuilder.create_base_embed(title, description, color)
        embed.add_field(name="💰 Ставка", value=f"{bet_amount:,} 💰", inline=True)
        if won:
            embed.add_field(name="🎉 Выигрыш", value=f"+{win_amount:,} 💰", inline=True)
            embed.add_field(name="💎 Чистая прибыль", value=f"+{win_amount - bet_amount:,} 💰", inline=True)
        else:
            embed.add_field(name="💸 Проигрыш", value=f"-{bet_amount:,} 💰", inline=True)
            embed.add_field(name="💎 Чистая прибыль", value=f"-{bet_amount:,} 💰", inline=True)
        
        return embed
    
    @staticmethod
    def create_dice_embed(bet_amount: int, dice_results: List[int], bet_type: str, bet_value: str, won: bool, win_amount: int = 0) -> Embed:
        """Создание embed для костей"""
        dice_text = " + ".join([str(d) for d in dice_results])
        total = sum(dice_results)
        
        if won:
            title = "🎲 КОСТИ - ПОБЕДА!"
            description = f"🎲 Результат: {dice_text} = **{total}**\n\n🎉 Вы правильно угадали!"
            color = Color(Config.EMBED_COLORS['success'])
        else:
            title = "🎲 КОСТИ - ПРОИГРЫШ" 
            description = f"🎲 Результат: {dice_text} = **{total}**\n\n💸 Неправильный выбор!"
            color = Color(Config.EMBED_COLORS['error'])
        
        embed = EmbedBuilder.create_base_embed(title, description, color)
        embed.add_field(name="🎯 Ваша ставка", value=f"{bet_type}: {bet_value}", inline=True)
        embed.add_field(name="💰 Ставка", value=f"{bet_amount:,} 💰", inline=True)
        if won:
            embed.add_field(name="🎉 Выигрыш", value=f"+{win_amount:,} 💰", inline=True)
        else:
            embed.add_field(name="💸 Проигрыш", value=f"-{bet_amount:,} 💰", inline=True)
        
        return embed
    
    @staticmethod
    def create_coin_embed(bet_amount: int, choice: str, result: str, won: bool, win_amount: int = 0) -> Embed:
        """Создание embed для монеты"""
        choice_text = "Орёл 🦅" if choice == "heads" else "Решка 🪙"
        result_text = "Орёл 🦅" if result == "heads" else "Решка 🪙"
        
        if won:
            title = "🪙 МОНЕТА - ПОБЕДА!"
            description = f"🪙 Вы выбрали: {choice_text}\n\nВыпало: {result_text}\n\n🎉 Вы угадали!"
            color = Color(Config.EMBED_COLORS['success'])
        else:
            title = "🪙 МОНЕТА - ПРОИГРЫШ"
            description = f"🪙 Вы выбрали: {choice_text}\n\nВыпало: {result_text}\n\n💸 Не повезло!"
            color = Color(Config.EMBED_COLORS['error'])
        
        embed = EmbedBuilder.create_base_embed(title, description, color)
        embed.add_field(name="💰 Ставка", value=f"{bet_amount:,} 💰", inline=True)
        if won:
            embed.add_field(name="🎉 Выигрыш", value=f"+{win_amount:,} 💰", inline=True)
            embed.add_field(name="💎 Чистая прибыль", value=f"+{win_amount - bet_amount:,} 💰", inline=True)
        else:
            embed.add_field(name="💸 Проигрыш", value=f"-{bet_amount:,} 💰", inline=True)
            embed.add_field(name="💎 Чистая прибыль", value=f"-{bet_amount:,} 💰", inline=True)
        
        return embed
    
    @staticmethod
    def create_blackjack_embed(
        player_cards: List[Dict], dealer_cards: List[Dict], 
        player_total: int, dealer_total: int, 
        bet_amount: int, won: bool, blackjack: bool = False, push: bool = False,
        win_amount: int = 0
    ) -> Embed:
        """Создание embed для блэкджека"""
        
        # Формируем строки карт
        player_cards_text = " ".join([f"{card['suit']}{card['rank']}" for card in player_cards])
        dealer_cards_text = " ".join([f"{card['suit']}{card['rank']}" for card in dealer_cards])
        
        if push:
            title = "🃏 БЛЭКДЖЕК - НИЧЬЯ"
            description = f"💳 Дилер: {dealer_cards_text} = **{dealer_total}**\n\n🧑 Игрок: {player_cards_text} = **{player_total}**\n\n🤝 Одинаковые значения!"
            color = Color(Config.EMBED_COLORS['info'])
        elif blackjack:
            title = "🃏 БЛЭКДЖЕК - РОЯЛЬНАЯ ПОБЕДА!"
            description = f"💳 Дилер: {dealer_cards_text} = **{dealer_total}**\n\n🧑 Игрок: {player_cards_text} = **{player_total}**\n\n🃏 БЛЭКДЖЕК! 21 из двух карт!"
            color = Color(Config.EMBED_COLORS['success'])
        elif won:
            title = "🃏 БЛЭКДЖЕК - ПОБЕДА!"
            description = f"💳 Дилер: {dealer_cards_text} = **{dealer_total}**\n\n🧑 Игрок: {player_cards_text} = **{player_total}**\n\n🎉 Вы выиграли!"
            color = Color(Config.EMBED_COLORS['success'])
        else:
            title = "🃏 БЛЭКДЖЕК - ПРОИГРЫШ"
            description = f"💳 Дилер: {dealer_cards_text} = **{dealer_total}**\n\n🧑 Игрок: {player_cards_text} = **{player_total}**\n\n💸 Вы проиграли!"
            color = Color(Config.EMBED_COLORS['error'])
        
        embed = EmbedBuilder.create_base_embed(title, description, color)
        embed.add_field(name="💰 Ставка", value=f"{bet_amount:,} 💰", inline=True)
        if won or blackjack:
            embed.add_field(name="🎉 Выигрыш", value=f"+{win_amount:,} 💰", inline=True)
            embed.add_field(name="💎 Чистая прибыль", value=f"+{win_amount - bet_amount:,} 💰", inline=True)
        elif not push:
            embed.add_field(name="💸 Проигрыш", value=f"-{bet_amount:,} 💰", inline=True)
            embed.add_field(name="💎 Чистая прибыль", value=f"-{bet_amount:,} 💰", inline=True)
        else:
            embed.add_field(name="🤝 Возврат", value="0 💰", inline=True)
            embed.add_field(name="💎 Чистая прибыль", value="0 💰", inline=True)
        
        return embed
    
    @staticmethod
    def create_roulette_embed(
        bet_amount: int, bet_type: str, bet_value: str, 
        winning_number: int, won: bool, win_amount: int = 0
    ) -> Embed:
        """Создание embed для рулетки"""
        
        # Определяем цвет выигрышного номера
        color = Config.ROULETTE_COLORS.get(winning_number, 'green')
        color_emoji = EMOJI_COLORS.get(color, "🟢")
        
        if won:
            title = "♻️ РУЛЕТКА - ПОБЕДА!"
            description = f"♻️ Выпало: {color_emoji} **{winning_number}**\n\n🎉 Ваша ставка сыграла!"
            color_embed = Color(Config.EMBED_COLORS['success'])
        else:
            title = "♻️ РУЛЕТКА - ПРОИГРЫШ"
            description = f"♻️ Выпало: {color_emoji} **{winning_number}**\n\n💸 Ставка не сыграла!"
            color_embed = Color(Config.EMBED_COLORS['error'])
        
        embed = EmbedBuilder.create_base_embed(title, description, color_embed)
        embed.add_field(name="🎯 Ставка", value=f"{bet_type}: {bet_value}", inline=True)
        embed.add_field(name="💰 Сумма", value=f"{bet_amount:,} 💰", inline=True)
        if won:
            embed.add_field(name="🎉 Выигрыш", value=f"+{win_amount:,} 💰", inline=True)
        else:
            embed.add_field(name="💸 Проигрыш", value=f"-{bet_amount:,} 💰", inline=True)
        
        return embed
    
    @staticmethod
    def create_hol_embed(
        bet_amount: int, current_card: Dict, choice: str, 
        next_card: Dict, won: bool, multiplier: float = 1.0, 
        series_continues: bool = False, win_amount: int = 0
    ) -> Embed:
        """Создание embed для Higher or Lower"""
        
        current_card_text = f"{current_card['suit']}{current_card['rank']}"
        next_card_text = f"{next_card['suit']}{next_card['rank']}"
        
        choice_text = "Выше ⬆️" if choice == "higher" else "Ниже ⬇️"
        
        if won:
            if series_continues:
                title = "⬆️⬇️ ВЫШЕ/НИЖЕ - СЕРИЯ!"
                description = f"🃏 Текущая карта: {current_card_text}\n\n⬆️⬇️ Вы выбрали: {choice_text}\n\n🃏 Следующая: {next_card_text}\n\n🎯 Правильно! Множитель: {multiplier}x"
                color = Color(Config.EMBED_COLORS['success'])
            else:
                title = "⬆️⬇️ ВЫШЕ/НИЖЕ - СЕРИЯ ЗАВЕРШЕНА!"
                description = f"🃏 Последняя карта: {next_card_text}\n\n🏆 Серия завершена! Общий выигрыш: +{win_amount:,} 💰"
                color = Color(Config.EMBED_COLORS['success'])
        else:
            title = "⬆️⬇️ ВЫШЕ/НИЖЕ - СЕРИЯ ПРЕРВАНА"
            description = f"🃏 Текущая карта: {current_card_text}\n\n⬆️⬇️ Вы выбрали: {choice_text}\n\n🃏 Следующая: {next_card_text}\n\n💸 Неправильный выбор! Серия прервана."
            color = Color(Config.EMBED_COLORS['error'])
        
        embed = EmbedBuilder.create_base_embed(title, description, color)
        embed.add_field(name="💰 Ставка", value=f"{bet_amount:,} 💰", inline=True)
        if won and not series_continues:
            embed.add_field(name="🎉 Финальный выигрыш", value=f"+{win_amount:,} 💰", inline=True)
            embed.add_field(name="💎 Чистая прибыль", value=f"+{win_amount - bet_amount:,} 💰", inline=True)
        elif won:
            embed.add_field(name="🎯 Текущий множитель", value=f"{multiplier}x", inline=True)
        else:
            embed.add_field(name="💸 Потеряна ставка", value=f"-{bet_amount:,} 💰", inline=True)
        
        return embed

class LeaderboardEmbeds:
    """Embeds для лидербордов"""
    
    @staticmethod
    def create_leaderboard_embed(players: List[Dict], game_type: Optional[str] = None, title_suffix: str = "") -> Embed:
        """Создание embed лидерборда"""
        
        if game_type:
            title = f"🏆 ТОП-{len(players)} ИГРОКОВ ({game_type.upper()})"
            description = f"Лидерборд по игре {game_type}{title_suffix}"
        else:
            title = f"🏆 ТОП-{len(players)} ИГРОКОВ (ОБЩИЙ)"
            description = f"Общий лидерборд казино{title_suffix}"
        
        embed = EmbedBuilder.create_base_embed(title, description, Color.gold())
        
        if not players:
            embed.description = "Пока нет данных для лидерборда"
            return embed
        
        # Создаем текст лидерборда
        leaderboard_text = ""
        for i, player in enumerate(players, 1):
            if i <= 3:
                medal = ["🥇", "🥈", "🥉"][i-1]
            else:
                medal = f"{i}."
            
            if game_type:
                # Для лидерборда по игре
                wins = player.get('wins', 0)
                games = player.get('games_played', 0)
                winnings = player.get('total_winnings', 0)
                leaderboard_text += f"{medal} **{player['username']}** - {winnings:,} 💰 ({wins}/{games} побед)\n"
            else:
                # Для общего лидерборда
                profit = player.get('net_profit', 0)
                games = player.get('total_games', 0)
                leaderboard_text += f"{medal} **{player['username']}** - {profit:+,} 💰 ({games} игр)\n"
        
        embed.add_field(name="👑 ЛИДЕРЫ", value=leaderboard_text[:1024], inline=False)
        
        # Добавляем информацию о рейтингах
        if not game_type:
            ratings = {}
            for player in players:
                rating = player.get('rating', 'Bronze')
                ratings[rating] = ratings.get(rating, 0) + 1
            
            if ratings:
                ratings_text = ""
                for rating, count in ratings.items():
                    ratings_text += f"{rating}: {count} игроков\n"
                embed.add_field(name="📊 РЕЙТИНГИ", value=ratings_text, inline=True)
        
        embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1127497844045803570.png")
        
        return embed

class AdminEmbeds:
    """Embeds для админ-команд"""
    
    @staticmethod
    def create_admin_stats_embed(stats: Dict[str, Any]) -> Embed:
        """Создание embed статистики казино"""
        
        embed = EmbedBuilder.create_base_embed(
            "📊 СТАТИСТИКА КАЗИНО",
            "Общая информация о работе казино",
            Color.purple()
        )
        
        # Основная статистика
        total_players = stats.get('total_players', 0)
        total_games = stats.get('total_games_played', 0)
        total_wins = stats.get('total_wins', 0)
        total_profit = stats.get('total_profit', 0)
        
        embed.add_field(
            name="👥 Игроки",
            value=f"Всего: **{total_players}**",
            inline=True
        )
        
        embed.add_field(
            name="🎮 Игры",
            value=f"Всего: **{total_games}**\nПобед: **{total_wins}**",
            inline=True
        )
        
        embed.add_field(
            name="💰 Финансы",
            value=f"Чистая прибыль: **{total_profit:+,}** 💰",
            inline=True
        )
        
        # Распределение по рейтингам
        ratings_text = ""
        for rating in ['Bronze', 'Silver', 'Gold', 'Platinum']:
            count = stats.get(f'{rating.lower()}_players', 0)
            if count > 0:
                ratings_text += f"{rating}: **{count}**\n"
        
        if ratings_text:
            embed.add_field(name="🏆 Рейтинги", value=ratings_text, inline=True)
        
        # Статистика по играм
        if 'game_breakdown' in stats and stats['game_breakdown']:
            games_text = ""
            for game_stat in stats['game_breakdown']:
                game_name = game_stat['game_type'].title()
                games_count = game_stat['games_count']
                total_bets = game_stat['total_bets']
                total_winnings = game_stat['total_winnings']
                games_text += f"**{game_name}:** {games_count} игр ({total_bets:,} 💰)\n"
            
            embed.add_field(name="🎯 По играм", value=games_text[:1024], inline=False)
        
        embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1127497844045803570.png")
        
        return embed
    
    @staticmethod
    def create_announcement_embed(message: str, author_name: str = "Администратор") -> Embed:
        """Создание embed объявления"""
        
        embed = EmbedBuilder.create_base_embed(
            "📢 ОБЪЯВЛЕНИЕ КАЗИНО",
            f"**От:** {author_name}\n\n**Сообщение:**\n{message}",
            Color.orange()
        )
        
        embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1127497844045803570.png")
        
        return embed
    
    @staticmethod
    def create_help_embed() -> Embed:
        """Создание embed помощи"""
        
        embed = EmbedBuilder.create_base_embed(
            "🎰 ПОМОЩЬ ПО КОМАНДАМ КАЗИНО",
            "Полный список доступных команд",
            Color.blue()
        )
        
        # Команды игрока
        player_commands = """`/profile` - просмотр профиля
`/play slots [ставка]` - игра в слоты
`/play dice [ставка]` - игра в кости
`/play coin [ставка]` - подбрасывание монеты
`/play blackjack [ставка]` - блэкджек
`/play roulette [ставка]` - рулетка
`/play hol [ставка]` - выше/ниже
`/daily_bonus` - ежедневный бонус
`/leaderboard` - таблица лидеров
`/stats` - личная статистика
`/help` - эта справка"""
        
        # Команды администратора
        admin_commands = """`/admin_set_balance <user> <amount>` - установить баланс
`/admin_add_balance <user> <amount>` - добавить баланс
`/admin_reset_user <user>` - сбросить игрока
`/admin_role_add <user> <role>` - выдать роль
`/admin_role_remove <user> <role>` - снять роль
`/admin_stats` - статистика казино
`/admin_announce <message>` - объявление
`/admin_reload` - перезагрузить бота"""
        
        embed.add_field(name="👤 КОМАНДЫ ИГРОКА", value=player_commands, inline=True)
        embed.add_field(name="🔧 КОМАНДЫ АДМИНИСТРАТОРА", value=admin_commands, inline=True)
        
        # Дополнительная информация
        additional_info = f"""💡 **Система ролей:**
• Игрок - базовые команды
• Помощник - повышенные лимиты
• Администратор - полный доступ

💰 **Экономика:**
• Стартовый баланс: {Config.STARTING_BALANCE} 💰
• Мин. ставка: {Config.MINIMUM_BET} 💰
• Ежедневный бонус: {Config.DAILY_BONUS_MIN}-{Config.DAILY_BONUS_MAX} 💰

🏆 **Рейтинги:** Bronze → Silver → Gold → Platinum"""
        
        embed.add_field(name="📋 ДОПОЛНИТЕЛЬНО", value=additional_info, inline=False)
        
        embed.set_thumbnail(url="https://cdn.discordapp.com/emojis/1127497844045803570.png")
        
        return embed