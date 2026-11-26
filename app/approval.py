
import json
from datetime import datetime, timezone
from pathlib import Path

AUDIT_FILE = Path("logs/audit.log")


def request_approval(flag_name, current_state, proposed_state, reason):
    print("\n===================================")
    print("       HUMAN APPROVAL REQUIRED")
    print("===================================")

    print("Feature flag:", flag_name)
    print("Current state:", current_state)
    print("Proposed state:", proposed_state)
    print("Reason:", reason)

    approval = input("\nApprove this change? (yes/no): ").strip().lower()

    if approval not in ("yes", "y"):
        log_action(flag_name, current_state, proposed_state, "REJECTED")
        print("\nChange rejected. No settings were modified.")
        return False

    log_action(flag_name, current_state, proposed_state, "APPROVED")
    print("\nApproval recorded.")
    print("The change is approved but has NOT been applied yet.")

    return True


def log_action(flag_name, current_state, proposed_state, decision):
    AUDIT_FILE.parent.mkdir(parents=True, exist_ok=True)

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "flag_name": flag_name,
        "current_state": current_state,
        "proposed_state": proposed_state,
        "decision": decision,
    }

    with AUDIT_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")
