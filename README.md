
# FlagGuard AI

**AI-Powered Feature Flag Security and Human Approval Agent**

FlagGuard AI integrates with Flagsmith to identify potentially risky feature flag configurations, provide security recommendations, and require human approval before applying changes.

## Problem

Feature flags help teams release features safely, but incorrectly configured flags can expose sensitive functionality, enable debug features, or increase security risks.

## Solution

FlagGuard AI provides a security review layer for feature flag management.

## Key Features

- Read-only integration with Flagsmith for feature discovery.
- Automated security risk analysis.
- Risk scoring and severity classification.
- Detection of potentially sensitive enabled flags.
- Human approval and rejection workflow.
- Approved changes published through Flagsmith versioning.
- Audit logging of approval decisions and applied changes.
- Verification of published feature states.

## Architecture

1. Flagsmith API — retrieves feature flags and versions.
2. Security Analyzer — evaluates configurations and calculates risk.
3. Approval Workflow — requires a human decision.
4. Flagsmith Publisher — creates and publishes approved changes.
5. Audit Logger — records decisions and outcomes.
6. Streamlit Dashboard — displays findings and approval controls.

## Technology Stack

- Python
- Streamlit
- Flagsmith Management API
- Requests
- Python-dotenv

## Example Demonstration

| Feature flag | Scenario | Result |
|---|---|---|
| debug_mode | Enabled sensitive flag | Approved and disabled |
| admin_panel_beta | Enabled sensitive flag | Rejected; unchanged |

## Security Safeguards

- API token stored in environment variables.
- API credentials are not exposed in the dashboard.
- Human approval required before configuration changes.
- Existing feature values are preserved during updates.
- Published changes are verified through the Flagsmith API.
- Audit records capture decisions and outcomes.
- The integration targets the Development environment.

## Setup

Clone the repository:

```bash
git clone https://github.com/hinan4/FlagGuard-AI.git
cd FlagGuard-AI
```

Create a virtual environment:

```bash
python -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file:

```env
FLAGSMITH_API_TOKEN=your_flagsmith_api_token
```

Run the dashboard:

```bash
python -m streamlit run app/main.py
```

Open:

```text
http://localhost:8501
```

## Project Status

Hackathon prototype — Track 02: AI Agents and Feature Flags.

## Future Improvements

- LLM-assisted security analysis.
- More advanced rollout and targeting analysis.
- Role-based approval workflows.
- Automated security policy checks.
- Expanded test coverage.
