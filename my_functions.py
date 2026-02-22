import random
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# -----------------------------
# Domain Enums and Constants
# -----------------------------
class GameChoice(Enum):
    """Enum for game choices to ensure type safety."""
    ROCK = "rock"
    PAPER = "paper"
    SCISSORS = "scissors"

    @classmethod
    def values(cls) -> List[str]:
        return [choice.value for choice in cls]


class GameResult(Enum):
    """Enum for game results."""
    WIN = "win"
    LOSE = "lose"
    TIE = "tie"


# -----------------------------
# Abstract Base Classes (Interfaces)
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


# -----------------------------
# Concrete Strategy Implementation
# -----------------------------
class RockPaperScissorsRules(GameRuleStrategy):
    """Concrete implementation of Rock-Paper-Scissors rules."""

    def __init__(self):
        self._winning_cases = {
            GameChoice.ROCK: GameChoice.SCISSORS,
            GameChoice.PAPER: GameChoice.ROCK,
            GameChoice.SCISSORS: GameChoice.PAPER,
        }

    def determine_winner(self, player_choice: GameChoice, computer_choice: GameChoice) -> GameResult:
        if player_choice == computer_choice:
            return GameResult.TIE

        if self._winning_cases[player_choice] == computer_choice:
            return GameResult.WIN

        return GameResult.LOSE


# -----------------------------
# Core Domain Models
# -----------------------------
@dataclass
class ScoreBoard:
    """Domain model for score tracking with business logic."""
    player_name: str
    wins: int = 0
    losses: int = 0
    ties: int = 0
    game_history: List[Dict[str, Any]] = field(default_factory=list)

    def update(self, result: GameResult, player_choice: GameChoice, computer_choice: GameChoice) -> None:
        """Update score based on game result."""
        if result == GameResult.WIN:
            self.wins += 1
        elif result == GameResult.LOSE:
            self.losses += 1
        elif result == GameResult.TIE:
            self.ties += 1

        # Record game history
        self.game_history.append({
            'player_choice': player_choice.value,
            'computer_choice': computer_choice.value,
            'result': result.value
        })

        logger.info(f"Score updated for {self.player_name}: {result.value}")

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

    def get_summary(self) -> Dict[str, Any]:
        """Get score summary as dictionary."""
        return {
            'player_name': self.player_name,
            'wins': self.wins,
            'losses': self.losses,
            'ties': self.ties,
            'total_games': self.total_games,
            'win_percentage': round(self.win_percentage, 2),
            'game_history': self.game_history[-10:]  # Last 10 games
        }

    def __str__(self) -> str:
        """String representation of scoreboard."""
        summary = self.get_summary()
        return (
            f"\n📊 Scoreboard for {summary['player_name']}\n"
            f"{'=' * 40}\n"
            f"Wins: {summary['wins']}\n"
            f"Losses: {summary['losses']}\n"
            f"Ties: {summary['ties']}\n"
            f"Total Games: {summary['total_games']}\n"
            f"Win Rate: {summary['win_percentage']}%\n"
            f"{'=' * 40}\n"
        )


# -----------------------------
# Game Engine (Service Layer)
# -----------------------------
class GameEngine:
    """Main game engine service."""

    def __init__(self, rule_strategy: GameRuleStrategy, random_generator: Optional[random.Random] = None):
        """
        Initialize game engine with dependency injection.

        Args:
            rule_strategy: Strategy for determining winner
            random_generator: Optional random generator for testing
        """
        self._rule_strategy = rule_strategy
        self._random = random_generator or random.Random()
        self._logger = logging.getLogger(f"{__name__}.GameEngine")

    def get_computer_choice(self) -> GameChoice:
        """Generate computer's choice."""
        return self._random.choice(list(GameChoice))

    def play_round(self, player_choice: GameChoice) -> tuple[GameChoice, GameResult]:
        """
        Play a single round.

        Args:
            player_choice: Player's chosen move

        Returns:
            Tuple of (computer_choice, result)
        """
        computer_choice = self.get_computer_choice()
        result = self._rule_strategy.determine_winner(player_choice, computer_choice)

        self._logger.debug(f"Round played - Player: {player_choice.value}, "
                           f"Computer: {computer_choice.value}, Result: {result.value}")

        return computer_choice, result


