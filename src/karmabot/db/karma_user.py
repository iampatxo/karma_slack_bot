import sqlalchemy as sa

from db.modelbase import SqlAlchemyBase


class KarmaUser(SqlAlchemyBase):
    """Models a slack user with karma in the DB"""

    __tablename__ = "karma_user"

    user_id = sa.Column(sa.String, primary_key=True)
    username = sa.Column(sa.String)
    karma_points = sa.Column(sa.Float, default=0)
    user_department = sa.Column(sa.String)
    user_country = sa.Column(sa.String)
    user_organization = sa.Column(sa.String)
    user_division = sa.Column(sa.String)
    user_manager = sa.Column(sa.String)
    user_realname = sa.Column(sa.String)
    user_firstname = sa.Column(sa.String)
    user_lastname = sa.Column(sa.String)
    user_email = sa.Column(sa.String)
    user_image = sa.Column(sa.String)
    user_admin = sa.Column(sa.Boolean, default=False)


    def formatted_user_id(self):
        """Formats user id for use in slack messages"""
        return f"<@{self.user_id}>"

    
