import random
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum
import sys

# -----------------------------
# Logging Setup
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# =============================
# ENUMS
# =============================
class GameChoice(Enum):
    ROCK = "rock"
    PAPER = "paper"
    SCISSORS = "scissors"

    @classmethod
    def values(cls) -> List[str]:
        return [c.value for c in cls]


class GameResult(Enum):
    WIN = "win"
    LOSE = "lose"
    TIE = "tie"


# =============================
# AI OPPONENT 🧠
# =============================
class SmartComputerPlayer:
    """AI opponent that learns player behavior."""

    def __init__(self):
        self.player_history: List[GameChoice] = []
        self._random = random.Random()

    def record_player_move(self, move: GameChoice) -> None:
        self.player_history.append(move)

    def predict_player_move(self) -> Optional[GameChoice]:
        if len(self.player_history) < 3:
            return None

        frequency = {
            GameChoice.ROCK: 0,
            GameChoice.PAPER: 0,
            GameChoice.SCISSORS: 0,
        }

        for move in self.player_history:
            frequency[move] += 1

        return max(frequency, key=frequency.get)

    def get_smart_choice(self) -> GameChoice:
        prediction = self.predict_player_move()

        # Not enough data → random
        if prediction is None:
            return self._random.choice(list(GameChoice))

        # Counter map
        counter_map = {
            GameChoice.ROCK: GameChoice.PAPER,
            GameChoice.PAPER: GameChoice.SCISSORS,
            GameChoice.SCISSORS: GameChoice.ROCK,
        }

        # 20% randomness
        if self._random.random() < 0.2:
            return self._random.choice(list(GameChoice))

        return counter_map[prediction]


# =============================
# RULE STRATEGY
# =============================
class GameRuleStrategy(ABC):
    @abstractmethod
    def determine_winner(
        self,
        player_choice: GameChoice,
        computer_choice: GameChoice
    ) -> GameResult:
        pass


class RockPaperScissorsRules(GameRuleStrategy):
    def __init__(self):
        self._winning_cases = {
            GameChoice.ROCK: GameChoice.SCISSORS,
            GameChoice.PAPER: GameChoice.ROCK,
            GameChoice.SCISSORS: GameChoice.PAPER,
        }

    def determine_winner(
        self,
        player_choice: GameChoice,
        computer_choice: GameChoice
    ) -> GameResult:

        if player_choice == computer_choice:
            return GameResult.TIE

        if self._winning_cases[player_choice] == computer_choice:
            return GameResult.WIN

        return GameResult.LOSE


# =============================
# SCOREBOARD
# =============================
@dataclass
class ScoreBoard:
    player_name: str
    wins: int = 0
    losses: int = 0
    ties: int = 0
    game_history: List[Dict[str, Any]] = field(default_factory=list)

    def update(
        self,
        result: GameResult,
        player_choice: GameChoice,
        computer_choice: GameChoice
    ) -> None:

        if result == GameResult.WIN:
            self.wins += 1
        elif result == GameResult.LOSE:
            self.losses += 1
        else:
            self.ties += 1

        self.game_history.append({
            "player": player_choice.value,
            "computer": computer_choice.value,
            "result": result.value,
        })

    @property
    def total_games(self) -> int:
        return self.wins + self.losses + self.ties

    @property
    def win_percentage(self) -> float:
        if self.total_games == 0:
            return 0.0
        return (self.wins / self.total_games) * 100

    def get_summary(self) -> Dict[str, Any]:
        return {
            "player_name": self.player_name,
            "wins": self.wins,
            "losses": self.losses,
            "ties": self.ties,
            "total_games": self.total_games,
            "win_percentage": round(self.win_percentage, 2),
        }

    def __str__(self) -> str:
        return (
            f"\n📊 Scoreboard for {self.player_name}\n"
            f"{'=' * 40}\n"
            f"Wins: {self.wins}\n"
            f"Losses: {self.losses}\n"
            f"Ties: {self.ties}\n"
            f"Total Games: {self.total_games}\n"
            f"Win Rate: {round(self.win_percentage,2)}%\n"
            f"{'=' * 40}\n"
        )


