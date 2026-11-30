import re
from typing import Dict

class TextNormalizer:
    """
    Normalizes spoken transcriptions and challenge text for fair, deterministic comparison.
    Strips punctuation, harmonizes casing, and maps digits to number words.
    """

    DIGIT_MAP: Dict[str, str] = {
        "0": "zero", "1": "one", "2": "two", "3": "three", "4": "four",
        "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine",
        "10": "ten", "11": "eleven", "12": "twelve", "13": "thirteen",
        "14": "fourteen", "15": "fifteen", "16": "sixteen", "17": "seventeen",
        "18": "eighteen", "19": "nineteen", "20": "twenty", "30": "thirty",
        "40": "forty", "50": "fifty", "60": "sixty", "70": "seventy",
        "80": "eighty", "90": "ninety"
    }

    @classmethod
    def normalize(cls, text: str) -> str:
        if not text:
            return ""

        # 1. Lowercase
        normalized = text.lower()

        # 2. Replace digits with words if present
        for digit, word in cls.DIGIT_MAP.items():
            normalized = re.sub(rf"\b{digit}\b", word, normalized)

        # 3. Strip non-alphanumeric characters (keep basic spaces and letters)
        normalized = re.sub(r"[^a-z0-9\s]", "", normalized)

        # 4. Collapse consecutive whitespace
        normalized = " ".join(normalized.split())

        return normalized
