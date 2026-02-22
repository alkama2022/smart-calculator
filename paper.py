"""
ROCK PAPER SCISSORS - PROFESSIONAL EDITION
Fixed encoding issues for Windows console
"""

import random
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Tuple, Callable
from enum import Enum
import sys
import time
from datetime import datetime
import json
import os
from collections import defaultdict, Counter
import threading
import platform

# Fix Windows console encoding
if platform.system() == 'Windows':
    import sys
    import codecs

    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')


# Configure logging with proper encoding for Windows
class SafeFileHandler(logging.FileHandler):
    """File handler that handles Unicode properly."""

    def __init__(self, filename, mode='a', encoding='utf-8', delay=False):
        super().__init__(filename, mode, encoding, delay)

    def emit(self, record):
        try:
            super().emit(record)
        except UnicodeEncodeError:
            # Remove emojis and try again
            msg = record.getMessage()
            # Simple emoji removal - keep only ASCII
            clean_msg = ''.join(char for char in msg if ord(char) < 128)
            record.msg = clean_msg
            super().emit(record)


# Also add a console handler that handles Unicode
class SafeConsoleHandler(logging.StreamHandler):
    """Console handler that handles Unicode properly."""

    def __init__(self, stream=None):
        super().__init__(stream)

    def emit(self, record):
        try:
            super().emit(record)
        except UnicodeEncodeError:
            # Remove emojis and try again
            msg = record.getMessage()
            clean_msg = ''.join(char for char in msg if ord(char) < 128)
            record.msg = clean_msg
            super().emit(record)


# Configure logging with safe handlers
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Remove any existing handlers
logger.handlers.clear()

# Add file handler with UTF-8
try:
    file_handler = SafeFileHandler('rps_game.log', encoding='utf-8')
    file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
    logger.addHandler(file_handler)
except:
    pass

# Add console handler that can handle Unicode
console_handler = SafeConsoleHandler()
console_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
logger.addHandler(console_handler)

# Voice library detection with multiple options
VOICE_ENABLED = False
VOICE_BACKEND = None

# Try different voice backends
try:
    import speech_recognition as sr

    VOICE_ENABLED = True
    VOICE_BACKEND = 'speech_recognition'
    logger.info("Speech recognition library loaded")
except ImportError:
    logger.warning("Speech recognition not available")

try:
    import pyttsx3

    if VOICE_BACKEND:
        VOICE_BACKEND = 'full'
    logger.info("Text-to-speech library loaded")
except ImportError:
    logger.warning("Text-to-speech not available")

# For Windows, also try the built-in SAPI
if platform.system() == 'Windows' and not VOICE_ENABLED:
    try:
        import win32com.client

        VOICE_ENABLED = True
        VOICE_BACKEND = 'windows_sapi'
        logger.info("Windows SAPI voice available")
    except ImportError:
        logger.warning("Windows SAPI not available")


