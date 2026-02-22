import random
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum
import sys
import time
from datetime import datetime
import json
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# -----------------------------
# Friendly Enums and Constants
# -----------------------------
class GameChoice(Enum):
    """Enum for game choices with friendly names and emojis."""
    ROCK = ("rock", "🪨", "Rock")
    PAPER = ("paper", "📄", "Paper")
    SCISSORS = ("scissors", "✂️", "Scissors")

    def __init__(self, value, emoji, display_name):
        self._value_ = value
        self.emoji = emoji
        self.display_name = display_name

    @property
    def value(self):
        return self._value_

    @classmethod
    def values(cls) -> List[str]:
        return [choice.value for choice in cls]

    @classmethod
    def from_value(cls, value: str) -> 'GameChoice':
        """Get enum member from string value."""
        for choice in cls:
            if choice.value == value:
                return choice
        raise ValueError(f"Invalid choice: {value}")

    def __str__(self):
        return f"{self.emoji} {self.display_name}"


class GameResult(Enum):
    """Enum for game results with friendly messages."""
    WIN = ("win", "🎉", "You won!", "Victory is yours!")
    LOSE = ("lose", "😢", "You lost!", "Better luck next time!")
    TIE = ("tie", "🤝", "It's a tie!", "Great minds think alike!")

    def __init__(self, value, emoji, message, fun_message):
        self._value_ = value
        self.emoji = emoji
        self.message = message
        self.fun_message = fun_message

    @property
    def value(self):
        return self._value_


# -----------------------------
# Abstract Base Classes
# -----------------------------
class GameRuleStrategy(ABC):
    """Strategy pattern interface for game rules."""

    @abstractmethod
    def determine_winner(self, player_choice: GameChoice, computer_choice: GameChoice) -> GameResult:
        """Determine the winner based on game rules."""
        pass


class ScoreStorage(ABC):
    """Interface for score storage implementations."""

    @abstractmethod
    def save_score(self, scoreboard: 'ScoreBoard') -> None:
        """Save scoreboard data."""
        pass

    @abstractmethod
    def load_score(self, player_name: str) -> Optional['ScoreBoard']:
        """Load scoreboard data for a player."""
        pass

    @abstractmethod
    def get_leaderboard(self) -> List[Dict[str, Any]]:
        """Get top players' leaderboard."""
        pass


# -----------------------------
# Game Rules Implementation
# -----------------------------
class RockPaperScissorsRules(GameRuleStrategy):
    """Friendly implementation of Rock-Paper-Scissors rules."""

    def __init__(self):
        self._winning_cases = {
            GameChoice.ROCK: GameChoice.SCISSORS,
            GameChoice.PAPER: GameChoice.ROCK,
            GameChoice.SCISSORS: GameChoice.PAPER,
        }

        # Fun messages for different matchups
        self.matchup_messages = {
            (GameChoice.ROCK, GameChoice.SCISSORS): "Rock crushes scissors! 💥",
            (GameChoice.PAPER, GameChoice.ROCK): "Paper covers rock! 📦",
            (GameChoice.SCISSORS, GameChoice.PAPER): "Scissors cut paper! ✂️",
            (GameChoice.ROCK, GameChoice.PAPER): "Paper covers rock! (Computer wins) 📦",
            (GameChoice.SCISSORS, GameChoice.ROCK): "Rock crushes scissors! (Computer wins) 💥",
            (GameChoice.PAPER, GameChoice.SCISSORS): "Scissors cut paper! (Computer wins) ✂️",
        }

    def determine_winner(self, player_choice: GameChoice, computer_choice: GameChoice) -> GameResult:
        if player_choice == computer_choice:
            return GameResult.TIE

        if self._winning_cases[player_choice] == computer_choice:
            return GameResult.WIN

        return GameResult.LOSE

    def get_matchup_message(self, player_choice: GameChoice, computer_choice: GameChoice) -> str:
        """Get a fun message for the matchup."""
        key = (player_choice, computer_choice)
        if key in self.matchup_messages:
            return self.matchup_messages[key]

        # Reverse the tuple for computer win messages
        reverse_key = (computer_choice, player_choice)
        if reverse_key in self.matchup_messages:
            return self.matchup_messages[reverse_key]

        return "Interesting choice!"


