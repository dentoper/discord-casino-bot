"""
Анимации для Discord Casino Bot
"""
import asyncio
import random
from typing import List, Dict, Any
from discord import Embed, Color
from discord.ui import Button, View
from utils.constants import ANIMATION_FRAMES, LOADING_FRAMES, SUCCESS_EMOJIS, ERROR_EMOJIS
from config import Config

class AnimationManager:
    """Менеджер анимаций для игр"""
    
    @staticmethod
    async def spin_slots(interaction, embed: Embed, symbol_sequence: List[str], duration: float = 0.7):
        """Анимация вращения слотов"""
        frames = 10
        
        for frame in range(frames):
            # Генерируем случайные символы для анимации
            current_symbols = []
            for _ in range(3):
                symbol = random.choice(list(Config.SLOT_SYMBOLS.keys()))
                current_symbols.append(symbol)
            
            # Обновляем embed с текущими символами
            symbols_text = " | ".join(current_symbols)
            embed.description = f"🎰 КРУТИМ СЛОТЫ...\n\n{symbol_text}"
            
            await interaction.edit_original_response(embed=embed)
            await asyncio.sleep(duration)
        
        # Финальный результат
        final_text = " | ".join(symbol_sequence)
        embed.description = f"🎰 РЕЗУЛЬТАТ:\n\n{final_text}"
        await interaction.edit_original_response(embed=embed)
    
    @staticmethod
    async def flip_coin(interaction, embed: Embed, result: str, duration: float = 0.5):
        """Анимация подбрасывания монеты"""
        frames = 5
        coin_emojis = ["🪙", "🪙", "🪙", "🪙", "🪙"]
        
        for frame in range(frames):
            embed.description = f"🪙 ПОДБРАСЫВАЕМ МОНЕТУ...\n\n{coin_emojis[frame % len(coin_emojis)]}"
            await interaction.edit_original_response(embed=embed)
            await asyncio.sleep(duration)
        
        # Показываем результат
        result_text = "Орёл 🦅" if result == "heads" else "Решка 🪙"
        embed.description = f"🪙 РЕЗУЛЬТАТ:\n\n{result_text}"
        await interaction.edit_original_response(embed=embed)
    
    @staticmethod
    async def roll_dice(interaction, embed: Embed, results: List[int], duration: float = 0.4):
        """Анимация броска костей"""
        frames = 7
        
        for frame in range(frames):
            # Показываем случайные числа во время анимации
            dice_show = []
            for _ in range(len(results)):
                num = random.randint(1, 6)
                dice_show.append(f"🎲 {num}")
            
            dice_text = " + ".join(dice_show) if len(results) > 1 else f"🎲 {dice_show[0]}"
            embed.description = f"🎲 БРОСАЕМ КОСТИ...\n\n{dice_text}"
            
            await interaction.edit_original_response(embed=embed)
            await asyncio.sleep(duration)
        
        # Показываем финальный результат
        final_dice = []
        for result in results:
            final_dice.append(f"🎲 {result}")
        
        final_text = " + ".join(final_dice) if len(results) > 1 else f"🎲 {final_dice[0]}"
        embed.description = f"🎲 РЕЗУЛЬТАТ:\n\n{final_text}"
        await interaction.edit_original_response(embed=embed)
    
    @staticmethod
    async def spin_roulette(interaction, embed: Embed, winning_number: int, duration: float = 0.6):
        """Анимация вращения рулетки"""
        frames = 10
        
        for frame in range(frames):
            # Показываем случайные числа во время вращения
            current_num = random.randint(0, 36)
            color = Config.ROULETTE_COLORS.get(current_num, 'green')
            color_emoji = "🔴" if color == 'red' else "⚫" if color == 'black' else "🟢"
            
            embed.description = f"♻️ КРУТИМ РУЛЕТКУ...\n\n{color_emoji} {current_num}"
            
            await interaction.edit_original_response(embed=embed)
            await asyncio.sleep(duration)
        
        # Показываем финальный результат
        final_color = Config.ROULETTE_COLORS.get(winning_number, 'green')
        color_emoji = "🔴" if final_color == 'red' else "⚫" if final_color == 'black' else "🟢"
        embed.description = f"♻️ ВЫПАЛО:\n\n{color_emoji} {winning_number}"
        await interaction.edit_original_response(embed=embed)
    
    @staticmethod
    async def loading_animation(interaction, embed: Embed, message: str, duration: float = 0.3):
        """Общая анимация загрузки с точками"""
        frames = 10
        
        for frame in range(frames):
            dots = "." * ((frame % 4) + 1)
            embed.description = f"{message}{dots}"
            
            await interaction.edit_original_response(embed=embed)
            await asyncio.sleep(duration)
    
    @staticmethod
    async def countdown_timer(interaction, embed: Embed, seconds: int):
        """Анимация обратного отсчета"""
        for remaining in range(seconds, 0, -1):
            embed.description = f"⏰ Время истекает через: {remaining} секунд"
            await interaction.edit_original_response(embed=embed)
            await asyncio.sleep(1)
    
    @staticmethod
    async def win_celebration(embed: Embed, win_amount: int):
        """Анимация празднования выигрыша"""
        # Изменяем цвет на зеленый
        embed.color = Color.green()
        
        # Добавляем случайный эмодзи успеха
        success_emoji = random.choice(SUCCESS_EMOJIS)
        title = f"{success_emoji} ПОБЕДА!"
        
        # Обновляем embed с анимацией
        if hasattr(embed, 'title') and embed.title:
            embed.title = f"{embed.title} {success_emoji}"
    
    @staticmethod
    async def loss_animation(embed: Embed, loss_amount: int):
        """Анимация проигрыша"""
        # Изменяем цвет на красный
        embed.color = Color.red()
        
        # Добавляем случайный эмодзи ошибки
        error_emoji = random.choice(ERROR_EMOJIS)
        
        # Обновляем embed с анимацией
        if hasattr(embed, 'title') and embed.title:
            embed.title = f"{embed.title} {error_emoji}"
    
    @staticmethod
    async def card_flip_animation(interaction, embed: Embed, card_info: Dict[str, Any], duration: float = 0.5):
        """Анимация переворота карты"""
        frames = 3
        
        for frame in range(frames):
            embed.description = f"🃏 ПЕРЕВОРАЧИВАЕМ КАРТУ...\n\n🂠"
            await interaction.edit_original_response(embed=embed)
            await asyncio.sleep(duration)
        
        # Показываем карту
        suit_emoji = card_info.get('suit', '🂠')
        rank = card_info.get('rank', '?')
        embed.description = f"🃏 КАРТА:\n\n{suit_emoji} {rank}"

