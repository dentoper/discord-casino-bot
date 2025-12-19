"""
База данных для Discord Casino Bot
SQLite функции CRUD для пользователей, игр и лидербордов
"""
import sqlite3
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from config import Config

logger = logging.getLogger(__name__)

class Database:
    """Класс для работы с базой данных SQLite"""
    
    def __init__(self, db_path: str = Config.DATABASE_PATH):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Инициализация таблиц базы данных"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Создание таблицы users
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    discord_id INTEGER UNIQUE NOT NULL,
                    username TEXT NOT NULL,
                    balance INTEGER DEFAULT ?,
                    level INTEGER DEFAULT 1,
                    xp INTEGER DEFAULT 0,
                    total_games INTEGER DEFAULT 0,
                    total_wins INTEGER DEFAULT 0,
                    total_losses INTEGER DEFAULT 0,
                    net_profit INTEGER DEFAULT 0,
                    rating TEXT DEFAULT 'Bronze',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_bonus TIMESTAMP
                )
            ''', (Config.STARTING_BALANCE,))
            
            # Создание таблицы game_results
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS game_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_id INTEGER NOT NULL,
                    game_type TEXT NOT NULL,
                    bet_amount INTEGER NOT NULL,
                    result_amount INTEGER DEFAULT 0,
                    status TEXT NOT NULL,
                    played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (player_id) REFERENCES users (id)
                )
            ''')
            
            # Создание таблицы leaderboard_cache
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS leaderboard_cache (
                    player_id INTEGER NOT NULL,
                    game_type TEXT NOT NULL,
                    position INTEGER NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (player_id, game_type),
                    FOREIGN KEY (player_id) REFERENCES users (id)
                )
            ''')
            
            conn.commit()
            logger.info("База данных инициализирована")
    
    def get_user(self, discord_id: int) -> Optional[Dict[str, Any]]:
        """Получение пользователя по Discord ID"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM users WHERE discord_id = ?', (discord_id,))
            row = cursor.fetchone()
            
            if row:
                return dict(row)
            return None
    
    def create_user(self, discord_id: int, username: str) -> Dict[str, Any]:
        """Создание нового пользователя"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO users (discord_id, username, balance)
                VALUES (?, ?, ?)
            ''', (discord_id, username, Config.STARTING_BALANCE))
            
            conn.commit()
            
            # Возвращаем созданного пользователя
            return self.get_user(discord_id)
    
    def update_user_balance(self, discord_id: int, new_balance: int):
        """Обновление баланса пользователя"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE users SET balance = ? WHERE discord_id = ?
            ''', (new_balance, discord_id))
            
            conn.commit()
    
    def add_to_user_balance(self, discord_id: int, amount: int):
        """Добавление суммы к балансу пользователя"""
        user = self.get_user(discord_id)
        if user:
            new_balance = user['balance'] + amount
            self.update_user_balance(discord_id, new_balance)
            return new_balance
        return None
    
    def update_user_stats(self, discord_id: int, game_type: str, won: bool, bet_amount: int, result_amount: int):
        """Обновление статистики пользователя после игры"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            user = self.get_user(discord_id)
            if not user:
                return
            
            # Обновляем основную статистику
            cursor.execute('''
                UPDATE users SET 
                    total_games = total_games + 1,
                    total_wins = total_wins + ?,
                    total_losses = total_losses + ?,
                    net_profit = net_profit + ?
                WHERE discord_id = ?
            ''', (
                1 if won else 0,
                0 if won else 1,
                result_amount - bet_amount,
                discord_id
            ))
            
            # Добавляем запись об игре
            cursor.execute('''
                INSERT INTO game_results (player_id, game_type, bet_amount, result_amount, status)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                user['id'],
                game_type,
                bet_amount,
                result_amount,
                'win' if won else 'lose'
            ))
            
            # Обновляем XP
            xp_gained = Config.XP_REWARD['win'] if won else Config.XP_REWARD['lose']
            new_xp = user['xp'] + xp_gained
            
            # Определяем новый уровень и рейтинг
            new_level = (new_xp // 1000) + 1
            new_rating = self.calculate_rating(new_xp)
            
            cursor.execute('''
                UPDATE users SET xp = ?, level = ?, rating = ? WHERE discord_id = ?
            ''', (new_xp, new_level, new_rating, discord_id))
            
            conn.commit()
    
    def calculate_rating(self, xp: int) -> str:
        """Расчет рейтинга на основе XP"""
        for rating, threshold in sorted(Config.RATING_THRESHOLDS.items(), key=lambda x: x[1], reverse=True):
            if xp >= threshold:
                return rating
        return 'Bronze'
    
    def get_user_stats(self, discord_id: int) -> Optional[Dict[str, Any]]:
        """Получение подробной статистики пользователя"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Основная информация о пользователе
            cursor.execute('SELECT * FROM users WHERE discord_id = ?', (discord_id,))
            user_row = cursor.fetchone()
            
            if not user_row:
                return None
            
            # Статистика по играм
            cursor.execute('''
                SELECT 
                    game_type,
                    COUNT(*) as total_games,
                    SUM(CASE WHEN status = 'win' THEN 1 ELSE 0 END) as wins,
                    SUM(CASE WHEN status = 'lose' THEN 1 ELSE 0 END) as losses,
                    SUM(bet_amount) as total_bet,
                    SUM(result_amount) as total_won
                FROM game_results 
                WHERE player_id = ?
                GROUP BY game_type
            ''', (user_row['id'],))
            
            game_stats = {}
            for row in cursor.fetchall():
                game_stats[row['game_type']] = {
                    'total_games': row['total_games'],
                    'wins': row['wins'],
                    'losses': row['losses'],
                    'total_bet': row['total_bet'],
                    'total_won': row['total_won'],
                    'win_rate': round((row['wins'] / row['total_games']) * 100, 1) if row['total_games'] > 0 else 0
                }
            
            # Общая статистика
            user_dict = dict(user_row)
            user_dict['game_stats'] = game_stats
            
            return user_dict
    
    def get_leaderboard(self, game_type: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Получение лидерборда"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            if game_type:
                # Лидерборд по конкретной игре
                cursor.execute('''
                    SELECT 
                        u.username,
                        u.balance,
                        u.level,
                        u.rating,
                        COUNT(gr.id) as games_played,
                        SUM(CASE WHEN gr.status = 'win' THEN 1 ELSE 0 END) as wins,
                        SUM(gr.result_amount) as total_winnings
                    FROM users u
                    LEFT JOIN game_results gr ON u.id = gr.player_id AND gr.game_type = ?
                    GROUP BY u.id
                    ORDER BY total_winnings DESC, games_played DESC
                    LIMIT ?
                ''', (game_type, limit))
            else:
                # Общий лидерборд
                cursor.execute('''
                    SELECT 
                        u.username,
                        u.balance,
                        u.level,
                        u.rating,
                        u.total_games,
                        u.total_wins,
                        u.net_profit,
                        u.xp
                    FROM users u
                    ORDER BY net_profit DESC, total_games DESC
                    LIMIT ?
                ''', (limit,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def can_claim_daily_bonus(self, discord_id: int) -> bool:
        """Проверка возможности получения ежедневного бонуса"""
        user = self.get_user(discord_id)
        if not user or not user['last_bonus']:
            return True
        
        last_bonus = datetime.fromisoformat(user['last_bonus'])
        time_diff = datetime.now() - last_bonus
        
        return time_diff.total_seconds() >= Config.DAILY_BONUS_COOLDOWN
    
    def claim_daily_bonus(self, discord_id: int) -> Optional[int]:
        """Получение ежедневного бонуса"""
        if not self.can_claim_daily_bonus(discord_id):
            return None
        
        import random
        bonus_amount = random.randint(Config.DAILY_BONUS_MIN, Config.DAILY_BONUS_MAX)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Обновляем баланс и время последнего бонуса
            cursor.execute('''
                UPDATE users 
                SET balance = balance + ?, last_bonus = CURRENT_TIMESTAMP 
                WHERE discord_id = ?
            ''', (bonus_amount, discord_id))
            
            conn.commit()
        
        return bonus_amount
    
    def reset_user(self, discord_id: int):
        """Полный сброс профиля пользователя"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Удаляем результаты игр
            user = self.get_user(discord_id)
            if user:
                cursor.execute('DELETE FROM game_results WHERE player_id = ?', (user['id']))
            
            # Сбрасываем профиль
            cursor.execute('''
                UPDATE users SET 
                    balance = ?,
                    level = 1,
                    xp = 0,
                    total_games = 0,
                    total_wins = 0,
                    total_losses = 0,
                    net_profit = 0,
                    rating = 'Bronze',
                    last_bonus = NULL
                WHERE discord_id = ?
            ''', (Config.STARTING_BALANCE, discord_id))
            
            conn.commit()
    
    def get_casino_stats(self) -> Dict[str, Any]:
        """Общая статистика казино"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Основная статистика
            cursor.execute('''
                SELECT 
                    COUNT(*) as total_players,
                    SUM(total_games) as total_games_played,
                    SUM(total_wins) as total_wins,
                    SUM(net_profit) as total_profit,
                    SUM(CASE WHEN rating = 'Bronze' THEN 1 ELSE 0 END) as bronze_players,
                    SUM(CASE WHEN rating = 'Silver' THEN 1 ELSE 0 END) as silver_players,
                    SUM(CASE WHEN rating = 'Gold' THEN 1 ELSE 0 END) as gold_players,
                    SUM(CASE WHEN rating = 'Platinum' THEN 1 ELSE 0 END) as platinum_players
                FROM users
            ''')
            
            stats = dict(cursor.fetchone())
            
            # Статистика по играм
            cursor.execute('''
                SELECT 
                    game_type,
                    COUNT(*) as games_count,
                    SUM(bet_amount) as total_bets,
                    SUM(result_amount) as total_winnings
                FROM game_results
                GROUP BY game_type
            ''')
            
            stats['game_breakdown'] = [dict(row) for row in cursor.fetchall()]
            
            return stats

# Глобальный экземпляр базы данных
db = Database()