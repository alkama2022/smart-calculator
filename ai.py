import random
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Tuple
from enum import Enum
import sys
import time
from datetime import datetime
import json
import os
from collections import defaultdict, Counter
import numpy as np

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
    def values_with_emoji(cls) -> List[str]:
        return [f"{choice.emoji} {choice.display_name}" for choice in cls]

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
# AI Prediction Engine
# -----------------------------
class RPSAIPredictor:
    """
    AI that learns player patterns and predicts their next move.
    Uses multiple strategies for better prediction accuracy.
    """

    def __init__(self, player_name: str):
        self.player_name = player_name
        self.move_history: List[str] = []
        self.result_history: List[str] = []

        # Pattern recognition
        self.transition_matrix = defaultdict(lambda: defaultdict(int))  # Move -> Next move count
        self.counter_move = {
            'rock': 'paper',
            'paper': 'scissors',
            'scissors': 'rock'
        }

        # Statistics
        self.move_counts = Counter()
        self.win_patterns = defaultdict(lambda: defaultdict(int))
        self.psychological_factors = {
            'after_win': defaultdict(int),
            'after_loss': defaultdict(int),
            'after_tie': defaultdict(int)
        }

        # Learning parameters
        self.confidence_threshold = 0.6  # Minimum confidence to give advice
        self.pattern_length = 3  # Look for patterns of this length
        self.patterns_found = defaultdict(int)

        self._logger = logging.getLogger(f"{__name__}.RPSAIPredictor")

    def record_move(self, move: str, result: str) -> None:
        """Record a player's move and its result."""
        # Update history
        self.move_history.append(move)
        self.result_history.append(result)
        self.move_counts[move] += 1

        # Update transition matrix (what move follows what)
        if len(self.move_history) > 1:
            prev_move = self.move_history[-2]
            self.transition_matrix[prev_move][move] += 1

        # Update psychological patterns
        if len(self.result_history) > 1:
            prev_result = self.result_history[-2]
            self.psychological_factors[prev_result][move] += 1

        # Look for patterns
        self._find_patterns()

        self._logger.debug(f"Recorded move: {move}, result: {result}")

    def _find_patterns(self) -> None:
        """Find recurring patterns in player's moves."""
        if len(self.move_history) < self.pattern_length + 1:
            return

        # Look for sequences of length pattern_length
        for i in range(len(self.move_history) - self.pattern_length):
            pattern = tuple(self.move_history[i:i + self.pattern_length])
            next_move = self.move_history[i + self.pattern_length]

            pattern_key = str(pattern)
            self.patterns_found[(pattern_key, next_move)] += 1

    def predict_next_move(self) -> Tuple[Optional[str], float, Dict[str, Any]]:
        """
        Predict player's next move using multiple strategies.

        Returns:
            Tuple of (predicted_move, confidence, reasoning)
        """
        if len(self.move_history) < 3:
            return None, 0.0, {"strategy": "Not enough data", "details": "Play a few more games first!"}

        predictions = []

        # Strategy 1: Most common move
        if self.move_counts:
            most_common = self.move_counts.most_common(1)[0]
            predictions.append({
                'move': most_common[0],
                'confidence': most_common[1] / len(self.move_history) * 0.7,
                'reason': "You seem to favor this move"
            })

        # Strategy 2: Transition-based prediction
        if len(self.move_history) > 0:
            last_move = self.move_history[-1]
            if last_move in self.transition_matrix:
                total = sum(self.transition_matrix[last_move].values())
                if total > 0:
                    for move, count in self.transition_matrix[last_move].items():
                        predictions.append({
                            'move': move,
                            'confidence': (count / total) * 0.8,
                            'reason': f"After playing {last_move}, you often play {move}"
                        })

        # Strategy 3: Psychological prediction (based on previous result)
        if len(self.result_history) > 0:
            last_result = self.result_history[-1]
            if last_result in self.psychological_factors:
                recent_moves = self.psychological_factors[last_result]
                total = sum(recent_moves.values())
                if total > 0:
                    for move, count in recent_moves.items():
                        predictions.append({
                            'move': move,
                            'confidence': (count / total) * 0.75,
                            'reason': f"After a {last_result}, you tend to play {move}"
                        })

        # Strategy 4: Pattern matching
        if len(self.move_history) >= self.pattern_length:
            recent_pattern = tuple(self.move_history[-self.pattern_length:])
            pattern_key = str(recent_pattern)

            for (pat, next_move), count in self.patterns_found.items():
                if pat == pattern_key:
                    predictions.append({
                        'move': next_move,
                        'confidence': count * 0.9,
                        'reason': "I've seen this pattern before!"
                    })

        # Combine predictions (weighted average)
        if not predictions:
            return None, 0.0, {"strategy": "Insufficient patterns", "details": "Keep playing!"}

        # Score each move
        move_scores = defaultdict(float)
        move_reasons = defaultdict(list)

        for pred in predictions:
            move_scores[pred['move']] += pred['confidence']
            move_reasons[pred['move']].append(pred['reason'])

        # Find best prediction
        if move_scores:
            best_move = max(move_scores.items(), key=lambda x: x[1])
            confidence = min(best_move[1] / 2.0, 0.95)  # Normalize confidence

            # Get reasoning
            reasons = move_reasons[best_move[0]]
            reasoning = {
                "strategy": "Multiple signals",
                "details": reasons[0] if reasons else "Pattern detected",
                "all_reasons": reasons,
                "confidence_level": self._get_confidence_level(confidence)
            }

            return best_move[0], confidence, reasoning

        return None, 0.0, {"strategy": "Random", "details": "Couldn't find a pattern"}

    def _get_confidence_level(self, confidence: float) -> str:
        """Get a friendly confidence level description."""
        if confidence >= 0.8:
            return "🔮 VERY CONFIDENT"
        elif confidence >= 0.6:
            return "📊 Pretty sure"
        elif confidence >= 0.4:
            return "🤔 Maybe"
        elif confidence >= 0.2:
            return "🌱 Just a hunch"
        else:
            return "🎲 Wild guess"

    def get_winning_advice(self) -> Dict[str, Any]:
        """
        Get advice on what to play to win against the predicted move.

        Returns:
            Dictionary with advice and reasoning
        """
        predicted_move, confidence, reasoning = self.predict_next_move()

        if not predicted_move or confidence < 0.3:
            return {
                'has_advice': False,
                'message': "🤖 I'm still learning your style! Play a few more rounds!",
                'confidence': 0
            }

        # The move that beats the predicted move
        recommended_move = self.counter_move[predicted_move]
        recommended_choice = GameChoice.from_value(recommended_move)

        # The move that would lose to predicted move (to warn against)
        losing_move = self.counter_move[self.counter_move[predicted_move]]  # The move that predicted beats
        losing_choice = GameChoice.from_value(losing_move)

        return {
            'has_advice': True,
            'predicted_move': GameChoice.from_value(predicted_move),
            'recommended_move': recommended_choice,
            'losing_move': losing_choice,
            'confidence': confidence,
            'confidence_level': reasoning['confidence_level'],
            'reasoning': reasoning['details'],
            'message': self._generate_advice_message(
                recommended_choice,
                GameChoice.from_value(predicted_move),
                confidence,
                reasoning['details']
            )
        }

    def _generate_advice_message(self, recommended: GameChoice, predicted: GameChoice, confidence: float,
                                 reason: str) -> str:
        """Generate a friendly advice message."""
        messages = [
            f"I predict you'll play {predicted.emoji}... so you should play {recommended.emoji} to win!",
            f"Based on your patterns, {recommended.emoji} would be perfect! (I think you'll play {predicted.emoji})",
            f"🤖 AI Analysis: You're likely to choose {predicted.emoji}, so {recommended.emoji} is your winning move!",
            f"Strategic advice: Play {recommended.emoji} to counter your predicted {predicted.emoji} move!"
        ]

        if confidence > 0.8:
            messages.append(f"🔮 I'm almost certain! Play {recommended.emoji} and watch me lose!")

        return random.choice(messages)

    def get_stats(self) -> Dict[str, Any]:
        """Get AI learning statistics."""
        total_moves = len(self.move_history)
        if total_moves == 0:
            return {"message": "No data yet! Play some games first!"}

        # Calculate move distribution
        move_distribution = {}
        for move in GameChoice.values():
            count = self.move_counts.get(move, 0)
            percentage = (count / total_moves) * 100 if total_moves > 0 else 0
            move_distribution[move] = {
                'count': count,
                'percentage': round(percentage, 1),
                'emoji': GameChoice.from_value(move).emoji
            }

        # Calculate most common transitions
        transitions = []
        for from_move in GameChoice.values():
            if from_move in self.transition_matrix:
                total = sum(self.transition_matrix[from_move].values())
                if total > 0:
                    for to_move, count in self.transition_matrix[from_move].items():
                        transitions.append({
                            'from': from_move,
                            'to': to_move,
                            'percentage': (count / total) * 100
                        })

        transitions.sort(key=lambda x: x['percentage'], reverse=True)

        return {
            'total_moves_analyzed': total_moves,
            'move_distribution': move_distribution,
            'top_transitions': transitions[:3],
            'patterns_found': len(self.patterns_found),
            'learning_progress': min(100, int((total_moves / 20) * 100))  # 20 games = 100% learning
        }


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
        """Get top players leaderboard."""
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
# Friendly ScoreBoard Model with AI
# -----------------------------
@dataclass
class ScoreBoard:
    """Domain model for score tracking with friendly features and AI."""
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
    ai_predictor: Optional[RPSAIPredictor] = None
    ai_advice_followed: int = 0
    ai_advice_ignored: int = 0

    def __post_init__(self):
        """Initialize AI predictor if not provided."""
        if self.ai_predictor is None:
            self.ai_predictor = RPSAIPredictor(self.player_name)

    def update(self, result: GameResult, player_choice: GameChoice, computer_choice: GameChoice,
               followed_ai: bool = False) -> None:
        """Update score based on game result with streak tracking and AI feedback."""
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

        # Track AI advice
        if followed_ai:
            self.ai_advice_followed += 1
        else:
            self.ai_advice_ignored += 1

        # Update favorite choice
        self._update_favorite_choice(player_choice)

        # Update last played
        self.last_played = datetime.now()

        # Record game history with friendly format
        game_entry = {
            'timestamp': datetime.now().isoformat(),
            'player_choice': player_choice.value,
            'player_emoji': player_choice.emoji,
            'computer_choice': computer_choice.value,
            'computer_emoji': computer_choice.emoji,
            'result': result.value,
            'result_emoji': result.emoji,
            'followed_ai': followed_ai
        }

        self.game_history.append(game_entry)

        # Update AI with this move
        if self.ai_predictor:
            self.ai_predictor.record_move(player_choice.value, result.value)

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

    def get_ai_advice(self) -> Dict[str, Any]:
        """Get AI advice for next move."""
        if self.ai_predictor:
            return self.ai_predictor.get_winning_advice()
        return {'has_advice': False, 'message': 'AI not available'}

    def get_ai_stats(self) -> Dict[str, Any]:
        """Get AI learning statistics."""
        if self.ai_predictor:
            stats = self.ai_predictor.get_stats()
            stats['advice_followed'] = self.ai_advice_followed
            stats['advice_ignored'] = self.ai_advice_ignored
            stats['advice_success_rate'] = self._calculate_advice_success_rate()
            return stats
        return {}

    def _calculate_advice_success_rate(self) -> float:
        """Calculate how often following AI advice leads to wins."""
        total_advice = self.ai_advice_followed + self.ai_advice_ignored
        if total_advice == 0 or self.ai_advice_followed == 0:
            return 0.0

        # Look at games where player followed AI advice
        wins_after_advice = 0
        advice_games = 0

        for game in self.game_history[-10:]:  # Check recent games
            if game.get('followed_ai', False):
                advice_games += 1
                if game['result'] == 'win':
                    wins_after_advice += 1

        if advice_games == 0:
            return 0.0

        return (wins_after_advice / advice_games) * 100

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

    def get_friendly_summary(self) -> Dict[str, Any]:
        """Get score summary with friendly formatting."""
        favorite = None
        if self.favorite_choice:
            try:
                fav_choice = GameChoice.from_value(self.favorite_choice)
                favorite = f"{fav_choice.emoji} {fav_choice.display_name}"
            except ValueError:
                favorite = self.favorite_choice

        # Get AI stats
        ai_stats = self.get_ai_stats()

        return {
            'player_name': self.player_name,
            'wins': self.wins,
            'losses': self.losses,
            'ties': self.ties,
            'total_games': self.total_games,
            'win_percentage': round(self.win_percentage, 2),
            'performance_rating': self.performance_rating,
            'win_streak': self.win_streak,
            'current_streak': self.current_streak,
            'favorite_choice': favorite,
            'join_date': self.join_date.strftime("%B %d, %Y"),
            'last_played': self.last_played.strftime("%B %d, %Y at %I:%M %p") if self.last_played else "Never",
            'ai_stats': ai_stats,
            'game_history': self.game_history[-5:]  # Last 5 games for quick view
        }

    def __str__(self) -> str:
        """Friendly string representation."""
        s = self.get_friendly_summary()

        # Create streak indicator
        streak_indicator = ""
        if s['current_streak'] >= 3:
            streak_indicator = f"🔥 {s['current_streak']} wins in a row! 🔥"
        elif s['current_streak'] <= -3:
            streak_indicator = f"😅 {abs(s['current_streak'])} losses - time for comeback!"
        elif s['current_streak'] > 0:
            streak_indicator = f"✨ {s['current_streak']} win streak! ✨"

        # AI learning progress
        ai_progress = ""
        if s.get('ai_stats') and s['ai_stats'].get('learning_progress'):
            progress = s['ai_stats']['learning_progress']
            ai_progress = f"🤖 AI Learning: {progress}% complete"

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
║  {streak_indicator:<52} ║
╠══════════════════════════════════════════════════════════╣
║  ⭐ Favorite Choice: {s['favorite_choice'] if s['favorite_choice'] else '🤔 Still deciding':<33} ║
║  🔥 Best Win Streak: {s['win_streak']:<3} games                               ║
║  {ai_progress:<52} ║
╚══════════════════════════════════════════════════════════╝
"""


# -----------------------------
# Game Engine with AI Integration
# -----------------------------
class GameEngine:
    """Friendly game engine service with AI integration."""

    def __init__(self, rule_strategy: GameRuleStrategy, random_generator: Optional[random.Random] = None):
        self._rule_strategy = rule_strategy
        self._random = random_generator or random.Random()
        self._logger = logging.getLogger(f"{__name__}.GameEngine")

    def get_computer_choice(self) -> GameChoice:
        """Generate computer's choice."""
        return self._random.choice(list(GameChoice))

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
            'game_history': scoreboard.game_history,
            'ai_advice_followed': scoreboard.ai_advice_followed,
            'ai_advice_ignored': scoreboard.ai_advice_ignored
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
            current_streak=data.get('current_streak', 0),
            ai_advice_followed=data.get('ai_advice_followed', 0),
            ai_advice_ignored=data.get('ai_advice_ignored', 0)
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
# Friendly Game Controller with AI
# -----------------------------
class FriendlyGameController:
    """Friendly facade for game operations with AI integration."""

    def __init__(self, game_engine: GameEngine, score_storage: ScoreStorage):
        self._game_engine = game_engine
        self._score_storage = score_storage
        self._current_scoreboard: Optional[ScoreBoard] = None
        self._last_ai_advice: Optional[Dict[str, Any]] = None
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
                'tip': "Remember: Rock crushes Scissors, Scissors cuts Paper, Paper covers Rock!",
                'ai_intro': "🤖 I have an AI that will learn your style and help you win more!"
            }

    def get_ai_advice(self) -> Dict[str, Any]:
        """Get AI advice for next move."""
        if not self._current_scoreboard:
            return {'has_advice': False, 'message': 'Start a game first!'}

        advice = self._current_scoreboard.get_ai_advice()
        self._last_ai_advice = advice
        return advice

    def play_round(self, player_choice_str: str, followed_ai: bool = False) -> Dict[str, Any]:
        """
        Play a round with friendly feedback and AI tracking.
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

        # Update score with AI tracking
        self._current_scoreboard.update(result, player_choice, computer_choice, followed_ai)

        # Save after each round
        self._score_storage.save_score(self._current_scoreboard)

        # Check if AI advice was correct
        ai_correct = False
        if self._last_ai_advice and self._last_ai_advice.get('has_advice'):
            predicted = self._last_ai_advice.get('predicted_move')
            if predicted and predicted.value == player_choice.value:
                ai_correct = True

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
            'ai_correct': ai_correct,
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
            "Strategy tip: People tend to repeat winning moves! 🧠",
            "AI fact: I'm learning your patterns with every move! 🤖"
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
# Super Friendly Console Interface with AI
# -----------------------------
class SuperFriendlyConsoleInterface:
    """Ultra-friendly console interface with AI assistance."""

    def __init__(self, game_controller: FriendlyGameController):
        self._game_controller = game_controller
        self._logger = logging.getLogger(f"{__name__}.SuperFriendlyConsoleInterface")
        self.player_name = None
        self.ai_mode = False  # Whether to auto-show AI advice

    def run(self) -> None:
        """Main game loop with friendly atmosphere."""
        try:
            self._display_splash_screen()

            # Get player name with personality
            self.player_name = self._get_player_name_with_personality()

            # Ask about AI mode
            self.ai_mode = self._ask_about_ai()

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
║                   🎮  ROCK • PAPER • SCISSORS  🎮                ║
║                                                                   ║
║                    ⭐ WITH AI ASSISTANT! ⭐                       ║
║                                                                   ║
║              🪨  vs  📄  vs  ✂️  +  🤖  =  🏆                    ║
║                                                                   ║
║              I'll learn your style and help you win!              ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝
"""
        print(splash)
        self._typewriter_effect("Loading AI", 0.05)
        print("...", end="", flush=True)
        time.sleep(0.5)
        print(" AI Ready! 🎉\n")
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

            responses = [
                f"✨ What a great name, {name}! ✨",
                f"🎮 Nice to meet you, {name}!",
                f"⭐ {name}... I like it!",
                f"🌟 Welcome, {name}! You seem cool!"
            ]
            print(random.choice(responses))
            time.sleep(0.5)

            return name

    def _ask_about_ai(self) -> bool:
        """Ask if player wants AI assistance."""
        print("\n🤖 I have an AI that can help you win!")
        print("It learns your playing style and predicts your moves,")
        print("then tells you what to play to win against yourself!")

        while True:
            answer = input("\nWould you like AI assistance? (y/n): ").lower().strip()
            if answer in ('y', 'yes'):
                print("🎯 Awesome! I'll give you winning advice!")
                return True
            elif answer in ('n', 'no'):
                print("👍 No problem! Play your own way!")
                return False
            print("😊 Just say yes or no!")

    def _display_welcome(self, start_info: Dict[str, Any]) -> None:
        """Display warm welcome message."""
        scoreboard = start_info['scoreboard']

        print("\n" + "~" * 50)
        print(start_info['welcome_message'])

        if start_info['is_new_player']:
            print(f"\n💡 {start_info['tip']}")
            if 'ai_intro' in start_info:
                print(f"🤖 {start_info['ai_intro']}")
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
        """Show leaderboard occasionally."""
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
        """Execute a single round with AI advice."""
        print(f"\n{'=' * 20} ROUND {round_number} {'=' * 20}")

        # Get AI advice if enabled
        followed_ai = False
        if self.ai_mode:
            advice = self._game_controller.get_ai_advice()
            if advice.get('has_advice'):
                self._display_ai_advice(advice)

                # Ask if they want to follow advice
                if self._ask_follow_ai():
                    followed_ai = True
                    print(f"🎯 Great choice! Playing {advice['recommended_move']}!")

        # Get player choice
        player_choice = self._get_player_choice_with_flair()

        # Show "thinking" animation
        self._show_thinking_animation()

        # Play round
        try:
            result = self._game_controller.play_round(player_choice, followed_ai)
            self._display_round_result_with_flair(result)

            # Show AI feedback if applicable
            if result.get('ai_correct'):
                print("\n🤖 AI Note: I correctly predicted your move!")

        except ValueError as e:
            print(f"\n😅 Oops! {e}")
            print("Let's try that again!\n")
            self._play_round(round_number)  # Retry same round

    def _display_ai_advice(self, advice: Dict[str, Any]) -> None:
        """Display AI advice in a friendly way."""
        print("\n" + "🤖" * 15)
        print("AI ASSISTANT")
        print("🤖" * 15)

        confidence = advice['confidence']
        conf_level = advice['confidence_level']

        print(f"\n{advice['message']}")
        print(f"\nConfidence: {conf_level} ({confidence * 100:.0f}%)")
        print(f"Reason: {advice['reasoning']}")

        # Show what move beats what
        rec = advice['recommended_move']
        pred = advice['predicted_move']
        print(f"\n📊 Strategy: {rec.emoji} beats {pred.emoji}")

        # Warn about losing move
        lose = advice['losing_move']
        print(f"⚠️  Avoid: {lose.emoji} (would lose to {pred.emoji})")

        print("🤖" * 15)

    def _ask_follow_ai(self) -> bool:
        """Ask if player wants to follow AI advice."""
        while True:
            answer = input("\n🤔 Follow AI advice? (y/n): ").lower().strip()
            if answer in ('y', 'yes'):
                return True
            elif answer in ('n', 'no'):
                return False
            print("😊 Please answer y or n")

    def _get_player_choice_with_flair(self) -> str:
        """Get player choice with visual flair."""
        print("\n🤔 What's your move?")
        print("  🪨  [1] Rock")
        print("  📄  [2] Paper")
        print("  ✂️  [3] Scissors")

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

        # Show AI stats if available
        if score.get('ai_stats') and score['ai_stats'].get('advice_followed', 0) > 0:
            ai_stats = score['ai_stats']
            print(f"🤖 AI Advice: Followed {ai_stats['advice_followed']} times")
            if ai_stats.get('advice_success_rate', 0) > 0:
                print(f"📈 Win rate when following AI: {ai_stats['advice_success_rate']:.1f}%")

        print("─" * 40)

    def _ask_play_again(self) -> bool:
        """Ask if player wants to play again with personality."""
        print("\n" + "🎮" * 15)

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

        # Show AI performance summary
        ai_stats = scoreboard.get_ai_stats()
        if ai_stats.get('advice_followed', 0) > 0:
            print("\n🤖 AI PERFORMANCE REPORT 🤖")
            print("─" * 30)
            print(f"Advice given: {ai_stats['advice_followed'] + ai_stats.get('advice_ignored', 0)} times")
            print(f"Advice followed: {ai_stats['advice_followed']} times")
            print(f"Win rate when following AI: {ai_stats.get('advice_success_rate', 0):.1f}%")
            print(f"Moves analyzed: {ai_stats.get('total_moves_analyzed', 0)}")
            print("─" * 30)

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

            # Show AI stats
            ai_stats = final_score.get_ai_stats()
            if ai_stats.get('advice_followed', 0) > 0:
                print(f"🤖 You followed my advice {ai_stats['advice_followed']} times!")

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
    def create_super_friendly_game_with_ai() -> SuperFriendlyConsoleInterface:
        """Create a super friendly game instance with AI."""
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
        # Create and run super friendly game with AI
        game = FriendlyApplicationFactory.create_super_friendly_game_with_ai()
        game.run()
    except Exception as e:
        print(f"\n💥 Oh no! Something went wrong: {e}")
        print("Please try again later. Sorry! 🙏")
        logger.critical(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()