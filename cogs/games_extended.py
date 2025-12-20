"""
Дополнительные игры для Discord Casino Bot
Blackjack, Roulette, Higher or Lower
"""
import asyncio
import random
import logging
from typing import List, Dict, Any, Optional

import discord
from discord.ext import commands
from discord import Embed, Color, User, Member, ui, Button

from config import Config
from database import db
from utils.validators import Validator, RoleChecker, ValidationError
from utils.animations import AnimationManager, ButtonAnimation, ProgressBarAnimation
from utils.embeds import GameEmbeds, EmbedBuilder
from utils.constants import MESSAGES, BLACKJACK_CARD_VALUES, CARD_SUITS, CARD_RANKS

logger = logging.getLogger(__name__)

class BlackjackCard:
    """Класс карты для блэкджека"""
    
    def __init__(self, suit: str, rank: str):
        self.suit = suit
        self.rank = rank
        self.value = BLACKJACK_CARD_VALUES[rank]
    
    def __str__(self):
        return f"{self.suit}{self.rank}"
    
    @property
    def display(self):
        return f"{self.suit}{self.rank}"

class BlackjackDeck:
    """Колода карт для блэкджека"""
    
    def __init__(self):
        self.cards = []
        self.reset()
    
    def reset(self):
        """Перемешивает колоду"""
        self.cards = []
        for suit in CARD_SUITS:
            for rank in CARD_RANKS:
                self.cards.append(BlackjackCard(suit, rank))
        random.shuffle(self.cards)
    
    def deal_card(self) -> BlackjackCard:
        """Выдает одну карту"""
        if not self.cards:
            self.reset()
        return self.cards.pop()

class BlackjackGame:
    """Логика игры в блэкджек"""
    
    def __init__(self):
        self.deck = BlackjackDeck()
        self.player_cards = []
        self.dealer_cards = []
        self.player_total = 0
        self.dealer_total = 0
        self.game_over = False
        self.player_won = False
        self.is_blackjack = False
        self.is_push = False
    
    def deal_initial_cards(self):
        """Раздает начальные карты"""
        # Раздаем по две карты каждому
        for _ in range(2):
            self.player_cards.append(self.deck.deal_card())
            self.dealer_cards.append(self.deck.deal_card())
        
        self.calculate_totals()
        self.check_initial_blackjack()
    
    def calculate_totals(self):
        """Рассчитывает суммы очков"""
        # Сумма игрока
        self.player_total = sum(card.value for card in self.player_cards)
        
        # Сумма дилера
        self.dealer_total = sum(card.value for card in self.dealer_cards)
        
        # Обрабатываем тузы (могут быть 1 или 11)
        player_aces = sum(1 for card in self.player_cards if card.rank == 'A')
        while self.player_total > 21 and player_aces > 0:
            self.player_total -= 10
            player_aces -= 1
        
        dealer_aces = sum(1 for card in self.dealer_cards if card.rank == 'A')
        while self.dealer_total > 21 and dealer_aces > 0:
            self.dealer_total -= 10
            dealer_aces -= 1
    
    def check_initial_blackjack(self):
        """Проверяет блэкджек в начале игры"""
        # Если у игрока 21 с двумя картами - блэкджек
        if len(self.player_cards) == 2 and self.player_total == 21:
            self.is_blackjack = True
            self.game_over = True
            self.player_won = True
        # Если у дилера 21 с двумя картами - дилер выигрывает
        elif len(self.dealer_cards) == 2 and self.dealer_total == 21:
            self.game_over = True
            self.player_won = False
        # Если оба имеют 21 - ничья
        elif (len(self.player_cards) == 2 and self.player_total == 21 and 
              len(self.dealer_cards) == 2 and self.dealer_total == 21):
            self.is_push = True
            self.game_over = True
    
    def player_hit(self):
        """Игрок берет карту"""
        self.player_cards.append(self.deck.deal_card())
        self.calculate_totals()
        
        if self.player_total > 21:
            self.game_over = True
            self.player_won = False
        elif self.player_total == 21:
            self.game_over = True
            self.player_won = True
    
    def player_stand(self):
        """Игрок останавливается"""
        self.game_over = True
        
        # Дилер играет по правилам
        while self.dealer_total < 17:
            self.dealer_cards.append(self.deck.deal_card())
            self.calculate_totals()
        
        # Определяем победителя
        if self.dealer_total > 21:
            self.player_won = True
        elif self.player_total > self.dealer_total:
            self.player_won = True
        elif self.player_total == self.dealer_total:
            self.is_push = True
            self.player_won = False
        else:
            self.player_won = False

