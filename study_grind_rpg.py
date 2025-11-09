#!/usr/bin/env python3
"""
Study Grind RPG - Terminal Pomodoro Timer with RPG Progression
A productivity tool that gamifies focus sessions with character progression,
achievements, quests, and detailed statistics tracking.
"""

import sqlite3
import time
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import threading
import random

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.progress import Progress, BarColumn, TextColumn, TimeRemainingColumn
    from rich.table import Table
    from rich.layout import Layout
    from rich.text import Text
    from rich.prompt import Prompt, Confirm
    from rich import box
    from rich.align import Align
except ImportError:
    print("Installing required dependencies...")
    os.system(f"{sys.executable} -m pip install rich --quiet")
    from rich.console import Console
    from rich.panel import Panel
    from rich.progress import Progress, BarColumn, TextColumn, TimeRemainingColumn
    from rich.table import Table
    from rich.layout import Layout
    from rich.text import Text
    from rich.prompt import Prompt, Confirm
    from rich import box
    from rich.align import Align

console = Console()


def clear_screen():
    """Clear console properly across all platforms"""
    os.system('cls' if os.name == 'nt' else 'clear')


class Database:
    """SQLite database manager for persistent storage"""
    
    def __init__(self, db_path: str = "study_grind.db"):
        self.db_path = db_path
        self.conn = None
        self.init_database()
    
    def init_database(self):
        """Initialize database and create tables if they don't exist"""
        self.conn = sqlite3.connect(self.db_path)
        cursor = self.conn.cursor()
        
        # Users table - stores all user profiles
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                created_at TEXT NOT NULL,
                last_login TEXT NOT NULL
            )
        ''')
        
        # Player table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS player (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                level INTEGER DEFAULT 1,
                xp INTEGER DEFAULT 0,
                total_xp INTEGER DEFAULT 0,
                focus_power INTEGER DEFAULT 1,
                discipline INTEGER DEFAULT 1,
                endurance INTEGER DEFAULT 1,
                wisdom INTEGER DEFAULT 1,
                total_sessions INTEGER DEFAULT 0,
                total_work_time INTEGER DEFAULT 0,
                total_break_time INTEGER DEFAULT 0,
                current_streak INTEGER DEFAULT 0,
                best_streak INTEGER DEFAULT 0,
                sessions_today INTEGER DEFAULT 0,
                last_session_date TEXT,
                active_title TEXT DEFAULT 'Novice',
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Titles table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS titles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id INTEGER,
                title TEXT NOT NULL,
                unlocked_at TEXT,
                FOREIGN KEY (player_id) REFERENCES player (id)
            )
        ''')
        
        # Sessions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id INTEGER,
                duration INTEGER NOT NULL,
                session_type TEXT NOT NULL,
                xp_earned INTEGER NOT NULL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (player_id) REFERENCES player (id)
            )
        ''')
        
        # Achievements table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS achievements (
                id TEXT NOT NULL,
                player_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                requirement INTEGER NOT NULL,
                stat_type TEXT NOT NULL,
                reward_xp INTEGER NOT NULL,
                icon TEXT DEFAULT '🏆',
                unlocked INTEGER DEFAULT 0,
                unlock_date TEXT,
                PRIMARY KEY (id, player_id),
                FOREIGN KEY (player_id) REFERENCES player (id)
            )
        ''')
        
        # Quests table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS quests (
                id TEXT NOT NULL,
                player_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                requirement INTEGER NOT NULL,
                reward_xp INTEGER NOT NULL,
                quest_type TEXT DEFAULT 'sessions',
                progress INTEGER DEFAULT 0,
                completed INTEGER DEFAULT 0,
                claimed INTEGER DEFAULT 0,
                date_assigned TEXT NOT NULL,
                PRIMARY KEY (id, player_id),
                FOREIGN KEY (player_id) REFERENCES player (id)
            )
        ''')
        
        self.conn.commit()
    
    def get_all_users(self):
        """Get all registered users"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT id, username, created_at, last_login 
            FROM users 
            ORDER BY last_login DESC
        ''')
        return cursor.fetchall()
    
    def create_user(self, username: str):
        """Create a new user profile"""
        cursor = self.conn.cursor()
        now = datetime.now().isoformat()
        try:
            cursor.execute('''
                INSERT INTO users (username, created_at, last_login)
                VALUES (?, ?, ?)
            ''', (username, now, now))
            self.conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            # Username already exists
            return None
    
    def update_last_login(self, user_id: int):
        """Update user's last login time"""
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE users SET last_login = ?
            WHERE id = ?
        ''', (datetime.now().isoformat(), user_id))
        self.conn.commit()
    
    def get_user_by_username(self, username: str):
        """Get user by username"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT id, username, created_at, last_login
            FROM users
            WHERE username = ?
        ''', (username,))
        return cursor.fetchone()
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
    
    def save_player(self, player, user_id: int):
        """Save or update player data"""
        cursor = self.conn.cursor()
        
        # Check if player exists for this user
        cursor.execute('SELECT id FROM player WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        
        if result:
            player_id = result[0]
            cursor.execute('''
                UPDATE player SET
                    name = ?, level = ?, xp = ?, total_xp = ?,
                    focus_power = ?, discipline = ?, endurance = ?, wisdom = ?,
                    total_sessions = ?, total_work_time = ?, total_break_time = ?,
                    current_streak = ?, best_streak = ?, sessions_today = ?,
                    last_session_date = ?, active_title = ?
                WHERE id = ?
            ''', (
                player.name, player.level, player.xp, player.total_xp,
                player.focus_power, player.discipline, player.endurance, player.wisdom,
                player.total_sessions, player.total_work_time, player.total_break_time,
                player.current_streak, player.best_streak, player.sessions_today,
                player.last_session_date, player.active_title, player_id
            ))
        else:
            cursor.execute('''
                INSERT INTO player (
                    user_id, name, level, xp, total_xp,
                    focus_power, discipline, endurance, wisdom,
                    total_sessions, total_work_time, total_break_time,
                    current_streak, best_streak, sessions_today,
                    last_session_date, active_title, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user_id, player.name, player.level, player.xp, player.total_xp,
                player.focus_power, player.discipline, player.endurance, player.wisdom,
                player.total_sessions, player.total_work_time, player.total_break_time,
                player.current_streak, player.best_streak, player.sessions_today,
                player.last_session_date, player.active_title, player.created_at
            ))
            player_id = cursor.lastrowid
        
        # Save titles
        cursor.execute('DELETE FROM titles WHERE player_id = ?', (player_id,))
        for title in player.titles:
            cursor.execute('INSERT INTO titles (player_id, title) VALUES (?, ?)', (player_id, title))
        
        self.conn.commit()
        return player_id
    
    def load_player(self, user_id: int):
        """Load player data for a specific user"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM player WHERE user_id = ?', (user_id,))
        row = cursor.fetchone()
        
        if not row:
            return None
        
        player = Player(row[2])  # name is at index 2
        player.id = row[0]  # Store player_id
        player.level = row[3]
        player.xp = row[4]
        player.total_xp = row[5]
        player.focus_power = row[6]
        player.discipline = row[7]
        player.endurance = row[8]
        player.wisdom = row[9]
        player.total_sessions = row[10]
        player.total_work_time = row[11]
        player.total_break_time = row[12]
        player.current_streak = row[13]
        player.best_streak = row[14]
        player.sessions_today = row[15]
        player.last_session_date = row[16]
        player.active_title = row[17]
        player.created_at = row[18]
        
        # Load titles
        cursor.execute('SELECT title FROM titles WHERE player_id = ?', (player.id,))
        player.titles = [row[0] for row in cursor.fetchall()]
        if not player.titles:
            player.titles = ['Novice']
        
        return player
    
    def save_session(self, session, player_id=1):
        """Save a completed session"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO sessions (player_id, duration, session_type, xp_earned, timestamp)
            VALUES (?, ?, ?, ?, ?)
        ''', (player_id, session.duration, session.session_type, session.xp_earned, session.timestamp))
        self.conn.commit()
    
    def get_sessions(self, player_id=1):
        """Get all sessions for a player"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT duration, session_type, xp_earned, timestamp
            FROM sessions WHERE player_id = ?
            ORDER BY timestamp DESC
        ''', (player_id,))
        
        sessions = []
        for row in cursor.fetchall():
            session = Session(row[0], row[1])
            session.xp_earned = row[2]
            session.timestamp = row[3]
            sessions.append(session)
        
        return sessions
    
    def save_achievements(self, achievements, player_id: int):
        """Save all achievements for a player"""
        cursor = self.conn.cursor()
        for ach in achievements:
            cursor.execute('''
                INSERT OR REPLACE INTO achievements
                (id, player_id, name, description, requirement, stat_type, reward_xp, icon, unlocked, unlock_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (ach.id, player_id, ach.name, ach.description, ach.requirement, ach.stat_type,
                  ach.reward_xp, ach.icon, 1 if ach.unlocked else 0, ach.unlock_date))
        self.conn.commit()
    
    def load_achievements(self, default_achievements, player_id: int):
        """Load achievements for a player and merge with defaults"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM achievements WHERE player_id = ?', (player_id,))
        
        saved = {}
        for row in cursor.fetchall():
            saved[row[0]] = {  # row[0] is id
                'unlocked': bool(row[8]),  # row[8] is unlocked
                'unlock_date': row[9]  # row[9] is unlock_date
            }
        
        # Update default achievements with saved data
        for ach in default_achievements:
            if ach.id in saved:
                ach.unlocked = saved[ach.id]['unlocked']
                ach.unlock_date = saved[ach.id]['unlock_date']
        
        return default_achievements
    
    def save_quests(self, quests, player_id: int):
        """Save all quests for a player"""
        cursor = self.conn.cursor()
        cursor.execute('DELETE FROM quests WHERE player_id = ?', (player_id,))
        
        for quest in quests:
            cursor.execute('''
                INSERT INTO quests
                (id, player_id, name, description, requirement, reward_xp, quest_type,
                 progress, completed, claimed, date_assigned)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (quest.id, player_id, quest.name, quest.description, quest.requirement,
                  quest.reward_xp, quest.quest_type, quest.progress,
                  1 if quest.completed else 0, 1 if quest.claimed else 0,
                  quest.date_assigned))
        
        self.conn.commit()
    
    def load_quests(self, player_id: int):
        """Load quests for a player"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM quests WHERE player_id = ?', (player_id,))
        
        quests = []
        for row in cursor.fetchall():
            quest = Quest(row[0], row[2], row[3], row[4], row[5], row[6])  # id, name, desc, req, reward, type
            quest.progress = row[7]
            quest.completed = bool(row[8])
            quest.claimed = bool(row[9])
            quest.date_assigned = row[10]
            quests.append(quest)
        
        return quests


class Achievement:
    """Represents an unlockable achievement"""
    
    def __init__(self, id: str, name: str, description: str, 
                 requirement: int, stat_type: str, reward_xp: int, 
                 icon: str = "🏆"):
        self.id = id
        self.name = name
        self.description = description
        self.requirement = requirement
        self.stat_type = stat_type
        self.reward_xp = reward_xp
        self.icon = icon
        self.unlocked = False
        self.unlock_date = None
    
    def check_unlock(self, player_stats: Dict) -> bool:
        """Check if achievement should be unlocked"""
        if self.unlocked:
            return False
        
        current_value = player_stats.get(self.stat_type, 0)
        if current_value >= self.requirement:
            self.unlocked = True
            self.unlock_date = datetime.now().isoformat()
            return True
        return False
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'requirement': self.requirement,
            'stat_type': self.stat_type,
            'reward_xp': self.reward_xp,
            'icon': self.icon,
            'unlocked': self.unlocked,
            'unlock_date': self.unlock_date
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Achievement':
        ach = cls(
            data['id'], data['name'], data['description'],
            data['requirement'], data['stat_type'], data['reward_xp'],
            data.get('icon', '🏆')
        )
        ach.unlocked = data.get('unlocked', False)
        ach.unlock_date = data.get('unlock_date')
        return ach


class Quest:
    """Represents a daily quest based on atomic habits principles"""
    
    def __init__(self, id: str, name: str, description: str,
                 requirement: int, reward_xp: int, quest_type: str = "sessions"):
        self.id = id
        self.name = name
        self.description = description
        self.requirement = requirement
        self.reward_xp = reward_xp
        self.quest_type = quest_type
        self.progress = 0
        self.completed = False
        self.claimed = False
        self.date_assigned = datetime.now().date().isoformat()
    
    def update_progress(self, amount: int = 1) -> bool:
        """Update quest progress, returns True if just completed"""
        if self.completed:
            return False
        
        self.progress = min(self.progress + amount, self.requirement)
        if self.progress >= self.requirement:
            self.completed = True
            return True
        return False
    
    def can_claim(self) -> bool:
        return self.completed and not self.claimed
    
    def claim_reward(self) -> int:
        """Claim quest reward, returns XP amount"""
        if self.can_claim():
            self.claimed = True
            return self.reward_xp
        return 0


# Atomic Habits Quest Pool - 20+ different quests that rotate
ATOMIC_HABITS_QUESTS = [
    # Tiny Wins (Easy - 1 session)
    {
        'id': 'atomic_start',
        'name': 'Just Show Up',
        'description': 'Complete 1 focus session (atomic habit: make it easy to start)',
        'requirement': 1,
        'reward_xp': 50,
        'type': 'sessions'
    },
    # Small Steps (Medium - 2 sessions)
    {
        'id': 'atomic_two',
        'name': 'Build Momentum',
        'description': 'Complete 2 sessions today (atomic habit: stack small wins)',
        'requirement': 2,
        'reward_xp': 75,
        'type': 'sessions'
    },
    {
        'id': 'atomic_morning',
        'name': 'Morning Ritual',
        'description': 'Start your day with 2 focus sessions',
        'requirement': 2,
        'reward_xp': 75,
        'type': 'sessions'
    },
    # Consistency (Medium - 3 sessions)
    {
        'id': 'atomic_three',
        'name': 'Triple Threat',
        'description': 'Complete 3 sessions (atomic habit: consistency beats intensity)',
        'requirement': 3,
        'reward_xp': 100,
        'type': 'sessions'
    },
    {
        'id': 'atomic_steady',
        'name': 'Steady Progress',
        'description': 'Complete 3 focused sessions today',
        'requirement': 3,
        'reward_xp': 100,
        'type': 'sessions'
    },
    {
        'id': 'atomic_flow',
        'name': 'Enter Flow State',
        'description': 'Complete 3 sessions without skipping',
        'requirement': 3,
        'reward_xp': 100,
        'type': 'sessions'
    },
    # Power Sessions (Hard - 4 sessions)
    {
        'id': 'atomic_four',
        'name': 'Power Performer',
        'description': 'Complete 4 sessions (atomic habit: never miss twice)',
        'requirement': 4,
        'reward_xp': 150,
        'type': 'sessions'
    },
    {
        'id': 'atomic_dedicated',
        'name': 'Dedicated Day',
        'description': 'Show up with 4 complete sessions',
        'requirement': 4,
        'reward_xp': 150,
        'type': 'sessions'
    },
    {
        'id': 'atomic_deep',
        'name': 'Deep Work Day',
        'description': 'Achieve 4 deep focus sessions',
        'requirement': 4,
        'reward_xp': 150,
        'type': 'sessions'
    },
    # Elite (Very Hard - 5+ sessions)
    {
        'id': 'atomic_five',
        'name': 'Elite Grinder',
        'description': 'Complete 5 sessions (atomic habit: 1% better each day)',
        'requirement': 5,
        'reward_xp': 200,
        'type': 'sessions'
    },
    {
        'id': 'atomic_marathon',
        'name': 'Focus Marathon',
        'description': 'Push through 5 complete sessions',
        'requirement': 5,
        'reward_xp': 200,
        'type': 'sessions'
    },
    {
        'id': 'atomic_master',
        'name': 'Mastery Mode',
        'description': 'Complete 6 sessions - become a master',
        'requirement': 6,
        'reward_xp': 250,
        'type': 'sessions'
    },
    # Identity-Based (Special)
    {
        'id': 'atomic_identity_1',
        'name': 'I Am Focused',
        'description': 'Complete 2 sessions (embody focused identity)',
        'requirement': 2,
        'reward_xp': 80,
        'type': 'sessions'
    },
    {
        'id': 'atomic_identity_2',
        'name': 'I Am Disciplined',
        'description': 'Complete 3 sessions (prove your discipline)',
        'requirement': 3,
        'reward_xp': 110,
        'type': 'sessions'
    },
    {
        'id': 'atomic_identity_3',
        'name': 'I Am Productive',
        'description': 'Complete 4 sessions (productivity is my identity)',
        'requirement': 4,
        'reward_xp': 160,
        'type': 'sessions'
    },
    # Process-Focused
    {
        'id': 'atomic_process_1',
        'name': 'Fall in Love with Process',
        'description': 'Complete 2 sessions (focus on the process, not results)',
        'requirement': 2,
        'reward_xp': 75,
        'type': 'sessions'
    },
    {
        'id': 'atomic_process_2',
        'name': 'Trust the Process',
        'description': 'Complete 3 sessions (systems over goals)',
        'requirement': 3,
        'reward_xp': 105,
        'type': 'sessions'
    },
    {
        'id': 'atomic_process_3',
        'name': 'Process Excellence',
        'description': 'Complete 4 sessions (excellence is a process)',
        'requirement': 4,
        'reward_xp': 155,
        'type': 'sessions'
    },
    # Environment Design
    {
        'id': 'atomic_environment',
        'name': 'Design Your Environment',
        'description': 'Complete 3 sessions (make good habits easy)',
        'requirement': 3,
        'reward_xp': 100,
        'type': 'sessions'
    },
    # Plateau of Latent Potential
    {
        'id': 'atomic_plateau',
        'name': 'Break Through Plateau',
        'description': 'Complete 4 sessions (breakthrough is coming)',
        'requirement': 4,
        'reward_xp': 150,
        'type': 'sessions'
    },
]


class Session:
    """Represents a completed focus session"""
    
    def __init__(self, duration: int, session_type: str = "work"):
        self.duration = duration  # in seconds
        self.session_type = session_type  # "work" or "break"
        self.timestamp = datetime.now().isoformat()
        self.xp_earned = self.calculate_xp()
    
    def calculate_xp(self) -> int:
        """Calculate XP earned from this session"""
        if self.session_type == "work":
            # 10 XP per minute of work
            return (self.duration // 60) * 10
        else:
            # 2 XP per minute of break (encourages rest)
            return (self.duration // 60) * 2


class Player:
    """Represents the player character with RPG stats"""
    
    def __init__(self, name: str = "Grinder"):
        self.id = None  # Will be set when loaded from database
        self.name = name
        self.level = 1
        self.xp = 0
        self.total_xp = 0
        
        # RPG Stats
        self.focus_power = 1
        self.discipline = 1
        self.endurance = 1
        self.wisdom = 1
        
        # Gameplay stats
        self.total_sessions = 0
        self.total_work_time = 0  # in seconds
        self.total_break_time = 0
        self.current_streak = 0
        self.best_streak = 0
        self.sessions_today = 0
        self.last_session_date = None
        
        # Titles
        self.titles = ["Novice"]
        self.active_title = "Novice"
        
        # Creation date
        self.created_at = datetime.now().isoformat()
    
    def add_xp(self, amount: int) -> List[str]:
        """Add XP and handle level ups, returns list of level up messages"""
        self.xp += amount
        self.total_xp += amount
        
        level_ups = []
        while self.xp >= self.xp_for_next_level():
            self.xp -= self.xp_for_next_level()
            self.level += 1
            level_ups.append(self.level_up())
        
        return level_ups
    
    def xp_for_next_level(self) -> int:
        """Calculate XP needed for next level"""
        return 100 + (self.level - 1) * 50
    
    def level_up(self) -> str:
        """Handle level up, return message"""
        # Increase stats based on level
        self.focus_power += 1
        
        if self.level % 2 == 0:
            self.discipline += 1
        if self.level % 3 == 0:
            self.endurance += 1
        if self.level % 4 == 0:
            self.wisdom += 1
        
        # Grant titles at certain levels
        title_rewards = {
            5: "Dedicated Student",
            10: "Focus Master",
            15: "Productivity Wizard",
            20: "Grind Legend",
            25: "Time Sovereign",
            30: "Legendary Grinder",
            40: "Mythic Scholar",
            50: "Ascended One"
        }
        
        if self.level in title_rewards:
            new_title = title_rewards[self.level]
            if new_title not in self.titles:
                self.titles.append(new_title)
                return f"Level {self.level}! New title unlocked: {new_title}"
        
        return f"Level {self.level}! Stats increased!"
    
    def complete_session(self, session: Session):
        """Update player stats after completing a session"""
        self.total_sessions += 1
        
        if session.session_type == "work":
            self.total_work_time += session.duration
            
            # Update streak
            today = datetime.now().date().isoformat()
            if self.last_session_date == today:
                self.sessions_today += 1
            else:
                if self.last_session_date:
                    last_date = datetime.fromisoformat(self.last_session_date).date()
                    days_diff = (datetime.now().date() - last_date).days
                    
                    if days_diff == 1:
                        # Continue streak
                        self.current_streak += 1
                    elif days_diff > 1:
                        # Streak broken
                        self.current_streak = 1
                else:
                    self.current_streak = 1
                
                self.sessions_today = 1
                self.last_session_date = today
            
            if self.current_streak > self.best_streak:
                self.best_streak = self.current_streak
        else:
            self.total_break_time += session.duration
    
    def get_total_hours(self) -> float:
        """Get total work hours"""
        return self.total_work_time / 3600
    
    def get_stats_dict(self) -> Dict:
        """Get player stats as dictionary for achievement checking"""
        return {
            'total_sessions': self.total_sessions,
            'total_hours': self.get_total_hours(),
            'best_streak': self.best_streak,
            'level': self.level
        }


class GameData:
    """Manages all game data using SQLite database"""
    
    def __init__(self, db_path: str = "study_grind.db"):
        self.db = Database(db_path)
        self.user_id: Optional[int] = None
        self.username: Optional[str] = None
        self.player: Optional[Player] = None
        self.sessions: List[Session] = []
        self.achievements: List[Achievement] = []
        self.quests: List[Quest] = []
        
        # Initialize default achievements
        self._init_achievements()
    
    def _init_achievements(self):
        """Initialize all achievements"""
        self.achievements = [
            # Session milestones
            Achievement("first_session", "First Steps", "Complete your first session", 
                       1, "total_sessions", 50, "⭐"),
            Achievement("ten_sessions", "Getting Started", "Complete 10 sessions",
                       10, "total_sessions", 100, "🌟"),
            Achievement("fifty_sessions", "Dedicated", "Complete 50 sessions",
                       50, "total_sessions", 250, "✨"),
            Achievement("hundred_sessions", "Committed", "Complete 100 sessions",
                       100, "total_sessions", 500, "💫"),
            Achievement("fivehundred_sessions", "Obsessed", "Complete 500 sessions",
                       500, "total_sessions", 2000, "🌠"),
            
            # Hour milestones
            Achievement("one_hour", "First Hour", "Accumulate 1 hour of focus time",
                       1, "total_hours", 75, "⏰"),
            Achievement("ten_hours", "Time Warrior", "Accumulate 10 hours of focus time",
                       10, "total_hours", 200, "⏳"),
            Achievement("fifty_hours", "Focus Master", "Accumulate 50 hours of focus time",
                       50, "total_hours", 750, "🕐"),
            Achievement("hundred_hours", "Century Club", "Accumulate 100 hours of focus time",
                       100, "total_hours", 1500, "🕑"),
            Achievement("fivehundred_hours", "Time Lord", "Accumulate 500 hours of focus time",
                       500, "total_hours", 5000, "⌛"),
            
            # Streak achievements
            Achievement("three_streak", "On a Roll", "Maintain a 3-day streak",
                       3, "best_streak", 100, "🔥"),
            Achievement("seven_streak", "Weekly Warrior", "Maintain a 7-day streak",
                       7, "best_streak", 300, "🔥"),
            Achievement("thirty_streak", "Monthly Master", "Maintain a 30-day streak",
                       30, "best_streak", 1000, "🔥"),
            Achievement("hundred_streak", "Unstoppable", "Maintain a 100-day streak",
                       100, "best_streak", 3000, "🔥"),
            Achievement("threesixtyfive_streak", "Year of Discipline", "Maintain a 365-day streak",
                       365, "best_streak", 10000, "🔥"),
            
            # Level achievements
            Achievement("level_ten", "Rising Star", "Reach level 10",
                       10, "level", 500, "🌟"),
            Achievement("level_twenty", "Elite Grinder", "Reach level 20",
                       20, "level", 1000, "⭐"),
            Achievement("level_fifty", "Legendary Status", "Reach level 50",
                       50, "level", 5000, "💎"),
        ]
    
    def create_daily_quests(self) -> List[Quest]:
        """Generate 3 daily quests from atomic habits pool"""
        today = datetime.now().date().isoformat()
        
        # Check if we already have today's quests
        if self.quests:
            if self.quests[0].date_assigned == today:
                return self.quests
        
        # Use date as seed for consistent daily quests
        random.seed(today)
        
        # Pick 3 quests of varying difficulty
        # 1 easy (1-2 sessions), 1 medium (3 sessions), 1 hard (4+ sessions)
        easy_quests = [q for q in ATOMIC_HABITS_QUESTS if q['requirement'] <= 2]
        medium_quests = [q for q in ATOMIC_HABITS_QUESTS if q['requirement'] == 3]
        hard_quests = [q for q in ATOMIC_HABITS_QUESTS if q['requirement'] >= 4]
        
        selected_quests = []
        
        # Pick one from each category
        if easy_quests:
            easy = random.choice(easy_quests)
            selected_quests.append(Quest(
                easy['id'], easy['name'], easy['description'],
                easy['requirement'], easy['reward_xp'], easy['type']
            ))
        
        if medium_quests:
            medium = random.choice(medium_quests)
            selected_quests.append(Quest(
                medium['id'], medium['name'], medium['description'],
                medium['requirement'], medium['reward_xp'], medium['type']
            ))
        
        if hard_quests:
            hard = random.choice(hard_quests)
            selected_quests.append(Quest(
                hard['id'], hard['name'], hard['description'],
                hard['requirement'], hard['reward_xp'], hard['type']
            ))
        
        # Reset seed
        random.seed()
        
        self.quests = selected_quests
        return self.quests
    
    def update_quest_progress(self, session: Session):
        """Update quest progress based on completed session"""
        if session.session_type == "work":
            for quest in self.quests:
                if quest.quest_type == "sessions":
                    quest.update_progress(1)
    
    def check_achievements(self) -> List[Achievement]:
        """Check and unlock achievements, returns newly unlocked ones"""
        if not self.player:
            return []
        
        newly_unlocked = []
        player_stats = self.player.get_stats_dict()
        
        for achievement in self.achievements:
            if achievement.check_unlock(player_stats):
                newly_unlocked.append(achievement)
                self.player.add_xp(achievement.reward_xp)
        
        return newly_unlocked
    
    def save(self):
        """Save all game data to database"""
        try:
            if self.player and self.user_id:
                player_id = self.db.save_player(self.player, self.user_id)
                self.player.id = player_id
            
            # Save all sessions
            # Note: sessions are saved immediately when completed
            
            # Save achievements
            if self.player and self.player.id:
                self.db.save_achievements(self.achievements, self.player.id)
            
            # Save quests
            if self.player and self.player.id:
                self.db.save_quests(self.quests, self.player.id)
        except Exception as e:
            console.print(f"[red]⚠️  Error: Could not save progress[/red]")
            time.sleep(1)
    
    def load(self, user_id: int, username: str) -> bool:
        """Load game data for a specific user, returns True if successful"""
        try:
            self.user_id = user_id
            self.username = username
            
            # Update last login
            self.db.update_last_login(user_id)
            
            # Load player
            self.player = self.db.load_player(user_id)
            if not self.player:
                return False
            
            # Load sessions
            self.sessions = self.db.get_sessions(self.player.id)
            
            # Load achievements and merge with defaults
            self.achievements = self.db.load_achievements(self.achievements, self.player.id)
            
            # Load quests
            self.quests = self.db.load_quests(self.player.id)
            
            # Create daily quests if needed
            self.create_daily_quests()
            
            return True
        except Exception as e:
            console.print(f"[red]⚠️  Error: Could not load save data[/red]")
            return False
    
    def get_sessions_by_date(self) -> Dict[str, List[Session]]:
        """Group sessions by date"""
        sessions_by_date = {}
        for session in self.sessions:
            date = datetime.fromisoformat(session.timestamp).date().isoformat()
            if date not in sessions_by_date:
                sessions_by_date[date] = []
            sessions_by_date[date].append(session)
        return sessions_by_date
    
    def get_last_7_days_stats(self) -> List[Tuple[str, int, float]]:
        """Get sessions and hours for last 7 days"""
        stats = []
        sessions_by_date = self.get_sessions_by_date()
        
        for i in range(6, -1, -1):
            date = (datetime.now().date() - timedelta(days=i)).isoformat()
            sessions = sessions_by_date.get(date, [])
            work_sessions = [s for s in sessions if s.session_type == "work"]
            total_hours = sum(s.duration for s in work_sessions) / 3600
            stats.append((date, len(work_sessions), total_hours))
        
        return stats
    
    def close(self):
        """Close database connection"""
        self.db.close()


class Timer:
    """Handles countdown timer functionality"""
    
    def __init__(self, duration: int):
        self.duration = duration  # in seconds
        self.remaining = duration
        self.is_running = False
        self.is_paused = False
        self.start_time = None
        self.pause_time = None
    
    def start(self):
        """Start the timer"""
        self.is_running = True
        self.is_paused = False
        self.start_time = time.time()
    
    def pause(self):
        """Pause the timer"""
        if self.is_running and not self.is_paused:
            self.is_paused = True
            self.pause_time = time.time()
    
    def resume(self):
        """Resume the timer"""
        if self.is_paused:
            pause_duration = time.time() - self.pause_time
            self.start_time += pause_duration
            self.is_paused = False
    
    def stop(self):
        """Stop the timer"""
        self.is_running = False
        self.is_paused = False
    
    def update(self) -> bool:
        """Update timer, returns True if finished"""
        if not self.is_running or self.is_paused:
            return False
        
        elapsed = time.time() - self.start_time
        self.remaining = max(0, self.duration - int(elapsed))
        
        return self.remaining == 0
    
    def get_time_string(self) -> str:
        """Get formatted time string"""
        minutes, seconds = divmod(self.remaining, 60)
        return f"{minutes:02d}:{seconds:02d}"
    
    def get_progress_percent(self) -> float:
        """Get progress as percentage"""
        return ((self.duration - self.remaining) / self.duration) * 100


class StudyGrindRPG:
    """Main game class"""
    
    def __init__(self):
        self.game_data = GameData()
        self.running = True
        self.in_session = False
        
        # Timer settings (in seconds)
        self.work_duration = 25 * 60  # 25 minutes
        self.break_duration = 5 * 60  # 5 minutes
        self.long_break_duration = 15 * 60  # 15 minutes
    
    def start(self):
        """Start the game"""
        clear_screen()
        self.show_title_screen()
        
        # User login/selection
        if not self.user_login():
            return
        
        # Main game loop
        self.main_menu()
    
    def user_login(self) -> bool:
        """Handle user login/selection, returns False if cancelled"""
        while True:
            clear_screen()
            console.print(Panel("🎮 [bold cyan]User Login[/bold cyan] 🎮", box=box.DOUBLE))
            console.print()
            
            # Get all users
            users = self.game_data.db.get_all_users()
            
            if users:
                console.print("[bold]Existing Users:[/bold]")
                console.print()
                
                user_table = Table(box=box.ROUNDED)
                user_table.add_column("#", style="cyan", width=4)
                user_table.add_column("Username", style="yellow")
                user_table.add_column("Last Login", style="green")
                
                for i, (user_id, username, created_at, last_login) in enumerate(users, 1):
                    # Format last login
                    last_login_dt = datetime.fromisoformat(last_login)
                    if datetime.now().date() == last_login_dt.date():
                        last_login_str = "Today"
                    else:
                        days_ago = (datetime.now() - last_login_dt).days
                        if days_ago == 1:
                            last_login_str = "Yesterday"
                        else:
                            last_login_str = f"{days_ago} days ago"
                    
                    user_table.add_row(str(i), username, last_login_str)
                
                console.print(user_table)
                console.print()
                console.print("[dim]Enter number to login, or type username to create new[/dim]")
                console.print()
            else:
                console.print("[yellow]No users found. Create your first account![/yellow]")
                console.print()
            
            username_input = Prompt.ask("[bold]Enter username or number[/bold]")
            
            # Check if it's a number (selecting existing user)
            if username_input.isdigit() and users:
                idx = int(username_input) - 1
                if 0 <= idx < len(users):
                    user_id, username, _, _ = users[idx]
                    
                    # Load this user's data
                    if self.game_data.load(user_id, username):
                        console.print(f"\n[green]✓ Welcome back, {username}![/green]")
                        time.sleep(1)
                        return True
                    else:
                        console.print(f"\n[yellow]No save data found for {username}. Starting new game...[/yellow]")
                        self.game_data.player = Player(username)
                        self.game_data.player.created_at = datetime.now().isoformat()
                        self.game_data.create_daily_quests()
                        time.sleep(1)
                        return True
                else:
                    console.print("[red]⚠️  Invalid number[/red]")
                    time.sleep(1)
            else:
                # Creating new user or logging in by name
                username = username_input.strip()
                
                if len(username) < 2:
                    console.print("[red]⚠️  Username must be at least 2 characters[/red]")
                    time.sleep(1)
                    continue
                
                if len(username) > 20:
                    console.print("[red]⚠️  Username must be 20 characters or less[/red]")
                    time.sleep(1)
                    continue
                
                # Check if user exists
                existing_user = self.game_data.db.get_user_by_username(username)
                
                if existing_user:
                    # Login existing user
                    user_id = existing_user[0]
                    if self.game_data.load(user_id, username):
                        console.print(f"\n[green]✓ Welcome back, {username}![/green]")
                        time.sleep(1)
                        return True
                    else:
                        console.print(f"\n[yellow]No save data found. Starting new game...[/yellow]")
                        self.game_data.player = Player(username)
                        self.game_data.player.created_at = datetime.now().isoformat()
                        self.game_data.create_daily_quests()
                        time.sleep(1)
                        return True
                else:
                    # Create new user
                    user_id = self.game_data.db.create_user(username)
                    if user_id:
                        console.print(f"\n[green]✓ Account created! Welcome, {username}![/green]")
                        self.game_data.user_id = user_id
                        self.game_data.username = username
                        self.game_data.player = Player(username)
                        self.game_data.player.created_at = datetime.now().isoformat()
                        self.game_data.create_daily_quests()
                        time.sleep(1)
                        return True
                    else:
                        console.print("[red]⚠️  Could not create user[/red]")
                        time.sleep(1)
    
    def show_title_screen(self):
        """Display title screen"""
        title = """
╔═══════════════════════════════════════════════════════════╗
║                                                           ║
║      ███████╗████████╗██╗   ██╗██████╗ ██╗   ██╗        ║
║      ██╔════╝╚══██╔══╝██║   ██║██╔══██╗╚██╗ ██╔╝        ║
║      ███████╗   ██║   ██║   ██║██║  ██║ ╚████╔╝         ║
║      ╚════██║   ██║   ██║   ██║██║  ██║  ╚██╔╝          ║
║      ███████║   ██║   ╚██████╔╝██████╔╝   ██║           ║
║      ╚══════╝   ╚═╝    ╚═════╝ ╚═════╝    ╚═╝           ║
║                                                           ║
║         ██████╗ ██████╗ ██╗███╗   ██╗██████╗            ║
║        ██╔════╝ ██╔══██╗██║████╗  ██║██╔══██╗           ║
║        ██║  ███╗██████╔╝██║██╔██╗ ██║██║  ██║           ║
║        ██║   ██║██╔══██╗██║██║╚██╗██║██║  ██║           ║
║        ╚██████╔╝██║  ██║██║██║ ╚████║██████╔╝           ║
║         ╚═════╝ ╚═╝  ╚═╝╚═╝╚═╝  ╚═══╝╚═════╝            ║
║                                                           ║
║                   ██████╗ ██████╗  ██████╗               ║
║                   ██╔══██╗██╔══██╗██╔════╝               ║
║                   ██████╔╝██████╔╝██║  ███╗              ║
║                   ██╔══██╗██╔═══╝ ██║   ██║              ║
║                   ██║  ██║██║     ╚██████╔╝              ║
║                   ╚═╝  ╚═╝╚═╝      ╚═════╝               ║
║                                                           ║
║              Level Up Your Productivity                   ║
║                                                           ║
╚═══════════════════════════════════════════════════════════╝
        """
        console.print(title, style="bold cyan", justify="center")
        time.sleep(2)
    
    
    def main_menu(self):
        """Main menu loop"""
        while self.running:
            try:
                clear_screen()
                self.show_player_header()
                console.print()
                
                menu = Panel(
                    "[1] 🎯 Start Focus Session\n"
                    "[2] ☕ Start Break\n"
                    "[3] 📊 View Stats\n"
                    "[4] 🏆 Achievements\n"
                    "[5] 📜 Daily Quests\n"
                    "[6] 👤 Character Info\n"
                    "[7] ⚙️  Settings\n"
                    "[8] 🔄 Switch User\n"
                    "[9] 💾 Save & Exit",
                    title="[bold cyan]Main Menu[/bold cyan]",
                    box=box.ROUNDED
                )
                console.print(menu)
                
                choice = Prompt.ask("\nChoose an option", choices=["1", "2", "3", "4", "5", "6", "7", "8", "9"])
                
                if choice == "1":
                    self.start_focus_session()
                elif choice == "2":
                    self.start_break_session()
                elif choice == "3":
                    self.show_stats()
                elif choice == "4":
                    self.show_achievements()
                elif choice == "5":
                    self.show_quests()
                elif choice == "6":
                    self.show_character_info()
                elif choice == "7":
                    self.settings_menu()
                elif choice == "8":
                    self.switch_user()
                elif choice == "9":
                    self.exit_game()
            except KeyboardInterrupt:
                console.print("\n[yellow]⚠️  Use menu option [9] to exit properly[/yellow]")
                time.sleep(2)
            except Exception as e:
                console.print(f"\n[red]⚠️  Error: Something went wrong. Returning to menu...[/red]")
                time.sleep(2)
                # Continue the loop instead of crashing
    
    def switch_user(self):
        """Switch to a different user"""
        clear_screen()
        if Confirm.ask("[yellow]Save current progress and switch user?[/yellow]"):
            try:
                self.game_data.save()
                console.print("[green]✓ Progress saved[/green]")
            except:
                console.print("[yellow]⚠️  Could not save progress[/yellow]")
            
            time.sleep(1)
            
            # Restart the login process
            if self.user_login():
                console.print("[green]✓ User switched successfully![/green]")
                time.sleep(1)
            else:
                console.print("[yellow]⚠️  Could not switch user[/yellow]")
                time.sleep(1)
    
    def show_player_header(self):
        """Display player info header"""
        if not self.game_data.player:
            return
        
        player = self.game_data.player
        
        # Create a table for player info
        table = Table(show_header=False, box=box.SIMPLE, padding=(0, 1))
        table.add_column(style="cyan", justify="right")
        table.add_column(style="white")
        
        # Show username prominently
        table.add_row("👤 User:", f"[bold magenta]{self.game_data.username}[/bold magenta]")
        table.add_row("🎮 Character:", f"[bold]{player.name}[/bold] [{player.active_title}]")
        table.add_row("⭐ Level:", f"[bold yellow]{player.level}[/bold yellow]")
        
        xp_needed = player.xp_for_next_level()
        xp_progress = (player.xp / xp_needed) * 100
        xp_bar = "█" * int(xp_progress / 5) + "░" * (20 - int(xp_progress / 5))
        table.add_row("💫 XP:", f"{player.xp}/{xp_needed} [{xp_bar}]")
        
        table.add_row("🔥 Streak:", f"[bold red]{player.current_streak}[/bold red] days (Best: {player.best_streak})")
        table.add_row("📅 Today:", f"{player.sessions_today} sessions")
        
        console.print(Panel(table, title="[bold cyan]Character Status[/bold cyan]", 
                          border_style="cyan", box=box.ROUNDED))
    
    def start_focus_session(self):
        """Start a work/focus session"""
        clear_screen()
        console.print(Panel("🎯 [bold green]Focus Session Starting[/bold green] 🎯", 
                          box=box.DOUBLE))
        console.print()
        console.print("[yellow]Prepare yourself for deep focus...[/yellow]")
        console.print("[dim]Press Enter to begin (or 'c' to cancel)[/dim]")
        
        response = Prompt.ask("", default="")
        if response.lower() == 'c':
            return
        
        self.run_session(self.work_duration, "work")
    
    def start_break_session(self):
        """Start a break session"""
        clear_screen()
        console.print(Panel("☕ [bold blue]Break Time[/bold blue] ☕", box=box.DOUBLE))
        console.print()
        console.print("[yellow]Time to rest and recharge...[/yellow]")
        console.print("[dim]Press Enter to begin (or 'c' to cancel)[/dim]")
        
        response = Prompt.ask("", default="")
        if response.lower() == 'c':
            return
        
        self.run_session(self.break_duration, "break")
    
    def run_session(self, duration: int, session_type: str):
        """Run a timed session with ability to exit"""
        timer = Timer(duration)
        timer.start()
        self.in_session = True
        
        session_name = "Focus Session" if session_type == "work" else "Break Time"
        session_icon = "🎯" if session_type == "work" else "☕"
        
        # Flags for control
        should_quit = {'value': False}
        paused = {'value': False}
        
        try:
            while timer.is_running and not should_quit['value']:
                clear_screen()
                
                # Show header
                console.print(Panel(f"{session_icon} [bold cyan]{session_name}[/bold cyan] {session_icon}", 
                              box=box.DOUBLE))
                console.print()
                
                # Show timer
                time_display = Text(timer.get_time_string(), style="bold yellow", justify="center")
                if timer.remaining < 60:
                    time_display.stylize("bold red")
                console.print(Panel(time_display, box=box.HEAVY, border_style="yellow"))
                console.print()
                
                # Show progress bar
                progress = timer.get_progress_percent()
                bar_length = 50
                filled = int(bar_length * progress / 100)
                bar = "█" * filled + "░" * (bar_length - filled)
                console.print(f"[cyan]{bar}[/cyan] [bold]{progress:.1f}%[/bold]")
                console.print()
                
                # Show status and controls
                if timer.is_paused:
                    console.print("[yellow]⏸  PAUSED - Press 'r' to resume[/yellow]", justify="center")
                else:
                    console.print("[green]▶  IN PROGRESS[/green]", justify="center")
                
                console.print()
                console.print("[dim]Press: [bold yellow]P[/bold yellow] = Pause/Resume | [bold yellow]Q[/bold yellow] = Quit Session | [bold yellow]M[/bold yellow] = Main Menu[/dim]", justify="center")
                
                # Check for input (non-blocking)
                import select
                import sys
                
                try:
                    if os.name == 'nt':  # Windows
                        import msvcrt
                        if msvcrt.kbhit():
                            key = msvcrt.getch().decode('utf-8').lower()
                            if key == 'p' or key == 'r':
                                if timer.is_paused:
                                    timer.resume()
                                else:
                                    timer.pause()
                            elif key == 'q' or key == 'm':
                                if Confirm.ask("\n[yellow]Quit session without saving progress?[/yellow]"):
                                    should_quit['value'] = True
                                    timer.stop()
                                    break
                    else:  # Unix/Linux/Mac
                        import termios
                        import tty
                        
                        old_settings = termios.tcgetattr(sys.stdin)
                        try:
                            tty.setcbreak(sys.stdin.fileno())
                            if select.select([sys.stdin], [], [], 0.1)[0]:
                                key = sys.stdin.read(1).lower()
                                if key == 'p' or key == 'r':
                                    if timer.is_paused:
                                        timer.resume()
                                    else:
                                        timer.pause()
                                elif key == 'q' or key == 'm':
                                    termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
                                    if Confirm.ask("\n[yellow]Quit session without saving progress?[/yellow]"):
                                        should_quit['value'] = True
                                        timer.stop()
                                        break
                        finally:
                            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
                except Exception as e:
                    # If keyboard handling fails, just continue
                    pass
                
                # Update timer
                if timer.update():
                    break
                
                time.sleep(0.5)
                
        except KeyboardInterrupt:
            clear_screen()
            if Confirm.ask("\n[yellow]Quit session without saving progress?[/yellow]"):
                should_quit['value'] = True
                timer.stop()
            else:
                # Resume the session
                self.run_session(timer.remaining, session_type)
                return
        
        self.in_session = False
        
        # Session complete
        if timer.remaining == 0 and not should_quit['value']:
            clear_screen()
            self.session_complete(duration, session_type)
        else:
            clear_screen()
            console.print("\n[yellow]Session cancelled. No progress saved.[/yellow]")
            time.sleep(2)
    
    def session_complete(self, duration: int, session_type: str):
        """Handle session completion"""
        try:
            console.print(Panel("🎉 [bold green]Session Complete![/bold green] 🎉", 
                              box=box.DOUBLE))
            console.print()
            
            # Create session
            session = Session(duration, session_type)
            
            # Save session to database immediately
            try:
                self.game_data.db.save_session(session)
                self.game_data.sessions.append(session)
            except Exception as e:
                console.print("[yellow]⚠️  Warning: Session not saved to database[/yellow]")
            
            # Update player
            self.game_data.player.complete_session(session)
            
            # Add XP
            level_ups = self.game_data.player.add_xp(session.xp_earned)
            
            console.print(f"[green]✓ +{session.xp_earned} XP earned![/green]")
            
            # Show level ups
            for level_up_msg in level_ups:
                console.print(f"[bold yellow]🎊 {level_up_msg}[/bold yellow]")
            
            # Update quests
            if session_type == "work":
                self.game_data.update_quest_progress(session)
                
                # Check for completed quests
                for quest in self.game_data.quests:
                    if quest.completed and not quest.claimed:
                        console.print(f"[bold cyan]📜 Quest Complete: {quest.name}![/bold cyan]")
            
            # Check achievements
            newly_unlocked = self.game_data.check_achievements()
            for achievement in newly_unlocked:
                console.print(f"[bold magenta]{achievement.icon} Achievement Unlocked: {achievement.name}![/bold magenta]")
                console.print(f"[dim]{achievement.description}[/dim]")
                console.print(f"[green]+{achievement.reward_xp} Bonus XP![/green]")
            
            # Auto save
            try:
                self.game_data.save()
            except Exception as e:
                console.print("[yellow]⚠️  Warning: Progress may not be saved[/yellow]")
            
        except Exception as e:
            console.print("[red]⚠️  Error: Could not process session completion[/red]")
        
        console.print("\n[dim]Press Enter to continue...[/dim]")
        try:
            console.input()
        except:
            time.sleep(2)
    
    def show_stats(self):
        """Display detailed statistics"""
        clear_screen()
        console.print(Panel("📊 [bold cyan]Statistics[/bold cyan] 📊", box=box.DOUBLE))
        console.print()
        
        player = self.game_data.player
        
        # Overall stats
        stats_table = Table(title="[bold]Overall Statistics[/bold]", box=box.ROUNDED)
        stats_table.add_column("Metric", style="cyan")
        stats_table.add_column("Value", style="green", justify="right")
        
        stats_table.add_row("Total Sessions", str(player.total_sessions))
        stats_table.add_row("Total Focus Time", f"{player.get_total_hours():.1f} hours")
        stats_table.add_row("Total Break Time", f"{player.total_break_time / 3600:.1f} hours")
        stats_table.add_row("Current Streak", f"{player.current_streak} days 🔥")
        stats_table.add_row("Best Streak", f"{player.best_streak} days")
        stats_table.add_row("Account Age", self.get_account_age())
        
        console.print(stats_table)
        console.print()
        
        # Last 7 days
        week_stats = self.game_data.get_last_7_days_stats()
        
        week_table = Table(title="[bold]Last 7 Days[/bold]", box=box.ROUNDED)
        week_table.add_column("Date", style="cyan")
        week_table.add_column("Sessions", style="yellow", justify="center")
        week_table.add_column("Hours", style="green", justify="right")
        week_table.add_column("Visual", style="blue")
        
        for date, sessions, hours in week_stats:
            # Create visual bar
            bar_length = int(hours * 5) if hours > 0 else 0
            bar = "█" * min(bar_length, 20)
            
            # Format date
            date_obj = datetime.fromisoformat(date)
            date_str = date_obj.strftime("%a, %b %d")
            
            week_table.add_row(date_str, str(sessions), f"{hours:.1f}h", bar)
        
        console.print(week_table)
        console.print()
        
        console.print("[dim]Press Enter to continue...[/dim]")
        console.input()
    
    def get_account_age(self) -> str:
        """Get formatted account age"""
        created = datetime.fromisoformat(self.game_data.player.created_at)
        age = datetime.now() - created
        
        if age.days == 0:
            return "Today"
        elif age.days == 1:
            return "1 day"
        elif age.days < 30:
            return f"{age.days} days"
        elif age.days < 365:
            months = age.days // 30
            return f"{months} month{'s' if months > 1 else ''}"
        else:
            years = age.days // 365
            return f"{years} year{'s' if years > 1 else ''}"
    
    def show_achievements(self):
        """Display achievements"""
        clear_screen()
        console.print(Panel("🏆 [bold cyan]Achievements[/bold cyan] 🏆", box=box.DOUBLE))
        console.print()
        
        # Count unlocked
        total = len(self.game_data.achievements)
        unlocked_count = sum(1 for a in self.game_data.achievements if a.unlocked)
        
        console.print(f"[bold]Progress: {unlocked_count}/{total} "
                     f"({unlocked_count/total*100:.1f}%)[/bold]\n")
        
        # Group by stat type
        by_type = {}
        for ach in self.game_data.achievements:
            if ach.stat_type not in by_type:
                by_type[ach.stat_type] = []
            by_type[ach.stat_type].append(ach)
        
        type_names = {
            'total_sessions': 'Session Milestones',
            'total_hours': 'Hour Milestones',
            'best_streak': 'Streak Achievements',
            'level': 'Level Achievements'
        }
        
        for stat_type, achievements in by_type.items():
            table = Table(title=f"[bold]{type_names.get(stat_type, stat_type)}[/bold]", 
                         box=box.ROUNDED)
            table.add_column("Icon", style="yellow", width=4)
            table.add_column("Name", style="cyan")
            table.add_column("Description", style="white")
            table.add_column("Status", style="green", justify="center")
            
            for ach in achievements:
                status = "✓ Unlocked" if ach.unlocked else f"🔒 ({ach.requirement})"
                style = "green" if ach.unlocked else "dim"
                
                table.add_row(
                    ach.icon,
                    ach.name,
                    ach.description,
                    status,
                    style=style
                )
            
            console.print(table)
            console.print()
        
        console.print("[dim]Press Enter to continue...[/dim]")
        console.input()
    
    def show_quests(self):
        """Display daily quests"""
        clear_screen()
        console.print(Panel("📜 [bold cyan]Daily Atomic Habits[/bold cyan] 📜", box=box.DOUBLE))
        console.print()
        console.print("[dim]Small consistent actions compound into extraordinary results[/dim]\n")
        
        quests = self.game_data.quests
        
        if not quests:
            console.print("[yellow]No quests available. Creating today's quests...[/yellow]")
            self.game_data.create_daily_quests()
            quests = self.game_data.quests
        
        # Show quest completion summary
        completed_count = sum(1 for q in quests if q.completed)
        total_count = len(quests)
        console.print(f"[bold]Today's Progress: {completed_count}/{total_count} habits completed[/bold]\n")
        
        quest_table = Table(box=box.ROUNDED, show_header=True)
        quest_table.add_column("Habit", style="cyan", width=40)
        quest_table.add_column("Progress", style="yellow", justify="center", width=25)
        quest_table.add_column("Reward", style="green", justify="right", width=10)
        quest_table.add_column("Status", style="white", justify="center", width=12)
        
        for quest in quests:
            # Progress bar
            progress_percent = (quest.progress / quest.requirement) * 100
            bar_length = 15
            filled = int(bar_length * progress_percent / 100)
            bar = "█" * filled + "░" * (bar_length - filled)
            progress_str = f"{quest.progress}/{quest.requirement}\n{bar}"
            
            # Status
            if quest.claimed:
                status = "✓ Claimed"
                style = "dim"
            elif quest.completed:
                status = "🎁 Ready!"
                style = "bold green"
            else:
                status = "In Progress"
                style = "yellow"
            
            # Quest name and description
            quest_info = f"[bold]{quest.name}[/bold]\n[dim]{quest.description}[/dim]"
            
            quest_table.add_row(
                quest_info,
                progress_str,
                f"+{quest.reward_xp} XP",
                status,
                style=style
            )
        
        console.print(quest_table)
        console.print()
        
        # Check for claimable quests
        claimable = [q for q in quests if q.can_claim()]
        if claimable:
            if Confirm.ask("\n[green]You have rewards to claim! Claim now?[/green]"):
                total_xp = 0
                for quest in claimable:
                    xp = quest.claim_reward()
                    total_xp += xp
                    console.print(f"[green]✓ Claimed: {quest.name} (+{xp} XP)[/green]")
                
                level_ups = self.game_data.player.add_xp(total_xp)
                for level_up_msg in level_ups:
                    console.print(f"[bold yellow]🎊 {level_up_msg}[/bold yellow]")
                
                self.game_data.save()
                console.print(f"\n[bold green]Total earned: +{total_xp} XP![/bold green]")
        
        console.print("\n[dim]New quests appear daily at midnight[/dim]")
        console.print("[dim]Press Enter to continue...[/dim]")
        console.input()
    
    def show_character_info(self):
        """Display detailed character information"""
        clear_screen()
        console.print(Panel("👤 [bold cyan]Character Information[/bold cyan] 👤", 
                          box=box.DOUBLE))
        console.print()
        
        player = self.game_data.player
        
        # Basic info
        info_table = Table(show_header=False, box=box.SIMPLE)
        info_table.add_column(style="cyan", justify="right")
        info_table.add_column(style="white")
        
        info_table.add_row("Name:", f"[bold]{player.name}[/bold]")
        info_table.add_row("Level:", f"[bold yellow]{player.level}[/bold yellow]")
        info_table.add_row("Total XP:", f"{player.total_xp:,}")
        info_table.add_row("Current XP:", f"{player.xp}/{player.xp_for_next_level()}")
        
        console.print(Panel(info_table, title="[bold]Basic Info[/bold]", box=box.ROUNDED))
        console.print()
        
        # RPG Stats
        stats_table = Table(title="[bold]Character Stats[/bold]", box=box.ROUNDED)
        stats_table.add_column("Stat", style="cyan")
        stats_table.add_column("Level", style="yellow", justify="right")
        stats_table.add_column("Visual", style="blue")
        
        stats = [
            ("⚡ Focus Power", player.focus_power),
            ("🎯 Discipline", player.discipline),
            ("💪 Endurance", player.endurance),
            ("🧠 Wisdom", player.wisdom)
        ]
        
        for stat_name, stat_value in stats:
            bar = "█" * stat_value + "░" * (20 - min(stat_value, 20))
            stats_table.add_row(stat_name, str(stat_value), bar)
        
        console.print(stats_table)
        console.print()
        
        # Titles
        titles_table = Table(title="[bold]Titles[/bold]", box=box.ROUNDED)
        titles_table.add_column("Title", style="cyan")
        titles_table.add_column("Status", style="green", justify="center")
        
        for title in player.titles:
            status = "★ Active" if title == player.active_title else ""
            titles_table.add_row(title, status)
        
        console.print(titles_table)
        console.print()
        
        # Change title option
        if len(player.titles) > 1:
            if Confirm.ask("Would you like to change your active title?"):
                try:
                    console.print("\n[cyan]Available Titles:[/cyan]")
                    for i, title in enumerate(player.titles, 1):
                        console.print(f"[{i}] {title}")
                    
                    choice = Prompt.ask("Choose a title", 
                                       choices=[str(i) for i in range(1, len(player.titles) + 1)])
                    player.active_title = player.titles[int(choice) - 1]
                    console.print(f"\n[green]✓ Title changed to: {player.active_title}[/green]")
                    self.game_data.save()
                    time.sleep(1)
                except Exception as e:
                    console.print("[red]⚠️  Error: Could not change title[/red]")
                    time.sleep(1)
        
        console.print("\n[dim]Press Enter to continue...[/dim]")
        console.input()
    
    def settings_menu(self):
        """Settings menu"""
        while True:
            clear_screen()
            console.print(Panel("⚙️  [bold cyan]Settings[/bold cyan] ⚙️", box=box.DOUBLE))
            console.print()
            
            settings_table = Table(show_header=False, box=box.SIMPLE)
            settings_table.add_column(style="cyan", justify="right")
            settings_table.add_column(style="white")
            
            settings_table.add_row("Work Duration:", f"{self.work_duration // 60} minutes")
            settings_table.add_row("Break Duration:", f"{self.break_duration // 60} minutes")
            settings_table.add_row("Long Break Duration:", f"{self.long_break_duration // 60} minutes")
            
            console.print(settings_table)
            console.print()
            
            menu = Panel(
                "[1] Change Work Duration\n"
                "[2] Change Break Duration\n"
                "[3] Change Long Break Duration\n"
                "[4] Reset All Settings\n"
                "[5] Back to Main Menu",
                title="[bold cyan]Options[/bold cyan]",
                box=box.ROUNDED
            )
            console.print(menu)
            
            choice = Prompt.ask("\nChoose an option", choices=["1", "2", "3", "4", "5"])
            
            if choice == "1":
                try:
                    minutes_str = Prompt.ask("Enter work duration in minutes", default="25")
                    minutes = int(float(minutes_str))  # Convert to int, handle floats
                    if minutes < 1 or minutes > 180:
                        console.print("[red]⚠️  Error: Please enter a number between 1 and 180 minutes[/red]")
                        time.sleep(2)
                    else:
                        self.work_duration = minutes * 60
                        console.print(f"[green]✓ Work duration set to {minutes} minutes[/green]")
                        time.sleep(1)
                except (ValueError, TypeError):
                    console.print("[red]⚠️  Error: Please enter a valid number[/red]")
                    time.sleep(2)
            elif choice == "2":
                try:
                    minutes_str = Prompt.ask("Enter break duration in minutes", default="5")
                    minutes = int(float(minutes_str))
                    if minutes < 1 or minutes > 60:
                        console.print("[red]⚠️  Error: Please enter a number between 1 and 60 minutes[/red]")
                        time.sleep(2)
                    else:
                        self.break_duration = minutes * 60
                        console.print(f"[green]✓ Break duration set to {minutes} minutes[/green]")
                        time.sleep(1)
                except (ValueError, TypeError):
                    console.print("[red]⚠️  Error: Please enter a valid number[/red]")
                    time.sleep(2)
            elif choice == "3":
                try:
                    minutes_str = Prompt.ask("Enter long break duration in minutes", default="15")
                    minutes = int(float(minutes_str))
                    if minutes < 1 or minutes > 120:
                        console.print("[red]⚠️  Error: Please enter a number between 1 and 120 minutes[/red]")
                        time.sleep(2)
                    else:
                        self.long_break_duration = minutes * 60
                        console.print(f"[green]✓ Long break duration set to {minutes} minutes[/green]")
                        time.sleep(1)
                except (ValueError, TypeError):
                    console.print("[red]⚠️  Error: Please enter a valid number[/red]")
                    time.sleep(2)
            elif choice == "4":
                if Confirm.ask("Reset all settings to default?"):
                    self.work_duration = 25 * 60
                    self.break_duration = 5 * 60
                    self.long_break_duration = 15 * 60
                    console.print("[green]✓ Settings reset to default[/green]")
                    time.sleep(1)
            elif choice == "5":
                break
    
    def exit_game(self):
        """Save and exit"""
        clear_screen()
        console.print(Panel("💾 [bold cyan]Saving Game...[/bold cyan] 💾", box=box.DOUBLE))
        
        self.game_data.save()
        self.game_data.close()  # Close database connection
        
        console.print("\n[green]Game saved successfully![/green]")
        console.print("\n[yellow]Thank you for grinding! See you next time! 🎮[/yellow]")
        
        # Show session summary
        player = self.game_data.player
        console.print(f"\n[cyan]Session Summary:[/cyan]")
        console.print(f"Level: {player.level} | Total XP: {player.total_xp:,}")
        console.print(f"Total Sessions: {player.total_sessions}")
        console.print(f"Total Focus Time: {player.get_total_hours():.1f} hours")
        console.print(f"Current Streak: {player.current_streak} days 🔥")
        
        console.print("\n[dim]Press Enter to exit...[/dim]")
        console.input()
        
        self.running = False


def main():
    """Main entry point"""
    game = None
    try:
        game = StudyGrindRPG()
        game.start()
    except KeyboardInterrupt:
        console.print("\n\n[yellow]⚠️  Interrupted[/yellow]")
        if game and game.game_data:
            try:
                game.game_data.save()
                game.game_data.close()
                console.print("[green]✓ Progress saved[/green]")
            except:
                console.print("[yellow]⚠️  Could not save[/yellow]")
    except Exception as e:
        console.print(f"\n[red]⚠️  Error: Something went wrong[/red]")
        if game and game.game_data:
            try:
                game.game_data.close()
            except:
                pass
    finally:
        if game and game.game_data:
            try:
                game.game_data.close()
            except:
                pass
        console.print("\n[dim]Press Enter to exit...[/dim]")
        try:
            console.input()
        except:
            time.sleep(2)


if __name__ == "__main__":
    main()
