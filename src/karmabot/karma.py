import logging

from sqlalchemy import select, func, desc, cast, Numeric

import bot as bot
import slack as slack
from db.database import database
from db.karma_transaction import KarmaTransaction
from db.karma_user import KarmaUser
from db.karma_message import KarmaMessage
from exceptions import GetUserInfoException
from settings import KARMABOT_ID, MAX_POINTS


class Karma:
    def __init__(self, giver_id=None, receiver_id=None, karma_user_id=None, channel_id=None):
        self.session = database.session

        if giver_id is not None and receiver_id is not None:
            self.giver: KarmaUser = self.session.get(KarmaUser, giver_id)
            self.receiver: KarmaUser = self.session.get(KarmaUser, receiver_id)

            if not self.giver:
                self.giver = self._create_karma_user(giver_id)
            if not self.receiver:
                self.receiver = self._create_karma_user(receiver_id)

        elif karma_user_id is not None:
            self.karma_user: KarmaUser = self.session.get(KarmaUser, karma_user_id)

            if not self.karma_user:
                self.karma_user = self._create_karma_user(karma_user_id)

        self.channel_id: str = channel_id
        self.last_score_maxed_out: bool = False

    def _create_karma_user(self, user_id):
        response = bot.app.client.users_profile_get(user=user_id)
        status = response.status_code

        if status != 200:
            logging.info("Cannot get user info for %s - API error: %s", user_id, status)
            raise GetUserInfoException

        user_profile = response.data["profile"]
        fields = user_profile["fields"]
        username = slack.get_available_username(user_profile)
        user_realname = user_profile["real_name"]
        user_firstname = user_profile["first_name"]
        user_lastname = user_profile["last_name"]
        user_department = fields.get("Xf01M0K0JUCC",{}).get("value","")
        user_country = fields.get("Xf0304UJNZAL",{}).get("value","")
        user_organization = fields.get("Xf01LDLTL8TZ",{}).get("value","")
        user_division = fields.get("Xf01LRBLRX2R",{}).get("value","")
        user_manager = fields.get("Xf0305HCRBCG",{}).get("value","")
        user_email = user_profile["email"]
        user_image = user_profile["image_192"]

        new_user = KarmaUser(user_id=user_id, username=username, user_department=user_department,
                            user_country=user_country,user_organization=user_organization,
                            user_division=user_division,user_manager=user_manager,user_realname=user_realname,
                            user_firstname=user_firstname,user_lastname=user_lastname,user_email=user_email,
                            user_image=user_image, user_admin=False)
        self.session.add(new_user)
        self.session.commit()

        logging.info("Created new KarmaUser: %s", repr(new_user))
        return new_user

    def _calc_final_score(self, points):
        if abs(points) > MAX_POINTS:
            self.last_score_maxed_out = True
            return MAX_POINTS if points > 0 else -MAX_POINTS
        else:
            self.last_score_maxed_out = False
            return points

    def _create_msg_bot_self_karma(self, points) -> str:
        if points > 0:
            text = (
                f"Thanks {self.giver.username} for the extra karma"
                f", my karma is {self.receiver.karma_points} now"
            )
        else:
            text = (
                f"Not cool {self.giver.username} lowering my karma "
                f"to {self.receiver.karma_points}, but you are probably"
                f" right, I will work harder next time"
            )
        return text

    def _create_msg(self, points):
        receiver_name = self.receiver.username
        giver_name = self.giver.username

        poses = "'" if receiver_name.endswith("s") else "'s"
        action = "increase" if points > 0 else "decrease"

        text = (
            f"{giver_name} send karma to {receiver_name} "
        )
        if self.last_score_maxed_out:
            text += f" (= max {action} of {MAX_POINTS})"

        return text

    def _save_transaction(self, points, message_id=None, selection=None, message=None):
        response = bot.app.client.conversations_info(channel=self.channel_id)

        if response.status_code != 200:
            raise Exception(
                f"Slack API could not get Channel info - Status {response.status_code}"
            )
        channel_name = response.data["channel"].get("name")
        if not channel_name and response["channel"].get("is_im"):
            channel_name = "private"

        transaction = KarmaTransaction(
            giver_id=self.giver.user_id,
            receiver_id=self.receiver.user_id,
            channel=channel_name,
            message_id=message_id,
            leadership_value=selection,
            karma=points,
        )

        self.session.add(transaction)
        self.session.commit()

        # First, check if the message_id already exists in the karma_messages table
        existing_message = self.session.query(KarmaMessage).filter(KarmaMessage.message_id == message_id).first()

        # After committing the transaction, we save the message if points equal one
        if not existing_message and points == 1 and message_id is not None and message is not None:
            # Save the message content to the karma_messages table
            karma_message = KarmaMessage(message_id=message_id, message=message)
            self.session.add(karma_message)
            self.session.commit()

        finished_transaction = (
            self.session.execute(
                select(KarmaTransaction).order_by(KarmaTransaction.id.desc())
            ).first()
            # SQLAlchemy migration
            # self.session.query(KarmaTransaction)
            # .order_by(KarmaTransaction.id.desc())
            # .first()
        )
        logging.info(repr(finished_transaction))

    def change_karma(self, points, message_id=None, selection=None, message=None):
        """Updates Karma in the database"""
        # Check if the user already gave karma for that message
        if message_id:
            result = self.session.query(KarmaTransaction).filter(KarmaTransaction.message_id == message_id, 
                                                            KarmaTransaction.giver_id == self.giver.user_id,
                                                            KarmaTransaction.receiver_id == self.receiver.user_id)
            if result.all():
                return "You already gave karma to this message!"

        if not isinstance(points, float):
            err = "change_karma should not be called with a non int points arg!"
            raise RuntimeError(err)

        try:
            if self.receiver.user_id == self.giver.user_id:
                raise ValueError("Sorry, cannot give karma to self")

            points = self._calc_final_score(points)
            self.receiver.karma_points += points
            self.session.commit()

            self._save_transaction(points, message_id=message_id, selection=selection, message=message)

            if self.receiver.user_id == KARMABOT_ID:
                return self._create_msg_bot_self_karma(points)
            else:
                return self._create_msg(points)
        finally:
            logging.info(
                "[Karmachange] %s to %s: %s",
                self.giver.user_id,
                self.receiver.user_id,
                points,
        )

    def get_users_by_manager(self, manager_id, session):
        users = session.query(KarmaUser).filter(KarmaUser.user_manager == manager_id).all()
        return users