# -----------------------------
# Friendly ScoreBoard Model
# -----------------------------
@dataclass
class ScoreBoard:
    """Domain model for score tracking with friendly features."""
    player_name: str
    wins: int = 0
    losses: int = 0
    ties: int = 0
    game_history: List[Dict[str, Any]] = field(default_factory=list)
    join_date: datetime = field(default_factory=datetime.now)
    last_played: Optional[datetime] = None
    favorite_choice: Optional[str] = None
    win_streak: int = 0
    current_streak: int = 0

    def update(self, result: GameResult, player_choice: GameChoice, computer_choice: GameChoice) -> None:
        """Update score based on game result with streak tracking."""
        # Update streak
        if result == GameResult.WIN:
            self.wins += 1
            self.current_streak = self.current_streak + 1 if self.current_streak >= 0 else 1
            self.win_streak = max(self.win_streak, self.current_streak)
        elif result == GameResult.LOSE:
            self.losses += 1
            self.current_streak = self.current_streak - 1 if self.current_streak <= 0 else -1
        else:  # TIE
            self.ties += 1
            # Streak continues but doesn't increase/decrease

        # Update favorite choice
        self._update_favorite_choice(player_choice)

        # Update last played
        self.last_played = datetime.now()

        # Record game history with friendly format
        self.game_history.append({
            'timestamp': datetime.now().isoformat(),
            'player_choice': player_choice.value,
            'player_emoji': player_choice.emoji,
            'computer_choice': computer_choice.value,
            'computer_emoji': computer_choice.emoji,
            'result': result.value,
            'result_emoji': result.emoji
        })

        # Keep only last 20 games
        if len(self.game_history) > 20:
            self.game_history = self.game_history[-20:]

        logger.info(f"🎮 Score updated for {self.player_name}: {result.value}")

    def _update_favorite_choice(self, choice: GameChoice) -> None:
        """Update player's favorite choice based on usage."""
        if not self.game_history:
            return

        # Count choices
        choice_counts = {}
        for game in self.game_history:
            player_choice = game['player_choice']
            choice_counts[player_choice] = choice_counts.get(player_choice, 0) + 1

        # Add current choice
        choice_counts[choice.value] = choice_counts.get(choice.value, 0) + 1

        # Find most used
        favorite = max(choice_counts.items(), key=lambda x: x[1])
        self.favorite_choice = favorite[0]

    @property
    def total_games(self) -> int:
        """Calculate total games played."""
        return self.wins + self.losses + self.ties

    @property
    def win_percentage(self) -> float:
        """Calculate win percentage."""
        if self.total_games == 0:
            return 0.0
        return (self.wins / self.total_games) * 100

    @property
    def performance_rating(self) -> str:
        """Get a fun performance rating."""
        percentage = self.win_percentage

        if percentage >= 80:
            return "🏆 ROCK PAPER SCISSORS LEGEND! 🏆"
        elif percentage >= 60:
            return "🌟 Master Player! 🌟"
        elif percentage >= 40:
            return "👍 Solid Player! 👍"
        elif percentage >= 20:
            return "🌱 Growing Player! 🌱"
        else:
            return "🦉 Learning the Ropes! 🦉"

    @property
    def streak_message(self) -> str:
        """Get a fun message about current streak."""
        if self.current_streak >= 3:
            return f"🔥 ON FIRE! {self.current_streak} wins in a row! 🔥"
        elif self.current_streak <= -3:
            return f"😅 Tough luck! {abs(self.current_streak)} losses in a row! You'll get them next time!"
        elif self.current_streak > 0:
            return f"✨ {self.current_streak} win{'s' if self.current_streak > 1 else ''} in a row! ✨"
        elif self.current_streak < 0:
            return f"💪 {abs(self.current_streak)} loss{'es' if abs(self.current_streak) > 1 else ''} - time for a comeback!"
        else:
            return "🎯 Let's start a streak!"

    def get_friendly_summary(self) -> Dict[str, Any]:
        """Get score summary with friendly formatting."""
        favorite = None
        if self.favorite_choice:
            try:
                fav_choice = GameChoice.from_value(self.favorite_choice)
                favorite = f"{fav_choice.emoji} {fav_choice.display_name}"
            except ValueError:
                favorite = self.favorite_choice

        return {
            'player_name': self.player_name,
            'wins': self.wins,
            'losses': self.losses,
            'ties': self.ties,
            'total_games': self.total_games,
            'win_percentage': round(self.win_percentage, 2),
            'performance_rating': self.performance_rating,
            'streak_message': self.streak_message,
            'win_streak': self.win_streak,
            'favorite_choice': favorite,
            'join_date': self.join_date.strftime("%B %d, %Y"),
            'last_played': self.last_played.strftime("%B %d, %Y at %I:%M %p") if self.last_played else "Never",
            'game_history': self.game_history[-5:]  # Last 5 games for quick view
        }

    def __str__(self) -> str:
        """Friendly string representation."""
        s = self.get_friendly_summary()

        # Create a fun ASCII art scoreboard
        return f"""
╔══════════════════════════════════════════════════════════╗
║                   🎮 SCOREBOARD 🎮                       ║
╠══════════════════════════════════════════════════════════╣
║  Player: {s['player_name']:<42} ║
║  Member since: {s['join_date']:<36} ║
╠══════════════════════════════════════════════════════════╣
║  🏆 Wins:  {s['wins']:<3}   😢 Losses: {s['losses']:<3}   🤝 Ties: {s['ties']:<3}        ║
║  📊 Total Games: {s['total_games']:<3}   📈 Win Rate: {s['win_percentage']}%        ║
╠══════════════════════════════════════════════════════════╣
║  {s['performance_rating']:<52} ║
║  {s['streak_message']:<52} ║
╠══════════════════════════════════════════════════════════╣
║  ⭐ Favorite Choice: {s['favorite_choice'] if s['favorite_choice'] else '🤔 Still deciding':<33} ║
║  🔥 Best Win Streak: {s['win_streak']:<3} games                               ║
║  🕐 Last Played: {s['last_played']:<34} ║
╚══════════════════════════════════════════════════════════╝
"""


