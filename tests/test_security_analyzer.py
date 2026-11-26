
from app.security_analyzer import analyze_flag


def test_debug_flag_detection():
    flag = {
        "name": "debug_mode",
        "enabled": True,
        "description": "Internal debugging feature",
        "rollout_percentage": 100
    }

    result = analyze_flag(flag)

    assert result["risk_level"] == "HIGH"
    assert len(result["findings"]) > 0


def test_safe_flag():
    flag = {
        "name": "welcome_message",
        "enabled": False,
        "description": "Controls welcome message",
        "rollout_percentage": 0
    }

    result = analyze_flag(flag)

    assert result["risk_level"] == "NO FINDINGS"
