import secrets
from typing import Optional, List

class ChallengeGenerator:
    """
    Generates dynamic, ephemeral random challenges for workers to read during verification.
    Prevents replay attacks by ensuring each challenge is unique and unpredictable.
    Supports English with architecture prepared for Hindi and Kannada vernacular.
    """

    ADJECTIVES = [
        "blue", "green", "red", "golden", "silver", "quick", "bright", "silent",
        "brave", "calm", "rapid", "steady", "swift", "clever", "sunny"
    ]

    NOUNS = [
        "elephant", "tiger", "sparrow", "river", "mountain", "falcon", "lotus",
        "peacock", "banyan", "cloud", "forest", "harbor", "island", "bridge", "mango"
    ]

    ACTIONS = [
        "crossing", "watching", "flying", "resting", "standing", "near", "beside", "above"
    ]

    NUMBERS = [
        "seven", "twenty", "forty", "eighty", "ninety", "fifteen", "fifty",
        "thirty", "twelve", "sixty", "fourteen", "eighteen", "sixteen"
    ]

    # Vernacular vocabulary sets
    HINDI_WORDS = [
        "lal", "neela", "tez", "suraj", "pani", "sher", "mor", "chidiya", "paanch", "saat", "dus", "aasmaan", "hawa"
    ]

    KANNADA_WORDS = [
        "kempu", "neeli", "huli", "navilu", "maram", "banoo", "aaru", "yelu", "hathu", "nadi", "kaadu"
    ]

    @classmethod
    def generate_challenge(cls, language: str = "en") -> str:
        """Generates a dynamic 5-6 word challenge phrase for robust acoustic verification length."""
        if language == "hi":
            return " ".join(secrets.choice(cls.HINDI_WORDS) for _ in range(5))
        elif language == "kn":
            return " ".join(secrets.choice(cls.KANNADA_WORDS) for _ in range(5))

        adj1 = secrets.choice(cls.ADJECTIVES)
        noun1 = secrets.choice(cls.NOUNS)
        action = secrets.choice(cls.ACTIONS)
        adj2 = secrets.choice([a for a in cls.ADJECTIVES if a != adj1])
        noun2 = secrets.choice([n for n in cls.NOUNS if n != noun1])
        num = secrets.choice(cls.NUMBERS)
        return f"{adj1} {noun1} {action} {adj2} {noun2} {num}"