# -----------------------------
# Game Engine
# -----------------------------
class GameEngine:
    """Friendly game engine service."""

    def __init__(self, rule_strategy: GameRuleStrategy, random_generator: Optional[random.Random] = None):
        self._rule_strategy = rule_strategy
        self._random = random_generator or random.Random()
        self._logger = logging.getLogger(f"{__name__}.GameEngine")

    def get_computer_choice(self) -> GameChoice:
        """Generate computer's choice with a little personality."""
        choices = list(GameChoice)

        # Add a tiny bit of "personality" - computer sometimes favors certain choices
        # But keep it mostly random
        if self._random.random() < 0.1:  # 10% chance of "personality" pick
            # Computer "remembers" last choice? No, just for fun
            pass

        return self._random.choice(choices)

    def play_round(self, player_choice: GameChoice) -> tuple[GameChoice, GameResult, str]:
        """
        Play a single round with friendly messages.

        Returns:
            Tuple of (computer_choice, result, matchup_message)
        """
        computer_choice = self.get_computer_choice()
        result = self._rule_strategy.determine_winner(player_choice, computer_choice)
        matchup_message = self._rule_strategy.get_matchup_message(player_choice, computer_choice)

        self._logger.debug(f"Round played - Player: {player_choice.value}, "
                           f"Computer: {computer_choice.value}, Result: {result.value}")

        return computer_choice, result, matchup_message


