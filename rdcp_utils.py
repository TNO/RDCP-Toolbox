import json
import re
import requests
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_TIMEZONE = "Europe/Amsterdam"

def api_call(api_token, base_url, method, endpoint, request_params=None, request_data=None):
    """Return parsed JSON or raise the request or JSON decoding error."""

    if request_params is None:
        request_params = {}
    if request_data is None:
        request_data = {}

    request_headers = {
        "Authority": "gateway.krane.one",
        "Accept": "application/json",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://gateway.krane.one/api-docs/",
        "Authorization": f"bearer {api_token}"
    }

    try:

        url = f"{base_url}{endpoint}"

        # print(requests_to_curl(method, url, request_headers, request_params, request_data))

        response = requests.request(
            method,
            url,
            headers=request_headers,
            params=request_params,
            json=request_data,
            timeout=(5, 600)
        )

        response.raise_for_status()

    except requests.HTTPError:
        raise
    except requests.RequestException as e:
        print(f"ERROR: HTTP request failed: {e}")
        raise

    return response.json()

def get_study_id_by_study_title( api_token, base_url, study_title):

    response = api_call( api_token, base_url, "GET", "/study", {"order": "desc"})

    if not isinstance(response, list):
        raise ValueError("ERROR: Study response is not a list")

    if not isinstance(study_title, str):
        raise ValueError("ERROR: Invalid study title")

    if any(not isinstance(item, dict) or not isinstance(item.get("title"), str) or not isinstance(item.get("_id"), str) for item in response):
        raise ValueError("ERROR: Invalid study response item")

    study = next((item for item in response if item["title"].lower() == study_title.lower()), None)

    if study is None:
        raise ValueError(f"ERROR: Study with title '{study_title}' not found")

    return study["_id"]

def get_participant( api_token, base_url, participant_id ):

    response = api_call( api_token, base_url, "GET", f"/patient/{participant_id}" )

    required_fields = {"_id", "status", "email", "patientId", "studies", "invitedAt", "createdAt"}

    if (not isinstance(response, dict) or not required_fields.issubset(response) or not isinstance(response["_id"], str) or not isinstance(response["studies"], list) or ("consents" in response and not isinstance(response["consents"], list))):
        raise ValueError(f"ERROR: Invalid participant response for participant ID '{participant_id}'")

    return format_participant_info(response)

def get_all_participants(api_token, base_url, study_id=None, created_after_string=None, created_before_string=None):

    participants = []
    participant_ids = set()
    total_count = None
    page_size = 1000
    required_fields = {"_id", "status", "email", "patientId", "studies", "invitedAt", "createdAt"}

    while total_count is None or len(participants) < total_count:

        response = api_call(api_token, base_url, "GET", "/organization/patients", {"order": "desc", "skip": len(participants), "limit": page_size})

        if (not isinstance(response, dict) or not isinstance(response.get("items"), list) or type(response.get("totalCount")) is not int or response["totalCount"] < 0):
            raise ValueError("ERROR: Invalid participants response")

        if total_count is None:
            total_count = response["totalCount"]

        page_items = response["items"]

        if not page_items and len(participants) < total_count:
            raise ValueError("ERROR: Participants pagination returned an empty page before completion")

        for item in page_items:

            if (not isinstance(item, dict) or not required_fields.issubset(item) or not isinstance(item["_id"], str) or not isinstance(item["studies"], list) or ("consents" in item and not isinstance(item["consents"], list))):
                raise ValueError("ERROR: Invalid participant in participants response")
            if item["_id"] in participant_ids:
                raise ValueError("ERROR: Duplicate participant in participants response")

            participant_ids.add(item["_id"])

            participants.append(item)

        if len(participants) > total_count:
            raise ValueError("ERROR: Participants response exceeded total count")

    if study_id:

        participants = [
            p for p in participants if study_id in p["studies"]
        ]

        if created_after_string or created_before_string:

            timezone_info = ZoneInfo(DEFAULT_TIMEZONE)
            try:
                created_after = datetime.fromisoformat(created_after_string) if created_after_string else None
                created_before = datetime.fromisoformat(created_before_string) if created_before_string else None
            except (TypeError, ValueError) as error:
                raise ValueError("ERROR: Invalid participant creation date filter") from error

            if created_after is not None and created_after.tzinfo is None:
                created_after = created_after.replace(tzinfo=timezone_info)
            if created_before is not None and created_before.tzinfo is None:
                created_before = created_before.replace(tzinfo=timezone_info)

            filtered_participants = []
            for participant in participants:
                try:
                    created_at = adjust_timestamp(participant["createdAt"], DEFAULT_TIMEZONE, return_as_string=False)
                except ValueError as error:
                    raise ValueError("ERROR: Invalid participant creation timestamp") from error
                if ((created_after is None or created_at >= created_after) and (created_before is None or created_at <= created_before)):
                    filtered_participants.append(participant)
            participants = filtered_participants

    return [format_participant_info(p) for p in participants]

