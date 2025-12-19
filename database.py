"""
JSON-based database для Discord Casino Bot
Хранит всю статистику в JSON файле stats.json
"""
import json
import logging
import os
from datetime import datetime
from typing import Optional, List, Dict, Any
from config import Config
import threading

logger = logging.getLogger(__name__)

class Database:
    """Класс для работы с JSON базой данных"""
    
    def __init__(self, db_path: str = 'stats.json'):
        self.db_path = db_path
        self._lock = threading.Lock()
        self.init_database()
    
    def init_database(self):
        """Инициализация или загрузка базы данных из JSON файла"""
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, 'r', encoding='utf-8') as f:
                    self.data = json.load(f)
                logger.info(f"База данных загружена из {self.db_path}")
            except Exception as e:
                logger.error(f"Ошибка при загрузке базы данных: {e}")
                self.data = self._create_empty_database()
                self.save()
        else:
            self.data = self._create_empty_database()
            self.save()
            logger.info(f"Создана новая база данных: {self.db_path}")
    
    def _create_empty_database(self) -> Dict[str, Any]:
        """Создание пустой структуры базы данных"""
        return {
            'users': {},
            'game_results': [],
            'leaderboard_cache': {
                'global': [],
                'slots': [],
                'dice': [],
                'coin': [],
                'blackjack': [],
                'roulette': [],
                'hol': []
            }
        }
    
    def save(self):
        """Сохранение базы данных в JSON файл"""
        with self._lock:
            try:
                with open(self.db_path, 'w', encoding='utf-8') as f:
                    json.dump(self.data, f, indent=2, ensure_ascii=False)
            except Exception as e:
                logger.error(f"Ошибка при сохранении базы данных: {e}")
    
    def load(self):
        """Загрузка базы данных из JSON файла"""
        try:
            with open(self.db_path, 'r', encoding='utf-8') as f:
                self.data = json.load(f)
        except Exception as e:
            logger.error(f"Ошибка при загрузке базы данных: {e}")
            self.data = self._create_empty_database()
    
    def get_user(self, discord_id: int) -> Optional[Dict[str, Any]]:
        """Получение пользователя по Discord ID"""
        user_data = self.data['users'].get(str(discord_id))
        if user_data:
            return user_data
        return None
    
    def create_user(self, discord_id: int, username: str) -> Dict[str, Any]:
        """Создание нового пользователя"""
        discord_id_str = str(discord_id)
        
        if discord_id_str in self.data['users']:
            return self.data['users'][discord_id_str]
        
        user = {
            'discord_id': discord_id,
            'username': username,
            'balance': Config.STARTING_BALANCE,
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
        
        self.data['users'][discord_id_str] = user
        self.save()
        return user
    
    def update_user_balance(self, discord_id: int, new_balance: int):
        """Обновление баланса пользователя"""
        discord_id_str = str(discord_id)
        if discord_id_str in self.data['users']:
            self.data['users'][discord_id_str]['balance'] = new_balance
            self.save()
    
    def add_to_user_balance(self, discord_id: int, amount: int) -> Optional[int]:
        """Добавление суммы к балансу пользователя"""
        user = self.get_user(discord_id)
        if user:
            new_balance = user['balance'] + amount
            self.update_user_balance(discord_id, new_balance)
            return new_balance
        return None
    
    def update_user_stats(self, discord_id: int, game_type: str, won: bool, bet_amount: int, result_amount: int):
        """Обновление статистики пользователя после игры"""
        user = self.get_user(discord_id)
        if not user:
            return
        
        discord_id_str = str(discord_id)
        user = self.data['users'][discord_id_str]
        
        # Обновляем основную статистику
        user['total_games'] += 1
        if won:
            user['total_wins'] += 1
        else:
            user['total_losses'] += 1
        
        user['net_profit'] += result_amount - bet_amount
        
        # Добавляем запись об игре
        game_result = {
            'id': len(self.data['game_results']) + 1,
            'player_id': discord_id,
            'game_type': game_type,
            'bet_amount': bet_amount,
            'result_amount': result_amount,
            'status': 'win' if won else 'lose',
            'played_at': datetime.now().isoformat()
        }
        self.data['game_results'].append(game_result)
        
        # Обновляем XP
        xp_gained = Config.XP_REWARD['win'] if won else Config.XP_REWARD['lose']
        user['xp'] += xp_gained
        
        # Определяем новый уровень и рейтинг
        new_level = (user['xp'] // 1000) + 1
        user['level'] = new_level
        user['rating'] = self.calculate_rating(user['xp'])
        
        self.save()
    
    def calculate_rating(self, xp: int) -> str:
        """Расчет рейтинга на основе XP"""
        for rating, threshold in sorted(Config.RATING_THRESHOLDS.items(), key=lambda x: x[1], reverse=True):
            if xp >= threshold:
                return rating
        return 'Bronze'
    
    def get_user_stats(self, discord_id: int) -> Optional[Dict[str, Any]]:
        """Получение подробной статистики пользователя"""
        user = self.get_user(discord_id)
        if not user:
            return None
        
        # Копируем пользователя
        user_stats = user.copy()
        
        # Вычисляем статистику по играм
        game_stats = {}
        for game_result in self.data['game_results']:
            if game_result['player_id'] == discord_id:
                game_type = game_result['game_type']
                if game_type not in game_stats:
                    game_stats[game_type] = {
                        'total_games': 0,
                        'wins': 0,
                        'losses': 0,
                        'total_bet': 0,
                        'total_won': 0
                    }
                
                game_stats[game_type]['total_games'] += 1
                game_stats[game_type]['total_bet'] += game_result['bet_amount']
                game_stats[game_type]['total_won'] += game_result['result_amount']
                
                if game_result['status'] == 'win':
                    game_stats[game_type]['wins'] += 1
                else:
                    game_stats[game_type]['losses'] += 1
        
        # Вычисляем win rate
        for game_type in game_stats:
            stats = game_stats[game_type]
            if stats['total_games'] > 0:
                stats['win_rate'] = round((stats['wins'] / stats['total_games']) * 100, 1)
            else:
                stats['win_rate'] = 0
        
        user_stats['game_stats'] = game_stats
        return user_stats
    
    def get_leaderboard(self, game_type: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Получение лидерборда"""
        leaderboard = []
        
        if game_type:
            # Лидерборд по конкретной игре
            game_stats_by_user = {}
            
            for game_result in self.data['game_results']:
                if game_result['game_type'] == game_type:
                    player_id = game_result['player_id']
                    if player_id not in game_stats_by_user:
                        game_stats_by_user[player_id] = {
                            'games_played': 0,
                            'wins': 0,
                            'total_winnings': 0
                        }
                    
                    game_stats_by_user[player_id]['games_played'] += 1
                    game_stats_by_user[player_id]['total_winnings'] += game_result['result_amount']
                    
                    if game_result['status'] == 'win':
                        game_stats_by_user[player_id]['wins'] += 1
            
            # Формируем результаты с информацией о пользователе
            for player_id, stats in game_stats_by_user.items():
                user = self.get_user(player_id)
                if user:
                    entry = {
                        'username': user['username'],
                        'balance': user['balance'],
                        'level': user['level'],
                        'rating': user['rating'],
                        'games_played': stats['games_played'],
                        'wins': stats['wins'],
                        'total_winnings': stats['total_winnings']
                    }
                    leaderboard.append(entry)
            
            # Сортируем по выигрышам и количеству игр
            leaderboard.sort(key=lambda x: (x['total_winnings'], x['games_played']), reverse=True)
        else:
            # Общий лидерборд
            for discord_id_str, user in self.data['users'].items():
                entry = {
                    'username': user['username'],
                    'balance': user['balance'],
                    'level': user['level'],
                    'rating': user['rating'],
                    'total_games': user['total_games'],
                    'total_wins': user['total_wins'],
                    'net_profit': user['net_profit'],
                    'xp': user['xp']
                }
                leaderboard.append(entry)
            
            # Сортируем по net_profit и количеству игр
            leaderboard.sort(key=lambda x: (x['net_profit'], x['total_games']), reverse=True)
        
        return leaderboard[:limit]
    
    def can_claim_daily_bonus(self, discord_id: int) -> bool:
        """Проверка возможности получения ежедневного бонуса"""
        user = self.get_user(discord_id)
        if not user or not user['last_bonus']:
            return True
        
        try:
            last_bonus = datetime.fromisoformat(user['last_bonus'])
            time_diff = datetime.now() - last_bonus
            return time_diff.total_seconds() >= Config.DAILY_BONUS_COOLDOWN
        except:
            return True
    
    def claim_daily_bonus(self, discord_id: int) -> Optional[int]:
        """Получение ежедневного бонуса"""
        if not self.can_claim_daily_bonus(discord_id):
            return None
        
        import random
        bonus_amount = random.randint(Config.DAILY_BONUS_MIN, Config.DAILY_BONUS_MAX)
        
        discord_id_str = str(discord_id)
        if discord_id_str in self.data['users']:
            user = self.data['users'][discord_id_str]
            user['balance'] += bonus_amount
            user['last_bonus'] = datetime.now().isoformat()
            self.save()
            return bonus_amount
        
        return None
    
    def reset_user(self, discord_id: int):
        """Полный сброс профиля пользователя"""
        discord_id_str = str(discord_id)
        
        if discord_id_str in self.data['users']:
            # Удаляем результаты игр
            self.data['game_results'] = [
                gr for gr in self.data['game_results'] 
                if gr['player_id'] != discord_id
            ]
            
            # Сбрасываем профиль
            user = self.data['users'][discord_id_str]
            user['balance'] = Config.STARTING_BALANCE
            user['level'] = 1
            user['xp'] = 0
            user['total_games'] = 0
            user['total_wins'] = 0
            user['total_losses'] = 0
            user['net_profit'] = 0
            user['rating'] = 'Bronze'
            user['last_bonus'] = None
            
            self.save()
    
    def get_casino_stats(self) -> Dict[str, Any]:
        """Общая статистика казино"""
        stats = {
            'total_players': len(self.data['users']),
            'total_games_played': 0,
            'total_wins': 0,
            'total_profit': 0,
            'bronze_players': 0,
            'silver_players': 0,
            'gold_players': 0,
            'platinum_players': 0,
            'game_breakdown': {}
        }
        
        # Подсчитываем общую статистику
        for user_data in self.data['users'].values():
            stats['total_games_played'] += user_data['total_games']
            stats['total_wins'] += user_data['total_wins']
            stats['total_profit'] += user_data['net_profit']
            
            rating = user_data['rating']
            if rating == 'Bronze':
                stats['bronze_players'] += 1
            elif rating == 'Silver':
                stats['silver_players'] += 1
            elif rating == 'Gold':
                stats['gold_players'] += 1
            elif rating == 'Platinum':
                stats['platinum_players'] += 1
        
        # Статистика по играм
        game_stats = {}
        for game_result in self.data['game_results']:
            game_type = game_result['game_type']
            if game_type not in game_stats:
                game_stats[game_type] = {
                    'games_count': 0,
                    'total_bets': 0,
                    'total_winnings': 0
                }
            
            game_stats[game_type]['games_count'] += 1
            game_stats[game_type]['total_bets'] += game_result['bet_amount']
            game_stats[game_type]['total_winnings'] += game_result['result_amount']
        
        stats['game_breakdown'] = [
            {'game_type': k, **v} for k, v in game_stats.items()
        ]
        
        return stats


# Глобальный экземпляр базы данных
db = Database()