def _parse_karma_change(karma_change):
    user_id, voting = karma_change

    receiver = slack.get_user_id(user_id)
    points = voting.count("+") - voting.count("-")

    return receiver, points

def process_karma_changes_command(karma_giver_id, channel_id, users, message_id=None, 
                                  selection=None, karma_count=1, message=None):
    messages = []
    for user in users:
        receiver_id = slack.get_user_id(user)
        try:
            karma = Karma(
                giver_id=karma_giver_id,
                receiver_id=receiver_id,
                channel_id=channel_id,
            )
            text = karma.change_karma(float(karma_count), message_id=message_id, selection=selection, message=message)
        except (RuntimeError, ValueError) as exc:
            text = str(exc)
        except GetUserInfoException:
            return "Sorry, something went wrong while retrieving user information"
        finally:
            karma.session.close()

        messages.append(text)

    return messages

def process_karma_changes(karma_giver, channel_id, karma_users):
    messages = []
    for user in karma_users:
        receiver_id, points = _parse_karma_change(user)
        try:
            karma = Karma(
                giver_id=karma_giver,
                receiver_id=receiver_id,
                channel_id=channel_id,
            )
            text = karma.change_karma(points)
        except (RuntimeError, ValueError) as exc:
            text = str(exc)
        except GetUserInfoException:
            return "Sorry, something went wrong while retrieving user information"
        finally:
            karma.session.close()

        messages.append(text)

    return messages