# -----------------------------
# Enhanced Voice Manager with Multiple Backends
# -----------------------------
class ProfessionalVoiceManager:
    """
    Professional voice management with multiple backend support
    and graceful degradation.
    """

    def __init__(self):
        self.voice_enabled = VOICE_ENABLED
        self.backend = VOICE_BACKEND
        self.recognizer = None
        self.engine = None
        self.win_voice = None
        self.max_retries = 3
        self.patience_level = 5

        # Recognition statistics
        self.recognition_attempts = 0
        self.successful_recognitions = 0

        # Voice correction mapping - using ASCII only for matching
        self.voice_corrections = {
            'ock': 'rock', 'rok': 'rock', 'rack': 'rock',
            'wok': 'rock', 'rawk': 'rock', 'roch': 'rock',
            'rocky': 'rock', 'rocks': 'rock',
            'payper': 'paper', 'papered': 'paper', 'taper': 'paper',
            'pepper': 'paper', 'pape': 'paper', 'paypa': 'paper',
            'paper': 'paper', 'papers': 'paper',
            'sisters': 'scissors', 'scissor': 'scissors',
            'sizzles': 'scissors', 'sizzer': 'scissors',
            'sixers': 'scissors', 'seasons': 'scissors',
            'scissor': 'scissors', 'scissors': 'scissors',
            '1': 'rock', 'one': 'rock', 'won': 'rock',
            '2': 'paper', 'two': 'paper', 'too': 'paper',
            '3': 'scissors', 'three': 'scissors', 'tree': 'scissors'
        }

        if self.voice_enabled:
            self._initialize_voice()

    def _initialize_voice(self):
        """Initialize the best available voice backend."""
        try:
            # Initialize speech recognition
            if self.backend in ['speech_recognition', 'full']:
                self.recognizer = sr.Recognizer()
                self.recognizer.energy_threshold = 300
                self.recognizer.dynamic_energy_threshold = True
                self.recognizer.pause_threshold = 0.8

            # Initialize text-to-speech
            if self.backend == 'full':
                self.engine = pyttsx3.init()
                self.engine.setProperty('rate', 150)
                self.engine.setProperty('volume', 0.9)

                # Try to set a nice voice
                try:
                    voices = self.engine.getProperty('voices')
                    if voices:
                        # Prefer female voice
                        for voice in voices:
                            if 'female' in voice.name.lower():
                                self.engine.setProperty('voice', voice.id)
                                break
                except:
                    pass

            elif self.backend == 'windows_sapi':
                self.win_voice = win32com.client.Dispatch("SAPI.SpVoice")

            # Test microphone
            self._test_microphone()

            print(" Voice system ready! You can speak your moves.")
            if self.backend == 'windows_sapi':
                print("   (Using Windows built-in voice)")

        except Exception as e:
            self.voice_enabled = False
            logger.warning(f"Voice system limited: {e}")
            print(" Voice features limited - using text mode")

    def _test_microphone(self):
        """Test microphone availability."""
        if not self.recognizer:
            return

        try:
            with sr.Microphone() as source:
                print(" Testing microphone...", end='', flush=True)
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                print(" done!")
        except Exception as e:
            logger.warning(f"Microphone test failed: {e}")
            print(" Microphone not available - voice input disabled")
            self.recognizer = None

    def speak(self, text: str, wait: bool = True):
        """Speak text using available backend."""
        if not self.voice_enabled:
            return

        # Clean text for speech
        clean_text = self._clean_text(text)

        try:
            if self.engine:
                self.engine.say(clean_text)
                if wait:
                    self.engine.runAndWait()
                else:
                    thread = threading.Thread(target=self.engine.runAndWait)
                    thread.daemon = True
                    thread.start()
            elif self.win_voice:
                self.win_voice.Speak(clean_text)
        except Exception as e:
            logger.error(f"Speech error: {e}")

    def listen_patiently(self, prompt: str = None, timeout: int = 5,
                         max_attempts: int = 3) -> Optional[str]:
        """
        Patiently listen with multiple attempts and helpful prompts.
        """
        if not self.recognizer:
            return None

        if prompt:
            self.speak(prompt)

        for attempt in range(1, max_attempts + 1):
            try:
                print(f"\n Listening... (attempt {attempt}/{max_attempts})")

                with sr.Microphone() as source:
                    # Adjust for ambient noise
                    if attempt == 1:
                        self.recognizer.adjust_for_ambient_noise(source, duration=0.5)

                    # Listen
                    try:
                        audio = self.recognizer.listen(
                            source,
                            timeout=timeout,
                            phrase_time_limit=3
                        )
                    except sr.WaitTimeoutError:
                        remaining = max_attempts - attempt
                        if remaining > 0:
                            print(f" No speech. {remaining} more tries.")
                            if remaining == 1:
                                self.speak("Last try, speak clearly!")
                        continue

                    # Process
                    print(" Processing...")

                    # Try recognition
                    text = self._recognize_speech(audio)

                    if text:
                        self.successful_recognitions += 1
                        corrected = self._apply_corrections(text)
                        if corrected != text:
                            print(f" Understood: '{corrected}'")
                        else:
                            print(f" Got it: '{text}'")
                        return corrected

            except Exception as e:
                logger.debug(f"Listen error: {e}")

            # All attempts failed
            if attempt < max_attempts:
                self.speak("I didn't catch that. Please repeat.")

        print(" Voice not recognized. Please type instead.")
        return None

    def _recognize_speech(self, audio) -> Optional[str]:
        """Try multiple recognition engines."""
        self.recognition_attempts += 1

        # Try Google (best, needs internet)
        try:
            text = self.recognizer.recognize_google(audio, language="en-US")
            return text.lower()
        except:
            pass

        # Try Sphinx (offline)
        try:
            text = self.recognizer.recognize_sphinx(audio)
            return text.lower()
        except:
            pass

        return None

    def _apply_corrections(self, text: str) -> str:
        """Apply corrections for common misrecognitions."""
        words = text.lower().split()

        corrected = []
        for word in words:
            # Check exact match
            if word in self.voice_corrections:
                corrected.append(self.voice_corrections[word])
                continue

            # Check for close matches
            for key, value in self.voice_corrections.items():
                if key in word or word in key:
                    corrected.append(value)
                    break
            else:
                corrected.append(word)

        return ' '.join(corrected)

    def _clean_text(self, text: str) -> str:
        """Clean text for speech synthesis."""
        # Remove emojis and special chars
        import re
        return re.sub(r'[^\w\s.,!?-]', '', text)

    def get_stats(self) -> Dict[str, Any]:
        """Get voice recognition stats."""
        rate = (self.successful_recognitions / self.recognition_attempts * 100) \
            if self.recognition_attempts > 0 else 0

        return {
            'enabled': self.voice_enabled,
            'backend': self.backend,
            'attempts': self.recognition_attempts,
            'successful': self.successful_recognitions,
            'success_rate': round(rate, 1)
        }


