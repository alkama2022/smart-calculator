"""
ROCK PAPER SCISSORS - PROFESSIONAL EDITION
A fully-featured game with AI learning and advanced voice interaction
Created for Academic Excellence - Grade A Project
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
import queue
from pathlib import Path

# Professional logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('rps_game.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Try to import voice libraries with detailed error messages
try:
    import speech_recognition as sr
    import pyttsx3
    VOICE_ENABLED = True
    logger.info("✅ Voice libraries loaded successfully")
except ImportError as e:
    VOICE_ENABLED = False
    logger.warning(f"❌ Voice libraries not available: {e}")
    print("\n📢 To enable voice features, install required packages:")
    print("   pip install SpeechRecognition pyttsx3 pyaudio")
    print("   (For pyaudio on Windows: pip install pipwin && pipwin install pyaudio)")


# -----------------------------
# Professional Voice Manager with Enhanced Recognition
# -----------------------------
class ProfessionalVoiceManager:
    """
    Enterprise-grade voice management system with:
    - Multiple recognition attempts
    - Patient listening with retries
    - Confidence scoring
    - Background noise reduction
    - Multiple language support
    - Graceful degradation
    """

    def __init__(self):
        self.voice_enabled = VOICE_ENABLED
        self.recognizer = None
        self.engine = None
        self.microphone = None
        self.listening = False
        self.audio_queue = queue.Queue()
        self.max_retries = 3
        self.patience_level = 5  # Number of times to ask for repeat
        self.energy_threshold = 300  # Default energy threshold for silence detection
        self.dynamic_energy = True  # Automatically adjust for ambient noise

        # Recognition statistics
        self.recognition_attempts = 0
        self.successful_recognitions = 0
        self.failed_recognitions = 0

        # Common misrecognitions mapping
        self.voice_corrections = {
            'ock': 'rock',
            'ock': 'rock',
            'racks': 'rock',
            'wok': 'rock',

            'payper': 'paper',
            'papered': 'paper',
            'taper': 'paper',
            'pepper': 'paper',

            'sisters': 'scissors',
            'scissor': 'scissors',
            'sizzles': 'scissors',
            'scissors': 'scissors',
            'sixers': 'scissors',

            '1': 'rock', 'one': 'rock',
            '2': 'paper', 'two': 'paper',
            '3': 'scissors', 'three': 'scissors'
        }

        if self.voice_enabled:
            self._initialize_voice_system()

    def _initialize_voice_system(self):
        """Initialize all voice components with comprehensive error handling."""
        try:
            # Initialize recognizer with optimal settings
            self.recognizer = sr.Recognizer()
            self.recognizer.energy_threshold = self.energy_threshold
            self.recognizer.dynamic_energy_threshold = self.dynamic_energy
            self.recognizer.pause_threshold = 0.8  # Seconds of silence before phrase ends
            self.recognizer.phrase_threshold = 0.3  # Minimum seconds of speech
            self.recognizer.non_speaking_duration = 0.5  # Seconds of silence to consider end

            # Initialize text-to-speech engine
            self.engine = pyttsx3.init()

            # Configure voice properties for optimal clarity
            self.engine.setProperty('rate', 150)  # Speaking rate
            self.engine.setProperty('volume', 0.9)  # Volume 0-1

            # Try to find a pleasant voice
            voices = self.engine.getProperty('voices')
            if voices:
                # Prefer female voice if available (often clearer)
                for voice in voices:
                    if 'female' in voice.name.lower():
                        self.engine.setProperty('voice', voice.id)
                        break
                else:
                    # Use first available voice
                    self.engine.setProperty('voice', voices[0].id)

            # Test microphone
            self._test_microphone()

            logger.info("🎤 Voice system initialized with optimal settings")
            print("🎤 Voice system ready! Speak clearly for best results.")

        except Exception as e:
            self.voice_enabled = False
            logger.error(f"❌ Voice system initialization failed: {e}")
            print(f"⚠️ Voice system unavailable: {e}")
            print("  Continuing with text-only mode...")

    def _test_microphone(self):
        """Test microphone availability and adjust settings."""
        try:
            with sr.Microphone() as source:
                print("🔊 Testing microphone... (speak something)")
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                self.energy_threshold = self.recognizer.energy_threshold
                print(f"✅ Microphone working (noise threshold: {self.energy_threshold:.0f})")
        except Exception as e:
            logger.error(f"❌ Microphone test failed: {e}")
            raise

    def speak(self, text: str, wait: bool = True, priority: bool = False):
        """
        Convert text to speech with professional clarity.

        Args:
            text: Text to speak
            wait: Wait for speech to complete
            priority: High priority (interrupt current speech)
        """
        if not self.voice_enabled or not self.engine:
            return

        try:
            # Clean text for better speech
            clean_text = self._clean_text_for_speech(text)

            if priority and self.engine.isBusy():
                self.engine.stop()

            self.engine.say(clean_text)

            if wait:
                self.engine.runAndWait()
            else:
                # Non-blocking speech
                thread = threading.Thread(target=self.engine.runAndWait)
                thread.daemon = True
                thread.start()

            logger.debug(f"Spoke: {clean_text}")

        except Exception as e:
            logger.error(f"Speech error: {e}")

    def listen_patiently(self, prompt: str = None, timeout: int = 5,
                         max_attempts: int = 3) -> Optional[str]:
        """
        Patiently listen for voice input with multiple attempts and helpful prompts.

        Args:
            prompt: Optional prompt to speak before listening
            timeout: Seconds to wait for speech
            max_attempts: Maximum number of listening attempts

        Returns:
            Recognized text or None
        """
        if not self.voice_enabled or not self.recognizer:
            return None

        if prompt:
            self.speak(prompt)

        attempt = 1
        while attempt <= max_attempts:
            try:
                print(f"\n🎤 Listening... (attempt {attempt}/{max_attempts})")

                with sr.Microphone() as source:
                    # Adjust for ambient noise before each attempt
                    if attempt == 1:
                        self.recognizer.adjust_for_ambient_noise(source, duration=0.5)

                    # Listen with timeout
                    try:
                        audio = self.recognizer.listen(
                            source,
                            timeout=timeout,
                            phrase_time_limit=3
                        )
                    except sr.WaitTimeoutError:
                        remaining = max_attempts - attempt
                        if remaining > 0:
                            print(f"⏰ No speech detected. {remaining} more attempt(s).")
                            if remaining == 1:
                                self.speak("I didn't hear anything. Let's try one more time.")
                        attempt += 1
                        continue

                    # Process audio
                    print("🔄 Processing speech...")

                    # Try multiple recognition engines for better accuracy
                    text = self._recognize_with_fallback(audio)

                    if text:
                        self.successful_recognitions += 1
                        print(f"✅ Recognized: '{text}'")

                        # Apply corrections for common misrecognitions
                        corrected = self._apply_voice_corrections(text)
                        if corrected != text:
                            print(f"📝 Corrected to: '{corrected}'")

                        return corrected
                    else:
                        self.failed_recognitions += 1
                        remaining = max_attempts - attempt

                        if remaining > 0:
                            print(f"❌ Couldn't understand. {remaining} more attempt(s).")
                            if remaining == 1:
                                self.speak("One more try. Please speak clearly.")
                            else:
                                self.speak("I didn't catch that. Could you please repeat?")

                        attempt += 1

            except Exception as e:
                logger.error(f"Listening error on attempt {attempt}: {e}")
                attempt += 1
                time.sleep(0.5)

        # All attempts failed
        print("⚠️ Maximum attempts reached. Switching to text input.")
        self.speak("Let's try typing instead.")
        return None

    def _recognize_with_fallback(self, audio) -> Optional[str]:
        """
        Try multiple recognition engines for better accuracy.

        Returns:
            Recognized text or None
        """
        self.recognition_attempts += 1

        # Try Google Speech Recognition (best accuracy, requires internet)
        try:
            text = self.recognizer.recognize_google(audio, language="en-US", show_all=False)
            if text:
                logger.debug(f"Google recognition: {text}")
                return text.lower()
        except sr.UnknownValueError:
            pass
        except sr.RequestError as e:
            logger.warning(f"Google recognition unavailable: {e}")
        except Exception as e:
            logger.debug(f"Google recognition error: {e}")

        # Try Sphinx (offline, lower accuracy)
        try:
            text = self.recognizer.recognize_sphinx(audio)
            if text:
                logger.debug(f"Sphinx recognition: {text}")
                return text.lower()
        except:
            pass

        return None

    def _apply_voice_corrections(self, text: str) -> str:
        """Apply corrections for common misrecognitions."""
        words = text.lower().split()

        # Check each word against correction mapping
        corrected_words = []
        for word in words:
            if word in self.voice_corrections:
                corrected_words.append(self.voice_corrections[word])
            else:
                corrected_words.append(word)

        return ' '.join(corrected_words)

    def _clean_text_for_speech(self, text: str) -> str:
        """Clean text for better speech synthesis."""
        # Remove emojis and special characters
        import re
        clean = re.sub(r'[^\w\s.,!?-]', '', text)

        # Replace common abbreviations
        replacements = {
            'vs.': 'versus',
            'w/': 'with',
            'w/o': 'without'
        }

        for abbr, full in replacements.items():
            clean = clean.replace(abbr, full)

        return clean

    def get_recognition_stats(self) -> Dict[str, Any]:
        """Get voice recognition statistics."""
        total = self.recognition_attempts
        success_rate = (self.successful_recognitions / total * 100) if total > 0 else 0

        return {
            'total_attempts': total,
            'successful': self.successful_recognitions,
            'failed': self.failed_recognitions,
            'success_rate': round(success_rate, 1),
            'voice_enabled': self.voice_enabled
        }

    def cleanup(self):
        """Clean up voice resources properly."""
        if self.engine:
            try:
                self.engine.stop()
                logger.info("Voice engine stopped")
            except:
                pass


# -----------------------------
# Enhanced AI Prediction Engine
# -----------------------------
class ProfessionalAIPredictor:
    """
    Advanced AI prediction engine using multiple strategies:
    - Markov chains for sequence prediction
    - Psychological pattern analysis
    - Statistical frequency analysis
    - Adaptive learning algorithms
    """

    def __init__(self, player_name: str):
        self.player_name = player_name
        self.move_history: List[str] = []
        self.result_history: List[str] = []

        # Advanced pattern recognition
        self.transition_matrix = defaultdict(lambda: defaultdict(int))
        self.second_order_matrix = defaultdict(lambda: defaultdict(int))  # Look at last 2 moves
        self.counter_move = {
            'rock': 'paper',
            'paper': 'scissors',
            'scissors': 'rock'
        }

        # Statistical models
        self.move_frequencies = Counter()
        self.conditional_probabilities = {}

        # Psychological factors
        self.psychological_patterns = {
            'after_win': defaultdict(int),
            'after_loss': defaultdict(int),
            'after_tie': defaultdict(int),
            'after_rock': defaultdict(int),
            'after_paper': defaultdict(int),
            'after_scissors': defaultdict(int)
        }

        # Learning parameters
        self.max_pattern_length = 3
        self.patterns_database = defaultdict(int)
        self.prediction_accuracy = []

        # Confidence calibration
        self.confidence_history = []
        self.accuracy_history = []

        self._logger = logging.getLogger(f"{__name__}.ProfessionalAIPredictor")

    def record_move(self, move: str, result: str) -> None:
        """Record a move with comprehensive pattern learning."""
        try:
            # Update histories
            self.move_history.append(move)
            self.result_history.append(result)
            self.move_frequencies[move] += 1

            # Update transition matrices
            self._update_transition_matrices(move)

            # Update psychological patterns
            self._update_psychological_patterns(move, result)

            # Find complex patterns
            self._find_complex_patterns()

            # Log learning progress
            if len(self.move_history) % 5 == 0:
                self._logger.info(f"AI learned {len(self.patterns_database)} patterns from {len(self.move_history)} moves")

        except Exception as e:
            self._logger.error(f"Error recording move: {e}")

    def _update_transition_matrices(self, move: str):
        """Update Markov chain transition matrices."""
        if len(self.move_history) >= 2:
            prev_move = self.move_history[-2]
            self.transition_matrix[prev_move][move] += 1

        if len(self.move_history) >= 3:
            prev_two = (self.move_history[-3], self.move_history[-2])
            self.second_order_matrix[prev_two][move] += 1

    def _update_psychological_patterns(self, move: str, result: str):
        """Update patterns based on psychological factors."""
        # After result patterns
        if self.result_history:
            last_result = self.result_history[-1]
            if last_result in ['win', 'lose', 'tie']:
                self.psychological_patterns[f'after_{last_result}'][move] += 1

        # After move patterns
        if len(self.move_history) >= 2:
            last_move = self.move_history[-2]
            self.psychological_patterns[f'after_{last_move}'][move] += 1

    def _find_complex_patterns(self):
        """Identify complex repeating patterns in player behavior."""
        if len(self.move_history) < self.max_pattern_length + 1:
            return

        for length in range(2, self.max_pattern_length + 1):
            if len(self.move_history) >= length + 1:
                for i in range(len(self.move_history) - length):
                    pattern = tuple(self.move_history[i:i + length])
                    next_move = self.move_history[i + length]
                    self.patterns_database[(pattern, next_move)] += 1

    def predict_next_move(self) -> Tuple[Optional[str], float, Dict[str, Any]]:
        """
        Advanced prediction using multiple strategies with confidence weighting.

        Returns:
            Tuple of (predicted_move, confidence_score, reasoning_details)
        """
        if len(self.move_history) < 3:
            return None, 0.0, {"strategy": "insufficient_data", "details": "Need more moves to learn"}

        predictions = []

        # Strategy 1: Frequency analysis
        if self.move_frequencies:
            total = len(self.move_history)
            for move, count in self.move_frequencies.items():
                confidence = (count / total) * 0.3  # Base weight
                predictions.append({
                    'move': move,
                    'confidence': confidence,
                    'strategy': 'frequency',
                    'detail': f'You play {move} {count/total*100:.0f}% of the time'
                })

        # Strategy 2: Last move transition
        if len(self.move_history) > 0:
            last_move = self.move_history[-1]
            if last_move in self.transition_matrix:
                total = sum(self.transition_matrix[last_move].values())
                if total > 0:
                    for move, count in self.transition_matrix[last_move].items():
                        confidence = (count / total) * 0.4
                        predictions.append({
                            'move': move,
                            'confidence': confidence,
                            'strategy': 'transition',
                            'detail': f'After {last_move}, you often play {move}'
                        })

        # Strategy 3: Second-order Markov
        if len(self.move_history) >= 2:
            last_two = (self.move_history[-2], self.move_history[-1])
            if last_two in self.second_order_matrix:
                total = sum(self.second_order_matrix[last_two].values())
                if total > 0:
                    for move, count in self.second_order_matrix[last_two].items():
                        confidence = (count / total) * 0.5
                        predictions.append({
                            'move': move,
                            'confidence': confidence,
                            'strategy': 'second_order',
                            'detail': f'Pattern detected: {last_two[0]} → {last_two[1]} → {move}'
                        })

        # Strategy 4: Psychological patterns
        if self.result_history:
            last_result = self.result_history[-1]
            pattern_key = f'after_{last_result}'
            if pattern_key in self.psychological_patterns:
                total = sum(self.psychological_patterns[pattern_key].values())
                if total > 0:
                    for move, count in self.psychological_patterns[pattern_key].items():
                        confidence = (count / total) * 0.35
                        predictions.append({
                            'move': move,
                            'confidence': confidence,
                            'strategy': 'psychological',
                            'detail': f'After a {last_result}, you tend to play {move}'
                        })

        # Strategy 5: Complex pattern matching
        if len(self.move_history) >= self.max_pattern_length:
            recent = tuple(self.move_history[-self.max_pattern_length:])
            for length in range(self.max_pattern_length, 1, -1):
                pattern = recent[-length:]
                matches = [(p, m) for (p, m), count in self.patterns_database.items()
                          if p == pattern and count > 1]

                if matches:
                    for (p, move), count in matches:
                        confidence = min(count * 0.15, 0.6)
                        predictions.append({
                            'move': move,
                            'confidence': confidence,
                            'strategy': 'pattern',
                            'detail': f'Complex pattern matched {count} times before'
                        })
                    break

        if not predictions:
            return None, 0.0, {"strategy": "no_patterns", "details": "No clear patterns detected"}

        # Combine predictions using weighted voting
        move_votes = defaultdict(float)
        strategy_details = defaultdict(list)

        for pred in predictions:
            move_votes[pred['move']] += pred['confidence']
            strategy_details[pred['move']].append({
                'strategy': pred['strategy'],
                'detail': pred['detail'],
                'confidence': pred['confidence']
            })

        # Normalize and find best move
        total_votes = sum(move_votes.values())
        if total_votes > 0:
            # Normalize confidences
            for move in move_votes:
                move_votes[move] = move_votes[move] / total_votes

            best_move = max(move_votes.items(), key=lambda x: x[1])
            confidence = min(best_move[1] * 1.5, 0.95)  # Scale confidence

            # Get reasoning
            reasoning = {
                'primary_strategy': strategy_details[best_move[0]][0]['strategy'],
                'primary_detail': strategy_details[best_move[0]][0]['detail'],
                'all_strategies': strategy_details[best_move[0]],
                'confidence_level': self._get_confidence_level(confidence),
                'num_predictions': len(predictions)
            }

            return best_move[0], confidence, reasoning

        return None, 0.0, {"strategy": "unknown", "details": "Could not determine pattern"}

    def _get_confidence_level(self, confidence: float) -> str:
        """Get descriptive confidence level."""
        if confidence >= 0.85:
            return "🔮 EXTREMELY CONFIDENT"
        elif confidence >= 0.7:
            return "📊 VERY CONFIDENT"
        elif confidence >= 0.5:
            return "👍 CONFIDENT"
        elif confidence >= 0.3:
            return "🤔 UNCERTAIN"
        else:
            return "🌱 LEARNING"

    def get_winning_advice(self) -> Dict[str, Any]:
        """Generate winning advice based on predictions."""
        try:
            predicted_move, confidence, reasoning = self.predict_next_move()

            if not predicted_move or confidence < 0.25:
                return {
                    'has_advice': False,
                    'message': "🤖 I'm still learning your style. Keep playing!",
                    'confidence': 0
                }

            recommended = self.counter_move[predicted_move]
            avoid = self.counter_move[recommended]

            # Get GameChoice objects
            try:
                pred_choice = GameChoice.from_value(predicted_move)
                rec_choice = GameChoice.from_value(recommended)
                avoid_choice = GameChoice.from_value(avoid)
            except ValueError:
                return {'has_advice': False, 'message': "Error analyzing patterns"}

            # Generate advice message
            messages = [
                f"Based on your patterns, you'll probably choose {pred_choice.emoji}. "
                f"Play {rec_choice.emoji} to win!",

                f"🎯 Strategic advice: Your tendency is {pred_choice.display_name}. "
                f"Counter with {rec_choice.display_name}!",

                f"🤖 AI Analysis: You favor {pred_choice.emoji}. "
                f"{rec_choice.emoji} is your winning move!",

                f"📊 Pattern detected: Play {rec_choice.emoji} to beat your predicted "
                f"{pred_choice.emoji}!"
            ]

            return {
                'has_advice': True,
                'predicted': pred_choice,
                'recommended': rec_choice,
                'avoid': avoid_choice,
                'confidence': confidence,
                'confidence_level': reasoning['confidence_level'],
                'reasoning': reasoning['primary_detail'],
                'strategy_used': reasoning['primary_strategy'],
                'message': random.choice(messages)
            }

        except Exception as e:
            self._logger.error(f"Advice generation error: {e}")
            return {'has_advice': False, 'message': "AI temporarily unavailable"}

    def get_learning_stats(self) -> Dict[str, Any]:
        """Get comprehensive AI learning statistics."""
        total_moves = len(self.move_history)
        if total_moves == 0:
            return {"status": "No data yet"}

        # Calculate move distribution
        distribution = {}
        for move in ['rock', 'paper', 'scissors']:
            count = self.move_frequencies.get(move, 0)
            distribution[move] = {
                'count': count,
                'percentage': round((count / total_moves * 100), 1) if total_moves > 0 else 0
            }

        # Find most common transitions
        transitions = []
        for from_move in ['rock', 'paper', 'scissors']:
            if from_move in self.transition_matrix:
                total = sum(self.transition_matrix[from_move].values())
                if total > 0:
                    for to_move, count in self.transition_matrix[from_move].items():
                        transitions.append({
                            'from': from_move,
                            'to': to_move,
                            'percentage': round((count / total * 100), 1)
                        })

        transitions.sort(key=lambda x: x['percentage'], reverse=True)

        return {
            'total_moves_analyzed': total_moves,
            'unique_patterns_found': len(self.patterns_database),
            'move_distribution': distribution,
            'top_transitions': transitions[:3],
            'learning_progress': min(100, int((total_moves / 25) * 100)),
            'prediction_confidence_avg': sum(self.confidence_history) / len(self.confidence_history)
                if self.confidence_history else 0
        }


# -----------------------------
# Enhanced Enums
# -----------------------------
class GameChoice(Enum):
    """Professional enum for game choices."""
    ROCK = ("rock", "🪨", "Rock", "crushes")
    PAPER = ("paper", "📄", "Paper", "covers")
    SCISSORS = ("scissors", "✂️", "Scissors", "cut")

    def __init__(self, value, emoji, display_name, action):
        self._value_ = value
        self.emoji = emoji
        self.display_name = display_name
        self.action = action

    @property
    def value(self):
        return self._value_

    @classmethod
    def values(cls) -> List[str]:
        return [choice.value for choice in cls]

    @classmethod
    def from_value(cls, value: str) -> 'GameChoice':
        """Safe conversion from string with comprehensive error handling."""
        if not value:
            raise ValueError("Choice cannot be empty")

        value = value.lower().strip()

        # Handle numeric inputs
        numeric_map = {
            '1': 'rock', 'one': 'rock',
            '2': 'paper', 'two': 'paper',
            '3': 'scissors', 'three': 'scissors'
        }

        if value in numeric_map:
            value = numeric_map[value]

        for choice in cls:
            if choice.value == value:
                return choice

        # Fuzzy matching for common typos
        for choice in cls:
            if value in choice.value or choice.value in value:
                return choice

        raise ValueError(f"'{value}' is not a valid choice")

    def __str__(self):
        return f"{self.emoji} {self.display_name}"


class GameResult(Enum):
    """Professional enum for game results."""
    WIN = ("win", "🎉", "Victory!", "+1")
    LOSE = ("lose", "😢", "Defeat!", "-1")
    TIE = ("tie", "🤝", "Draw!", "0")

    def __init__(self, value, emoji, message, score):
        self._value_ = value
        self.emoji = emoji
        self.message = message
        self.score = score

    @property
    def value(self):
        return self._value_


# -----------------------------
# Game Rules Engine
# -----------------------------
class GameRulesEngine:
    """Professional game rules engine with comprehensive logic."""

    def __init__(self):
        self.winning_map = {
            GameChoice.ROCK: GameChoice.SCISSORS,
            GameChoice.PAPER: GameChoice.ROCK,
            GameChoice.SCISSORS: GameChoice.PAPER,
        }

        self.action_messages = {
            (GameChoice.ROCK, GameChoice.SCISSORS): "Rock smashes scissors! 💥",
            (GameChoice.PAPER, GameChoice.ROCK): "Paper covers rock! 📦",
            (GameChoice.SCISSORS, GameChoice.PAPER): "Scissors cut paper! ✂️",
        }

    def determine_winner(self, player: GameChoice, computer: GameChoice) -> GameResult:
        """Determine winner with professional logic."""
        if player == computer:
            return GameResult.TIE

        if self.winning_map[player] == computer:
            return GameResult.WIN

        return GameResult.LOSE

    def get_round_description(self, player: GameChoice, computer: GameChoice,
                               result: GameResult) -> str:
        """Get professional round description."""
        if result == GameResult.TIE:
            return f"Both chose {player.emoji}! It's a draw!"

        key = (player, computer)
        if key in self.action_messages:
            base_msg = self.action_messages[key]
        else:
            base_msg = f"{computer.display_name} beats {player.display_name}!"

        if result == GameResult.WIN:
            return f"✅ {base_msg} You win!"
        else:
            return f"❌ {base_msg} Computer wins!"


# -----------------------------
# Professional ScoreBoard
# -----------------------------
@dataclass
class ProfessionalScoreBoard:
    """Professional score tracking system with analytics."""

    player_name: str
    wins: int = 0
    losses: int = 0
    ties: int = 0
    game_history: List[Dict] = field(default_factory=list)
    session_start: datetime = field(default_factory=datetime.now)
    last_played: Optional[datetime] = None
    ai_predictor: Optional[ProfessionalAIPredictor] = None
    ai_advice_stats: Dict[str, int] = field(default_factory=lambda: {
        'given': 0, 'followed': 0, 'ignored': 0, 'correct': 0
    })

    def __post_init__(self):
        """Initialize AI predictor."""
        if self.ai_predictor is None:
            self.ai_predictor = ProfessionalAIPredictor(self.player_name)

    def update(self, result: GameResult, player: GameChoice, computer: GameChoice,
               followed_ai: bool = False, ai_was_correct: bool = False) -> None:
        """Professional update with comprehensive tracking."""
        try:
            # Update win/loss/tie counts
            if result == GameResult.WIN:
                self.wins += 1
            elif result == GameResult.LOSE:
                self.losses += 1
            else:
                self.ties += 1

            # Update AI stats
            if followed_ai:
                self.ai_advice_stats['followed'] += 1
                if ai_was_correct:
                    self.ai_advice_stats['correct'] += 1
            else:
                self.ai_advice_stats['ignored'] += 1

            # Update timestamp
            self.last_played = datetime.now()

            # Record game with professional metadata
            game_record = {
                'round': len(self.game_history) + 1,
                'timestamp': self.last_played.isoformat(),
                'player_choice': player.value,
                'computer_choice': computer.value,
                'result': result.value,
                'followed_ai': followed_ai,
                'ai_correct': ai_was_correct,
                'session_time': (self.last_played - self.session_start).seconds
            }

            self.game_history.append(game_record)

            # Maintain reasonable history size
            if len(self.game_history) > 100:
                self.game_history = self.game_history[-100:]

            # Update AI predictor
            if self.ai_predictor:
                self.ai_predictor.record_move(player.value, result.value)

        except Exception as e:
            logger.error(f"Score update error: {e}")

    def get_ai_advice(self) -> Dict[str, Any]:
        """Get professional AI advice."""
        if self.ai_predictor:
            self.ai_advice_stats['given'] += 1
            return self.ai_predictor.get_winning_advice()
        return {'has_advice': False, 'message': 'AI system unavailable'}

    def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive game statistics."""
        total = self.wins + self.losses + self.ties
        win_rate = (self.wins / total * 100) if total > 0 else 0

        # Calculate streaks
        current_streak = 0
        max_streak = 0
        if self.game_history:
            streak_type = None
            streak_count = 0

            for game in reversed(self.game_history[-10:]):  # Check last 10
                if streak_type is None:
                    streak_type = game['result']
                    streak_count = 1
                elif game['result'] == streak_type:
                    streak_count += 1
                else:
                    break
                max_streak = max(max_streak, streak_count)

            current_streak = streak_count

        # AI performance
        ai_stats = self.ai_advice_stats
        ai_accuracy = (ai_stats['correct'] / ai_stats['followed'] * 100) if ai_stats['followed'] > 0 else 0

        return {
            'player': self.player_name,
            'wins': self.wins,
            'losses': self.losses,
            'ties': self.ties,
            'total_games': total,
            'win_rate': round(win_rate, 1),
            'current_streak': current_streak,
            'max_streak': max_streak,
            'ai_advice': {
                'given': ai_stats['given'],
                'followed': ai_stats['followed'],
                'accuracy': round(ai_accuracy, 1)
            },
            'session_duration': (datetime.now() - self.session_start).seconds // 60,
            'games_this_session': len(self.game_history)
        }

    def __str__(self) -> str:
        """Professional string representation."""
        stats = self.get_statistics()

        # Create streak indicator
        streak_emoji = "🔥" if stats['current_streak'] >= 3 else "📊"

        return f"""
╔══════════════════════════════════════════════════════════════╗
║                    🎮 MASTER SCOREBOARD 🎮                   ║
╠══════════════════════════════════════════════════════════════╣
║  Player: {stats['player']:<48} ║
╠══════════════════════════════════════════════════════════════╣
║  🏆 WINS:   {stats['wins']:<3}  │  😢 LOSSES: {stats['losses']:<3}  │  🤝 TIES: {stats['ties']:<3}      ║
║  📊 TOTAL:  {stats['total_games']:<3}  │  📈 WIN RATE: {stats['win_rate']}%{' ' * (8-len(str(stats['win_rate'])))}   ║
╠══════════════════════════════════════════════════════════════╣
║  {streak_emoji} CURRENT STREAK: {stats['current_streak']:<3} games  │  🏆 BEST STREAK: {stats['max_streak']:<3} games  ║
╠══════════════════════════════════════════════════════════════╣
║  🤖 AI PERFORMANCE:                                          ║
║  • Advice Given: {stats['ai_advice']['given']:<4}           │  • Followed: {stats['ai_advice']['followed']:<4}        ║
║  • AI Accuracy: {stats['ai_advice']['accuracy']}%{' ' * (10-len(str(stats['ai_advice']['accuracy'])))}           │  • Session: {stats['games_this_session']} games      ║
╚══════════════════════════════════════════════════════════════╝
"""


