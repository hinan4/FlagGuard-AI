
import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_TOKEN = os.getenv("FLAGSMITH_API_TOKEN")
BASE_URL = "https://api.flagsmith.com/api/v1"

ORGANISATION_NAME = "FlagGuard Labs"
PROJECT_NAME = "FlagGuard AI"
ENVIRONMENT_NAME = "Development"


def api_request(method, endpoint, params=None, json_data=None):
    if not API_TOKEN:
        raise RuntimeError("Missing FLAGSMITH_API_TOKEN in .env")

    headers = {
        "Authorization": f"Api-Key {API_TOKEN}",
        "Accept": "application/json",
    }

    url = f"{BASE_URL}/{endpoint.strip('/')}/"

    response = requests.request(
        method,
        url,
        headers=headers,
        params=params,
        json=json_data,
        timeout=20,
    )

    if not response.ok:
        raise RuntimeError(
            f"Flagsmith API error ({response.status_code}): "
            f"{response.text[:1000]}"
        )

    return response.json() if response.content else {}

def api_get(endpoint, params=None):
    return api_request("GET", endpoint, params=params)


def api_post(endpoint, json_data):
    return api_request("POST", endpoint, json_data=json_data)

def get_results(data):
    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        return data.get("results", [])

    return []


def get_development_environment():
    organisations = get_results(api_get("organisations"))

    organisation = next(
        (item for item in organisations
         if item.get("name") == ORGANISATION_NAME),
        None,
    )

    if not organisation:
        raise RuntimeError("FlagGuard Labs organisation not found.")

    projects = get_results(
        api_get(
            "projects",
            params={"organisation": organisation["id"]},
        )
    )

    project = next(
        (item for item in projects
         if item.get("name") == PROJECT_NAME),
        None,
    )

    if not project:
        raise RuntimeError("FlagGuard AI project not found.")

    environments = get_results(
        api_get(
            "environments",
            params={"project": project["id"]},
        )
    )

    environment = next(
        (item for item in environments
         if item.get("name") == ENVIRONMENT_NAME),
        None,
    )

    if not environment or not environment.get("api_key"):
        raise RuntimeError("Development environment not found.")

    return environment


def get_development_flags():
    try:
        environment = get_development_environment()

        document = api_get(
            f"environments/{environment['api_key']}/document"
        )

        feature_states = document.get("feature_states", [])
        normalized_flags = []

        # Build a feature lookup from the environment document.
        features = {}

        for state in feature_states:
            feature = state.get("feature") or {}
            feature_id = feature.get("id")

            if feature_id:
                features[feature_id] = feature

        # Retrieve the latest live version for each feature.
        for feature_id, feature in features.items():
            versions_endpoint = (
                f"environments/{environment['id']}"
                f"/features/{feature_id}/versions"
            )

            versions_response = api_get(versions_endpoint)
            versions = get_results(versions_response)

            live_versions = [
                version for version in versions
                if version.get("is_live") is True
            ]

            if not live_versions:
                continue

            latest_version = live_versions[0]
            version_id = latest_version["uuid"]

            states_endpoint = (
                f"{versions_endpoint}/{version_id}/featurestates"
            )

            current_states = api_get(states_endpoint)

            for state in current_states:
                if state.get("feature_segment") is not None:
                    continue

                normalized_flags.append({
                    "id": state.get("id"),
                    "feature_id": feature_id,
                    "name": feature.get("name", "Unknown"),
                    "enabled": state.get("enabled", False),
                    "description": feature.get("description") or "",
                    "rollout_percentage": None,
                })

        return normalized_flags

    except requests.RequestException as error:
        print("Flagsmith API error:", error)
        return []

    except (ValueError, KeyError, TypeError, RuntimeError) as error:
        print("Flags retrieval error:", error)
        return []