# -----------------------------
# Friendly File Storage
# -----------------------------
class FriendlyFileScoreStorage(ScoreStorage):
    """File-based storage with friendly features."""

    def __init__(self, filepath: str = "rock_paper_scissors_scores.json"):
        self.filepath = filepath
        self._logger = logging.getLogger(f"{__name__}.FriendlyFileScoreStorage")

    def save_score(self, scoreboard: ScoreBoard) -> None:
        """Save scoreboard to file with friendly format."""
        try:
            data = self._to_dict(scoreboard)

            # Load existing data
            existing_data = self._load_all_scores()
            existing_data[scoreboard.player_name.lower()] = data

            # Save back to file
            with open(self.filepath, 'w') as f:
                json.dump(existing_data, f, indent=2, default=str)

            self._logger.info(f"💾 Score saved for {scoreboard.player_name}")
        except Exception as e:
            self._logger.error(f"Failed to save score: {e}")

    def load_score(self, player_name: str) -> Optional[ScoreBoard]:
        """Load scoreboard for a specific player."""
        try:
            all_scores = self._load_all_scores()
            key = player_name.lower()

            if key in all_scores:
                data = all_scores[key]
                return self._from_dict(data)
        except Exception as e:
            self._logger.error(f"Failed to load score: {e}")

        return None

    def get_leaderboard(self) -> List[Dict[str, Any]]:
        """Get top players by win percentage (minimum 5 games)."""
        try:
            all_scores = self._load_all_scores()
            players = []

            for data in all_scores.values():
                total = data.get('wins', 0) + data.get('losses', 0) + data.get('ties', 0)
                if total >= 5:  # Only consider players with at least 5 games
                    win_pct = (data.get('wins', 0) / total) * 100 if total > 0 else 0
                    players.append({
                        'name': data.get('player_name', 'Unknown'),
                        'wins': data.get('wins', 0),
                        'losses': data.get('losses', 0),
                        'ties': data.get('ties', 0),
                        'total': total,
                        'win_percentage': round(win_pct, 2)
                    })

            # Sort by win percentage
            players.sort(key=lambda x: x['win_percentage'], reverse=True)
            return players[:10]  # Top 10

        except Exception as e:
            self._logger.error(f"Failed to get leaderboard: {e}")
            return []

    def _to_dict(self, scoreboard: ScoreBoard) -> Dict[str, Any]:
        """Convert ScoreBoard to dictionary for storage."""
        return {
            'player_name': scoreboard.player_name,
            'wins': scoreboard.wins,
            'losses': scoreboard.losses,
            'ties': scoreboard.ties,
            'join_date': scoreboard.join_date.isoformat() if scoreboard.join_date else None,
            'last_played': scoreboard.last_played.isoformat() if scoreboard.last_played else None,
            'favorite_choice': scoreboard.favorite_choice,
            'win_streak': scoreboard.win_streak,
            'current_streak': scoreboard.current_streak,
            'game_history': scoreboard.game_history
        }

    def _from_dict(self, data: Dict[str, Any]) -> ScoreBoard:
        """Create ScoreBoard from dictionary."""
        # Parse dates if they exist
        join_date = None
        if data.get('join_date'):
            try:
                join_date = datetime.fromisoformat(data['join_date'])
            except (ValueError, TypeError):
                join_date = datetime.now()

        last_played = None
        if data.get('last_played'):
            try:
                last_played = datetime.fromisoformat(data['last_played'])
            except (ValueError, TypeError):
                last_played = None

        return ScoreBoard(
            player_name=data.get('player_name', 'Unknown'),
            wins=data.get('wins', 0),
            losses=data.get('losses', 0),
            ties=data.get('ties', 0),
            game_history=data.get('game_history', []),
            join_date=join_date or datetime.now(),
            last_played=last_played,
            favorite_choice=data.get('favorite_choice'),
            win_streak=data.get('win_streak', 0),
            current_streak=data.get('current_streak', 0)
        )

    def _load_all_scores(self) -> Dict[str, Any]:
        """Load all scores from file."""
        if not os.path.exists(self.filepath):
            return {}

        try:
            with open(self.filepath, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            self._logger.warning("📁 No score file found or corrupted, starting fresh")
            return {}


# -----------------------------
# Friendly Game Controller
# -----------------------------
class FriendlyGameController:
    """Friendly facade for game operations."""

    def __init__(self, game_engine: GameEngine, score_storage: ScoreStorage):
        self._game_engine = game_engine
        self._score_storage = score_storage
        self._current_scoreboard: Optional[ScoreBoard] = None
        self._logger = logging.getLogger(f"{__name__}.FriendlyGameController")

    def start_new_game(self, player_name: str) -> Dict[str, Any]:
        """Start a new game session with a welcome message."""
        # Try to load existing score
        existing_score = self._score_storage.load_score(player_name)

        if existing_score:
            self._current_scoreboard = existing_score
            welcome_back = self._get_welcome_back_message()
            logger.info(f"👋 Welcome back {player_name}")

            return {
                'is_new_player': False,
                'scoreboard': self._current_scoreboard,
                'welcome_message': welcome_back,
                'fun_fact': self._get_fun_fact()
            }
        else:
            self._current_scoreboard = ScoreBoard(player_name=player_name)
            logger.info(f"🎉 New player joined: {player_name}")

            return {
                'is_new_player': True,
                'scoreboard': self._current_scoreboard,
                'welcome_message': f"Welcome to the game, {player_name}! 🎮",
                'tip': "Remember: Rock crushes Scissors, Scissors cuts Paper, Paper covers Rock!"
            }

    def play_round(self, player_choice_str: str) -> Dict[str, Any]:
        """
        Play a round with friendly feedback.
        """
        if not self._current_scoreboard:
            raise ValueError("No active game. Please start a new game first!")

        # Validate and convert player choice
        try:
            player_choice = GameChoice.from_value(player_choice_str.lower())
        except ValueError:
            valid = ", ".join(GameChoice.values())
            raise ValueError(f"Oops! '{player_choice_str}' isn't valid. Please choose: {valid}")

        # Play round
        computer_choice, result, matchup_message = self._game_engine.play_round(player_choice)

        # Update score
        self._current_scoreboard.update(result, player_choice, computer_choice)

        # Save after each round
        self._score_storage.save_score(self._current_scoreboard)

        # Generate fun response messages
        encouragement = self._get_encouragement(result)
        trash_talk = self._get_trash_talk(result) if result == GameResult.LOSE else None

        return {
            'player_choice': str(player_choice),
            'computer_choice': str(computer_choice),
            'result': result,
            'matchup_message': matchup_message,
            'encouragement': encouragement,
            'trash_talk': trash_talk,
            'score_summary': self._current_scoreboard.get_friendly_summary()
        }

    def get_leaderboard(self) -> List[Dict[str, Any]]:
        """Get friendly leaderboard."""
        return self._score_storage.get_leaderboard()

    def end_game(self) -> ScoreBoard:
        """End current game session."""
        if self._current_scoreboard:
            self._score_storage.save_score(self._current_scoreboard)
            final_score = self._current_scoreboard
            self._current_scoreboard = None
            return final_score
        raise ValueError("No active game to end!")

    def _get_welcome_back_message(self) -> str:
        """Generate a friendly welcome back message."""
        messages = [
            "Welcome back, champion! 🏆",
            "Look who's back for more! 😎",
            "Ready to defend your title? 👊",
            "The legend returns! ⭐",
            "Back for another round? Let's go! 🎮"
        ]
        return random.choice(messages)

    def _get_fun_fact(self) -> str:
        """Get a random fun fact about RPS."""
        facts = [
            "Did you know? Rock Paper Scissors originated in China around 1600! 📜",
            "Fun fact: There's a World Rock Paper Scissors Championship! 🌍",
            "Pro tip: Statistics show beginners often choose Rock first! 🪨",
            "Did you know? Some tournaments use 'best of 3' or 'best of 5' formats! 🏆",
            "Fun fact: In some countries, it's called 'Rock, Paper, Scissors, Lizard, Spock'! 🦎",
            "Strategy tip: People tend to repeat winning moves! 🧠"
        ]
        return random.choice(facts)

    def _get_encouragement(self, result: GameResult) -> str:
        """Get encouraging message based on result."""
        if result == GameResult.WIN:
            messages = [
                "Awesome move! 🎯",
                "You're on fire! 🔥",
                "Excellent strategy! 🧠",
                "Nobody beats you! 💪",
                "Champion move! 👑"
            ]
        elif result == GameResult.TIE:
            messages = [
                "Great minds think alike! 🧠",
                "Excellent defense! 🛡️",
                "So close! Next time! ✨",
                "Great play! 🤝",
                "You're reading my mind! 🔮"
            ]
        else:  # LOSE
            messages = [
                "Good try! You'll get the next one! 💪",
                "Almost had it! Keep going! 🌟",
                "Don't give up! You're doing great! 🎯",
                "Learning from losses makes you stronger! 📚",
                "The comeback is coming! 🔥"
            ]

        return random.choice(messages)

    def _get_trash_talk(self, result: GameResult) -> Optional[str]:
        """Get friendly trash talk for losses."""
        if result != GameResult.LOSE:
            return None

        messages = [
            "The computer wins this round! 🤖",
            "Beep boop! Computer victory! 💻",
            "Nice try, human! 😄",
            "The machines are taking over! 🤖",
            "My circuits are superior! ⚡"
        ]

        return random.choice(messages)


# -----------------------------
# Super Friendly Console Interface
# -----------------------------
class SuperFriendlyConsoleInterface:
    """Ultra-friendly console interface with animations and personality."""

    def __init__(self, game_controller: FriendlyGameController):
        self._game_controller = game_controller
        self._logger = logging.getLogger(f"{__name__}.SuperFriendlyConsoleInterface")
        self.player_name = None

    def run(self) -> None:
        """Main game loop with friendly atmosphere."""
        try:
            self._display_splash_screen()

            # Get player name with personality
            self.player_name = self._get_player_name_with_personality()

            # Start game session with welcome
            start_info = self._game_controller.start_new_game(self.player_name)
            self._display_welcome(start_info)

            # Show quick tutorial for new players
            if start_info['is_new_player']:
                self._show_quick_tutorial()

            # Show leaderboard occasionally
            self._maybe_show_leaderboard()

            # Main game loop
            round_number = 1
            while True:
                self._play_round(round_number)

                if not self._ask_play_again():
                    break

                round_number += 1
                self._show_round_transition(round_number)

            # End game and show grand finale
            final_score = self._game_controller.end_game()
            self._display_grand_finale(final_score)

        except KeyboardInterrupt:
            self._handle_friendly_shutdown()
        except Exception as e:
            self._handle_friendly_error(e)

    def _display_splash_screen(self) -> None:
        """Display an awesome splash screen."""
        splash = """
╔═══════════════════════════════════════════════════════════════════╗
║                                                                   ║
║                   🎮  ROCK • PAPER • SCISSORS  🎮                 ║
║                                                                    ║
║                    ⭐ The Friendliest Game Ever! ⭐               ║
║                                                                   ║
║                      🪨  vs  📄  vs  ✂️                           ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝
"""
        print(splash)
        self._typewriter_effect("Loading game", 0.05)
        print("...", end="", flush=True)
        time.sleep(0.5)
        print(" Ready to play! 🎉\n")
        time.sleep(0.5)

    def _typewriter_effect(self, text: str, delay: float = 0.03) -> None:
        """Print text with typewriter effect."""
        for char in text:
            print(char, end='', flush=True)
            time.sleep(delay)
        print()

    def _get_player_name_with_personality(self) -> str:
        """Get player name with friendly interaction."""
        print("\n🌟 Let's get to know you! 🌟\n")

        # Random fun name prompts
        prompts = [
            "What should I call you, brave player? ",
            "Enter your gaming alias: ",
            "Who's playing today? ",
            "Your name, please: ",
            "I'm Computer, what's your name? "
        ]

        while True:
            name = input(random.choice(prompts)).strip()

            if not name:
                print("🤔 Hmm, I didn't catch that. What's your name?")
                continue

            if len(name) > 50:
                print("😮 That's a long name! Can I call you something shorter?")
                continue

            # Random friendly response
            responses = [
                f"✨ What a great name, {name}! ✨",
                f"🎮 Nice to meet you, {name}!",
                f"⭐ {name}... I like it!",
                f"🌟 Welcome, {name}! You seem cool!"
            ]
            print(random.choice(responses))
            time.sleep(0.5)

            return name

    def _display_welcome(self, start_info: Dict[str, Any]) -> None:
        """Display warm welcome message."""
        scoreboard = start_info['scoreboard']

        print("\n" + "~" * 50)
        print(start_info['welcome_message'])

        if start_info['is_new_player']:
            print(f"\n💡 {start_info['tip']}")
        else:
            print(f"\n{scoreboard}")

            if 'fun_fact' in start_info:
                print(f"\n📚 {start_info['fun_fact']}")

        print("~" * 50 + "\n")
        time.sleep(1)

    def _show_quick_tutorial(self) -> None:
        """Show a quick tutorial for new players."""
        print("\n📖 QUICK TUTORIAL 📖")
        print("─" * 30)
        print("To play, just type:")
        print("  🪨  'rock'     - Rock crushes Scissors")
        print("  📄  'paper'    - Paper covers Rock")
        print("  ✂️  'scissors' - Scissors cut Paper")
        print("\nIt's that simple! Ready to play? 🎮")
        print("─" * 30 + "\n")
        time.sleep(1.5)

    def _maybe_show_leaderboard(self) -> None:
        """Show leaderboard occasionally (20% chance)."""
        if random.random() < 0.2:  # 20% chance
            leaderboard = self._game_controller.get_leaderboard()
            if leaderboard:
                self._display_leaderboard(leaderboard)

    def _display_leaderboard(self, leaderboard: List[Dict[str, Any]]) -> None:
        """Display friendly leaderboard."""
        print("\n🏆 TOP PLAYERS 🏆")
        print("─" * 40)

        for i, player in enumerate(leaderboard[:5], 1):
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "📊"
            print(f"{medal} {i}. {player['name']:<15} "
                  f"W:{player['wins']} L:{player['losses']} "
                  f"({player['win_percentage']}% wins)")

        print("─" * 40 + "\n")
        time.sleep(1)

    def _play_round(self, round_number: int) -> None:
        """Execute a single round with flair."""
        print(f"\n{'=' * 20} ROUND {round_number} {'=' * 20}")

        # Get player choice with fun prompt
        player_choice = self._get_player_choice_with_flair()

        # Show "thinking" animation
        self._show_thinking_animation()

        # Play round
        try:
            result = self._game_controller.play_round(player_choice)
            self._display_round_result_with_flair(result)

        except ValueError as e:
            print(f"\n😅 Oops! {e}")
            print("Let's try that again!\n")
            self._play_round(round_number)  # Retry same round

    def _get_player_choice_with_flair(self) -> str:
        """Get player choice with visual flair."""
        print("\n🤔 What's your move?")
        print("  🪨  [1] Rock")
        print("  📄  [2] Paper")
        print("  ✂️  [3] Scissors")

        # Choice mapping
        choice_map = {
            '1': 'rock', 'rock': 'rock',
            '2': 'paper', 'paper': 'paper',
            '3': 'scissors', 'scissors': 'scissors'
        }

        while True:
            choice = input("\n👉 Your choice (1/2/3 or name): ").lower().strip()

            if choice in choice_map:
                return choice_map[choice]

            print("😕 Hmm, not sure what that means. Try 'rock', 'paper', 'scissors' or 1, 2, 3!")

    def _show_thinking_animation(self) -> None:
        """Show computer thinking animation."""
        print("\n🤖 Computer is thinking", end="")
        for _ in range(3):
            time.sleep(0.3)
            print(".", end="", flush=True)
        print(" 🤔")
        time.sleep(0.3)

    def _display_round_result_with_flair(self, result: Dict[str, Any]) -> None:
        """Display round results with excitement."""
        print("\n" + "─" * 40)
        print(f"🎯 YOU:      {result['player_choice']}")
        print(f"💻 COMPUTER: {result['computer_choice']}")
        print("─" * 40)

        # Dramatic pause
        time.sleep(0.5)

        # Show matchup message
        print(f"\n📢 {result['matchup_message']}")
        time.sleep(0.5)

        # Show result with emphasis
        result_obj = result['result']
        print(f"\n{result_obj.emoji} {result_obj.message} {result_obj.emoji}")

        if result['trash_talk']:
            print(f"💬 {result['trash_talk']}")

        print(f"\n💪 {result['encouragement']}")

        # Show quick score update
        score = result['score_summary']
        print(f"\n📊 SCORE: 🏆 {score['wins']}  |  😢 {score['losses']}  |  🤝 {score['ties']}")

        if score['win_streak'] >= 3:
            print(f"🔥 STREAK: {score['win_streak']} wins in a row! 🔥")

        print("─" * 40)

    def _ask_play_again(self) -> bool:
        """Ask if player wants to play again with personality."""
        print("\n" + "🎮" * 15)

        # Random fun prompts
        prompts = [
            "Ready for another round? (y/n): ",
            "One more game? (y/n): ",
            "Keep playing? (y/n): ",
            "Want to try again? (y/n): ",
            "Another exciting round? (y/n): "
        ]

        while True:
            answer = input(random.choice(prompts)).lower().strip()

            if answer in ('y', 'yes', 'yeah', 'yep', 'sure', 'ok'):
                print("🎉 Awesome! Let's go!")
                return True
            if answer in ('n', 'no', 'nope', 'nah', 'stop'):
                return False

            print("😊 Just a simple 'y' or 'n' works!")

    def _show_round_transition(self, next_round: int) -> None:
        """Show transition to next round."""
        print(f"\n✨ GET READY FOR ROUND {next_round}! ✨")
        time.sleep(0.5)

    def _display_grand_finale(self, scoreboard: ScoreBoard) -> None:
        """Display grand finale with celebration."""
        print("\n" + "🎉" * 25)
        print("🎮 GAME COMPLETE! 🎮")
        print("🎉" * 25)

        print(scoreboard)

        # Random farewell messages
        farewells = [
            f"\nThanks for playing, {self.player_name}! You're awesome! 🌟",
            f"\nCome back anytime, {self.player_name}! 👋",
            f"\nIt was a pleasure playing with you, {self.player_name}! 🎮",
            f"\nUntil next time, {self.player_name}! Stay awesome! ✨"
        ]
        print(random.choice(farewells))

        # Show leaderboard
        leaderboard = self._game_controller.get_leaderboard()
        if leaderboard:
            print("\n🏆 FINAL LEADERBOARD 🏆")
            for i, player in enumerate(leaderboard[:3], 1):
                medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉"
                print(f"{medal} {player['name']}: {player['wins']} wins ({player['win_percentage']}%)")

        print("\n" + "🎉" * 25)

    def _handle_friendly_shutdown(self) -> None:
        """Handle Ctrl+C gracefully and friendly."""
        print("\n\n👋 Oh, leaving so soon?")

        if self._game_controller._current_scoreboard:
            print("💾 Let me save your progress...")
            final_score = self._game_controller.end_game()
            print(f"✅ Saved! You've played {final_score.total_games} games.")
            print(f"Your win rate: {final_score.win_percentage:.1f}%")

        print("\nCome back anytime! Take care! 🌟")

    def _handle_friendly_error(self, error: Exception) -> None:
        """Handle errors in a friendly way."""
        self._logger.error(f"Unexpected error: {error}", exc_info=True)
        print("\n😅 Oops! Something unexpected happened!")
        print("Don't worry, it's not your fault!")
        print(f"Error: {error}")
        print("\nPlease try again later. Sorry about that! 🙏")


# -----------------------------
# Friendly Application Factory
# -----------------------------
class FriendlyApplicationFactory:
    """Factory for creating friendly game components."""

    @staticmethod
    def create_super_friendly_game() -> SuperFriendlyConsoleInterface:
        """Create a super friendly game instance."""
        # Create dependencies
        rules = RockPaperScissorsRules()
        game_engine = GameEngine(rules)
        score_storage = FriendlyFileScoreStorage()
        game_controller = FriendlyGameController(game_engine, score_storage)

        return SuperFriendlyConsoleInterface(game_controller)


# -----------------------------
# Entry Point
# -----------------------------
def main():
    """Application entry point with a friendly touch."""
    try:
        # Create and run super friendly game
        game = FriendlyApplicationFactory.create_super_friendly_game()
        game.run()
    except Exception as e:
        print(f"\n💥 Oh no! Something went wrong: {e}")
        print("Please try again later. Sorry! 🙏")
        logger.critical(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()