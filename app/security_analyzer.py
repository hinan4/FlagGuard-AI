
from typing import Any


def analyze_flag(flag: dict[str, Any]) -> dict[str, Any]:
    findings = []

    name = str(flag.get("name", "Unknown flag"))
    enabled = flag.get("enabled", False)
    description = str(flag.get("description", "")).lower()

    sensitive_keywords = [
        "admin", "debug", "internal", "beta",
        "payment", "sensitive", "maintenance"
    ]

    if enabled and any(word in name.lower() for word in sensitive_keywords):
        findings.append({
            "severity": "HIGH",
            "issue": "Potentially sensitive feature enabled",
            "recommendation": "Review access controls and rollout targeting."
        })

    if not description.strip():
        findings.append({
            "severity": "LOW",
            "issue": "Feature flag has no description",
            "recommendation": "Add documentation explaining the flag's purpose and owner."
        })

    weights = {"HIGH": 60, "MEDIUM": 30, "LOW": 10}

    risk_score = min(
        100,
        sum(weights[item["severity"]] for item in findings)
    )

    if any(item["severity"] == "HIGH" for item in findings):
        risk_level = "HIGH"
    elif any(item["severity"] == "MEDIUM" for item in findings):
        risk_level = "MEDIUM"
    elif findings:
        risk_level = "LOW"
    else:
        risk_level = "NO FINDINGS"

    return {
        "flag_name": name,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "findings": findings
    }