def get_all_participants_as_dict(api_token, base_url, study_id=None, created_after_string=None, created_before_string=None):

    participants = get_all_participants(api_token, base_url, study_id, created_after_string, created_before_string)

    return { p["id"]: p for p in participants }


def get_all_health_records(api_token, base_url, participant_id, param, start_date=None, end_date=None, page_limit=1000):

    if ((start_date is not None and not isinstance(start_date, str)) or (end_date is not None and not isinstance(end_date, str)) or type(page_limit) is not int or page_limit <= 0):
        raise ValueError("ERROR: Invalid health records request parameters")

    result_records = []
    total_count = None

    request_params = { "user_id": participant_id, "limit": page_limit }

    if start_date:
        request_params["start_date"] = start_date+"T00:00:00Z"
    if end_date:
        request_params["end_date"] = end_date+"T23:59:59Z"

    next_timestamp = None
    seen_cursors = {request_params["start_date"]} if "start_date" in request_params else set()

    while total_count is None or len(result_records) < total_count:

        if next_timestamp:
            request_params["start_date"] = next_timestamp

        response = api_call(
            api_token,
            base_url,
            "GET",
            f"/health/{param}",
            request_params
        )

        if (not isinstance(response, dict) or not isinstance(response.get("records"), list) or not isinstance(response.get("metadata"), dict) or type(response["metadata"].get("total_count")) is not int or response["metadata"]["total_count"] < 0):
            raise ValueError("ERROR: Invalid health records response")

        if total_count is None:
            total_count = response["metadata"]["total_count"]

        records = response["records"]

        if not records and len(result_records) < total_count:
            raise ValueError("ERROR: Health records pagination returned an empty page before completion")

        result_records.extend(records)

        if len(result_records) < total_count:

            next_timestamp = response["metadata"].get("next_timestamp")

            if not next_timestamp or not isinstance(next_timestamp, str):
                raise ValueError("ERROR: Missing or invalid health records pagination cursor")

            if next_timestamp in seen_cursors:
                raise ValueError("ERROR: Repeated health records pagination cursor")

            seen_cursors.add(next_timestamp)

    return {
        "records": result_records,
        "metadata": { "count": len(result_records), "total_count": total_count if total_count is not None else 0 }
    }

def requests_to_curl( method, url, headers=None, params=None, data=None ):

    curl_command = f'curl -X {method} "{url}"'

    if headers:
        for key, value in headers.items():
            curl_command += f' -H "{key}: {value}"'

    if params:
        param_str = "&".join([f"{key}={value}" for key, value in params.items()])
        curl_command = curl_command.replace(f'"{url}"', f'"{url}?{param_str}"')

    if data:
        if isinstance(data, dict):
            data = json.dumps(data)
        curl_command += f" -d {json.dumps(data)}"

    return curl_command

def has_admin_rights( user ):
    return bool(user) and "https://krane.one/roles" in user and "OrganizationAdmin" in user["https://krane.one/roles"]

