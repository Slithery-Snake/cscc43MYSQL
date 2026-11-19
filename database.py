import sqlalchemy

from sqlalchemy.exc import IntegrityError
from sqlalchemy import (
    create_engine,
    Integer,
    String,
    Double,
    Enum,
    ForeignKey,
    select,
    ForeignKeyConstraint,
    and_,
    or_
)
from sqlalchemy.orm import (
    DeclarativeBase,
    sessionmaker,
    relationship,
    mapped_column,
    Mapped,
    Session,
    load_only,
)

USER = "ROOT"
PASSWORD = "GUPPER"
HOST = "localhost"
PORT = "3306"
DATABASE = "csc43table"
# replace user and password with ur own credentials which you will create when downloading mysql
DATABASE_URL = f"postgresql://{USERNAME}:{PASSWORD}@{HOST}:{PORT}/{DATABASE}"

"""
Start of ORM table definitions

so these are just ways to define the actual tables in the MYSQL server
"""


class Base(DeclarativeBase):
    pass


class Users(Base):
    # allways define tablename, its the same name in the actual mysql server
    __tablename__ = "tableUsers"
    # mapped is a type hint the variable
    # mapped column is where you define what the actual data is
    # in the mysql server, a username is a 25 length string and is a primary key, that is expressed below
    username: Mapped[str] = mapped_column(String(25), primary_key=True)
    password: Mapped[str] = mapped_column(String(25), nullable=False)


class Friends(Base):
    __tablename__ = "tableUsers"
    username: Mapped[str] = mapped_column(String(25), primary_key=True)
    recipient: Mapped[str] = mapped_column(String(25), primary_key=True)
    status: Mapped[int] = mapped_column(Integer)
    # the below is how you do composite foreign keys
    # "user" and "recipient" point to the variable names above
    # "tableUsers.username" and "tableUsers.username" refer to the foreign key values in the ACTUAL mysql server, not any python stuff, simliar to the __tablename__ variable
    __table_args__ = (
        ForeignKeyConstraint(
            ["user", "recipient"], ["tableUsers.username", "tableUsers.username"]
        ),
    )


class StockLists(Base):
    __tablename__ = "stocklists"

    # sid INT AUTO_INCREMENT,
    # owner VARCHAR(25),
    # is_public BOOL,
    # PRIMARY KEY(sid,owner)
    # FOREIGN KEY(owner) REFERENCES tableUsers(username)
    sid: Mapped[int] = mapped_column(Integer, autoincrement=True, primary_key=True)
    owner: Mapped[str] = mapped_column(String(25), primary_key=True)
    is_public: Mapped[bool] = mapped_column(bool)

    __table_args__ = (ForeignKeyConstraint(["owner"], ["tableUsers.username"]),)


class Portolios(Base):
    __tablename__ = "portfolios"

    pid: Mapped[int] = mapped_column(Integer, autoincrement=True, primary_key=True)
    owner: Mapped[str] = mapped_column(String(25), primary_key=True)
    cash: Mapped[int] = mapped_column(Integer)

    __table_args__ = (ForeignKeyConstraint(["owner"], ["tableUsers.username"]),)


class StoredInStocklist(Base):
    __tablename__ = "storedInStocklist"

    sid: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner: Mapped[str] = mapped_column(String(25), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(8), primary_key=True)
    shares: Mapped[int] = mapped_column(Integer)

    __table_args__ = (
        ForeignKeyConstraint(["sid", "owner"], ["stocklists.sid", "stocklists.owner"]),
        ForeignKeyConstraint(["symbol"], ["stock.symbol"]),
    )

class SharedWith(Base):
    __tablename__ = "sharedWith"

    sid: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner: Mapped[str] = mapped_column(String(25), primary_key=True)
    friend: Mapped[str] = mapped_column(
        String(25),
        ForeignKey("tableUsers.username"),
        primary_key=True
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["sid", "owner"],
            ["stocklists.sid", "stocklists.owner"]
        ),
    )


"""
End of ORM table definitoins
"""

engine = create_engine(DATABASE_URL, echo=True, pool_recycle=3600)

ormSession = sessionmaker(bind=engine)


def makeSession():
    with ormSession() as session:
        yield session


try:
    with engine.connect() as connection:
        print("oh yeah")
except Exception as e:
    print(f"ruhroh: {e}")
