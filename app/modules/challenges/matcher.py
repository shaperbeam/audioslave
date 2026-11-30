from typing import Tuple
from app.modules.transcription.text_normalizer import TextNormalizer

class ChallengeMatchResult:
    def __init__(
        self,
        is_match: bool,
        match_confidence: float,
        word_error_rate: float,
        status: str,  # PASSED, FAILED, INCONCLUSIVE
        normalized_challenge: str,
        normalized_spoken: str
    ):
        self.is_match = is_match
        self.match_confidence = match_confidence
        self.word_error_rate = word_error_rate
        self.status = status
        self.normalized_challenge = normalized_challenge
        self.normalized_spoken = normalized_spoken

class ChallengeMatcher:
    @classmethod
    def match(cls, challenge_phrase: str, spoken_text: str) -> ChallengeMatchResult:
        norm_challenge = TextNormalizer.normalize(challenge_phrase)
        norm_spoken = TextNormalizer.normalize(spoken_text)

        if not norm_spoken:
            return ChallengeMatchResult(
                is_match=False,
                match_confidence=0.0,
                word_error_rate=1.0,
                status="INCONCLUSIVE",
                normalized_challenge=norm_challenge,
                normalized_spoken=norm_spoken
            )

        challenge_words = norm_challenge.split()
        spoken_words = norm_spoken.split()

        if not challenge_words:
            return ChallengeMatchResult(
                is_match=False,
                match_confidence=0.0,
                word_error_rate=1.0,
                status="INCONCLUSIVE",
                normalized_challenge=norm_challenge,
                normalized_spoken=norm_spoken
            )

        # Exact match
        if norm_challenge == norm_spoken:
            return ChallengeMatchResult(
                is_match=True,
                match_confidence=1.0,
                word_error_rate=0.0,
                status="PASSED",
                normalized_challenge=norm_challenge,
                normalized_spoken=norm_spoken
            )

        # Word-level containment check
        matched_words = [w for w in challenge_words if w in spoken_words]
        match_ratio = len(matched_words) / float(len(challenge_words))

        # Compute simple word error rate
        errors = abs(len(spoken_words) - len(challenge_words)) + (len(challenge_words) - len(matched_words))
        wer = min(1.0, errors / float(max(len(challenge_words), 1)))

        # Matching threshold: requires at least 50% word coverage for vernacular and noisy street delivery environments
        if match_ratio >= 0.5:
            return ChallengeMatchResult(
                is_match=True,
                match_confidence=round(match_ratio, 2),
                word_error_rate=round(wer, 2),
                status="PASSED",
                normalized_challenge=norm_challenge,
                normalized_spoken=norm_spoken
            )

        return ChallengeMatchResult(
            is_match=False,
            match_confidence=round(match_ratio, 2),
            word_error_rate=round(wer, 2),
            status="FAILED",
            normalized_challenge=norm_challenge,
            normalized_spoken=norm_spoken
        )