def is_participant( user ):
    return bool(user) and "https://krane.one/roles" in user and "Patient" in user["https://krane.one/roles"]

def adjust_timestamp(timestamp, timezone_name, return_as_string=True):

    if not timestamp or not isinstance(timestamp, str):
        raise ValueError("ERROR: Invalid timestamp provided.")

    if not timezone_name or not isinstance(timezone_name, str):
        raise ValueError("ERROR: Invalid timezone name provided.")

    normalized_timestamp = timestamp.replace("Z", "+00:00")

    try:
        offset_match = re.fullmatch(r"GMT([+-])([0-9]{2}):?([0-9]{2})", timezone_name)

        if offset_match:
            hours = int(offset_match.group(2))
            minutes = int(offset_match.group(3))
            if hours > 23 or minutes > 59:
                raise ValueError("Invalid GMT offset")
            offset = timedelta(hours=hours, minutes=minutes)
            timezone_info = timezone(offset if offset_match.group(1) == "+" else -offset)
        else:
            timezone_info = ZoneInfo(timezone_name)

        parsed_timestamp = datetime.fromisoformat(normalized_timestamp)

    except (ZoneInfoNotFoundError, ValueError) as error:
        raise ValueError(f"ERROR: Invalid timestamp {timestamp!r} or timezone {timezone_name!r}") from error

    if parsed_timestamp.tzinfo is None:
        parsed_timestamp = parsed_timestamp.replace(tzinfo=timezone.utc)

    adjusted_timestamp = parsed_timestamp.astimezone(timezone_info)

    if return_as_string:
        timespec = "milliseconds" if "." in timestamp else "seconds"
        return adjusted_timestamp.isoformat(timespec=timespec)
    else:
        return adjusted_timestamp

def is_timestamp_after(timestamp_a, timestamp_b):
    """Return whether ISO-8601 timestamp A is later than timestamp B."""
    try:
        adjusted_a = adjust_timestamp(timestamp_a, DEFAULT_TIMEZONE, return_as_string=False)
        adjusted_b = adjust_timestamp(timestamp_b, DEFAULT_TIMEZONE, return_as_string=False)
    except ValueError as error:
        raise ValueError(f"ERROR: Invalid timestamp(s) provided: {timestamp_a!r}, {timestamp_b!r}") from error

    return adjusted_a > adjusted_b

def adjust_experiment_timestamp(timestamp, experiment, return_as_string=True):

    if not isinstance(experiment, dict):
        raise ValueError("ERROR: Invalid experiment")

    device_metadata = experiment["deviceMetadata"] if "deviceMetadata" in experiment else None

    if isinstance(device_metadata, dict) and isinstance(device_metadata.get("timezoneName"), str) and device_metadata["timezoneName"]:
        timezone_name = device_metadata["timezoneName"]
    else:
        # print(f"WARNING: No device metadata found for experiment '{experiment.get('_id', 'unknown')}', defaulting to {DEFAULT_TIMEZONE}.")
        timezone_name = DEFAULT_TIMEZONE

    return adjust_timestamp(timestamp, timezone_name, return_as_string=return_as_string)

def format_participant_info(participant):

    def format_participant_timestamp(value):

        adjusted = adjust_timestamp(value, DEFAULT_TIMEZONE)

        return datetime.fromisoformat(adjusted).isoformat(timespec="minutes")

    return {
        "id": participant["_id"],
        "firstname": participant.get("firstname", None),
        "lastname": participant.get("lastname", None),
        "email": participant["email"],
        "patientId": participant["patientId"],
        "customId": participant.get("customId", None),
        "studies": participant["studies"],
        "invitedAt": format_participant_timestamp(participant["invitedAt"]),
        "createdAt": format_participant_timestamp(participant["createdAt"]),
        "active": participant["status"] == "Active",
        "consentCount": len(participant["consents"]) if "consents" in participant else 0
    }