# =============================
# GAME ENGINE
# =============================
class GameEngine:
    """Game engine with smart AI."""

    def __init__(
        self,
        rule_strategy: GameRuleStrategy,
        smart_ai: Optional[SmartComputerPlayer] = None,
    ):
        self._rule_strategy = rule_strategy
        self._smart_ai = smart_ai or SmartComputerPlayer()

    def get_computer_choice(self) -> GameChoice:
        return self._smart_ai.get_smart_choice()

    def play_round(self, player_choice: GameChoice):
        computer_choice = self.get_computer_choice()
        result = self._rule_strategy.determine_winner(
            player_choice,
            computer_choice,
        )

        # Teach AI
        self._smart_ai.record_player_move(player_choice)

        return computer_choice, result


# =============================
# CONTROLLER
# =============================
class GameController:
    def __init__(self, game_engine: GameEngine):
        self._game_engine = game_engine
        self._scoreboard: Optional[ScoreBoard] = None

    def start_new_game(self, player_name: str):
        self._scoreboard = ScoreBoard(player_name)

    def play_round(self, player_choice_str: str) -> Dict[str, Any]:
        if not self._scoreboard:
            raise ValueError("Start a game first.")

        try:
            player_choice = GameChoice(player_choice_str.lower())
        except ValueError:
            raise ValueError(f"Choose from: {GameChoice.values()}")

        computer_choice, result = self._game_engine.play_round(player_choice)
        self._scoreboard.update(result, player_choice, computer_choice)

        return {
            "player_choice": player_choice.value,
            "computer_choice": computer_choice.value,
            "result": result.value,
            "score": self._scoreboard.get_summary(),
        }

    def end_game(self) -> ScoreBoard:
        return self._scoreboard


# =============================
# CONSOLE UI 🎮
# =============================
class ConsoleInterface:
    def __init__(self, controller: GameController):
        self._controller = controller

    def run(self):
        try:
            self._welcome()
            name = self._get_name()
            self._controller.start_new_game(name)

            while True:
                self._play_round()

                if not self._ask_again():
                    break

            final_score = self._controller.end_game()
            print(final_score)
            print("🙏 Thanks for playing!")

        except KeyboardInterrupt:
            print("\n👋 Game interrupted. Goodbye!")

    # ---------------- UI Helpers ----------------
    def _welcome(self):
        print("\n" + "=" * 50)
        print("🎮 Welcome to Rock–Paper–Scissors! 🎮")
        print("Let's have some fun 😊")
        print("=" * 50)

    def _get_name(self) -> str:
        while True:
            name = input("Enter your name: ").strip()
            if name:
                return name
            print("❌ Please enter a valid name.")

    def _play_round(self):
        print("\n" + "-" * 30)
        print("💡 Tip: rock beats scissors, scissors beats paper, paper beats rock.")

        choice = self._get_choice()

        try:
            result = self._controller.play_round(choice)
            self._show_result(result)
        except ValueError as e:
            print(f"❌ {e}")

    def _get_choice(self) -> str:
        valid = GameChoice.values()
        display = "/".join(valid)

        while True:
            choice = input(f"👉 Choose your move ({display}): ").lower().strip()
            if choice in valid:
                return choice
            print("❌ Invalid choice.")

    def _show_result(self, result: Dict[str, Any]):
        emojis = {
            "win": "🎉 You WIN! Great job!",
            "lose": "😢 You LOSE. Try again!",
            "tie": "🤝 It's a TIE!",
        }

        print("\n📝 Round Results")
        print("-" * 25)
        print(f"You: {result['player_choice'].upper()}")
        print(f"Computer: {result['computer_choice'].upper()}")
        print(emojis[result["result"]])

        score = result["score"]
        print(
            f"\n📊 Score → W:{score['wins']} "
            f"L:{score['losses']} T:{score['ties']} "
            f"({score['win_percentage']}%)"
        )

    def _ask_again(self) -> bool:
        while True:
            ans = input("\n🔁 Play again? (y/n): ").lower().strip()
            if ans in ("y", "yes"):
                return True
            if ans in ("n", "no"):
                return False
            print("❌ Enter y or n.")


# =============================
# MAIN
# =============================
def main():
    rules = RockPaperScissorsRules()
    smart_ai = SmartComputerPlayer()
    engine = GameEngine(rules, smart_ai)
    controller = GameController(engine)
    ui = ConsoleInterface(controller)
    ui.run()


if __name__ == "__main__":
    main()