def set_development_flag_enabled(
    flag_id,
    expected_name,
    expected_feature_id,
    enabled,
    expected_current_state=True,
):
    if not isinstance(enabled, bool):
        raise ValueError("The enabled value must be Boolean.")

    environment = get_development_environment()
    environment_id = environment["id"]

    # Get the latest live version for this feature.
    versions_endpoint = (
        f"environments/{environment_id}/features/"
        f"{expected_feature_id}/versions"
    )

    versions = get_results(api_get(versions_endpoint))

    live_versions = [
        version for version in versions
        if version.get("is_live") is True
    ]

    if not live_versions:
        raise RuntimeError("No live feature version found.")

    current_version = live_versions[0]
    current_version_id = current_version["uuid"]

    # Retrieve the current default state.
    current_states = api_get(
        f"{versions_endpoint}/{current_version_id}/featurestates"
    )

    current_state = next(
        (
            state for state in current_states
            if state.get("feature") == expected_feature_id
            and state.get("feature_segment") is None
        ),
        None,
    )

    if current_state is None:
        raise RuntimeError("Current default feature state not found.")

    current_state_id = current_state.get("id")

    if current_state_id != flag_id:
        raise RuntimeError(
            "Feature state changed. Refresh the dashboard before approval."
        )

    if current_state.get("enabled") != expected_current_state:
        raise RuntimeError(
            "Current flag state differs from the approved state."
        )

    current_value = current_state.get("feature_state_value") or {}

    if current_value.get("type") != "bool":
        raise RuntimeError("Expected a Boolean feature value.")

    current_boolean = current_value.get("boolean_value")

    # Check for existing unpublished drafts.
    existing_drafts = [
        version for version in versions
        if version.get("published") is False
    ]

    if existing_drafts:
        raise RuntimeError(
            "An unpublished draft already exists. Inspect it first."
        )

    # Create a draft version.
    draft_payload = {
        "description": (
            f"FlagGuard AI approved change: "
            f"{expected_name} -> {enabled}"
        ),
        "feature_states_to_update": [
            {
                "enabled": enabled,
                "feature_state_value": {
                    "type": "bool",
                    "boolean_value": current_boolean,
                },
                "feature_segment": None,
            }
        ],
        "publish_immediately": False,
    }

    draft = api_post(versions_endpoint, draft_payload)
    draft_id = draft.get("uuid")

    if not draft_id:
        raise RuntimeError("Draft creation did not return a UUID.")

    if draft.get("published") is not False:
        raise RuntimeError("Expected an unpublished draft.")

    # Verify draft contents before publication.
    draft_states = api_get(
        f"{versions_endpoint}/{draft_id}/featurestates"
    )

    draft_state = next(
        (
            state for state in draft_states
            if state.get("feature") == expected_feature_id
            and state.get("feature_segment") is None
        ),
        None,
    )

    if draft_state is None:
        raise RuntimeError("Draft default state not found.")

    if draft_state.get("enabled") != enabled:
        raise RuntimeError("Draft enabled state verification failed.")

    draft_value = draft_state.get("feature_state_value") or {}

    if draft_value.get("boolean_value") != current_boolean:
        raise RuntimeError("Draft Boolean value was not preserved.")

    # Publish the approved draft.
    publish_endpoint = (
        f"{versions_endpoint}/{draft_id}/publish"
    )

    api_post(publish_endpoint, {})

    # Confirm publication through the version list.
    updated_versions = get_results(api_get(versions_endpoint))

    published_version = next(
        (
            version for version in updated_versions
            if version.get("uuid") == draft_id
        ),
        None,
    )

    if not published_version:
        raise RuntimeError("Published version was not found.")

    if not published_version.get("published"):
        raise RuntimeError("Version publication could not be confirmed.")

    if not published_version.get("is_live"):
        raise RuntimeError("Published version is not live.")

    # Verify the actual published state.
    published_states = api_get(
        f"{versions_endpoint}/{draft_id}/featurestates"
    )

    verified_state = next(
        (
            state for state in published_states
            if state.get("feature") == expected_feature_id
            and state.get("feature_segment") is None
        ),
        None,
    )

    if verified_state is None:
        raise RuntimeError("Published feature state could not be verified.")

    if verified_state.get("enabled") != enabled:
        raise RuntimeError("Published enabled state verification failed.")

    verified_value = verified_state.get("feature_state_value") or {}

    if verified_value.get("boolean_value") != current_boolean:
        raise RuntimeError("Original Boolean value was not preserved.")

    return {
        "success": True,
        "environment": ENVIRONMENT_NAME,
        "flag_name": expected_name,
        "previous_state": expected_current_state,
        "new_state": verified_state["enabled"],
        "feature_value_preserved": True,
        "published_version": draft_id,
        "new_state_id": verified_state.get("id"),
    }















































