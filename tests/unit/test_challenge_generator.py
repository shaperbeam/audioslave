from app.modules.challenges.generator import ChallengeGenerator

def test_challenge_generator_english():
    phrase = ChallengeGenerator.generate_challenge(language="en")
    words = phrase.split()
    assert len(words) == 6
    assert words[0] in ChallengeGenerator.ADJECTIVES
    assert words[1] in ChallengeGenerator.NOUNS
    assert words[2] in ChallengeGenerator.ACTIONS
    assert words[3] in ChallengeGenerator.ADJECTIVES
    assert words[4] in ChallengeGenerator.NOUNS
    assert words[5] in ChallengeGenerator.NUMBERS

def test_challenge_generator_hindi_and_kannada():
    hi_phrase = ChallengeGenerator.generate_challenge(language="hi")
    assert len(hi_phrase.split()) == 5

    kn_phrase = ChallengeGenerator.generate_challenge(language="kn")
    assert len(kn_phrase.split()) == 5

def test_challenge_generator_randomness():
    phrases = {ChallengeGenerator.generate_challenge() for _ in range(20)}
    # High entropy check: 20 generations should produce at least 15 unique phrases
    assert len(phrases) >= 15
