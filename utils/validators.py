"""
Валидация данных для Discord Casino Bot
"""
import re
from typing import Union, Optional
from discord import User, Member
from discord.ext.commands import CommandError
from config import Config
from utils.constants import VALIDATION_ERRORS

class ValidationError(CommandError):
    """Пользовательская ошибка валидации"""
    pass

class Validator:
    """Класс для валидации данных"""
    
    @staticmethod
    def validate_bet_amount(amount: Union[int, str], user_balance: int) -> int:
        """Валидация суммы ставки"""
        try:
            bet = int(amount)
        except (ValueError, TypeError):
            raise ValidationError(VALIDATION_ERRORS['invalid_amount'])
        
        if bet <= 0:
            raise ValidationError(VALIDATION_ERRORS['invalid_amount'])
        
        if bet < Config.MINIMUM_BET:
            raise ValidationError(VALIDATION_ERRORS['minimum_bet'])
        
        if bet > user_balance:
            raise ValidationError(VALIDATION_ERRORS['not_enough_balance'])
        
        # Проверка лимитов по уровню
        if bet > Config.LEVEL_LIMITS.get(1, 1000):
            level_limit = Config.LEVEL_LIMITS.get(1, 1000)
            raise ValidationError(f"Максимальная ставка для вашего уровня: {level_limit} 💰")
        
        return bet
    
    @staticmethod
    def validate_user(user: Union[User, Member]) -> bool:
        """Валидация пользователя"""
        return user is not None
    
    @staticmethod
    def validate_role(role_name: str) -> bool:
        """Валидация имени роли"""
        valid_roles = ['player', 'helper', 'admin']
        return role_name.lower() in valid_roles
    
    @staticmethod
    def validate_game_type(game_type: str) -> bool:
        """Валидация типа игры"""
        return game_type.lower() in Config.GAME_TYPES
    
    @staticmethod
    def validate_dice_bet_type(bet_type: str) -> bool:
        """Валидация типа ставки для костей"""
        valid_types = ['parity', 'range', 'exact']
        return bet_type.lower() in valid_types
    
    @staticmethod
    def validate_dice_number(number: Union[int, str]) -> int:
        """Валидация числа для костей"""
        try:
            num = int(number)
            if 1 <= num <= 6:
                return num
            raise ValidationError(VALIDATION_ERRORS['invalid_number'])
        except (ValueError, TypeError):
            raise ValidationError(VALIDATION_ERRORS['invalid_number'])
    
    @staticmethod
    def validate_coin_choice(choice: str) -> str:
        """Валидация выбора монеты"""
        choice_lower = choice.lower().strip()
        if choice_lower in ['орел', 'heads', 'h']:
            return 'heads'
        elif choice_lower in ['решка', 'tails', 't']:
            return 'tails'
        else:
            raise ValidationError(VALIDATION_ERRORS['invalid_coin_choice'])
    
    @staticmethod
    def validate_roulette_bet(bet_type: str, bet_value: Union[str, int]) -> tuple:
        """Валидация ставки для рулетки"""
        bet_type_lower = bet_type.lower()
        
        if bet_type_lower == 'number':
            try:
                number = int(bet_value)
                if 0 <= number <= 36:
                    return ('number', number)
                raise ValidationError("Номер должен быть от 0 до 36")
            except (ValueError, TypeError):
                raise ValidationError(VALIDATION_ERRORS['invalid_roulette_bet'])
        
        elif bet_type_lower == 'color':
            color_lower = bet_value.lower().strip()
            if color_lower in ['красный', 'red', 'r']:
                return ('color', 'red')
            elif color_lower in ['черный', 'black', 'b']:
                return ('color', 'black')
            else:
                raise ValidationError("Выберите красный или черный цвет")
        
        elif bet_type_lower == 'parity':
            parity_lower = bet_value.lower().strip()
            if parity_lower in ['четное', 'even', 'e']:
                return ('parity', 'even')
            elif parity_lower in ['нечетное', 'odd', 'o']:
                return ('parity', 'odd')
            else:
                raise ValidationError("Выберите четное или нечетное")
        
        elif bet_type_lower == 'range':
            range_lower = bet_value.lower().strip()
            if range_lower in ['1-18', 'low', 'l']:
                return ('range', 'low')
            elif range_lower in ['19-36', 'high', 'h']:
                return ('range', 'high')
            else:
                raise ValidationError("Выберите 1-18 или 19-36")
        
        else:
            raise ValidationError(VALIDATION_ERRORS['invalid_bet_type'])
    
    @staticmethod
    def validate_hol_choice(choice: str) -> str:
        """Валидация выбора для Higher or Lower"""
        choice_lower = choice.lower().strip()
        if choice_lower in ['выше', 'higher', 'up', 'h', '↑']:
            return 'higher'
        elif choice_lower in ['ниже', 'lower', 'down', 'l', '↓']:
            return 'lower'
        else:
            raise ValidationError("Выберите выше или ниже")
    
    @staticmethod
    def check_cooldown(last_command_time: Optional[float]) -> bool:
        """Проверка кулдауна команды"""
        if last_command_time is None:
            return True
        
        import time
        current_time = time.time()
        time_diff = current_time - last_command_time
        
        return time_diff >= Config.COMMAND_COOLDOWN
    
    @staticmethod
    def sanitize_username(username: str) -> str:
        """Очистка имени пользователя"""
        # Удаляем упоминания и специальные символы
        sanitized = re.sub(r'[<@!#>]', '', username)
        return sanitized.strip()
    
    @staticmethod
    def format_time_remaining(seconds: int) -> str:
        """Форматирование оставшегося времени"""
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        
        if hours > 0:
            return f"{hours}ч {minutes}м {secs}с"
        elif minutes > 0:
            return f"{minutes}м {secs}с"
        else:
            return f"{secs}с"
    
    @staticmethod
    def validate_bet_limit(bet_amount: int, user_level: int) -> bool:
        """Проверка лимитов ставки по уровню"""
        level_limit = Config.LEVEL_LIMITS.get(user_level, 1000)
        return bet_amount <= level_limit
    
    @staticmethod
    def calculate_new_balance(current_balance: int, bet_amount: int, won: bool, win_multiplier: float = 1.0) -> int:
        """Расчет нового баланса после игры

        win_multiplier трактуется как выплата относительно ставки (payout = bet_amount * win_multiplier).
        """
        if won:
            payout = int(bet_amount * win_multiplier)
            return current_balance - bet_amount + payout
        return current_balance - bet_amount