# -----------------------------
# Professional Game Choice Enum
# -----------------------------
class GameChoice(Enum):
    """Game choices with enhanced parsing."""
    ROCK = ("rock", "Rock")
    PAPER = ("paper", "Paper")
    SCISSORS = ("scissors", "Scissors")

    def __init__(self, value, display_name):
        self._value_ = value
        self.display_name = display_name

    @property
    def value(self):
        return self._value_

    @property
    def emoji(self):
        emojis = {
            'rock': '🪨',
            'paper': '📄',
            'scissors': '✂️'
        }
        return emojis.get(self.value, '')

    @classmethod
    def values(cls) -> List[str]:
        return [c.value for c in cls]

    @classmethod
    def from_input(cls, input_str: str) -> Optional['GameChoice']:
        """
        Parse user input to GameChoice with intelligent matching.
        Handles numbers, full words, and partial matches.
        """
        if not input_str:
            return None

        input_str = input_str.lower().strip()

        # Direct mapping
        mapping = {
            '1': 'rock', 'one': 'rock', 'rock': 'rock',
            '2': 'paper', 'two': 'paper', 'paper': 'paper',
            '3': 'scissors', 'three': 'scissors', 'scissors': 'scissors',
            'r': 'rock', 'p': 'paper', 's': 'scissors',
            'roc': 'rock', 'rok': 'rock', 'pap': 'paper', 'scis': 'scissors'
        }

        if input_str in mapping:
            return cls.from_value(mapping[input_str])

        # Partial matching
        for choice in cls:
            if choice.value.startswith(input_str) or input_str in choice.value:
                return choice

        return None

    @classmethod
    def from_value(cls, value: str) -> 'GameChoice':
        for choice in cls:
            if choice.value == value:
                return choice
        raise ValueError(f"Invalid choice: {value}")

    def __str__(self):
        return f"{self.emoji} {self.display_name}"