# -----------------------------
# File-based Score Storage
# -----------------------------
class FileScoreStorage(ScoreStorage):
    """File-based implementation of score storage."""

    def __init__(self, filepath: str = "scores.json"):
        self.filepath = filepath
        self._logger = logging.getLogger(f"{__name__}.FileScoreStorage")

    def save_score(self, scoreboard: ScoreBoard) -> None:
        """Save scoreboard to file."""
        try:
            import json
            data = scoreboard.get_summary()

            # Load existing data
            existing_data = self._load_all_scores()
            existing_data[scoreboard.player_name] = data

            # Save back to file
            with open(self.filepath, 'w') as f:
                json.dump(existing_data, f, indent=2)

            self._logger.info(f"Score saved for {scoreboard.player_name}")
        except Exception as e:
            self._logger.error(f"Failed to save score: {e}")

    def load_score(self, player_name: str) -> Optional[ScoreBoard]:
        """Load scoreboard for a specific player."""
        try:
            all_scores = self._load_all_scores()
            if player_name in all_scores:
                data = all_scores[player_name]
                return ScoreBoard(
                    player_name=data['player_name'],
                    wins=data['wins'],
                    losses=data['losses'],
                    ties=data['ties']
                )
        except Exception as e:
            self._logger.error(f"Failed to load score: {e}")

        return None

    def _load_all_scores(self) -> Dict[str, Any]:
        """Load all scores from file."""
        import json
        import os

        if not os.path.exists(self.filepath):
            return {}

        try:
            with open(self.filepath, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            self._logger.warning("Corrupted score file, starting fresh")
            return {}


# -----------------------------
# Game Controller (Facade Pattern)
# -----------------------------
class GameController:
    """Facade for game operations."""

    def __init__(self, game_engine: GameEngine, score_storage: ScoreStorage):
        self._game_engine = game_engine
        self._score_storage = score_storage
        self._current_scoreboard: Optional[ScoreBoard] = None

    def start_new_game(self, player_name: str) -> None:
        """Start a new game session for a player."""
        # Try to load existing score
        existing_score = self._score_storage.load_score(player_name)

        if existing_score:
            self._current_scoreboard = existing_score
            logger.info(f"Loaded existing game for {player_name}")
        else:
            self._current_scoreboard = ScoreBoard(player_name=player_name)
            logger.info(f"Started new game for {player_name}")

    def play_round(self, player_choice_str: str) -> Dict[str, Any]:
        """
        Play a round with the given player choice.

        Args:
            player_choice_str: String representation of player's choice

        Returns:
            Dictionary with round results
        """
        if not self._current_scoreboard:
            raise ValueError("No active game. Call start_new_game first.")

        # Validate and convert player choice
        try:
            player_choice = GameChoice(player_choice_str.lower())
        except ValueError:
            raise ValueError(f"Invalid choice. Must be one of: {GameChoice.values()}")

        # Play round
        computer_choice, result = self._game_engine.play_round(player_choice)

        # Update score
        self._current_scoreboard.update(result, player_choice, computer_choice)

        # Save score after each round
        self._score_storage.save_score(self._current_scoreboard)

        return {
            'player_choice': player_choice.value,
            'computer_choice': computer_choice.value,
            'result': result.value,
            'score_summary': self._current_scoreboard.get_summary()
        }

    def get_current_score(self) -> Optional[ScoreBoard]:
        """Get current scoreboard."""
        return self._current_scoreboard

    def end_game(self) -> ScoreBoard:
        """End current game session and return final score."""
        if self._current_scoreboard:
            self._score_storage.save_score(self._current_scoreboard)
            final_score = self._current_scoreboard
            self._current_scoreboard = None
            return final_score
        raise ValueError("No active game to end")


# -----------------------------
# User Interface (Separated from logic)
# -----------------------------
class ConsoleInterface:
    """Handles all user interaction."""

    def __init__(self, game_controller: GameController):
        self._game_controller = game_controller
        self._logger = logging.getLogger(f"{__name__}.ConsoleInterface")

    def run(self) -> None:
        """Main game loop."""
        try:
            self._display_welcome()
            player_name = self._get_player_name()

            # Start game session
            self._game_controller.start_new_game(player_name)

            # Game loop
            while True:
                self._play_round()

                if not self._ask_play_again():
                    break

            # End game and show final score
            final_score = self._game_controller.end_game()
            self._display_final_score(final_score)

        except KeyboardInterrupt:
            self._handle_graceful_shutdown()
        except Exception as e:
            self._handle_error(e)

    def _display_welcome(self) -> None:
        """Display welcome message."""
        print("\n" + "=" * 50)
        print("🎮 WELCOME TO ROCK-PAPER-SCISSORS 🎮")
        print("=" * 50 + "\n")

    def _get_player_name(self) -> str:
        """Get player name with validation."""
        while True:
            name = input("Enter your name: ").strip()
            if name and len(name) <= 50:
                return name
            print("❌ Name must be between 1 and 50 characters.")

    def _play_round(self) -> None:
        """Execute a single round."""
        print("\n" + "-" * 30)

        # Get player choice
        player_choice = self._get_player_choice()

        # Play round through controller
        try:
            result = self._game_controller.play_round(player_choice)
            self._display_round_result(result)
        except ValueError as e:
            print(f"❌ Error: {e}")

    def _get_player_choice(self) -> str:
        """Get and validate player's choice."""
        valid_choices = GameChoice.values()
        choices_display = "/".join(valid_choices)

        while True:
            choice = input(f"Choose ({choices_display}): ").lower().strip()
            if choice in valid_choices:
                return choice
            print(f"❌ Invalid choice. Please choose: {choices_display}")

    def _display_round_result(self, result: Dict[str, Any]) -> None:
        """Display round results."""
        print(f"\n📝 Round Results:")
        print(f"  Your choice: {result['player_choice'].upper()}")
        print(f"  Computer's choice: {result['computer_choice'].upper()}")
        print(f"  Result: {self._format_result(result['result'])}")

        # Show current score
        score = result['score_summary']
        print(f"\n📊 Current Score:")
        print(f"  Wins: {score['wins']} | Losses: {score['losses']} | Ties: {score['ties']}")
        print(f"  Win Rate: {score['win_percentage']}%")

    def _format_result(self, result: str) -> str:
        """Format result with emoji."""
        emojis = {
            'win': '✅ WIN!',
            'lose': '❌ LOSE',
            'tie': '🤝 TIE'
        }
        return emojis.get(result, result.upper())

    def _ask_play_again(self) -> bool:
        """Ask if player wants to play again."""
        print()
        while True:
            answer = input("Play again? (y/n): ").lower().strip()
            if answer in ('y', 'yes'):
                return True
            if answer in ('n', 'no'):
                return False
            print("❌ Please enter 'y' or 'n'")

    def _display_final_score(self, scoreboard: ScoreBoard) -> None:
        """Display final score."""
        print("\n" + "=" * 50)
        print("🎮 GAME OVER 🎮")
        print(scoreboard)
        print("Thank you for playing!")
        print("=" * 50 + "\n")

    def _handle_graceful_shutdown(self) -> None:
        """Handle Ctrl+C gracefully."""
        print("\n\n👋 Game interrupted. Saving your progress...")
        if self._game_controller.get_current_score():
            final_score = self._game_controller.end_game()
            print(f"Progress saved for {final_score.player_name}")
        print("Goodbye!")

    def _handle_error(self, error: Exception) -> None:
        """Handle unexpected errors."""
        self._logger.error(f"Unexpected error: {error}", exc_info=True)
        print(f"\n❌ An unexpected error occurred: {error}")
        print("Please try again later.")


# -----------------------------
# Application Factory
# -----------------------------
class ApplicationFactory:
    """Factory for creating application components."""

    @staticmethod
    def create_console_game() -> ConsoleInterface:
        """Create a console-based game instance."""
        # Create dependencies
        rules = RockPaperScissorsRules()
        game_engine = GameEngine(rules)
        score_storage = FileScoreStorage()
        game_controller = GameController(game_engine, score_storage)

        return ConsoleInterface(game_controller)


# -----------------------------
# Entry Point
# -----------------------------
def main():
    """Application entry point."""
    try:
        # Create and run game
        game = ApplicationFactory.create_console_game()
        game.run()
    except Exception as e:
        logger.critical(f"Fatal error: {e}", exc_info=True)
        print(f"\n💥 Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()