class GameCogExtended(commands.Cog):
    """Расширение кога игр для дополнительных игр"""
    
    def __init__(self, bot):
        self.bot = bot
        self.active_blackjack_games = {}  # user_id -> BlackjackGame
    
    @commands.slash_command(name="play", description="Играть в казино")
    async def play_extended(self, ctx):
        """Основная команда игры"""
        pass
    
    @play_extended.subcommand(name="blackjack", description="Играть в блэкджек")
    async def play_blackjack(self, ctx, bet_amount: int):
        """Игра в блэкджек"""
        try:
            # Валидация
            user = db.get_user(ctx.author.id)
            bet = Validator.validate_bet_amount(bet_amount, user['balance'])
            
            # Создаем новую игру
            game = BlackjackGame()
            game.deal_initial_cards()
            
            # Сохраняем игру
            self.active_blackjack_games[ctx.author.id] = game
            
            # Создаем embed для показа карт
            await self._show_blackjack_cards(ctx, bet)
            
        except ValidationError as e:
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", str(e)), ephemeral=True)
        except Exception as e:
            logger.error(f"Ошибка в блэкджеке: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    async def _show_blackjack_cards(self, ctx, bet_amount: int):
        """Показывает карты в блэкджеке"""
        game = self.active_blackjack_games.get(ctx.author.id)
        if not game:
            return
        
        # Показываем только первую карту дилера
        dealer_visible = game.dealer_cards[0]
        dealer_cards_display = f"{dealer_visible.display} 🂠"
        
        embed = EmbedBuilder.create_base_embed(
            "🃏 БЛЭКДЖЕК",
            f"💰 Ставка: {bet_amount:,} 💰",
            Color(Config.EMBED_COLORS['info'])
        )
        
        embed.add_field(
            name="💳 Карты дилера",
            value=dealer_cards_display,
            inline=True
        )
        
        embed.add_field(
            name="🧑 Ваши карты",
            value=" ".join([card.display for card in game.player_cards]),
            inline=True
        )
        
        embed.add_field(
            name="📊 Ваша сумма",
            value=str(game.player_total),
            inline=True
        )
        
        # Проверяем окончание игры
        if game.game_over:
            await self._finish_blackjack_game(ctx, bet_amount)
            return
        
        # Создаем кнопки для действий
        view = BlackjackActionView(ctx.author.id, bet_amount)
        await ctx.respond(embed=embed, view=view)
    
    @play_extended.subcommand(name="roulette", description="Играть в рулетку")
    async def play_roulette(self, ctx, bet_amount: int):
        """Игра в рулетку"""
        try:
            # Валидация
            user = db.get_user(ctx.author.id)
            bet = Validator.validate_bet_amount(bet_amount, user['balance'])
            
            # Создаем embed с кнопками для выбора типа ставки
            embed = EmbedBuilder.create_base_embed(
                "♻️ РУЛЕТКА - ВЫБЕРИТЕ СТАВКУ",
                f"💰 Ставка: {bet:,} 💰\n\nВыберите тип ставки:",
                Color(Config.EMBED_COLORS['info'])
            )
            
            view = RouletteBetView(ctx.author.id, bet)
            await ctx.respond(embed=embed, view=view)
            
            # Ждем выбора пользователя
            await view.wait()
            
            if view.selected_bet:
                await self._process_roulette_game(ctx, bet, view.selected_bet, view.bet_value)
            else:
                await ctx.edit_original_response(
                    embed=EmbedBuilder.create_error_embed("⏰ Время вышло", "Время выбора типа ставки истекло"),
                    view=None
                )
                
        except ValidationError as e:
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", str(e)), ephemeral=True)
        except Exception as e:
            logger.error(f"Ошибка в рулетке: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    async def _process_roulette_game(self, ctx, bet: int, bet_type: str, bet_value: str):
        """Обработка игры в рулетку"""
        # Генерируем выигрышный номер
        winning_number = random.randint(0, 36)
        
        # Определяем результат
        won = False
        multiplier = 1.0
        
        if bet_type == 'number':
            won = winning_number == int(bet_value)
            multiplier = 35.0
        
        elif bet_type == 'color':
            color = Config.ROULETTE_COLORS.get(winning_number, 'green')
            won = (bet_value == 'red' and color == 'red') or (bet_value == 'black' and color == 'black')
            multiplier = 2.0
        
        elif bet_type == 'parity':
            if winning_number == 0:
                won = False  # 0 не четное и не нечетное
            else:
                is_even = winning_number % 2 == 0
                won = (bet_value == 'even' and is_even) or (bet_value == 'odd' and not is_even)
            multiplier = 2.0
        
        elif bet_type == 'range':
            won = (bet_value == 'low' and 1 <= winning_number <= 18) or \
                  (bet_value == 'high' and 19 <= winning_number <= 36)
            multiplier = 2.0
        
        win_amount = int(bet * multiplier) if won else 0
        
        # Обновляем embed с анимацией
        embed = EmbedBuilder.create_base_embed(
            "♻️ РУЛЕТКА",
            f"💰 Ставка: {bet:,} 💰\n🎯 {bet_type}: {bet_value}",
            Color(Config.EMBED_COLORS['info'])
        )
        
        await ctx.edit_original_response(embed=embed)
        
        # Анимация вращения рулетки
        await AnimationManager.spin_roulette(ctx.interaction, embed, winning_number)
        
        # Обновляем базу данных
        user = db.get_user(ctx.author.id)
        new_balance = Validator.calculate_new_balance(user['balance'], bet, won, multiplier if won else 1.0)
        db.update_user_balance(ctx.author.id, new_balance)
        db.update_user_stats(ctx.author.id, 'roulette', won, bet, win_amount)
        
        # Показываем результат
        result_embed = GameEmbeds.create_roulette_embed(bet, bet_type, bet_value, winning_number, won, win_amount)
        await ctx.edit_original_response(embed=result_embed)
        
        if won:
            await AnimationManager.win_celebration(result_embed, win_amount)
            await ctx.edit_original_response(embed=result_embed)
    
    @play_extended.subcommand(name="hol", description="Игра Выше или Ниже")
    async def play_hol(self, ctx, bet_amount: int):
        """Игра Higher or Lower"""
        try:
            # Валидация
            user = db.get_user(ctx.author.id)
            bet = Validator.validate_bet_amount(bet_amount, user['balance'])
            
            # Создаем игру Higher or Lower
            game = HigherOrLowerGame()
            game.start_game(bet)
            
            # Показываем первую карту
            await self._show_hol_card(ctx, bet, game.current_card, game.multiplier)
            
        except ValidationError as e:
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", str(e)), ephemeral=True)
        except Exception as e:
            logger.error(f"Ошибка в Higher or Lower: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    async def _show_hol_card(self, ctx, bet_amount: int, card: Dict, multiplier: float):
        """Показывает карту в Higher or Lower"""
        embed = EmbedBuilder.create_base_embed(
            "⬆️⬇️ ВЫШЕ ИЛИ НИЖЕ",
            f"💰 Ставка: {bet_amount:,} 💰\n🎯 Множитель: {multiplier}x",
            Color(Config.EMBED_COLORS['info'])
        )
        
        embed.add_field(
            name="🃏 Текущая карта",
            value=f"{card['suit']}{card['rank']}",
            inline=True
        )
        
        embed.add_field(
            name="🎯 Задача",
            value="Будет ли следующая карта выше или ниже?",
            inline=False
        )
        
        view = HolChoiceView(ctx.author.id, bet_amount)
        await ctx.respond(embed=embed, view=view)
    
    async def _finish_blackjack_game(self, ctx, bet_amount: int):
        """Завершение игры в блэкджек"""
        game = self.active_blackjack_games.get(ctx.author.id)
        if not game:
            return
        
        # Удаляем игру из активных
        del self.active_blackjack_games[ctx.author.id]
        
        # Определяем результат
        won = game.player_won and not game.is_push
        win_amount = 0
        
        if game.is_blackjack:
            win_amount = int(bet_amount * 2.5)  # 3:2 для блэкджека
            won = True
        elif won:
            win_amount = bet_amount * 2
        elif game.is_push:
            win_amount = bet_amount  # Возврат ставки
            won = True
        
        # Обновляем базу данных
        user = db.get_user(ctx.author.id)
        new_balance = Validator.calculate_new_balance(user['balance'], bet_amount, won, 2.5 if game.is_blackjack else 2.0 if won else 1.0)
        db.update_user_balance(ctx.author.id, new_balance)
        db.update_user_stats(ctx.author.id, 'blackjack', won, bet_amount, win_amount)
        
        # Показываем финальный результат
        result_embed = GameEmbeds.create_blackjack_embed(
            game.player_cards, game.dealer_cards,
            game.player_total, game.dealer_total,
            bet_amount, won, game.is_blackjack, game.is_push, win_amount
        )
        
        await ctx.edit_original_response(embed=result_embed)
        
        if won:
            await AnimationManager.win_celebration(result_embed, win_amount)
            await ctx.edit_original_response(embed=result_embed)

class HigherOrLowerGame:
    """Логика игры Higher or Lower"""
    
    def __init__(self):
        self.current_card = None
        self.bet_amount = 0
        self.multiplier = 1.0
        self.game_over = False
    
    def start_game(self, bet_amount: int):
        """Начинает игру"""
        self.bet_amount = bet_amount
        self.multiplier = 1.0
        self.current_card = self._generate_card()
    
    def _generate_card(self) -> Dict:
        """Генерирует случайную карту"""
        suit = random.choice(CARD_SUITS)
        rank = random.choice(CARD_RANKS)
        return {'suit': suit, 'rank': rank, 'value': BLACKJACK_CARD_VALUES[rank]}
    
    def make_choice(self, choice: str) -> Dict:
        """Делает выбор в игре"""
        next_card = self._generate_card()
        
        # Определяем выше или ниже
        is_higher = next_card['value'] > self.current_card['value']
        user_chosen_higher = choice == 'higher'
        
        won = is_higher == user_chosen_higher
        
        if won:
            # Увеличиваем множитель
            self.multiplier *= 1.5
            
            # Проверяем максимальный множитель
            if self.multiplier > 10.0:
                self.multiplier = 10.0
                self.game_over = True
        else:
            self.game_over = True
        
        result = {
            'won': won,
            'next_card': next_card,
            'current_card': self.current_card,
            'multiplier': self.multiplier,
            'game_over': self.game_over
        }
        
        self.current_card = next_card
        return result

# Интерактивные вью для дополнительных игр

class BlackjackActionView(ui.View):
    """Кнопки для блэкджека"""
    
    def __init__(self, user_id: int, bet: int):
        super().__init__(timeout=60.0)
        self.user_id = user_id
        self.bet = bet
    
    @ui.button(label="Ещё", style=1, emoji="➕")
    async def hit_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        # Логика Hit будет обработана в когах
        self.stop()
    
    @ui.button(label="Хватит", style=2, emoji="✋")
    async def stand_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        # Логика Stand будет обработана в когах
        self.stop()

class RouletteBetView(ui.View):
    """Выбор типа ставки для рулетки"""
    
    def __init__(self, user_id: int, bet: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.bet = bet
        self.selected_bet = None
        self.bet_value = None
    
    @ui.button(label="Номер", style=1, emoji="🎯")
    async def number_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        embed = Embed(
            title="♻️ РУЛЕТКА - ТОЧНЫЙ НОМЕР",
            description=f"💰 Ставка: {self.bet:,} 💰\n\nВыберите номер от 0 до 36:",
            color=Color(Config.EMBED_COLORS['info'])
        )
        
        view = RouletteNumberView(self.user_id, self.bet)
        await interaction.response.send_message(embed=embed, view=view)
        
        await view.wait()
        if view.selected_number is not None:
            self.selected_bet = 'number'
            self.bet_value = str(view.selected_number)
            self.stop()
    
    @ui.button(label="Цвет", style=2, emoji="🔴")
    async def color_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        embed = Embed(
            title="♻️ РУЛЕТКА - ЦВЕТ",
            description=f"💰 Ставка: {self.bet:,} 💰\n\nВыберите цвет:",
            color=Color(Config.EMBED_COLORS['info'])
        )
        
        view = RouletteColorView(self.user_id, self.bet)
        await interaction.response.send_message(embed=embed, view=view)
        
        await view.wait()
        if view.selected_color:
            self.selected_bet = 'color'
            self.bet_value = view.selected_color
            self.stop()
    
    @ui.button(label="Чет/Нечет", style=3, emoji="⚫")
    async def parity_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        embed = Embed(
            title="♻️ РУЛЕТКА - ЧЕТНОСТЬ",
            description=f"💰 Ставка: {self.bet:,} 💰\n\nВыберите четное или нечетное:",
            color=Color(Config.EMBED_COLORS['info'])
        )
        
        view = RouletteParityView(self.user_id, self.bet)
        await interaction.response.send_message(embed=embed, view=view)
        
        await view.wait()
        if view.selected_parity:
            self.selected_bet = 'parity'
            self.bet_value = view.selected_parity
            self.stop()
    
    @ui.button(label="1-18 / 19-36", style=3, emoji="📊")
    async def range_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        embed = Embed(
            title="♻️ РУЛЕТКА - ПОЛОВИНА",
            description=f"💰 Ставка: {self.bet:,} 💰\n\nВыберите половину:",
            color=Color(Config.EMBED_COLORS['info'])
        )
        
        view = RouletteRangeView(self.user_id, self.bet)
        await interaction.response.send_message(embed=embed, view=view)
        
        await view.wait()
        if view.selected_range:
            self.selected_bet = 'range'
            self.bet_value = view.selected_range
            self.stop()

class RouletteNumberView(ui.View):
    """Выбор номера для рулетки"""
    
    def __init__(self, user_id: int, bet: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.bet = bet
        self.selected_number = None
        
        # Добавляем кнопки для номеров 0-36
        for num in range(37):
            if num == 0:
                style = discord.ButtonStyle.secondary
                emoji = "🟢"
            elif num % 2 == 0:
                style = discord.ButtonStyle.secondary
                emoji = "⚫"
            else:
                style = discord.ButtonStyle.danger
                emoji = "🔴"
            
            self.add_item(RouletteNumberButton(num, style, emoji))
    
    async def on_timeout(self):
        self.selected_number = None
        self.stop()

class RouletteNumberButton(Button):
    """Кнопка для выбора номера рулетки"""
    
    def __init__(self, number: int, style: discord.ButtonStyle, emoji: str):
        super().__init__(label=str(number), style=style, emoji=emoji)
        self.number = number
    
    async def callback(self, interaction: discord.Interaction):
        view = self.view
        if isinstance(view, RouletteNumberView):
            if interaction.user.id != view.user_id:
                await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
                return
            
            view.selected_number = self.number
            view.stop()

class RouletteColorView(ui.View):
    """Выбор цвета для рулетки"""
    
    def __init__(self, user_id: int, bet: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.bet = bet
        self.selected_color = None
    
    @ui.button(label="Красный", style=discord.ButtonStyle.danger, emoji="🔴")
    async def red_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        self.selected_color = 'red'
        self.stop()
    
    @ui.button(label="Черный", style=discord.ButtonStyle.secondary, emoji="⚫")
    async def black_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        self.selected_color = 'black'
        self.stop()

class RouletteParityView(ui.View):
    """Выбор четности для рулетки"""
    
    def __init__(self, user_id: int, bet: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.bet = bet
        self.selected_parity = None
    
    @ui.button(label="Четное", style=discord.ButtonStyle.primary, emoji="⚫")
    async def even_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        self.selected_parity = 'even'
        self.stop()
    
    @ui.button(label="Нечетное", style=discord.ButtonStyle.secondary, emoji="🔴")
    async def odd_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        self.selected_parity = 'odd'
        self.stop()

class RouletteRangeView(ui.View):
    """Выбор половины для рулетки"""
    
    def __init__(self, user_id: int, bet: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.bet = bet
        self.selected_range = None
    
    @ui.button(label="1-18", style=discord.ButtonStyle.primary, emoji="⬇️")
    async def low_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        self.selected_range = 'low'
        self.stop()
    
    @ui.button(label="19-36", style=discord.ButtonStyle.secondary, emoji="⬆️")
    async def high_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        self.selected_range = 'high'
        self.stop()

class HolChoiceView(ui.View):
    """Выбор для Higher or Lower"""
    
    def __init__(self, user_id: int, bet: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.bet = bet
        self.choice = None
        self.result = None
    
    @ui.button(label="Выше", style=discord.ButtonStyle.primary, emoji="⬆️")
    async def higher_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        self.choice = 'higher'
        self.stop()
    
    @ui.button(label="Ниже", style=discord.ButtonStyle.secondary, emoji="⬇️")
    async def lower_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        self.choice = 'lower'
        self.stop()

async def setup(bot):
    await bot.add_cog(GameCogExtended(bot))