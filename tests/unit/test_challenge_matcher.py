from app.modules.challenges.matcher import ChallengeMatcher

def test_exact_challenge_match():
    challenge = "blue elephant seven"
    spoken = "Blue, Elephant 7!"
    res = ChallengeMatcher.match(challenge, spoken)
    assert res.is_match is True
    assert res.status == "PASSED"
    assert res.match_confidence == 1.0
    assert res.word_error_rate == 0.0

def test_challenge_mismatch():
    challenge = "blue elephant seven"
    spoken = "pizza delivery scooter"
    res = ChallengeMatcher.match(challenge, spoken)
    assert res.is_match is False
    assert res.status == "FAILED"
    assert res.match_confidence < 0.3

def test_empty_spoken_text():
    challenge = "blue elephant seven"
    spoken = ""
    res = ChallengeMatcher.match(challenge, spoken)
    assert res.is_match is False
    assert res.status == "INCONCLUSIVE"
