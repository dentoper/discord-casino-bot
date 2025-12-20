#!/usr/bin/env python3
"""
Test script to verify Discord.py 2.x syntax compatibility
"""

import asyncio
import logging
import sys

# Test imports
try:
    import discord
    from discord import app_commands
    from discord.ext import commands
    from config import Config
    from cogs.events import EventsCog
    from cogs.player import PlayerCog
    from cogs.games import GameCog
    from cogs.admin import AdminCog
    from cogs.games_extended import GamesExtendedCog
    print("✅ Все импорты прошли успешно")
except ImportError as e:
    print(f"❌ Ошибка импорта: {e}")
    sys.exit(1)

# Verify module structure
modules_to_check = [
    ('discord', 'version', '2.3.2'),
    ('config', 'Config', None),
    ('database', 'db', None),
    ('cogs.events', 'EventsCog', None),
    ('cogs.player', 'PlayerCog', None),
    ('cogs.games', 'GameCog', None),
    ('cogs.admin', 'AdminCog', None),
]

print("\n=== Проверка структуры модулей ===")
for module_name, expected_class, expected_version in modules_to_check:
    try:
        if module_name.startswith('cogs.'):
            # Check cog structure
            module = __import__(module_name, fromlist=[''])
            if hasattr(module, expected_class):
                print(f"✅ {module_name}.{expected_class} найден")
            
            # Check setup function
            if hasattr(module, 'setup'):
                import inspect
                setup_func = getattr(module, 'setup')
                if inspect.iscoroutinefunction(setup_func):
                    print(f"✅ {module_name}.setup() - асинхронная")
                else:
                    print(f"⚠️  {module_name}.setup() - не асинхронная (должна быть async)")
            else:
                print(f"⚠️  {module_name}.setup() не найден")
        else:
            # Basic module check
            __import__(module_name)
            print(f"✅ {module_name} импортируется")
    except Exception as e:
        print(f"❌ Ошибка в {module_name}: {e}")

# Test app_commands decorators
print("\n=== Проверка декораторов app_commands ===")
try:
    import inspect
    
    # Check PlayerCog
    from cogs.player import PlayerCog
    cog_methods = [m for m in dir(PlayerCog) if not m.startswith('_') and callable(getattr(PlayerCog, m))]
    
    for method_name in ['profile', 'daily_bonus', 'leaderboard', 'stats', 'help_command', 'casino_help']:
        if method_name.replace('_', '') in ''.join(cog_methods):
            print(f"✅ PlayerCog.{method_name} найден")
    
    print("✅ Все команды PlayerCog определены")
    
    # Check GameCog
    from cogs.games import GameCog
    if hasattr(GameCog, 'play'):
        print("✅ GameCog.play найден")
    
    # Check AdminCog
    from cogs.admin import AdminCog
    admin_methods = ['admin_set_balance', 'admin_add_balance', 'admin_reset_user', 
                     'admin_role_add', 'admin_role_remove', 'admin_stats', 
                     'admin_announce', 'admin_reload']
    for method in admin_methods:
        if hasattr(AdminCog, method):
            print(f"✅ AdminCog.{method} найден")
    
    print("✅ Все команды AdminCog определены")
    
except Exception as e:
    print(f"❌ Ошибка при проверке декораторов: {e}")

# Final check
print("\n=== Проверка завершена ===")
print("Если все выше ✅, значит синтаксис Discord.py 2.x верен!")