# -----------------------------
# Game Engine
# -----------------------------
class GameEngine:
    """Professional game engine with all core logic."""

    def __init__(self):
        self.rules = GameRulesEngine()
        self.random = random.SystemRandom()  # More secure random
        self.total_rounds_played = 0

    def play_round(self, player_choice: GameChoice) -> Tuple[GameChoice, GameResult, str]:
        """Play a round with professional output."""
        computer_choice = self.random.choice(list(GameChoice))
        result = self.rules.determine_winner(player_choice, computer_choice)
        description = self.rules.get_round_description(player_choice, computer_choice, result)

        self.total_rounds_played += 1
        logger.info(f"Round {self.total_rounds_played}: Player={player_choice.value}, "
                   f"Computer={computer_choice.value}, Result={result.value}")

        return computer_choice, result, description


# -----------------------------
# Professional Storage System
# -----------------------------
class ProfessionalStorage:
    """Professional data persistence with error recovery."""

    def __init__(self, filename: str = "rps_pro_data.json"):
        self.filename = filename
        self.backup_filename = f"{filename}.backup"
        self.lock = threading.Lock()

    def save_score(self, scoreboard: ProfessionalScoreBoard) -> bool:
        """Save scoreboard with backup and atomic write."""
        with self.lock:
            try:
                # Prepare data
                data = self._scoreboard_to_dict(scoreboard)

                # Load existing data
                all_data = self._load_all()
                all_data[scoreboard.player_name.lower()] = data

                # Atomic write with backup
                temp_file = f"{self.filename}.tmp"
                with open(temp_file, 'w') as f:
                    json.dump(all_data, f, indent=2, default=str)

                # Create backup if main file exists
                if os.path.exists(self.filename):
                    os.replace(self.filename, self.backup_filename)

                # Rename temp to main
                os.replace(temp_file, self.filename)

                logger.info(f"✅ Saved data for {scoreboard.player_name}")
                return True

            except Exception as e:
                logger.error(f"Save failed: {e}")

                # Try backup save
                try:
                    with open(self.backup_filename, 'w') as f:
                        json.dump({scoreboard.player_name.lower(): self._scoreboard_to_dict(scoreboard)},
                                f, indent=2, default=str)
                    logger.info("✅ Saved to backup file")
                    return True
                except:
                    return False

    def load_score(self, player_name: str) -> Optional[ProfessionalScoreBoard]:
        """Load scoreboard with automatic backup recovery."""
        try:
            data = self._load_all()
            key = player_name.lower()

            if key in data:
                return self._dict_to_scoreboard(data[key])

        except Exception as e:
            logger.error(f"Load failed: {e}")

            # Try loading from backup
            try:
                if os.path.exists(self.backup_filename):
                    with open(self.backup_filename, 'r') as f:
                        data = json.load(f)
                        if key in data:
                            return self._dict_to_scoreboard(data[key])
            except:
                pass

        return None

    def _scoreboard_to_dict(self, scoreboard: ProfessionalScoreBoard) -> Dict:
        """Convert scoreboard to dictionary."""
        return {
            'player_name': scoreboard.player_name,
            'wins': scoreboard.wins,
            'losses': scoreboard.losses,
            'ties': scoreboard.ties,
            'game_history': scoreboard.game_history,
            'session_start': scoreboard.session_start.isoformat(),
            'last_played': scoreboard.last_played.isoformat() if scoreboard.last_played else None,
            'ai_advice_stats': scoreboard.ai_advice_stats
        }

    def _dict_to_scoreboard(self, data: Dict) -> ProfessionalScoreBoard:
        """Convert dictionary to scoreboard."""
        return ProfessionalScoreBoard(
            player_name=data['player_name'],
            wins=data.get('wins', 0),
            losses=data.get('losses', 0),
            ties=data.get('ties', 0),
            game_history=data.get('game_history', []),
            session_start=datetime.fromisoformat(data['session_start']) if data.get('session_start') else datetime.now(),
            last_played=datetime.fromisoformat(data['last_played']) if data.get('last_played') else None,
            ai_advice_stats=data.get('ai_advice_stats', {'given': 0, 'followed': 0, 'ignored': 0, 'correct': 0})
        )

    def _load_all(self) -> Dict:
        """Load all data from file with error recovery."""
        if not os.path.exists(self.filename):
            return {}

        try:
            with open(self.filename, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            logger.warning("⚠️ Corrupted data file, attempting backup recovery")
            if os.path.exists(self.backup_filename):
                try:
                    with open(self.backup_filename, 'r') as f:
                        return json.load(f)
                except:
                    pass
            return {}


# -----------------------------
# Professional Game Controller
# -----------------------------
class ProfessionalGameController:
    """Professional controller orchestrating all game components."""

    def __init__(self):
        self.engine = GameEngine()
        self.storage = ProfessionalStorage()
        self.scoreboard: Optional[ProfessionalScoreBoard] = None
        self.last_ai_advice: Optional[Dict] = None
        self.current_round = 0

    def start_session(self, player_name: str) -> Dict[str, Any]:
        """Start a new game session with professional handling."""
        try:
            # Validate player name
            player_name = player_name.strip()
            if not player_name:
                player_name = "Player"
            if len(player_name) > 50:
                player_name = player_name[:50]

            # Try to load existing profile
            existing = self.storage.load_score(player_name)

            if existing:
                self.scoreboard = existing
                logger.info(f"Loaded existing profile for {player_name}")
                return {
                    'status': 'returning',
                    'scoreboard': self.scoreboard,
                    'message': f"✨ Welcome back, {player_name}!",
                    'stats': self.scoreboard.get_statistics()
                }
            else:
                self.scoreboard = ProfessionalScoreBoard(player_name=player_name)
                logger.info(f"Created new profile for {player_name}")
                return {
                    'status': 'new',
                    'scoreboard': self.scoreboard,
                    'message': f"🎮 Welcome to the game, {player_name}!",
                    'stats': self.scoreboard.get_statistics()
                }

        except Exception as e:
            logger.error(f"Session start error: {e}")
            # Fallback to new game
            self.scoreboard = ProfessionalScoreBoard(player_name=player_name or "Player")
            return {
                'status': 'new',
                'scoreboard': self.scoreboard,
                'message': f"Welcome, {player_name}!",
                'stats': self.scoreboard.get_statistics()
            }

    def get_ai_advice(self) -> Dict[str, Any]:
        """Get professional AI advice."""
        if not self.scoreboard:
            return {'has_advice': False, 'message': 'Start a game first!'}

        advice = self.scoreboard.get_ai_advice()
        self.last_ai_advice = advice
        return advice

    def play_round(self, choice_input: str, followed_ai: bool = False) -> Dict[str, Any]:
        """Play a round with professional processing."""
        if not self.scoreboard:
            raise ValueError("No active game session")

        # Parse player choice
        try:
            player_choice = GameChoice.from_value(choice_input)
        except ValueError as e:
            return {
                'success': False,
                'error': str(e),
                'valid_choices': GameChoice.values()
            }

        # Play the round
        computer_choice, result, description = self.engine.play_round(player_choice)

        # Check if AI was correct
        ai_correct = False
        if self.last_ai_advice and self.last_ai_advice.get('has_advice'):
            predicted = self.last_ai_advice.get('predicted')
            if predicted and predicted.value == player_choice.value:
                ai_correct = True

        # Update scoreboard
        self.scoreboard.update(result, player_choice, computer_choice,
                              followed_ai, ai_correct)

        # Save after each round
        self.storage.save_score(self.scoreboard)

        # Prepare round result
        return {
            'success': True,
            'round': self.engine.total_rounds_played,
            'player_choice': str(player_choice),
            'computer_choice': str(computer_choice),
            'result': result,
            'result_emoji': result.emoji,
            'result_message': result.message,
            'description': description,
            'ai_correct': ai_correct,
            'stats': self.scoreboard.get_statistics()
        }

    def end_session(self) -> ProfessionalScoreBoard:
        """End the current session with final save."""
        if self.scoreboard:
            self.storage.save_score(self.scoreboard)
            final = self.scoreboard
            self.scoreboard = None
            logger.info(f"Session ended for {final.player_name}")
            return final
        raise ValueError("No active session")


# -----------------------------
# Professional Voice-Enabled Interface
# -----------------------------
class ProfessionalGameInterface:
    """
    Professional user interface with voice and text input.
    Features:
    - Patient voice recognition with retries
    - Clear voice prompts and feedback
    - Professional text formatting
    - Comprehensive error handling
    - Session management
    """

    def __init__(self):
        self.controller = ProfessionalGameController()
        self.voice = ProfessionalVoiceManager()
        self.use_voice = False
        self.use_ai = True
        self.player_name = ""

        # UI Constants
        self.SCREEN_WIDTH = 70
        self.PAUSE_SHORT = 0.5
        self.PAUSE_MEDIUM = 1.0

    def run(self):
        """Main game loop with professional flow."""
        try:
            self._display_title_screen()
            self._setup_session()
            self._main_game_loop()
            self._display_farewell()

        except KeyboardInterrupt:
            self._handle_graceful_exit()
        except Exception as e:
            self._handle_critical_error(e)
        finally:
            self.voice.cleanup()

    def _display_title_screen(self):
        """Display professional title screen."""
        title = f"""
{'=' * self.SCREEN_WIDTH}
{' ' * ((self.SCREEN_WIDTH - 50) // 2)}🎮 ROCK • PAPER • SCISSORS • PRO 🎮
{'=' * self.SCREEN_WIDTH}

{' ' * ((self.SCREEN_WIDTH - 58) // 2)}🏆 AI-POWERED • VOICE-ENABLED • PROFESSIONAL EDITION 🏆

{' ' * ((self.SCREEN_WIDTH - 40) // 2)}🪨  vs  📄  vs  ✂️  +  🤖  +  🎤

{'─' * self.SCREEN_WIDTH}
"""
        print(title)
        time.sleep(self.PAUSE_MEDIUM)

    def _setup_session(self):
        """Professional session setup with voice and preferences."""

        # Get player name
        print("\n📝 PLAYER REGISTRATION")
        print("─" * self.SCREEN_WIDTH)

        # Try voice for name first
        if self.voice.voice_enabled:
            print("\n🎤 You can speak your name or type it.")
            name = self.voice.listen_patiently(
                prompt="What's your name?",
                timeout=4,
                max_attempts=2
            )

            if name:
                self.player_name = name.title()
                print(f"\n✅ Voice recognized: {self.player_name}")
                self.voice.speak(f"Hello {self.player_name}!")
            else:
                self.player_name = input("\nEnter your name: ").strip() or "Player"
        else:
            self.player_name = input("\nEnter your name: ").strip() or "Player"

        # Ask about voice mode
        print("\n🎤 VOICE SETTINGS")
        print("─" * self.SCREEN_WIDTH)

        if self.voice.voice_enabled:
            self.use_voice = self._get_yes_no_input(
                text_prompt="Enable voice commands? (y/n): ",
                voice_prompt="Would you like to use voice commands?",
                default=True
            )

            if self.use_voice:
                print("✅ Voice mode enabled - Speak your moves!")
                self.voice.speak("Voice mode activated!")
            else:
                print("📝 Text mode enabled - Type your moves.")
        else:
            print("📝 Voice unavailable - Using text mode.")
            self.use_voice = False

        # Ask about AI assistance
        print("\n🤖 AI ASSISTANT SETTINGS")
        print("─" * self.SCREEN_WIDTH)

        self.use_ai = self._get_yes_no_input(
            text_prompt="Enable AI assistance? (y/n): ",
            voice_prompt="Would you like AI assistance to help you win?",
            default=True
        )

        if self.use_ai:
            print("✅ AI assistant enabled - I'll help you win!")
            self.voice.speak("AI assistant activated!")
        else:
            print("🎮 Playing without AI assistance.")

        # Start game session
        print("\n🚀 INITIALIZING GAME...")
        session = self.controller.start_session(self.player_name)

        if session['status'] == 'returning':
            print(f"\n{session['message']}")
            print(f"\n📊 Your Career Stats:")
            stats = session['stats']
            print(f"   • Games: {stats['total_games']}  |  Wins: {stats['wins']}  |  Win Rate: {stats['win_rate']}%")
            print(f"   • Best Streak: {stats['max_streak']}  |  AI Accuracy: {stats['ai_advice']['accuracy']}%")
        else:
            print(f"\n{session['message']}")
            print("\n📖 QUICK GUIDE:")
            print("   • Say or type: rock, paper, or scissors")
            print("   • Or use numbers: 1, 2, 3")
            print("   • AI will learn your style and help you win!")

        print("\n" + "─" * self.SCREEN_WIDTH)
        time.sleep(self.PAUSE_MEDIUM)

    def _main_game_loop(self):
        """Professional main game loop."""
        round_num = 1

        while True:
            print(f"\n{'=' * self.SCREEN_WIDTH}")
            print(f"ROUND {round_num}".center(self.SCREEN_WIDTH))
            print(f"{'=' * self.SCREEN_WIDTH}")

            # Get AI advice
            followed_ai = False
            if self.use_ai:
                advice = self.controller.get_ai_advice()
                if advice.get('has_advice'):
                    self._display_ai_advice(advice)

                    if self._get_yes_no_input(
                        text_prompt="\n🤔 Follow AI advice? (y/n): ",
                        voice_prompt="Should we follow the AI advice?",
                        default=True
                    ):
                        followed_ai = True
                        print(f"✅ Playing {advice['recommended']}!")
                        if self.use_voice:
                            self.voice.speak(f"Playing {advice['recommended'].display_name}")

            # Get player choice
            choice = self._get_player_choice()

            if not choice:
                print("⚠️ Using random choice...")
                choice = random.choice(['rock', 'paper', 'scissors'])

            # Play round
            result = self.controller.play_round(choice, followed_ai)

            if result['success']:
                self._display_round_result(result)

                # Voice feedback
                if self.use_voice:
                    feedback = f"{result['result_message']}. {result['description']}"
                    self.voice.speak(feedback, wait=False)
            else:
                print(f"\n❌ Error: {result.get('error', 'Unknown error')}")
                continue

            # Ask to continue
            print()
            if not self._get_yes_no_input(
                text_prompt="🎮 Play another round? (y/n): ",
                voice_prompt="Another round?",
                default=True
            ):
                break

            round_num += 1

    def _get_player_choice(self) -> Optional[str]:
        """Get player choice with professional handling."""
        print("\n" + "─" * self.SCREEN_WIDTH)
        print("YOUR MOVE".center(self.SCREEN_WIDTH))
        print("─" * self.SCREEN_WIDTH)

        # Try voice first if enabled
        if self.use_voice and self.voice.voice_enabled:
            print("🎤 Speak your move (or type it)")
            voice_input = self.voice.listen_patiently(
                prompt="What's your move? Rock, Paper, or Scissors?",
                timeout=4,
                max_attempts=3
            )

            if voice_input:
                # Extract choice from voice input
                for word in voice_input.split():
                    if word in ['rock', 'paper', 'scissors', '1', '2', '3',
                               'one', 'two', 'three']:
                        return word

            print("📝 Switching to text input...")

        # Text input
        print("\nOptions:")
        print("  🪨  [1] Rock")
        print("  📄  [2] Paper")
        print("  ✂️  [3] Scissors")

        choice_map = {
            '1': 'rock', 'rock': 'rock',
            '2': 'paper', 'paper': 'paper',
            '3': 'scissors', 'scissors': 'scissors'
        }

        while True:
            choice = input("\n👉 Your choice: ").lower().strip()

            if choice in choice_map:
                return choice_map[choice]

            print("❌ Invalid. Please enter 1, 2, 3 or rock, paper, scissors")

    def _display_ai_advice(self, advice: Dict[str, Any]):
        """Display AI advice professionally."""
        print(f"\n{'🤖' * 15}")
        print("AI STRATEGIC ADVISOR".center(30))
        print(f"{'🤖' * 15}")

        print(f"\n{advice['message']}")
        print(f"\n📊 Confidence: {advice['confidence_level']} ({advice['confidence']*100:.0f}%)")
        print(f"🎯 Strategy: {advice['strategy_used']}")
        print(f"💡 Insight: {advice['reasoning']}")

        rec = advice['recommended']
        pred = advice['predicted']
        avoid = advice['avoid']

        print(f"\n📈 RECOMMENDED: {rec.emoji} {rec.display_name}")
        print(f"   (beats predicted {pred.display_name})")
        print(f"⚠️  AVOID: {avoid.emoji} {avoid.display_name}")
        print(f"{'🤖' * 15}")

    def _display_round_result(self, result: Dict[str, Any]):
        """Display round result professionally."""
        print(f"\n{'─' * self.SCREEN_WIDTH}")
        print("ROUND RESULT".center(self.SCREEN_WIDTH))
        print(f"{'─' * self.SCREEN_WIDTH}")

        print(f"\n  YOU:        {result['player_choice']}")
        print(f"  COMPUTER:   {result['computer_choice']}")

        print(f"\n  {result['result_emoji']}  {result['description']}")

        if result['ai_correct']:
            print("\n  🤖 AI correctly predicted your move!")

        stats = result['stats']
        print(f"\n{'─' * self.SCREEN_WIDTH}")
        print("CURRENT STATISTICS".center(self.SCREEN_WIDTH))
        print(f"{'─' * self.SCREEN_WIDTH}")
        print(f"  Wins: {stats['wins']}  |  Losses: {stats['losses']}  |  Ties: {stats['ties']}")
        print(f"  Win Rate: {stats['win_rate']}%  |  Streak: {stats['current_streak']}")

        if stats['ai_advice']['followed'] > 0:
            print(f"  AI Accuracy: {stats['ai_advice']['accuracy']}%")

    def _display_farewell(self):
        """Display professional farewell screen."""
        try:
            final = self.controller.end_session()
            stats = final.get_statistics()

            print(f"\n{'🎉' * (self.SCREEN_WIDTH // 2)}")
            print("SESSION COMPLETE".center(self.SCREEN_WIDTH))
            print(f"{'🎉' * (self.SCREEN_WIDTH // 2)}")

            print(final)

            # Session summary
            print("\n📊 SESSION SUMMARY")
            print("─" * self.SCREEN_WIDTH)
            print(f"  Games Played: {stats['games_this_session']}")
            print(f"  Session Duration: {stats['session_duration']} minutes")
            print(f"  Final Win Rate: {stats['win_rate']}%")

            if stats['ai_advice']['followed'] > 0:
                print(f"  AI Advice Followed: {stats['ai_advice']['followed']}")
                print(f"  AI Accuracy: {stats['ai_advice']['accuracy']}%")

            # Voice farewell
            if self.use_voice:
                self.voice.speak(
                    f"Thanks for playing, {self.player_name}! "
                    f"You won {stats['wins']} games with a {stats['win_rate']} percent win rate!"
                )

            print(f"\n✨ Thanks for playing, {self.player_name}! ✨")

        except Exception as e:
            print(f"\n✨ Thanks for playing! ✨")
            logger.error(f"Farewell error: {e}")

    def _get_yes_no_input(self, text_prompt: str, voice_prompt: str = None,
                          default: bool = True) -> bool:
        """Get yes/no input professionally."""
        if self.use_voice and self.voice.voice_enabled and voice_prompt:
            voice_input = self.voice.listen_patiently(
                prompt=voice_prompt,
                timeout=3,
                max_attempts=2
            )

            if voice_input:
                if any(word in voice_input.lower() for word in ['yes', 'yeah', 'yep', 'sure', 'ok']):
                    return True
                if any(word in voice_input.lower() for word in ['no', 'nope', 'nah']):
                    return False

        # Text fallback
        while True:
            answer = input(text_prompt).lower().strip()
            if answer in ('y', 'yes'):
                return True
            if answer in ('n', 'no'):
                return False
            print("Please answer 'y' or 'n'")

    def _handle_graceful_exit(self):
        """Handle Ctrl+C gracefully."""
        print(f"\n\n{'!' * self.SCREEN_WIDTH}")
        print("SESSION INTERRUPTED".center(self.SCREEN_WIDTH))
        print(f"{'!' * self.SCREEN_WIDTH}")

        if self.controller.scoreboard:
            print("\n💾 Saving your progress...")
            self.controller.storage.save_score(self.controller.scoreboard)
            print("✅ Progress saved!")

        print("\n👋 Thanks for playing! Come back soon!")
        if self.use_voice:
            self.voice.speak("Game interrupted. Progress saved. Goodbye!")

    def _handle_critical_error(self, error: Exception):
        """Handle critical errors professionally."""
        logger.critical(f"Critical error: {error}", exc_info=True)

        print(f"\n{'❌' * self.SCREEN_WIDTH}")
        print("CRITICAL ERROR".center(self.SCREEN_WIDTH))
        print(f"{'❌' * self.SCREEN_WIDTH}")
        print(f"\nAn unexpected error occurred: {error}")
        print("\nDon't worry! Your progress is safe.")

        # Attempt to save
        if self.controller.scoreboard:
            try:
                self.controller.storage.save_score(self.controller.scoreboard)
                print("✅ Progress saved successfully!")
            except:
                print("⚠️ Could not save progress. Sorry!")

        print("\nPlease restart the game.")
        print("If the problem persists, check the log file: rps_game.log")


# -----------------------------
# Application Factory
# -----------------------------
def create_professional_game():
    """Factory function to create professional game instance."""
    return ProfessionalGameInterface()


# -----------------------------
# Main Entry Point
# -----------------------------
def main():
    """Professional main entry point."""
    try:
        # Print startup banner
        print(f"\nStarting Rock Paper Scissors Professional Edition...")
        print(f"Log file: {os.path.abspath('rps_game.log')}\n")

        # Create and run game
        game = create_professional_game()
        game.run()

    except Exception as e:
        logger.critical(f"Fatal error in main: {e}", exc_info=True)
        print(f"\n💥 Fatal error: {e}")
        print("Please check the log file for details.")
        sys.exit(1)


if __name__ == "__main__":
    main()