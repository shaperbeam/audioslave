from app.modules.risk.engine import RiskEngine

def test_clean_audio_low_risk():
    res = RiskEngine.evaluate(
        challenge_match=True,
        is_duplicate_audio=False,
        eidos_verdict="MATCH",
        eidos_score=0.95,
        aletheia_verdict="REAL",
        aletheia_score=0.02
    )
    assert res.risk_score == 0
    assert res.risk_category == "LOW"
    assert res.recommended_action == "ALLOW"
    assert res.should_alert is False

def test_challenge_mismatch_medium_risk():
    res = RiskEngine.evaluate(
        challenge_match=False,
        is_duplicate_audio=False,
        eidos_verdict="MATCH",
        eidos_score=0.95,
        aletheia_verdict="REAL",
        aletheia_score=0.02
    )
    assert res.risk_score == 15
    assert res.risk_category == "MEDIUM"
    assert res.recommended_action == "STEP_UP_SELFIE"
    assert res.should_alert is False

def test_deepfake_synthetic_high_risk():
    res = RiskEngine.evaluate(
        challenge_match=True,
        is_duplicate_audio=False,
        eidos_verdict="MATCH",
        eidos_score=0.90,
        aletheia_verdict="FAKE",
        aletheia_score=0.95
    )
    assert res.risk_score == 50
    assert res.risk_category == "HIGH"
    assert res.recommended_action == "INVESTIGATE"
    assert res.should_alert is True
    assert res.alert_category == "DEEPFAKE_INDICATION"

def test_proxy_speaker_mismatch_high_risk():
    res = RiskEngine.evaluate(
        challenge_match=True,
        is_duplicate_audio=False,
        eidos_verdict="NO_MATCH",
        eidos_score=0.15,
        aletheia_verdict="REAL",
        aletheia_score=0.03
    )
    assert res.risk_score == 50
    assert res.risk_category == "HIGH"
    assert res.recommended_action == "INVESTIGATE"
    assert res.should_alert is True
    assert res.alert_category == "SPEAKER_MISMATCH"

def test_critical_composite_fraud():
    res = RiskEngine.evaluate(
        challenge_match=False,
        is_duplicate_audio=True,
        eidos_verdict="NO_MATCH",
        eidos_score=0.10,
        aletheia_verdict="FAKE",
        aletheia_score=0.98
    )
    assert res.risk_score == 100
    assert res.risk_category == "CRITICAL"
    assert res.recommended_action == "FREEZE_SHIFT"
    assert res.should_alert is True
