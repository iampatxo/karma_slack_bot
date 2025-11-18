from slack_bolt import App
import unicodedata
from karma import process_karma_changes, process_karma_changes_command, get_karma_status, \
    get_karma_team_ranking, get_karma_deparment_ranking, get_karma_channel_ranking, \
    get_karma_channel_only_ranking
from db.karma_user import KarmaUser
from db.database import database
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
import slack
import json
import random
import linecache


# Settings
from settings import (
    ADMINS,
    KARMA_USERS_PATTERN,
    KARMA_ACTION_PATTERN,
    BALANDRITO_ACTION_PATTERN,
    KARMA_RECOGNITION_ACTION_PATTERN,
    MY_KARMA_PATTERN,
    MY_DEPARMENT_KARMA_PATTERN,
    MY_CHANNEL_KARMA_PATTERN,
    MY_CHANNEL_ONLY_KARMA_PATTERN,
    HELP_KARMA_PATTERN,
    MY_MANAGED_KARMA_PATTERN,
    MY_TEAM_KARMA_PATTERN,
    KARMA_EMOJI,
    SLACK_APP_TOKEN,
    SLACK_TEAM_NAME,
    KARMABOT_ID,
    LOG_CHANNEL,
    SLACK_BOT_TOKEN,
    TEST_MODE,
    TOMTOM_VALUES
)

# Initializes your app with your bot token and socket mode handler
TOKEN_VERIFICATION = not TEST_MODE
app = App(
    token=SLACK_BOT_TOKEN,
    name="Karma",
    token_verification_enabled=TOKEN_VERIFICATION,
)

def get_random_line(filename):
    total_lines = sum(1 for line in open(filename))
    random_line_number = random.randint(1, total_lines+1)
    line = linecache.getline(filename, random_line_number).strip()
    return line

def read_file(filename):
    with open(filename, 'r') as file:
        data = file.read()
    return data

@app.event("app_mention")
def handle_app_mentions(body, say, logger):
    text = body['event']['text']
    if KARMA_ACTION_PATTERN.search(text) or BALANDRITO_ACTION_PATTERN.search(text):
        karma_action(body['event'], say)
    #elif KARMA_RECOGNITION_ACTION_PATTERN.search(text):
    #    karma_recognition_action(body['event'], say)
    else:
        app.client.chat_postMessage(channel=body['event']["channel"],
                            thread_ts=body['event']["ts"],
                            text=get_random_line("src/karmabot/data/answers.txt"))


# Top priority: process karma
def karma_action(message, say):
    msg = unicodedata.normalize("NFKD", message["text"])

    msg = msg.replace(f"<@{KARMABOT_ID}>",'')

    karma_giver = message["user"]
    channel_id = message["channel"]
    karma_users = list(set(KARMA_USERS_PATTERN.findall(msg)))

    # Get the timestamp of the original message
    original_message_ts = message["ts"]
    karma_replies = process_karma_changes_command(karma_giver, channel_id, karma_users, 
                                                  message=unicodedata.normalize("NFKD", message["text"]), 
                                                  message_id=original_message_ts)
    for reply in karma_replies:
        # Use the `thread_ts` parameter to specify the parent message's timestamp
        app.client.chat_postEphemeral(channel=channel_id,
                            user=karma_giver,
                            text=reply)
    
    # Add the "karma" emoji reaction to the original message
    app.client.reactions_add(
        channel=channel_id,
        name="karma",
        timestamp=original_message_ts
    )


# Top priority: process karma
@app.shortcut("give_karma_shortcut")  # type: ignore
def karma_shortcut(ack, shortcut, client):
    karma_giver = shortcut["user"]["id"]
    channel_id = shortcut["channel"]["id"]

    # Get the timestamp of the original message
    original_message_ts = shortcut["message"]["ts"]
    karma_users = [shortcut["message"]["user"]]
    karma_replies = process_karma_changes_command(karma_giver, channel_id, karma_users, message_id=original_message_ts)

    # Create a link to the original message
    message_link = f"{SLACK_TEAM_NAME}/archives/{channel_id}/p{original_message_ts.replace('.', '')}"

    add_msg = f"\nYou can view the original message {message_link}."

    for reply in karma_replies:
        # Use the `thread_ts` parameter to specify the parent message's timestamp
        app.client.chat_postEphemeral(channel=channel_id,
                                  user=karma_giver,
                                 text=reply+add_msg)
        app.client.chat_postEphemeral(channel=channel_id,
                                  user=shortcut["message"]["user"],
                                  text=reply+add_msg)
        
    # Add the "karma" emoji reaction to the original message
    app.client.reactions_add(
        channel=channel_id,
        name="karma",
        timestamp=original_message_ts
    )
    ack()


@app.command("/karma")
def handle_some_command(ack, body, logger):

    ack()
    text = body['text']
    match_found = False
    channel = body["channel_id"]
    user = body["user_id"]

    if MY_KARMA_PATTERN.search(text):
        app.client.chat_postEphemeral(channel=channel,
                                  user=user,
                                 text=get_karma_status(karma_user_id=user, channel_id=channel))
        match_found = True
    if MY_TEAM_KARMA_PATTERN.search(text):
        app.client.chat_postEphemeral(channel=channel,
                                  user=user,
                                 text=get_karma_team_ranking(user, is_manager=False, channel_id=channel))
        match_found = True
    if MY_MANAGED_KARMA_PATTERN.search(text):
        app.client.chat_postEphemeral(channel=channel,
                                  user=user,
                                 text=get_karma_team_ranking(user, is_manager=True, channel_id=channel))
        match_found = True
    if MY_CHANNEL_KARMA_PATTERN.search(text):
        app.client.chat_postEphemeral(channel=channel,
                                  user=user,
                                 text=get_karma_channel_only_ranking(channel_id=channel))
        match_found = True
    if HELP_KARMA_PATTERN.search(text):
        with open('src/karmabot/data/help_message.json') as f:
            blocks = json.load(f)
        app.client.chat_postEphemeral(channel=channel,
                                  user=user,
                                text='Fallback text for notifications and previews',
                                 blocks=blocks)
        match_found = True    
    if not match_found:
        app.client.chat_postEphemeral(channel=channel,
                                  user=user,
                                  text="Are you sure you are using the right command?")

