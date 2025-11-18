from slack_bolt.adapter.socket_mode import SocketModeHandler
from db.database import database
from settings import SLACK_APP_TOKEN
from bot import app


def main():
    database.connect()
    database.create_models()

    handler = SocketModeHandler(app, SLACK_APP_TOKEN)
    handler.start()

# Start your app
if __name__ == "__main__":
    main()