import logging
import os
import re
from pathlib import Path
from typing import Union

from dotenv import load_dotenv

import argparse


def get_env_var(env_var: str, default: Union[str, None] = None) -> str:
    env_var_value = os.environ.get(env_var)

    # explicit check for None as None is returned by environ.get for non existing keys
    if env_var_value is None:
        if default is not None:
            return default

        raise KeyError(
            f"{env_var} was not found. Please check your .settings file as well as the README.md."
        )

    if not env_var_value:
        raise ValueError(
            f"{env_var} was found but seems empty. Please check your .settings file as well as the README.md."
        )

    return env_var_value

parser = argparse.ArgumentParser()
parser.add_argument('--test', action='store_true', help='Use test settings.')
args = parser.parse_args()


dotenv_path = Path(".").resolve() / ".settings"
if args.test:
    dotenv_path = Path(".").resolve() / ".settings_test"
    print("Test mode enabled")

print(dotenv_path)
if dotenv_path.exists():
    logging.info("Loading environmental variables from: '%s'", dotenv_path)
    load_dotenv(dotenv_path)

# Environment variables
KARMABOT_ID = get_env_var("KARMABOT_SLACK_USER")
DATABASE_URL = get_env_var("KARMABOT_DATABASE_URL")
SLACK_APP_TOKEN = get_env_var("KARMABOT_SLACK_APP_TOKEN")
SLACK_BOT_TOKEN = get_env_var("KARMABOT_SLACK_BOT_TOKEN")
TEST_MODE = bool(get_env_var("KARMABOT_TEST_MODE") == "true")
logging.info("Test mode enabled: %s", TEST_MODE)
SLACK_TEAM_NAME = get_env_var("SLACK_TEAM_NAME")

# Slack
GENERAL_CHANNEL = get_env_var("KARMABOT_GENERAL_CHANNEL")
LOG_CHANNEL = get_env_var("KARMABOT_LOG_CHANNEL")
ADMINS = get_env_var("KARMABOT_ADMINS")
ADMINS = ADMINS.split(",")  # type: ignore

# Karma
KARMA_ACTION_PATTERN = re.compile(
    r"(?:^| )(\S{2,}?)\s?[\+\-]([\+\-]+)", flags=re.MULTILINE
)
KARMA_ACTION_PATTERN = re.compile(r"\bgive_karma\b", re.IGNORECASE)
BALANDRITO_ACTION_PATTERN = re.compile(r"\bgive_balandrito\b", re.IGNORECASE)
KARMA_RECOGNITION_ACTION_PATTERN = re.compile(r"\bgive_karma_values\b", re.IGNORECASE)
KARMA_USERS_PATTERN = re.compile(r"@[\w]+", flags=re.MULTILINE)
MY_KARMA_PATTERN = re.compile(r"\bme\b", re.IGNORECASE)
MY_MANAGED_KARMA_PATTERN = re.compile(r"\bmy_managed\b", re.IGNORECASE)
MY_TEAM_KARMA_PATTERN = re.compile(r"\bmy_team\b", re.IGNORECASE)
MY_DEPARMENT_KARMA_PATTERN = re.compile(r"\bmy_department\b", re.IGNORECASE)
HELP_KARMA_PATTERN = re.compile(r"\bhelp\b", re.IGNORECASE)
MY_CHANNEL_KARMA_PATTERN = re.compile(r"\bmy_channel\b", re.IGNORECASE)
MY_CHANNEL_ONLY_KARMA_PATTERN = re.compile(r"\bmy_channel_only\b", re.IGNORECASE)


KARMA_EMOJI = "karma"

TOMTOM_VALUES = ["Accountability", "Ownership", "Influence", "Multiplying"]

MAX_POINTS = 1
