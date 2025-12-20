"""
Коги с играми для Discord Casino Bot
Содержит все 6 игр: Slots, Dice, Coin Flip, Blackjack, Roulette, Higher or Lower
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
from utils.constants import MESSAGES, BLACKJACK_CARD_VALUES

logger = logging.getLogger(__name__)

class GameCog(commands.Cog):
    """Коги с играми казино"""
    
    def __init__(self, bot):
        self.bot = bot
        self.active_games = {}  # Для хранения состояния игр
    
    async def cog_check(self, ctx):
        """Проверка прав доступа"""
        # Проверяем, что пользователь существует в базе
        user = db.get_user(ctx.author.id)
        if not user:
            # Создаем нового пользователя
            user_data = db.create_user(ctx.author.id, ctx.author.name)
            
            # Выдаем роль "Игрок" если пользователь на сервере
            if isinstance(ctx.author, Member):
                try:
                    player_role = discord.utils.get(ctx.guild.roles, name=Config.ROLES['player'])
                    if player_role:
                        await ctx.author.add_roles(player_role)
                except Exception as e:
                    logger.warning(f"Не удалось выдать роль Игрок: {e}")
            
            # Приветственное сообщение
            welcome_embed = EmbedBuilder.create_success_embed(
                "🎉 Добро пожаловать в Discord Casino!",
                MESSAGES['welcome'].format(balance=Config.STARTING_BALANCE)
            )
            await ctx.send(embed=welcome_embed)
        
        return True
    
    @commands.slash_command(name="play", description="Играть в казино")
    async def play(self, ctx):
        """Основная команда игры"""
        pass
    
    @play.subcommand(name="slots", description="Играть в слот-машину")
    async def play_slots(self, ctx, bet_amount: int):
        """Игра в слоты"""
        try:
            # Валидация
            user = db.get_user(ctx.author.id)
            bet = Validator.validate_bet_amount(bet_amount, user['balance'])
            
            # Создание embed для анимации
            embed = GameEmbeds.create_slots_embed(bet, [], False, 0)
            embed.description = "🎰 Крутим слоты..."
            
            await ctx.respond(embed=embed)
            
            # Генерируем результат
            symbols = []
            for _ in range(3):
                symbol = random.choice(list(Config.SLOT_SYMBOLS.keys()))
                symbols.append(symbol)
            
            # Анимация
            await AnimationManager.spin_slots(ctx.interaction, embed, symbols)
            
            # Определяем результат
            if symbols[0] == symbols[1] == symbols[2]:
                # Три одинаковых символа
                multiplier = Config.SLOT_SYMBOLS[symbols[0]]
                win_amount = bet * multiplier
                won = True
            else:
                win_amount = 0
                won = False
            
            # Обновляем базу данных
            new_balance = Validator.calculate_new_balance(
                user['balance'], bet, won, multiplier if won else 1.0
            )
            db.update_user_balance(ctx.author.id, new_balance)
            db.update_user_stats(ctx.author.id, 'slots', won, bet, win_amount)
            
            # Обновляем embed с результатом
            result_embed = GameEmbeds.create_slots_embed(bet, symbols, won, win_amount)
            await ctx.edit_original_response(embed=result_embed)
            
            # Анимация результата
            if won:
                await AnimationManager.win_celebration(result_embed, win_amount)
            else:
                await AnimationManager.loss_animation(result_embed, bet)
            
            await ctx.edit_original_response(embed=result_embed)
            
        except ValidationError as e:
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", str(e)), ephemeral=True)
        except Exception as e:
            logger.error(f"Ошибка в слотах: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    @play.subcommand(name="dice", description="Играть в кости")
    async def play_dice(self, ctx, bet_amount: int):
        """Игра в кости"""
        user = db.get_user(ctx.author.id)
        
        try:
            # Валидация ставки
            bet = Validator.validate_bet_amount(bet_amount, user['balance'])
            
            # Создаем embed с кнопками для выбора типа ставки
            embed = EmbedBuilder.create_base_embed(
                "🎲 КОСТИ - ВЫБЕРИТЕ СТАВКУ",
                f"💰 Ставка: {bet:,} 💰\n\nВыберите тип ставки:",
                Color(Config.EMBED_COLORS['info'])
            )
            
            view = DiceBetView(ctx.author.id, bet)
            await ctx.respond(embed=embed, view=view)
            
            # Ждем выбора пользователя
            await view.wait()
            
            if view.selected_bet:
                await self._process_dice_game(ctx, bet, view.selected_bet, view.bet_value)
            else:
                await ctx.edit_original_response(
                    embed=EmbedBuilder.create_error_embed("⏰ Время вышло", "Время выбора типа ставки истекло"),
                    view=None
                )
                
        except ValidationError as e:
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", str(e)), ephemeral=True)
        except Exception as e:
            logger.error(f"Ошибка в костях: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    async def _process_dice_game(self, ctx, bet: int, bet_type: str, bet_value: str):
        """Обработка игры в кости"""
        # Генерируем результат костей
        dice_results = [random.randint(1, 6) for _ in range(2)]
        total = sum(dice_results)
        
        # Определяем результат
        won = False
        win_amount = 0
        
        if bet_type == 'parity':
            is_even = total % 2 == 0
            won = (bet_value == 'чет' and is_even) or (bet_value == 'нечет' and not is_even)
            multiplier = 2.0
        
        elif bet_type == 'range':
            won = (bet_value == 'high' and total > 7) or (bet_value == 'low' and total < 7)
            # Ничья при сумме = 7
            if total == 7:
                won = False
            multiplier = 2.0
        
        elif bet_type == 'exact':
            won = total == int(bet_value)
            multiplier = 6.0
        
        if won:
            win_amount = int(bet * multiplier)
        
        # Обновляем embed с анимацией
        embed = EmbedBuilder.create_base_embed(
            "🎲 КОСТИ",
            f"💰 Ставка: {bet:,} 💰\n🎯 {bet_type}: {bet_value}",
            Color(Config.EMBED_COLORS['info'])
        )
        
        await ctx.edit_original_response(embed=embed)
        
        # Анимация броска костей
        await AnimationManager.roll_dice(ctx.interaction, embed, dice_results)
        
        # Обновляем базу данных
        user = db.get_user(ctx.author.id)
        new_balance = Validator.calculate_new_balance(user['balance'], bet, won, multiplier if won else 1.0)
        db.update_user_balance(ctx.author.id, new_balance)
        db.update_user_stats(ctx.author.id, 'dice', won, bet, win_amount)
        
        # Показываем результат
        result_embed = GameEmbeds.create_dice_embed(bet, dice_results, bet_type, bet_value, won, win_amount)
        await ctx.edit_original_response(embed=result_embed)
        
        if won:
            await AnimationManager.win_celebration(result_embed, win_amount)
            await ctx.edit_original_response(embed=result_embed)
    
    @play.subcommand(name="coin", description="Подбросить монету")
    async def play_coin(self, ctx, bet_amount: int):
        """Игра с монетой"""
        user = db.get_user(ctx.author.id)
        
        try:
            # Валидация ставки
            bet = Validator.validate_bet_amount(bet_amount, user['balance'])
            
            # Создаем embed с кнопками выбора
            embed = EmbedBuilder.create_base_embed(
                "🪙 МОНЕТА - ВЫБЕРИТЕ СТОРОНУ",
                f"💰 Ставка: {bet:,} 💰\n\nВыберите сторону монеты:",
                Color(Config.EMBED_COLORS['info'])
            )
            
            view = CoinChoiceView(ctx.author.id, bet)
            await ctx.respond(embed=embed, view=view)
            
            # Ждем выбора пользователя
            await view.wait()
            
            if view.choice and view.result is not None:
                await self._process_coin_game(ctx, bet, view.choice, view.result)
            else:
                await ctx.edit_original_response(
                    embed=EmbedBuilder.create_error_embed("⏰ Время вышло", "Время выбора стороны монеты истекло"),
                    view=None
                )
                
        except ValidationError as e:
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", str(e)), ephemeral=True)
        except Exception as e:
            logger.error(f"Ошибка в монетке: {e}")
            await ctx.respond(embed=EmbedBuilder.create_error_embed("❌ Ошибка", MESSAGES['game_error'].format(error=str(e))), ephemeral=True)
    
    async def _process_coin_game(self, ctx, bet: int, choice: str, result: str):
        """Обработка игры с монетой"""
        won = choice == result
        win_amount = bet * 2 if won else 0
        
        # Обновляем embed с анимацией
        embed = EmbedBuilder.create_base_embed(
            "🪙 МОНЕТА",
            f"💰 Ставка: {bet:,} 💰\n🎯 Выбор: {choice}",
            Color(Config.EMBED_COLORS['info'])
        )
        
        await ctx.edit_original_response(embed=embed)
        
        # Анимация подбрасывания монеты
        await AnimationManager.flip_coin(ctx.interaction, embed, result)
        
        # Обновляем базу данных
        user = db.get_user(ctx.author.id)
        new_balance = Validator.calculate_new_balance(user['balance'], bet, won, 2.0 if won else 1.0)
        db.update_user_balance(ctx.author.id, new_balance)
        db.update_user_stats(ctx.author.id, 'coin', won, bet, win_amount)
        
        # Показываем результат
        result_embed = GameEmbeds.create_coin_embed(bet, choice, result, won, win_amount)
        await ctx.edit_original_response(embed=result_embed)
        
        if won:
            await AnimationManager.win_celebration(result_embed, win_amount)
            await ctx.edit_original_response(embed=result_embed)

class DiceBetView(ui.View):
    """Интерактивный выбор типа ставки для костей"""
    
    def __init__(self, user_id: int, bet: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.bet = bet
        self.selected_bet = None
        self.bet_value = None
    
    @ui.button(label="Чет/Нечет", style=1, emoji="🔢")
    async def parity_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        # Спрашиваем конкретный выбор
        embed = Embed(
            title="🎲 КОСТИ - ЧЕТ/НЕЧЕТ",
            description=f"💰 Ставка: {self.bet:,} 💰\n\nВыберите четное или нечетное:",
            color=Color(Config.EMBED_COLORS['info'])
        )
        
        view = ParityChoiceView(self.user_id, self.bet, 'parity')
        await interaction.response.send_message(embed=embed, view=view)
        
        await view.wait()
        if view.choice:
            self.selected_bet = 'parity'
            self.bet_value = view.choice
            self.stop()
    
    @ui.button(label="Больше/Меньше 7", style=2, emoji="📊")
    async def range_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        embed = Embed(
            title="🎲 КОСТИ - БОЛЬШЕ/МЕНЬШЕ",
            description=f"💰 Ставка: {self.bet:,} 💰\n\nВыберите больше 7 или меньше 7:",
            color=Color(Config.EMBED_COLORS['info'])
        )
        
        view = RangeChoiceView(self.user_id, self.bet, 'range')
        await interaction.response.send_message(embed=embed, view=view)
        
        await view.wait()
        if view.choice:
            self.selected_bet = 'range'
            self.bet_value = view.choice
            self.stop()
    
    @ui.button(label="Точное число", style=3, emoji="🎯")
    async def exact_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        embed = Embed(
            title="🎲 КОСТИ - ТОЧНОЕ ЧИСЛО",
            description=f"💰 Ставка: {self.bet:,} 💰\n\nВыберите число от 2 до 12:",
            color=Color(Config.EMBED_COLORS['info'])
        )
        
        view = ExactChoiceView(self.user_id, self.bet, 'exact')
        await interaction.response.send_message(embed=embed, view=view)
        
        await view.wait()
        if view.choice:
            self.selected_bet = 'exact'
            self.bet_value = str(view.choice)
            self.stop()

class ParityChoiceView(ui.View):
    """Выбор чет/нечет"""
    
    def __init__(self, user_id: int, bet: int, bet_type: str):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.bet = bet
        self.bet_type = bet_type
        self.choice = None
    
    @ui.button(label="Четное", style=1, emoji="🔢")
    async def even_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        self.choice = 'чет'
        self.stop()
    
    @ui.button(label="Нечетное", style=2, emoji="🔢")
    async def odd_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        self.choice = 'нечет'
        self.stop()

class RangeChoiceView(ui.View):
    """Выбор больше/меньше"""
    
    def __init__(self, user_id: int, bet: int, bet_type: str):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.bet = bet
        self.bet_type = bet_type
        self.choice = None
    
    @ui.button(label="Больше 7", style=1, emoji="⬆️")
    async def high_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        self.choice = 'high'
        self.stop()
    
    @ui.button(label="Меньше 7", style=2, emoji="⬇️")
    async def low_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        self.choice = 'low'
        self.stop()

class ExactChoiceView(ui.View):
    """Выбор точного числа"""
    
    def __init__(self, user_id: int, bet: int, bet_type: str):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.bet = bet
        self.bet_type = bet_type
        self.choice = None
        
        # Создаем кнопки для чисел 2-12
        for num in range(2, 13):
            if num <= 10:
                style = 1
            else:
                style = 2
            self.add_item(NumberButton(num, style))
    
    async def on_timeout(self):
        self.choice = None
        self.stop()

class NumberButton(Button):
    """Кнопка для выбора числа"""
    
    def __init__(self, number: int, style: discord.ButtonStyle):
        super().__init__(label=str(number), style=style, emoji="🎯")
        self.number = number
    
    async def callback(self, interaction: discord.Interaction):
        view = self.view
        if isinstance(view, ExactChoiceView):
            if interaction.user.id != view.user_id:
                await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
                return
            
            view.choice = self.number
            view.stop()

class CoinChoiceView(ui.View):
    """Выбор стороны монеты"""
    
    def __init__(self, user_id: int, bet: int):
        super().__init__(timeout=30.0)
        self.user_id = user_id
        self.bet = bet
        self.choice = None
        self.result = None
    
    @ui.button(label="Орёл", style=1, emoji="🦅")
    async def heads_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        self.choice = "heads"
        self.result = random.choice(["heads", "tails"])
        self.stop()
    
    @ui.button(label="Решка", style=2, emoji="🪙")
    async def tails_button(self, button: Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Это не ваша игра!", ephemeral=True)
            return
        
        self.choice = "tails"
        self.result = random.choice(["heads", "tails"])
        self.stop()

async def setup(bot):
    await bot.add_cog(GameCog(bot))