def get_karma_status(karma_user_id, channel_id):
    receiver_id = slack.get_user_id(karma_user_id)
    try:
        karma = Karma(
            karma_user_id=receiver_id,
            channel_id=channel_id,
        )
        points = karma.session.query(func.round(cast(func.sum(KarmaTransaction.karma), Numeric(10,2)),1))\
        .filter(KarmaTransaction.receiver_id == receiver_id)\
        .scalar()
    except GetUserInfoException:
        return "Sorry, something went wrong while retrieving user information"
    finally:
        karma.session.close()

    if points is None:
        return "You have no karma yet"

    return "Your karma is " + str(points)

def get_karma_team_ranking(karma_user_id, is_manager=False, channel_id=None):

    receiver_id = slack.get_user_id(karma_user_id)
    try:
        karma = Karma(
            karma_user_id=receiver_id,
            channel_id=channel_id,
        )

        msg = "Your team ranking is:"
        if is_manager:
            manager = karma.karma_user.user_id
        else:
            manager = karma.karma_user.user_manager

        users = karma.session.query(KarmaUser.username, func.round(cast(func.sum(KarmaTransaction.karma), Numeric(10,2)),1).label('total_karma'))\
           .join(KarmaTransaction, KarmaUser.user_id == KarmaTransaction.receiver_id)\
           .filter(KarmaUser.user_manager == manager)\
           .group_by(KarmaUser.user_id)\
           .order_by(func.sum(KarmaTransaction.karma).desc())
        
        for user in users:
            msg += f"\nUser: {user.username} | Score: {user.total_karma}"
    except GetUserInfoException:
        return "Sorry, something went wrong while retrieving user information"
    finally:
        karma.session.close()
    return msg

def get_karma_deparment_ranking(karma_user_id, channel_id=None):

    receiver_id = slack.get_user_id(karma_user_id)
    try:
        karma = Karma(
            karma_user_id=receiver_id,
            channel_id=channel_id,
        )    

        msg = "Your deparment ranking is:"

        users = karma.session.query(KarmaUser.username, func.round(cast(func.sum(KarmaTransaction.karma), Numeric(10,2)),1).label('total_karma'))\
           .join(KarmaTransaction, KarmaUser.user_id == KarmaTransaction.receiver_id)\
           .filter(KarmaUser.user_department == karma.karma_user.user_department)\
           .group_by(KarmaUser.user_id)\
           .order_by(func.sum(KarmaTransaction.karma).desc())
        
        for user in users:
            msg += f"\nUser: {user.username} | Score: {user.total_karma}"

    except GetUserInfoException:
        return "Sorry, something went wrong while retrieving user information"
    finally:
        karma.session.close()
    return msg

def get_karma_channel_ranking(channel_id):

    response = bot.app.client.conversations_members(channel=channel_id)

    channel_users = response.data["members"]
    
    session = database.session
    try:
        msg = "Your channel ranking is:"

        users = session.query(KarmaUser.username, func.round(cast(func.sum(KarmaTransaction.karma), Numeric(10,2)),1).label('total_karma'))\
           .join(KarmaTransaction, KarmaUser.user_id == KarmaTransaction.receiver_id)\
           .filter(KarmaUser.user_id.in_(channel_users))\
           .group_by(KarmaUser.user_id)\
           .order_by(func.sum(KarmaTransaction.karma).desc())
        
        for user in users:
            msg += f"\nUser: {user.username} | Score: {user.total_karma}"

    finally:
        session.close()
    return msg

def get_karma_channel_only_ranking(channel_id):
    
    response = bot.app.client.conversations_info(channel=channel_id)

    if response.status_code != 200:
        raise Exception(
            f"Slack API could not get Channel info - Status {response.status_code}"
        )
    channel_name = response.data["channel"].get("name")

    session = database.session
    try:
        msg = "Your channel ranking is:"

        users = session.query(KarmaUser.username, func.round(cast(func.sum(KarmaTransaction.karma), Numeric(10,2)),1).label('total_karma'))\
           .join(KarmaTransaction, KarmaUser.user_id == KarmaTransaction.receiver_id)\
           .filter(KarmaTransaction.channel == channel_name)\
           .group_by(KarmaUser.user_id)\
           .order_by(func.sum(KarmaTransaction.karma).desc())

        for user in users:
            msg += f"\nUser: {user.username} | Score: {user.total_karma}"
    finally:
        session.close()
    return msg