class RoleChecker:
    """Класс для проверки ролей пользователей"""
    
    @staticmethod
    def has_admin_role(member) -> bool:
        """Проверка наличия роли администратора по ID"""
        if not member:
            return False
        
        # Проверяем по ID роли, если он настроен
        if Config.ADMIN_ROLE_ID > 0:
            admin_role = member.guild.get_role(Config.ADMIN_ROLE_ID)
            if admin_role and admin_role in member.roles:
                return True
        
        # Фолбэк на проверку по имени, если ID не настроен
        admin_role_name = Config.ROLES['admin']
        return any(role.name == admin_role_name for role in member.roles)
    
    @staticmethod
    def has_helper_role(member) -> bool:
        """Проверка наличия роли помощника по ID"""
        if not member:
            return False
        
        # Проверяем по ID роли, если он настроен
        if Config.HELPER_ROLE_ID > 0:
            helper_role = member.guild.get_role(Config.HELPER_ROLE_ID)
            if helper_role and helper_role in member.roles:
                return True
        
        # Фолбэк на проверку по имени, если ID не настроен
        helper_role_name = Config.ROLES['helper']
        return any(role.name == helper_role_name for role in member.roles)
    
    @staticmethod
    def has_player_role(member) -> bool:
        """Проверка наличия роли игрока по ID"""
        if not member:
            return False
        
        # Проверяем по ID роли, если он настроен
        if Config.PLAYER_ROLE_ID > 0:
            player_role = member.guild.get_role(Config.PLAYER_ROLE_ID)
            if player_role and player_role in member.roles:
                return True
        
        # Фолбэк на проверку по имени, если ID не настроен
        player_role_name = Config.ROLES['player']
        return any(role.name == player_role_name for role in member.roles)
    
    @staticmethod
    def get_user_role_level(member) -> int:
        """Получение уровня роли пользователя (0-3)"""
        if RoleChecker.has_admin_role(member):
            return 3
        elif RoleChecker.has_helper_role(member):
            return 2
        elif RoleChecker.has_player_role(member):
            return 1
        else:
            return 0
    
    @staticmethod
    def can_access_admin_commands(member) -> bool:
        """Проверка доступа к админ-командам"""
        return RoleChecker.has_admin_role(member)
    
    @staticmethod
    def can_access_helper_commands(member) -> bool:
        """Проверка доступа к командам помощника"""
        return RoleChecker.has_admin_role(member) or RoleChecker.has_helper_role(member)