# -----------------------------
# Simplified Game Controller
# -----------------------------
class GameController:
    """Simplified but professional game controller."""

    def __init__(self):
        self.wins = 0
        self.losses = 0
        self.ties = 0
        self.rounds = 0
        self.winning_moves = {
            'rock': 'paper',
            'paper': 'scissors',
            'scissors': 'rock'
        }

    def play_round(self, player_choice: str) -> Dict[str, Any]:
        """Play a round and return results."""
        computer = random.choice(['rock', 'paper', 'scissors'])

        # Determine winner
        if player_choice == computer:
            result = 'tie'
            self.ties += 1
        elif self.winning_moves[player_choice] == computer:
            result = 'win'
            self.wins += 1
        else:
            result = 'lose'
            self.losses += 1

        self.rounds += 1

        # Generate messages
        messages = {
            ('rock', 'scissors'): "Rock crushes scissors!",
            ('paper', 'rock'): "Paper covers rock!",
            ('scissors', 'paper'): "Scissors cut paper!"
        }

        player_choice_obj = GameChoice.from_value(player_choice)
        computer_choice_obj = GameChoice.from_value(computer)

        if result == 'tie':
            message = f"Both chose {player_choice_obj.emoji}! It's a tie!"
        else:
            key = (player_choice, computer) if result == 'win' else (computer, player_choice)
            base_msg = messages.get(key, f"{computer} beats {player_choice}!")
            if result == 'win':
                message = f" {base_msg} You win!"
            else:
                message = f" {base_msg} Computer wins!"

        return {
            'success': True,
            'player_choice': player_choice,
            'computer_choice': computer,
            'result': result,
            'message': message,
            'stats': self.get_stats()
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get current statistics."""
        total = self.wins + self.losses + self.ties
        win_rate = (self.wins / total * 100) if total > 0 else 0

        return {
            'wins': self.wins,
            'losses': self.losses,
            'ties': self.ties,
            'total': total,
            'win_rate': round(win_rate, 1)
        }


# -----------------------------
# Main Game Interface
# -----------------------------
class GameInterface:
    """Professional game interface with voice support."""

    def __init__(self):
        self.controller = GameController()
        self.voice = ProfessionalVoiceManager()
        self.player_name = "Player"
        self.use_voice = False
        self.SCREEN_WIDTH = 70

    def run(self):
        """Main game loop."""
        try:
            self._show_welcome()
            self._setup_player()
            self._main_loop()
            self._show_farewell()
        except KeyboardInterrupt:
            self._handle_exit()
        except Exception as e:
            self._handle_error(e)

    def _show_welcome(self):
        """Display welcome screen."""
        print("=" * self.SCREEN_WIDTH)
        title = "ROCK • PAPER • SCISSORS - PROFESSIONAL EDITION"
        print(title.center(self.SCREEN_WIDTH))
        print("=" * self.SCREEN_WIDTH)
        print("\nFeatures: Voice Commands • Smart Recognition • Statistics")
        print("-" * self.SCREEN_WIDTH)

    def _setup_player(self):
        """Setup player preferences."""
        # Get name
        print("\nPlayer Setup")
        name = input("Enter your name: ").strip()
        if name:
            self.player_name = name

        # Check voice
        if self.voice.voice_enabled:
            print("\nVoice System Status:")
            stats = self.voice.get_stats()
            print(f"   • Microphone: {' Ready' if stats['enabled'] else ' Unavailable'}")
            print(f"   • Recognition Accuracy: {stats['success_rate']}%")

            choice = input("\nUse voice commands? (y/n): ").lower().strip()
            self.use_voice = choice in ('y', 'yes')

            if self.use_voice:
                self.voice.speak(f"Hello {self.player_name}! Let's play!")

    def _main_loop(self):
        """Main game loop."""
        print(f"\n{'=' * self.SCREEN_WIDTH}")
        print(f"Welcome, {self.player_name}! Let's play!")
        print(f"{'=' * self.SCREEN_WIDTH}")

        round_num = 1

        while True:
            print(f"\nROUND {round_num}")
            print("-" * self.SCREEN_WIDTH)

            # Get player choice
            choice = self._get_player_choice()

            if not choice:
                print("Using random choice...")
                choice = random.choice(['rock', 'paper', 'scissors'])

            # Play round
            result = self.controller.play_round(choice)

            # Display result
            print(f"\n{result['message']}")
            stats = result['stats']
            print(f"\nScore: {stats['wins']}W - {stats['losses']}L - {stats['ties']}T")
            print(f"   Win Rate: {stats['win_rate']}%")

            # Voice feedback
            if self.use_voice:
                self.voice.speak(result['message'], wait=False)

            # Play again?
            print()
            again = input("Play again? (y/n): ").lower().strip()
            if again not in ('y', 'yes'):
                break

            round_num += 1

    def _get_player_choice(self) -> Optional[str]:
        """Get player choice with voice or text."""
        # Try voice first
        if self.use_voice:
            voice_choice = self.voice.listen_patiently(
                prompt="Rock, Paper, or Scissors?",
                timeout=4,
                max_attempts=3
            )

            if voice_choice:
                choice = GameChoice.from_input(voice_choice)
                if choice:
                    print(f"\nYou chose: {choice}")
                    return choice.value

        # Text input
        print("\nChoose your move:")
        print("  [1] Rock  🪨")
        print("  [2] Paper  📄")
        print("  [3] Scissors  ✂️")

        while True:
            choice = input("\nYour choice: ").lower().strip()

            parsed = GameChoice.from_input(choice)
            if parsed:
                print(f"\nYou chose: {parsed}")
                return parsed.value

            print(" Invalid. Try 'rock', 'paper', 'scissors' or 1, 2, 3")

    def _show_farewell(self):
        """Show farewell screen."""
        stats = self.controller.get_stats()

        print(f"\n{'=' * self.SCREEN_WIDTH}")
        print("GAME OVER".center(self.SCREEN_WIDTH))
        print(f"{'=' * self.SCREEN_WIDTH}")
        print(f"\nFinal Statistics for {self.player_name}:")
        print(f"  • Wins:  {stats['wins']}")
        print(f"  • Losses: {stats['losses']}")
        print(f"  • Ties:  {stats['ties']}")
        print(f"  • Win Rate: {stats['win_rate']}%")
        print(f"\nThanks for playing! Come back soon!")

        if self.use_voice:
            self.voice.speak(f"Thanks for playing, {self.player_name}! You won {stats['wins']} games!")

    def _handle_exit(self):
        """Handle graceful exit."""
        print(f"\n\n{'!' * self.SCREEN_WIDTH}")
        print("Game interrupted. Thanks for playing!")
        print(f"{'!' * self.SCREEN_WIDTH}")

    def _handle_error(self, error: Exception):
        """Handle errors gracefully."""
        print(f"\n An error occurred: {error}")
        print("Please restart the game.")
        logger.error(f"Game error: {error}", exc_info=True)


# -----------------------------
# Main Entry Point
# -----------------------------
def main():
    """Main entry point."""
    # Set console to handle Unicode properly
    if platform.system() == 'Windows':
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)

    print("\nInitializing Rock Paper Scissors...")

    # Start game
    game = GameInterface()
    game.run()


if __name__ == "__main__":
    main()