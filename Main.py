from dataclasses import dataclass
from typing import List, Union


@dataclass
class CalculationRecord:
    number1: float
    operator: str
    number2: float
    result: Union[float, str]


class CalculateNumber:
    def __init__(self):
        self.history: List[CalculationRecord] = []

    # -----------------------------
    # Input Validation
    # -----------------------------
    def _validate_number(self, prompt: str) -> float | None:
        while True:
            try:
                number = input(prompt).strip()
                if not number:
                    print("❌ Input cannot be empty.")
                    continue
                return float(number)
            except ValueError:
                print("❌ Please enter a valid number.")

    def _validate_operator(self, prompt: str) -> str:
        operators = {"+", "-", "*", "/", "^", "%"}
        while True:
            operator = input(prompt).strip()
            if operator in operators:
                return operator
            print("❌ Invalid operator. Use + - * / ^ %")

    # -----------------------------
    # Core Calculation
    # -----------------------------
    def _calculate(self, n1: float, n2: float, op: str) -> Union[float, str]:
        if op == "+":
            return n1 + n2
        elif op == "-":
            return n1 - n2
        elif op == "*":
            return n1 * n2
        elif op == "/":
            return "Division by zero error" if n2 == 0 else n1 / n2
        elif op == "%":
            return "Modulo by zero error" if n2 == 0 else n1 % n2
        elif op == "^": return n1 ** n2
        return "Unknown operation"

    # -----------------------------
    # User Flow
    # -----------------------------
    def perform_calculation(self):
        number1 = self._validate_number("Enter first number: ")
        number2 = self._validate_number("Enter second number: ")
        operator = self._validate_operator("Enter operator: ")

        result = self._calculate(number1, number2, operator)

        # Safe printing
        if isinstance(result, float):
            print(f"✅ Result: {result:.2f}")
        else:
            print(f"❌ Error: {result}")

        # Save structured history
        record = CalculationRecord(number1, operator, number2, result)
        self.history.append(record)

    # -----------------------------
    # History
    # -----------------------------
    def print_history(self):
        if not self.history:
            print("📭 No history available.")
            return

        print("\n📊 Calculation History:")
        for i, record in enumerate(self.history, start=1):
            print(
                f"{i}. {record.number1} {record.operator} "
                f"{record.number2} = {record.result}"
            )


# =============================
# Main Program Loop
# =============================
calculator = CalculateNumber()

while True:
    print("""
1. Calculate Number
2. Check History
3. Exit
""")

    choice = input("Enter your choice: ").strip()

    if choice == "1":
        calculator.perform_calculation()
    elif choice == "2":
        calculator.print_history()
    elif choice == "3":
        print("👋 Thank you for using this program.")
        break
    else:
        print("❌ Invalid choice.")
