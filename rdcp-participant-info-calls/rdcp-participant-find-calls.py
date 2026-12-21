import rdcp_utils
import rdcp_script_utils

import json

participants = rdcp_script_utils.call_or_exit_on_api_error(rdcp_utils.get_all_participants,rdcp_script_utils.get_api_token(), rdcp_script_utils.get_base_url())
emails = []

participant_ids = [
]

participants_firstnames = [
    '1.003',
    '1.061',
    '1.006',
    '1.022',
    '2.084'
]

for participant in participants:

    # if participant_ids and participant['id'] in participant_ids:
    #     print( f"{participant['firstname']}\t{participant['email']}" )
    #     emails.append(participant['email'])

    if participants_firstnames and participant['firstname'] in participants_firstnames:
        print(f"'{participant['id']}',")
        # print(f"{participant['firstname']}\t{participant['email']}")
        # emails.append(participant['email'])

# print(', '.join(emails))