class ButtonAnimation:
    """Класс для анимированных кнопок"""
    
    @staticmethod
    def create_game_buttons(game_type: str) -> Dict[str, Button]:
        """Создание кнопок для игры"""
        buttons = {}
        
        if game_type == "coin":
            buttons['heads'] = Button(label="Орёл", style=1, emoji="🦅")
            buttons['tails'] = Button(label="Решка", style=1, emoji="🪙")
        
        elif game_type == "dice":
            buttons['parity'] = Button(label="Чет/Нечет", style=2, emoji="🔢")
            buttons['range'] = Button(label="Бол/Мен 3.5", style=2, emoji="📊")
            buttons['exact'] = Button(label="Точное число", style=2, emoji="🎯")
        
        elif game_type == "blackjack":
            buttons['hit'] = Button(label="Ещё", style=1, emoji="➕")
            buttons['stand'] = Button(label="Хватит", style=2, emoji="✋")
            buttons['double'] = Button(label="Удвоить", style=3, emoji="💰")
        
        elif game_type == "roulette":
            buttons['number'] = Button(label="Номер", style=1, emoji="🎯")
            buttons['color'] = Button(label="Цвет", style=2, emoji="🔴")
            buttons['parity'] = Button(label="Чет/Нечет", style=2, emoji="⚫")
            buttons['range'] = Button(label="1-18/19-36", style=2, emoji="📊")
        
        elif game_type == "hol":
            buttons['higher'] = Button(label="Выше", style=1, emoji="⬆️")
            buttons['lower'] = Button(label="Ниже", style=2, emoji="⬇️")
        
        return buttons
    
    @staticmethod
    def create_action_buttons() -> Dict[str, Button]:
        """Создание кнопок действий"""
        return {
            'play_again': Button(label="Играть снова", style=1, emoji="🔄"),
            'main_menu': Button(label="Главное меню", style=2, emoji="🏠"),
            'back': Button(label="Назад", style=2, emoji="↩️")
        }

