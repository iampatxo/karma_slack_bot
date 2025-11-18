import sqlalchemy as sa
from db.modelbase import SqlAlchemyBase  # Assuming you're using SqlAlchemyBase as the base model

class KarmaMessage(SqlAlchemyBase):  # Replace `SqlAlchemyBase` with `Base` if that's your base class
    __tablename__ = 'karma_messages'

    # Assuming that message_id is a string that can uniquely identify a message, it is set as the primary key.
    message_id = sa.Column(sa.String, primary_key=True)

    # Assuming that message is a string that contains the content of the message.
    message = sa.Column(sa.String)

    def __repr__(self):
        return f"[KarmaMessage] ID: {self.message_id} | Message: {self.message}"

    def __str__(self):
        return f"(ID: {self.message_id}): {self.message}."
