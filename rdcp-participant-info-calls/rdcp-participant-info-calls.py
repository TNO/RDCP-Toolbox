# RDCP Toolbox - Participant info calls
# This script retrieves participant information using the participant ID.
import rdcp_utils
import rdcp_script_utils

import json

# participant_id = '69aa9e2b68d655bb6b79a7e8'
# response = rdcp_utils.api_call( rdcp_script_utils.get_api_token(), rdcp_script_utils.get_base_url(), "GET", f"/patient/{participant_id}" )
# print(json.dumps(response, indent=2))

# study_id = rdcp_script_utils.id_input('study')
#
# response = rdcp_script_utils.call_or_exit_on_api_error(rdcp_utils.get_all_participants, rdcp_script_utils.get_api_token(), rdcp_script_utils.get_base_url(), study_id )
#
# for participant in response:
#     print(json.dumps(participant, indent=4))
#     print(f"{participant['id']}\t\t{participant['patientId']}\t{participant['firstname']}\t{participant['lastname']}\t{participant['email']}")


participant_id = '69d7754f2ef688394ef1a42f'
response = rdcp_script_utils.call_or_exit_on_api_error(rdcp_utils.api_call, rdcp_script_utils.get_api_token(), rdcp_script_utils.get_base_url(), "GET", f"/patient/{participant_id}/experiments/questionnaire", { "user_id": participant_id } )

print(json.dumps(response, indent=2))

experiment_id = '6b23f36bdf26cfee7eb19a56'

response = rdcp_script_utils.call_or_exit_on_api_error(rdcp_utils.api_call, rdcp_script_utils.get_api_token(), rdcp_script_utils.get_base_url(), "PATCH", f"/answer/{experiment_id}/delete", { "incorrect": True } )

print(json.dumps(response, indent=2))

# patch = {
#     "lastname": "Jagers"
# }
#
# response = rdcp_utils.api_call( rdcp_script_utils.get_api_token(), rdcp_script_utils.get_base_url(), "PATCH", f"/user/{participant_id}", None, patch )
# print(json.dumps(response, indent=2))

# response = rdcp_utils.api_call( rdcp_script_utils.get_api_token(), rdcp_script_utils.get_base_url(), "GET", f"/patient/{participant_id}", { "user_id": participant_id } )
#
# schedule_entries = []
#
# if response:
#
#     # print(json.dumps(response, indent=4))
#
#     for item in response['schedules']:
#
#         # print(f"{item['startOn']['startDatetime']}: {item['active']}")
#         schedule_entries.append(f"{item['startOn']['startDatetime']}: {item['active']}")
#
# for item in sorted(schedule_entries):
#     print(item)
