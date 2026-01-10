"""
Database module for Discord Casino Bot
JSON-based storage for user data and game statistics
"""

import json
import os
import threading
from datetime import datetime
from typing import Optional, Dict, Any, List

import config

class Database:
    """JSON database for storing casino bot data"""
    
    def __init__(self, db_path: str = 'stats.json'):
        self.db_path = db_path
        self._lock = threading.Lock()
        self.data = self._load_or_create()
    
    def _load_or_create(self) -> Dict[str, Any]:
        """Load existing database or create new one"""
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                print(f"✅ База данных загружена из {self.db_path}")
                return data
            except Exception as e:
                print(f"❌ Ошибка загрузки БД: {e}")
                return self._create_empty()
        else:
            print(f"📄 Создана новая база данных: {self.db_path}")
            return self._create_empty()
    
    def _create_empty(self) -> Dict[str, Any]:
        """Create empty database structure"""
        return {
            'users': {},
            'game_results': [],
            'leaderboard_cache': {}
        }
    
    def save(self):
        """Save database to file"""
        with self._lock:
            try:
                with open(self.db_path, 'w', encoding='utf-8') as f:
                    json.dump(self.data, f, indent=2, ensure_ascii=False)
            except Exception as e:
                print(f"❌ Ошибка сохранения БД: {e}")
    
    def get_user(self, discord_id: int) -> Optional[Dict[str, Any]]:
        """Get user by Discord ID"""
        return self.data['users'].get(str(discord_id))
    
    def create_user(self, discord_id: int, username: str) -> Dict[str, Any]:
        """Create new user"""
        user = {
            'discord_id': discord_id,
            'username': username,
            'balance': config.STARTING_BALANCE,
            'level': 1,
            'xp': 0,
            'total_games': 0,
            'total_wins': 0,
            'total_losses': 0,
            'net_profit': 0,
            'rating': 'Bronze',
            'created_at': datetime.now().isoformat(),
            'last_bonus': None,
            'is_admin': False  # Добавлено для совместимости с casino_roles
        }
        self.data['users'][str(discord_id)] = user
        self.save()
        return user
    
    def update_balance(self, discord_id: int, new_balance: int):
        """Update user balance"""
        if str(discord_id) in self.data['users']:
            self.data['users'][str(discord_id)]['balance'] = new_balance
            self.save()
    
    def add_game_result(self, discord_id: int, game_type: str, bet: int, win: bool, payout: int):
        """Add game result to database"""
        user = self.data['users'][str(discord_id)]
        user['total_games'] += 1
        if win:
            user['total_wins'] += 1
        else:
            user['total_losses'] += 1
        user['net_profit'] += payout - bet
        user['xp'] += 50 if win else 10
        
        self.data['game_results'].append({
            'player_id': discord_id,
            'game_type': game_type,
            'bet': bet,
            'payout': payout,
            'win': win,
            'timestamp': datetime.now().isoformat()
        })
        self.save()
    
    def can_claim_bonus(self, discord_id: int) -> bool:
        """Check if user can claim daily bonus"""
        user = self.get_user(discord_id)
        if not user or not user['last_bonus']:
            return True
        try:
            last = datetime.fromisoformat(user['last_bonus'])
            return (datetime.now() - last).total_seconds() >= config.DAILY_BONUS_COOLDOWN
        except:
            return True
    
    def claim_bonus(self, discord_id: int) -> Optional[int]:
        """Claim daily bonus"""
        if not self.can_claim_bonus(discord_id):
            return None
        
        amount = config.DAILY_BONUS_MIN  # Simplified for this implementation
        user = self.data['users'][str(discord_id)]
        user['balance'] += amount
        user['last_bonus'] = datetime.now().isoformat()
        self.save()
        return amount
    
    def get_leaderboard(self, game_type: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Get leaderboard"""
        leaderboard = []
        
        for discord_id, user in self.data['users'].items():
            entry = {
                'username': user['username'],
                'balance': user['balance'],
                'level': user['level'],
                'total_games': user['total_games'],
                'wins': user.get('total_wins', 0),
                'net_profit': user['net_profit']
            }
            leaderboard.append(entry)
        
        leaderboard.sort(key=lambda x: x['net_profit'], reverse=True)
        return leaderboard[:limit]
    
    def get_casino_stats(self) -> Dict[str, Any]:
        """Get overall casino statistics"""
        stats = {
            'total_players': len(self.data['users']),
            'total_games': 0,
            'total_wins': 0,
            'total_profit': 0
        }
        
        for user in self.data['users'].values():
            stats['total_games'] += user['total_games']
            stats['total_wins'] += user['total_wins']
            stats['total_profit'] += user['net_profit']
        
        return stats
    
    def get_all_users(self) -> List[Dict[str, Any]]:
        """Get all users (for role sync)"""
        return [user for user in self.data['users'].values()]
    
    def update_user(self, discord_id: int, updates: Dict[str, Any]):
        """Update user fields"""
        if str(discord_id) in self.data['users']:
            self.data['users'][str(discord_id)].update(updates)
            self.save()

# Global database instance
db = Database()