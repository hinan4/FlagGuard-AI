
from app.flagsmith_client import get_development_flags
from app.security_analyzer import analyze_flag
from app.approval import request_approval


def run_security_analysis():
    print("\n===================================")
    print("       FLAGGUARD AI AGENT")
    print("===================================")

    flags = get_development_flags()

    if not flags:
        print("\nNo feature flags available for analysis.")
        return

    print("\nStarting security analysis...")

    for flag in flags:
        result = analyze_flag(flag)

        print("\n-----------------------------------")
        print("Flag:", result["flag_name"])
        print("Risk Level:", result["risk_level"])
        print("Risk Score:", result["risk_score"], "/ 100")

        for finding in result["findings"]:
            print("\nSeverity:", finding["severity"])
            print("Issue:", finding["issue"])
            print("Recommendation:", finding["recommendation"])

        if result["risk_level"] == "HIGH" and flag["enabled"]:
            print("\nHIGH-RISK FLAG DETECTED")

            request_approval(
                flag_name=flag["name"],
                current_state=flag["enabled"],
                proposed_state=False,
                reason="High-risk enabled feature flag requires review."
            )

    print("\n===================================")
    print("       ANALYSIS COMPLETED")
    print("===================================")


if __name__ == "__main__":
    run_security_analysis()
