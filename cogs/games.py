"""
Ког с играми для Discord Casino Bot.

Совместим с discord.py 2.3.2 (app_commands).
Команда: /play game amount
"""

import logging
import random
from typing import Optional, Literal

import discord
from discord import app_commands
from discord.ext import commands

from config import Config
from database import db
from utils.animations import AnimationManager
from utils.embeds import GameEmbeds, EmbedBuilder
from utils.constants import MESSAGES, BLACKJACK_CARD_VALUES
from utils.validators import Validator, ValidationError

logger = logging.getLogger(__name__)


GAME_CHOICES = [
    app_commands.Choice(name="🎰 Слоты", value="slots"),
    app_commands.Choice(name="🎲 Кости", value="dice"),
    app_commands.Choice(name="🪙 Монетка", value="coin"),
    app_commands.Choice(name="🃏 Блэкджек", value="blackjack"),
    app_commands.Choice(name="♻️ Рулетка", value="roulette"),
    app_commands.Choice(name="⬆️⬇️ Выше/Ниже", value="hol"),
]


class GameCog(commands.Cog):
    """Игровые команды казино"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def _ensure_user(self, interaction: discord.Interaction) -> dict:
        user = db.get_user(interaction.user.id)
        if user:
            return user

        user = db.create_user(interaction.user.id, interaction.user.name)

        if interaction.guild and isinstance(interaction.user, discord.Member):
            try:
                player_role = discord.utils.get(interaction.guild.roles, name=Config.ROLES['player'])
                if player_role and player_role not in interaction.user.roles:
                    self.bot.loop.create_task(interaction.user.add_roles(player_role))
            except Exception as e:
                logger.warning(f"Не удалось выдать роль Игрок: {e}")

        return user

    @app_commands.command(name="play", description="Начать игру")
    @app_commands.describe(
        game="Название игры (slots, dice, coin, blackjack, roulette, hol)",
        amount="Размер ставки (минимум 10 монет)",
    )
    @app_commands.choices(game=GAME_CHOICES)
    async def play(self, interaction: discord.Interaction, game: str, amount: int):
        user = self._ensure_user(interaction)

        try:
            bet = Validator.validate_bet_amount(amount, user['balance'])
        except ValidationError as e:
            await interaction.response.send_message(
                embed=EmbedBuilder.create_error_embed("❌ Ошибка", str(e)),
                ephemeral=True,
            )
            return

        await interaction.response.defer(thinking=True)

        try:
            if game == 'slots':
                await self._play_slots(interaction, bet)
            elif game == 'dice':
                await self._play_dice(interaction, bet)
            elif game == 'coin':
                await self._play_coin(interaction, bet)
            elif game == 'blackjack':
                await self._play_blackjack(interaction, bet)
            elif game == 'roulette':
                await self._play_roulette(interaction, bet)
            elif game == 'hol':
                await self._play_hol(interaction, bet)
            else:
                await interaction.edit_original_response(
                    embed=EmbedBuilder.create_error_embed("❌ Ошибка", "Неизвестная игра"),
                    view=None,
                )

        except Exception as e:
            logger.error(f"Ошибка в игре {game}: {e}")
            await interaction.edit_original_response(
                embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))),
                view=None,
            )

    async def _play_slots(self, interaction: discord.Interaction, bet: int):
        embed = GameEmbeds.create_slots_embed(bet, ["❔", "❔", "❔"], False, 0)
        embed.description = "🎰 Крутим слоты..."
        await interaction.edit_original_response(embed=embed, view=None)

        symbols = [random.choice(list(Config.SLOT_SYMBOLS.keys())) for _ in range(3)]
        await AnimationManager.spin_slots(interaction, embed, symbols)

        won = symbols[0] == symbols[1] == symbols[2]
        multiplier = float(Config.SLOT_SYMBOLS[symbols[0]]) if won else 1.0
        payout = int(bet * multiplier) if won else 0

        user = db.get_user(interaction.user.id)
        new_balance = Validator.calculate_new_balance(user['balance'], bet, won, multiplier)
        db.update_user_balance(interaction.user.id, new_balance)
        db.update_user_stats(interaction.user.id, 'slots', won, bet, payout)

        result_embed = GameEmbeds.create_slots_embed(bet, symbols, won, payout)
        if won:
            await AnimationManager.win_celebration(result_embed, payout)
        else:
            await AnimationManager.loss_animation(result_embed, bet)

        await interaction.edit_original_response(embed=result_embed, view=None)

    async def _play_dice(self, interaction: discord.Interaction, bet: int):
        embed = EmbedBuilder.create_base_embed(
            "🎲 КОСТИ - ВЫБЕРИТЕ СТАВКУ",
            f"💰 Ставка: {bet:,} 💰\n\nВыберите тип ставки:",
            discord.Color(Config.EMBED_COLORS['info']),
        )

        view = DiceBetView(interaction.user.id, bet)
        await interaction.edit_original_response(embed=embed, view=view)

        await view.wait()
        if not view.selected_bet:
            await interaction.edit_original_response(
                embed=EmbedBuilder.create_error_embed("⏰ Время вышло", "Время выбора типа ставки истекло"),
                view=None,
            )
            return

        await self._process_dice_game(interaction, bet, view.selected_bet, view.bet_value)

    async def _process_dice_game(self, interaction: discord.Interaction, bet: int, bet_type: str, bet_value: str):
        dice_results = [random.randint(1, 6) for _ in range(2)]
        total = sum(dice_results)

        won = False
        multiplier = 1.0

        if bet_type == 'parity':
            is_even = total % 2 == 0
            won = (bet_value == 'чет' and is_even) or (bet_value == 'нечет' and not is_even)
            multiplier = 2.0

        elif bet_type == 'range':
            if total == 7:
                won = False
            else:
                won = (bet_value == 'high' and total > 7) or (bet_value == 'low' and total < 7)
            multiplier = 2.0

        elif bet_type == 'exact':
            won = total == int(bet_value)
            multiplier = 6.0

        payout = int(bet * multiplier) if won else 0

        embed = EmbedBuilder.create_base_embed(
            "🎲 КОСТИ",
            f"💰 Ставка: {bet:,} 💰\n🎯 {bet_type}: {bet_value}",
            discord.Color(Config.EMBED_COLORS['info']),
        )
        await interaction.edit_original_response(embed=embed, view=None)

        await AnimationManager.roll_dice(interaction, embed, dice_results)

        user = db.get_user(interaction.user.id)
        new_balance = Validator.calculate_new_balance(user['balance'], bet, won, multiplier)
        db.update_user_balance(interaction.user.id, new_balance)
        db.update_user_stats(interaction.user.id, 'dice', won, bet, payout)

        result_embed = GameEmbeds.create_dice_embed(bet, dice_results, bet_type, bet_value, won, payout)
        if won:
            await AnimationManager.win_celebration(result_embed, payout)
        else:
            await AnimationManager.loss_animation(result_embed, bet)

        await interaction.edit_original_response(embed=result_embed, view=None)

    async def _play_coin(self, interaction: discord.Interaction, bet: int):
        embed = EmbedBuilder.create_base_embed(
            "🪙 МОНЕТА - ВЫБЕРИТЕ СТОРОНУ",
            f"💰 Ставка: {bet:,} 💰\n\nВыберите сторону монеты:",
            discord.Color(Config.EMBED_COLORS['info']),
        )

        view = CoinChoiceView(interaction.user.id)
        await interaction.edit_original_response(embed=embed, view=view)

        await view.wait()
        if not view.choice:
            await interaction.edit_original_response(
                embed=EmbedBuilder.create_error_embed("⏰ Время вышло", "Время выбора стороны монеты истекло"),
                view=None,
            )
            return

        result = random.choice(["heads", "tails"])
        won = view.choice == result
        multiplier = 2.0
        payout = int(bet * multiplier) if won else 0

        embed = EmbedBuilder.create_base_embed(
            "🪙 МОНЕТА",
            f"💰 Ставка: {bet:,} 💰\n🎯 Выбор: {'Орёл' if view.choice == 'heads' else 'Решка'}",
            discord.Color(Config.EMBED_COLORS['info']),
        )
        await interaction.edit_original_response(embed=embed, view=None)

        await AnimationManager.flip_coin(interaction, embed, result)

        user = db.get_user(interaction.user.id)
        new_balance = Validator.calculate_new_balance(user['balance'], bet, won, multiplier)
        db.update_user_balance(interaction.user.id, new_balance)
        db.update_user_stats(interaction.user.id, 'coin', won, bet, payout)

        result_embed = GameEmbeds.create_coin_embed(bet, view.choice, result, won, payout)
        if won:
            await AnimationManager.win_celebration(result_embed, payout)
        else:
            await AnimationManager.loss_animation(result_embed, bet)

        await interaction.edit_original_response(embed=result_embed, view=None)

    def _draw_blackjack_card(self) -> dict:
        suit = random.choice(Config.CARD_SUITS)
        rank = random.choice(Config.CARD_RANKS)
        return {'suit': suit, 'rank': rank, 'value': BLACKJACK_CARD_VALUES[rank]}

    @staticmethod
    def _blackjack_total(cards: list[dict]) -> int:
        total = sum(c['value'] for c in cards)
        aces = sum(1 for c in cards if c['rank'] == 'A')
        while total > 21 and aces > 0:
            total -= 10
            aces -= 1
        return total

    async def _play_blackjack(self, interaction: discord.Interaction, bet: int):
        player_cards = [self._draw_blackjack_card(), self._draw_blackjack_card()]
        dealer_cards = [self._draw_blackjack_card(), self._draw_blackjack_card()]

        player_total = self._blackjack_total(player_cards)
        dealer_total = self._blackjack_total(dealer_cards)

        blackjack = player_total == 21 and len(player_cards) == 2
        dealer_blackjack = dealer_total == 21 and len(dealer_cards) == 2

        won = False
        push = False
        multiplier = 1.0

        if blackjack and dealer_blackjack:
            push = True
            won = True
            multiplier = 1.0
        elif blackjack:
            won = True
            multiplier = 2.5
        else:
            while dealer_total < 17:
                dealer_cards.append(self._draw_blackjack_card())
                dealer_total = self._blackjack_total(dealer_cards)

            if player_total > 21:
                won = False
            elif dealer_total > 21:
                won = True
                multiplier = 2.0
            elif player_total > dealer_total:
                won = True
                multiplier = 2.0
            elif player_total == dealer_total:
                push = True
                won = True
                multiplier = 1.0
            else:
                won = False

        payout = int(bet * multiplier) if won else 0

        user = db.get_user(interaction.user.id)
        new_balance = Validator.calculate_new_balance(user['balance'], bet, won, multiplier)
        db.update_user_balance(interaction.user.id, new_balance)
        db.update_user_stats(interaction.user.id, 'blackjack', won, bet, payout)

        # GameEmbeds ожидает список dict с ключами suit/rank
        cards_player_embed = [{'suit': c['suit'], 'rank': c['rank']} for c in player_cards]
        cards_dealer_embed = [{'suit': c['suit'], 'rank': c['rank']} for c in dealer_cards]

        result_embed = GameEmbeds.create_blackjack_embed(
            cards_player_embed,
            cards_dealer_embed,
            player_total,
            dealer_total,
            bet,
            won,
            blackjack=blackjack,
            push=push,
            win_amount=payout,
        )

        if won and not push:
            await AnimationManager.win_celebration(result_embed, payout)
        elif not won:
            await AnimationManager.loss_animation(result_embed, bet)

        await interaction.edit_original_response(embed=result_embed, view=None)

    async def _play_roulette(self, interaction: discord.Interaction, bet: int):
        embed = EmbedBuilder.create_base_embed(
            "♻️ РУЛЕТКА - ВЫБЕРИТЕ ЦВЕТ",
            f"💰 Ставка: {bet:,} 💰\n\nВыберите цвет:",
            discord.Color(Config.EMBED_COLORS['info']),
        )

        view = RouletteColorView(interaction.user.id)
        await interaction.edit_original_response(embed=embed, view=view)

        await view.wait()
        if not view.color:
            await interaction.edit_original_response(
                embed=EmbedBuilder.create_error_embed("⏰ Время вышло", "Время выбора ставки истекло"),
                view=None,
            )
            return

        winning_number = random.randint(0, 36)
        winning_color = Config.ROULETTE_COLORS.get(winning_number, 'green')

        spin_embed = EmbedBuilder.create_base_embed(
            "♻️ РУЛЕТКА",
            f"💰 Ставка: {bet:,} 💰\n🎯 Цвет: {view.color}",
            discord.Color(Config.EMBED_COLORS['info']),
        )
        await interaction.edit_original_response(embed=spin_embed, view=None)

        await AnimationManager.spin_roulette(interaction, spin_embed, winning_number)

        won = winning_color == view.color
        multiplier = 2.0
        payout = int(bet * multiplier) if won else 0

        user = db.get_user(interaction.user.id)
        new_balance = Validator.calculate_new_balance(user['balance'], bet, won, multiplier)
        db.update_user_balance(interaction.user.id, new_balance)
        db.update_user_stats(interaction.user.id, 'roulette', won, bet, payout)

        result_embed = GameEmbeds.create_roulette_embed(bet, 'color', view.color, winning_number, won, payout)
        if won:
            await AnimationManager.win_celebration(result_embed, payout)
        else:
            await AnimationManager.loss_animation(result_embed, bet)

        await interaction.edit_original_response(embed=result_embed, view=None)

    async def _play_hol(self, interaction: discord.Interaction, bet: int):
        current = self._draw_blackjack_card()  # используем ту же генерацию карт
        current_card = {'suit': current['suit'], 'rank': current['rank'], 'value': current['value']}

        embed = EmbedBuilder.create_base_embed(
            "⬆️⬇️ ВЫШЕ ИЛИ НИЖЕ",
            f"💰 Ставка: {bet:,} 💰\n\nТекущая карта: {current_card['suit']}{current_card['rank']}\n\nБудет ли следующая карта выше или ниже?",
            discord.Color(Config.EMBED_COLORS['info']),
        )

        view = HolChoiceView(interaction.user.id)
        await interaction.edit_original_response(embed=embed, view=view)

        await view.wait()
        if not view.choice:
            await interaction.edit_original_response(
                embed=EmbedBuilder.create_error_embed("⏰ Время вышло", "Время выбора истекло"),
                view=None,
            )
            return

        next_card_raw = self._draw_blackjack_card()
        next_card = {'suit': next_card_raw['suit'], 'rank': next_card_raw['rank'], 'value': next_card_raw['value']}

        is_higher = next_card['value'] > current_card['value']
        won = (view.choice == 'higher' and is_higher) or (view.choice == 'lower' and not is_higher)
        # при равенстве считаем проигрышем
        if next_card['value'] == current_card['value']:
            won = False

        multiplier = 2.0
        payout = int(bet * multiplier) if won else 0

        user = db.get_user(interaction.user.id)
        new_balance = Validator.calculate_new_balance(user['balance'], bet, won, multiplier)
        db.update_user_balance(interaction.user.id, new_balance)
        db.update_user_stats(interaction.user.id, 'hol', won, bet, payout)

        result_embed = GameEmbeds.create_hol_embed(
            bet,
            {'suit': current_card['suit'], 'rank': current_card['rank']},
            view.choice,
            {'suit': next_card['suit'], 'rank': next_card['rank']},
            won,
            multiplier=multiplier,
            series_continues=False,
            win_amount=payout,
        )

        if won:
            await AnimationManager.win_celebration(result_embed, payout)
        else:
            await AnimationManager.loss_animation(result_embed, bet)

        await interaction.edit_original_response(embed=result_embed, view=None)


class DiceBetView(discord.ui.View):
    """Интерактивный выбор типа ставки для костей"""

    def __init__(self, user_id: int, bet: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.bet = bet
        self.selected_bet: Optional[str] = None
        self.bet_value: Optional[str] = None

    async def on_timeout(self):
        self.stop()

    @discord.ui.button(label="Чет/Нечет", style=discord.ButtonStyle.primary, emoji="🔢")
    async def parity_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return

        embed = discord.Embed(
            title="🎲 КОСТИ - ЧЕТ/НЕЧЕТ",
            description=f"💰 Ставка: {self.bet:,} 💰\n\nВыберите четное или нечетное:",
            color=discord.Color(Config.EMBED_COLORS['info']),
        )
        view = ParityChoiceView(self.user_id)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

        await view.wait()
        if view.choice:
            self.selected_bet = 'parity'
            self.bet_value = view.choice
            await interaction.followup.send("Выбор принят.", ephemeral=True)
            self.stop()

    @discord.ui.button(label="Больше/Меньше 7", style=discord.ButtonStyle.secondary, emoji="📊")
    async def range_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return

        embed = discord.Embed(
            title="🎲 КОСТИ - БОЛЬШЕ/МЕНЬШЕ",
            description=f"💰 Ставка: {self.bet:,} 💰\n\nВыберите больше 7 или меньше 7:",
            color=discord.Color(Config.EMBED_COLORS['info']),
        )
        view = RangeChoiceView(self.user_id)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

        await view.wait()
        if view.choice:
            self.selected_bet = 'range'
            self.bet_value = view.choice
            await interaction.followup.send("Выбор принят.", ephemeral=True)
            self.stop()

    @discord.ui.button(label="Точное число", style=discord.ButtonStyle.success, emoji="🎯")
    async def exact_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return

        embed = discord.Embed(
            title="🎲 КОСТИ - ТОЧНОЕ ЧИСЛО",
            description=f"💰 Ставка: {self.bet:,} 💰\n\nВыберите число от 2 до 12:",
            color=discord.Color(Config.EMBED_COLORS['info']),
        )
        view = ExactChoiceView(self.user_id)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

        await view.wait()
        if view.choice:
            self.selected_bet = 'exact'
            self.bet_value = str(view.choice)
            await interaction.followup.send("Выбор принят.", ephemeral=True)
            self.stop()


class ParityChoiceView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.choice: Optional[str] = None

    @discord.ui.button(label="Четное", style=discord.ButtonStyle.primary, emoji="🔢")
    async def even_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'чет'
        await interaction.response.defer()
        self.stop()

    @discord.ui.button(label="Нечетное", style=discord.ButtonStyle.secondary, emoji="🔢")
    async def odd_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'нечет'
        await interaction.response.defer()
        self.stop()


class RangeChoiceView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.choice: Optional[str] = None

    @discord.ui.button(label="Больше 7", style=discord.ButtonStyle.primary, emoji="⬆️")
    async def high_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'high'
        await interaction.response.defer()
        self.stop()

    @discord.ui.button(label="Меньше 7", style=discord.ButtonStyle.secondary, emoji="⬇️")
    async def low_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'low'
        await interaction.response.defer()
        self.stop()


class ExactChoiceView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.choice: Optional[int] = None

        for num in range(2, 13):
            self.add_item(NumberButton(num))

    async def on_timeout(self):
        self.stop()


class NumberButton(discord.ui.Button):
    def __init__(self, number: int):
        super().__init__(label=str(number), style=discord.ButtonStyle.primary if number <= 10 else discord.ButtonStyle.secondary, emoji="🎯")
        self.number = number

    async def callback(self, interaction: discord.Interaction):
        view = self.view
        if not isinstance(view, ExactChoiceView):
            await interaction.response.defer()
            return

        if interaction.user.id != view.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return

        view.choice = self.number
        await interaction.response.defer()
        view.stop()


class CoinChoiceView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.choice: Optional[Literal['heads', 'tails']] = None

    async def on_timeout(self):
        self.stop()

    @discord.ui.button(label="Орёл", style=discord.ButtonStyle.primary, emoji="🦅")
    async def heads_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'heads'
        await interaction.response.defer()
        self.stop()

    @discord.ui.button(label="Решка", style=discord.ButtonStyle.secondary, emoji="🪙")
    async def tails_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'tails'
        await interaction.response.defer()
        self.stop()


class RouletteColorView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.color: Optional[Literal['red', 'black']] = None

    async def on_timeout(self):
        self.stop()

    @discord.ui.button(label="Красный", style=discord.ButtonStyle.danger, emoji="🔴")
    async def red_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.color = 'red'
        await interaction.response.defer()
        self.stop()

    @discord.ui.button(label="Чёрный", style=discord.ButtonStyle.secondary, emoji="⚫")
    async def black_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.color = 'black'
        await interaction.response.defer()
        self.stop()


class HolChoiceView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.choice: Optional[Literal['higher', 'lower']] = None

    async def on_timeout(self):
        self.stop()

    @discord.ui.button(label="Выше", style=discord.ButtonStyle.primary, emoji="⬆️")
    async def higher_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'higher'
        await interaction.response.defer()
        self.stop()

    @discord.ui.button(label="Ниже", style=discord.ButtonStyle.secondary, emoji="⬇️")
    async def lower_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        self.choice = 'lower'
        await interaction.response.defer()
        self.stop()


async def setup(bot: commands.Bot):
    await bot.add_cog(GameCog(bot))