class ProgressBarAnimation:
    """Класс для анимации прогресс-баров"""
    
    @staticmethod
    def create_progress_bar(current: int, maximum: int, length: int = 20) -> str:
        """Создание ASCII прогресс-бара"""
        if maximum == 0:
            return "[" + "░" * length + "]"
        
        filled = int((current / maximum) * length)
        bar = "█" * filled + "░" * (length - filled)
        percentage = int((current / maximum) * 100)
        
        return f"[{bar}] {percentage}%"
    
    @staticmethod
    def create_xp_progress(current_xp: int, next_level_xp: int) -> str:
        """Создание прогресс-бара для XP"""
        return ProgressBarAnimation.create_progress_bar(current_xp, next_level_xp)
    
    @staticmethod
    async def animate_xp_gain(interaction, embed: Embed, old_xp: int, new_xp: int, next_level_xp: int):
        """Анимация получения XP"""
        steps = 10
        xp_per_step = (new_xp - old_xp) // steps
        
        for step in range(steps + 1):
            current_xp = old_xp + (xp_per_step * step)
            progress = ProgressBarAnimation.create_xp_progress(current_xp, next_level_xp)
            
            # Обновляем embed
            for field in embed.fields:
                if "Опыт" in field.name or "XP" in field.name:
                    field.value = f"{progress}\n{current_xp}/{next_level_xp} XP"
                    break
            
            await interaction.edit_original_response(embed=embed)
            await asyncio.sleep(0.2)

class EmoteAnimation:
    """Класс для анимации эмодзи и эмоций"""
    
    @staticmethod
    def get_loading_emote(frame: int) -> str:
        """Получение эмодзи загрузки для текущего кадра"""
        return LOADING_FRAMES[frame % len(LOADING_FRAMES)]
    
    @staticmethod
    def get_slots_symbol_for_frame(frame: int) -> str:
        """Получение случайного символа слота для кадра анимации"""
        symbols = list(Config.SLOT_SYMBOLS.keys())
        return random.choice(symbols)
    
    @staticmethod
    def get_dice_face_for_frame(frame: int) -> int:
        """Получение случайной грани кости для кадра анимации"""
        return random.randint(1, 6)
    
    @staticmethod
    def get_roulette_number_for_frame(frame: int) -> int:
        """Получение случайного номера рулетки для кадра анимации"""
        return random.randint(0, 36)
    
    @staticmethod
    async def pulse_embed_color(embed: Embed, original_color: Color, target_color: Color, duration: float = 0.5):
        """Анимация пульсации цвета embed"""
        # Создаем промежуточные цвета
        steps = 5
        for step in range(steps + 1):
            # Интерполяция цвета
            ratio = step / steps
            r = int(original_color.r + (target_color.r - original_color.r) * ratio)
            g = int(original_color.g + (target_color.g - original_color.g) * ratio)
            b = int(original_color.b + (target_color.b - original_color.b) * ratio)
            
            embed.color = Color.from_rgb(r, g, b)
            await asyncio.sleep(duration / (steps + 1))