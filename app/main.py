import sys
from pathlib import Path

# Add the project root to Python's module search path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import json
import streamlit as st

from app.flagsmith_client import (
    get_development_flags,
    set_development_flag_enabled,
)
from app.security_analyzer import analyze_flag
from app.approval import log_action

AUDIT_FILE = PROJECT_ROOT / "logs" / "audit.log"
st.set_page_config(
    page_title="FlagGuard AI",
    page_icon="🛡️",
    layout="wide"
)

st.title("🛡️ FlagGuard AI")
st.caption("AI-powered Feature Flag Security Monitoring")
st.divider()

# Sidebar
st.sidebar.title("FlagGuard Labs")
st.sidebar.write("Environment: Development")
st.sidebar.info("Development environment | Human approval required")

if st.button("🔄 Refresh Security Analysis"):
    st.rerun()

# Retrieve flags
with st.spinner("Retrieving feature flags from Flagsmith..."):
    flags = get_development_flags()

if not flags:
    st.warning("No feature flags retrieved. Check your Flagsmith connection.")
    st.stop()

# Analyze flags
results = [
    (flag, analyze_flag(flag))
    for flag in flags
]

high_count = sum(
    1 for _, result in results
    if result["risk_level"] == "HIGH"
)

medium_count = sum(
    1 for _, result in results
    if result["risk_level"] == "MEDIUM"
)

low_count = sum(
    1 for _, result in results
    if result["risk_level"] == "LOW"
)

# Overview
st.subheader("Security Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Flags", len(flags))
col2.metric("High Risk", high_count)
col3.metric("Medium Risk", medium_count)
col4.metric("Low Risk", low_count)

st.divider()

# Feature flag details
st.subheader("Feature Flag Analysis")

for index, (flag, result) in enumerate(results):
    with st.container(border=True):

        col1, col2 = st.columns([3, 1])

        with col1:
            st.markdown(f"### {result['flag_name']}")
            st.write(
                "Status:",
                "🟢 Enabled" if flag["enabled"] else "⚪ Disabled"
            )

        with col2:
            st.metric("Risk Score", f"{result['risk_score']}/100")
            st.write("Risk Level:", result["risk_level"])

        if result["findings"]:
            st.markdown("**Security Findings**")

            for finding in result["findings"]:
                st.warning(
                    f"{finding['severity']}: {finding['issue']}"
                )
                st.write(
                    "Recommendation:",
                    finding["recommendation"]
                )
        else:
            st.success("No potential issues detected.")



        # Human approval for high-risk enabled flags
        if result["risk_level"] == "HIGH" and flag["enabled"]:
            st.markdown("**Human Approval Required**")
            st.write(
                "Proposed action: Disable this feature flag in Development."
            )
            st.caption(
                "Approving will send a change to Flagsmith Development. "
                "Production is not affected."
            )

            approve_col, reject_col = st.columns(2)

            with approve_col:
                if st.button(
                    "Approve Recommendation",
                    key=f"approve_{index}"
                ):
                    try:
                        update_result = set_development_flag_enabled(
                            flag_id=flag["id"],
                            expected_name=flag["name"],
                            expected_feature_id=flag["feature_id"],
                            enabled=False,
                            expected_current_state=True,
                        )

                        log_action(
                            flag["name"],
                            True,
                            False,
                            "APPROVED_AND_APPLIED"
                        )

                        st.success(
                            "Approved and applied. "
                            "Flagsmith Development flag is now disabled."
                        )
                        st.json(update_result)
                        st.rerun()

                    except Exception as error:
                        log_action(
                            flag["name"],
                            True,
                            False,
                            "APPROVED_BUT_FAILED"
                        )

                        st.error(
                            f"Approval was recorded, but the change failed: {error}"
                        )

            with reject_col:
                if st.button(
                    "Reject Recommendation",
                    key=f"reject_{index}"
                ):
                    log_action(
                        flag["name"],
                        True,
                        False,
                        "REJECTED"
                    )

                    st.info(
                        "Recommendation rejected. "
                        "No Flagsmith settings changed."
                    )

st.divider()

# Audit history
st.subheader("Audit History")

if AUDIT_FILE.exists():
    records = []

    with AUDIT_FILE.open("r", encoding="utf-8") as file:
        for line in file:
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue

    if records:
        for record in reversed(records):
            st.write(
                f"**{record.get('flag_name')}** | "
                f"{record.get('decision')} | "
                f"{record.get('timestamp')}"
            )
    else:
        st.info("No audit records available.")
else:
    st.info("No audit records available.")

st.divider()

st.caption(
    "FlagGuard AI | FlagGuard Labs | "
    "Human approval required before any configuration change."
)
