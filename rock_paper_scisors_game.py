import random
from dataclasses import dataclass


CHOICES = ("rock", "paper", "scissors")


# -----------------------------
# Game Logic (PURE BACKEND)
# -----------------------------
class GameEngine:
    @staticmethod
    def get_computer_choice() -> str:
        return random.choice(CHOICES)

    @staticmethod
    def determine_winner(player: str, computer: str) -> str:
        """Return: win | lose | tie"""
        if player == computer:
            return "tie"

        winning_cases = {
            "rock": "scissors",
            "paper": "rock",
            "scissors": "paper",
        }

        if winning_cases[player] == computer:
            return "win"
        return "lose"


# -----------------------------
# Score Tracking
# -----------------------------
@dataclass
class ScoreBoard:
    player_name: str
    wins: int = 0
    losses: int = 0
    ties: int = 0

    def update(self, result: str) -> None:
        if result == "win":
            self.wins += 1
        elif result == "lose":
            self.losses += 1
        elif result == "tie":
            self.ties += 1

    def performance(self) -> float:
        total = self.wins + self.losses + self.ties
        if total == 0:
            return 0.0
        return (self.wins / total) * 100

    def summary(self) -> str:
        return (
            f"\nPlayer: {self.player_name}\n"
            f"Wins: {self.wins}\n"
            f"Losses: {self.losses}\n"
            f"Ties: {self.ties}\n"
            f"Performance: {self.performance():.2f}%\n"
        )


# -----------------------------
# Input Helpers (UI Layer)
# -----------------------------
def get_player_choice() -> str:
    while True:
        choice = input("Choose rock, paper, or scissors: ").lower().strip()
        if choice in CHOICES:
            return choice
        print("❌ Invalid choice. Try again.")


def ask_play_again() -> bool:
    while True:
        answer = input("Play again? (y/n): ").lower().strip()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("❌ Invalid input.")


# -----------------------------
# Main Controller
# -----------------------------
def main():
    name = input("Enter your name: ").strip()
    scoreboard = ScoreBoard(player_name=name)

    print(f"\n🎮 Welcome, {name}!")

    while True:
        player_choice = get_player_choice()
        computer_choice = GameEngine.get_computer_choice()

        result = GameEngine.determine_winner(
            player_choice, computer_choice
        )

        scoreboard.update(result)

        print(f"\nPlayer choice: {player_choice}")
        print(f"Computer choice: {computer_choice}")
        print(f"Result: {result.upper()}")

        if not ask_play_again():
            break

    print("\n✅ Thanks for playing!")
    print(scoreboard.summary())


# -----------------------------
# Entry Point
# -----------------------------
if __name__ == "__main__":
    main()