"""
@app.command("/give_karma")
def handle_give_karma(ack, respond, command):
    ack()
    command['user'] = command['user_id']
    command['channel'] = command['channel_id']
    karma_action(command, respond)

@app.command("/give_karma_values")
def handle_give_karma_values(ack, respond, command):
    ack()
    command['user'] = command['user_id']
    command['channel'] = command['channel_id']
    karma_recognition_action(command, respond)
"""
        
# Listen for reaction added events
@app.event("reaction_added")
def handle_reaction_added(event, say):
    reaction_karma(0.1, event)

"""          
# Listen for reaction added events
@app.event("reaction_removed")
def handle_reaction_added(event, say):
    reaction_karma(-0.1, event)
"""

def reaction_karma(points, event):
    if event["reaction"] == "karma":
        channel_id = event["item"]["channel"]
        message_ts = event["item"]["ts"]
        karma_giver = event["user"]

        # Retrieve the reactions on the message
        reactions_response = app.client.reactions_get(channel=channel_id, timestamp=message_ts)
        message_reactions = reactions_response["message"]["reactions"]
        msg = unicodedata.normalize("NFKD", reactions_response["message"]["text"])

        if ("give_karma" in msg or "give_karma_values" in msg) and f"<@{KARMABOT_ID}>" in msg:
            msg = msg.replace(f"<@{KARMABOT_ID}>",'')
            user_ids = KARMA_USERS_PATTERN.findall(msg)
        else:
            user_ids = [reactions_response["message"]["user"]]
                    
        karma_given = False
        # Check if the bot has reacted with the "karma" emoji
        for reaction in message_reactions:
            if reaction["name"] == "karma" and KARMABOT_ID in reaction["users"]:
                karma_given = True
                # The bot has already reacted with the "karma" emoji
                karma_replies = process_karma_changes_command(karma_giver, channel_id, user_ids, message_id=message_ts, karma_count=points)
                for reply in karma_replies:
                    # Use the `thread_ts` parameter to specify the parent message's timestamp
                    app.client.chat_postEphemeral(channel=channel_id,
                                        user=karma_giver,
                                        text=reply)
        if not karma_given:
            # The bot has not reacted with the "karma" emoji
            karma_replies = process_karma_changes_command(karma_giver, channel_id, user_ids, message_id=message_ts, karma_count=1)
            for reply in karma_replies:
                # Use the `thread_ts` parameter to specify the parent message's timestamp
                app.client.chat_postEphemeral(channel=channel_id,
                                    user=karma_giver,
                                    text=reply)
            # Add the "karma" emoji reaction to the original message
            app.client.reactions_add(
                channel=channel_id,
                name="karma",
                timestamp=message_ts
            )


# Top priority: process karma
def karma_recognition_action(message, say):
    msg = unicodedata.normalize("NFKD", message["text"])
    msg = msg.replace(f"<@{KARMABOT_ID}>", '')
    karma_giver = message["user"]
    channel_id = message["channel"]
    karma_users = list(set(KARMA_USERS_PATTERN.findall(msg)))
    original_message_ts = message["ts"]
    
    # Create a list of option objects for the menu
    options = [
        {
            "text": {
                "type": "plain_text",
                "text": option
            },
            "value": json.dumps({"giver": karma_giver,"channel_id": channel_id, 
                                    "users": karma_users, "option": option, "message": original_message_ts})
        }
        for option in TOMTOM_VALUES
    ]

    # Create the interactive menu
    menu = {
        "type": "static_select",
        "placeholder": {
            "type": "plain_text",
            "text": "Select an option"
        },
        "options": options,
        "action_id": "select_option"
    }

    # Send the menu as a message with context
    app.client.chat_postMessage(
        channel=channel_id,  # Replace with your channel ID
        text="Please select an option:",
        blocks=[
            {
                "type": "section",
                "block_id": "menu_section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"Please select an option:"
                },
                "accessory": menu
            },
        ],
        thread_ts=original_message_ts
    )

# Handle the menu selection action
@app.action("select_option")
def handle_menu_selection(ack, body, say):
    selected_option = json.loads(body["actions"][0]["selected_option"]["value"])
    ack()  # Acknowledge the menu selection
    
    # Retrieve karma_giver, channel_id, and karma_users from context
    karma_giver = selected_option["giver"]
    channel_id = selected_option["channel_id"]
    karma_users = selected_option["users"]
    option = selected_option["option"]
    message_id = selected_option["message"]

    
    # Process karma changes with the selected option
    karma_replies = process_karma_changes_command(karma_giver, channel_id, karma_users, selection=option)
    
    # Send the replies with the selected option
    for reply in karma_replies:
        say(f"{reply}due to {option}", channel=channel_id, thread_ts=message_id)
    
    delete_message(channel_id=channel_id,message_ts=body["message"]["ts"])

    # Add the "karma" emoji reaction to the original message
    app.client.reactions_add(
        channel=channel_id,
        name="karma",
        timestamp=message_id
    )

def delete_message(channel_id, message_ts):
    try:
        # Use the chat.update method to delete the button message
        app.client.chat_delete(
            channel=channel_id,
            ts=message_ts
        )
    except Exception as e:
        print(f"Error deleting button: {e}")