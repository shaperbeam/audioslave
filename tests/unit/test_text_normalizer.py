from app.modules.transcription.text_normalizer import TextNormalizer

def test_text_normalizer_basic():
    raw = "  Hello, World! This is a TEST.  "
    normalized = TextNormalizer.normalize(raw)
    assert normalized == "hello world this is a test"

def test_text_normalizer_number_mapping():
    raw = "Blue Elephant 7."
    normalized = TextNormalizer.normalize(raw)
    assert normalized == "blue elephant seven"

def test_text_normalizer_punctuation_and_whitespace():
    raw = "Rapid... Tiger???  40!!!"
    normalized = TextNormalizer.normalize(raw)
    assert normalized == "rapid tiger forty"
