import sqlalchemy
from datetime import date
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
    or_,Text,Float,Date,
    func,union_all,union,delete
)
from sqlalchemy.orm import (
    DeclarativeBase,
    sessionmaker,
    relationship,
    mapped_column,
    Mapped,
    Session,
    load_only, aliased
)


"""
Start of ORM table definitions

so these are just ways to define the actual tables in the MYSQL server
"""


class Base(DeclarativeBase):
    pass


class Users(Base):
    def __init__(self, username, password):
        self.username = username
        self.password = password
    # allways define tablename, its the same name in the actual mysql server
    __tablename__ = "tableusers"
    # mapped is a type hint the variable
    # mapped column is where you define what the actual data is
    # in the mysql server, a username is a 25 length string and is a primary key, that is expressed below
    username: Mapped[str] = mapped_column(String(25), primary_key=True)
    password: Mapped[str] = mapped_column(String(25), nullable=False)


class Friends(Base):
    def __init__(self, sender, recipient,status):
            self.sender = sender
            self.recipient = recipient
            self.status = status
    __tablename__ = "friends"
    sender: Mapped[str] = mapped_column(String(25), primary_key=True)
    recipient: Mapped[str] = mapped_column(String(25), primary_key=True)
    status: Mapped[int] = mapped_column(Integer)
    # the below is how you do composite foreign keys
    # "user" and "recipient" point to the variable names above
    # "tableUsers.username" and "tableUsers.username" refer to the foreign key values in the ACTUAL mysql server, not any python stuff, simliar to the __tablename__ variable
    __table_args__ = (
        ForeignKeyConstraint(
            ["sender", "recipient"], ["tableusers.username", "tableusers.username"]
        ),
    )


class StockLists(Base):

    def __init__(self, owner, is_public):
        self.owner = owner
        self.is_public = is_public
    __tablename__ = "stocklists"

    # sid INT AUTO_INCREMENT,
    # owner VARCHAR(25),
    # is_public BOOL,
    # PRIMARY KEY(sid,owner)
    # FOREIGN KEY(owner) REFERENCES tableUsers(username)
    sid: Mapped[int] = mapped_column(Integer, autoincrement=True, primary_key=True)
    owner: Mapped[str] = mapped_column(String(25), primary_key=True)
    is_public: Mapped[bool] = mapped_column()

    __table_args__ = (ForeignKeyConstraint(["owner"], ["tableusers.username"]),)


class Portfolios(Base):
    def __init__(self, owner, cash):
            self.owner = owner
            self.cash = cash
    
    __tablename__ = "portfolios"

    pid: Mapped[int] = mapped_column(Integer, autoincrement=True, primary_key=True)
    owner: Mapped[str] = mapped_column(String(25), primary_key=True)
    cash: Mapped[int] = mapped_column(Integer)

    __table_args__ = (ForeignKeyConstraint(["owner"], ["tableusers.username"]),)


class PortTransaction(Base):
    def __init__(self,owner, pid, symbol, time,shares,cost,ispurchase):
                self.owner = owner
                self.pid = pid
                self.symbol = symbol
                self.time = time
                self.shares = shares
                self.cost = cost
                self.ispurchase = ispurchase

    __tablename__ = "porttransaction"

    owner: Mapped[str] = mapped_column(String(25), primary_key=True)
    pid: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(
        String(8),
        ForeignKey("stock.symbol"),
        primary_key=True
    )
    time: Mapped[date] = mapped_column(
        Date,
        primary_key=True
    )

    shares: Mapped[int] = mapped_column(Integer)
    cost: Mapped[float] = mapped_column(Float)
    ispurchase: Mapped[bool] = mapped_column()

    __table_args__ = (
        ForeignKeyConstraint(
            ["pid", "owner"],
            ["portfolios.pid", "portfolios.owner"]
        ),
    )

class StoredInPortfolio(Base):

    def __init__(self,owner, pid, symbol,shares):
        self.owner = owner
        self.pid = pid
        self.symbol = symbol
        self.shares = shares
                    

    __tablename__ = "storedinportofolio"

    owner: Mapped[str] = mapped_column(String(25), primary_key=True)
    pid: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(
        String(8),
        ForeignKey("stock.symbol"),
        primary_key=True
    )

    shares: Mapped[int] = mapped_column(Integer)

    __table_args__ = (
        ForeignKeyConstraint(
            ["pid", "owner"],
            ["portfolios.pid", "portfolios.owner"]
        ),
    )


class StoredInStocklist(Base):
    def __init__(self,sid, owner, symbol,shares):
        self.sid = sid
        self.owner = owner
        self.symbol = symbol
        self.shares = shares
    __tablename__ = "storedinstocklist"

    sid: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner: Mapped[str] = mapped_column(String(25), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(8), primary_key=True)
    shares: Mapped[int] = mapped_column(Integer)

    __table_args__ = (
        ForeignKeyConstraint(["sid", "owner"], ["stocklists.sid", "stocklists.owner"]),
        ForeignKeyConstraint(["symbol"], ["stock.symbol"]),
    )

class SharedWith(Base):
    def __init__(self,sid, owner, friend):
        self.sid = sid
        self.owner = owner
        self.friend = friend
    __tablename__ = "sharedwith"

    sid: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner: Mapped[str] = mapped_column(String(25), primary_key=True)
    friend: Mapped[str] = mapped_column(
        String(25),
        ForeignKey("tableusers.username"),
        primary_key=True
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["sid", "owner"],
            ["stocklists.sid", "stocklists.owner"]
        ),
    )


class Reviews(Base):
    def __init__(self,sid, owner, author,text):
        self.sid = sid
        self.owner = owner
        self.author = author
        self.text = text
    __tablename__ = "reviews"

    owner: Mapped[str] = mapped_column(String(25), primary_key=True)
    sid: Mapped[int] = mapped_column(Integer, primary_key=True)
    author: Mapped[str] = mapped_column(
        String(25),
        ForeignKey("tableusers.username"),
        primary_key=True
    )
    text: Mapped[str] = mapped_column(Text)

    __table_args__ = (
        ForeignKeyConstraint(
            ["sid", "owner"],
            ["stocklists.sid", "stocklists.owner"]
        ),
    )


class Stock(Base):
    def __init__(self,symbol, beta, variance,dirty,startTimeCache,endTimeCache):
        self.symbol = symbol
        self.beta = beta
        self.variance = variance
        self.dirty = dirty
        self.starttimecache = startTimeCache
        self.endtimecache = endTimeCache
    __tablename__ = "stock"

    symbol: Mapped[str] = mapped_column(String(8), primary_key=True)
    beta : Mapped[float] = mapped_column(Float)
    variance : Mapped[float] = mapped_column(Float)
    dirty : Mapped[bool] = mapped_column()
    starttimecache: Mapped[date] = mapped_column(Date)
    endtimecache: Mapped[date] = mapped_column(Date)

   








class StockHistoryBase:

    def __init__(self,symbol, time,open,high,low,close,volume):
        self.symbol = symbol
        self.time = time
        self.open = open
        self.high = high
        self.low = low
        self.close = close
        self.volume = volume
        

    symbol: Mapped[str] = mapped_column(
        String(8),
        ForeignKey("stock.symbol"),
        primary_key=True
    )

    time: Mapped[date] = mapped_column(Date, primary_key=True)

    open: Mapped[float] = mapped_column(Float)
    high: Mapped[float] = mapped_column(Float)
    low: Mapped[float] = mapped_column(Float)
    close: Mapped[float] = mapped_column(Float)
    volume: Mapped[int] = mapped_column(Integer)



class StockHistory(StockHistoryBase, Base):
    __tablename__ = "stockhistory"


class StockReadOnlyHistory(StockHistoryBase, Base):

    def __init__(self,id,isFolio,owner,symbol1,symbol2,startTimeCache,endTimeCache,dirty,covariance):
        self.id = id
        self.isFolio = isFolio
        self.owner = owner
        self.symbol1 = symbol1
        self.symbol2 = symbol2
        self.starttimecache = startTimeCache
        self.endtimecache = endTimeCache
        self.dirty = dirty
        self.covariance = covariance


    __tablename__ = "stockreadonlyhistory"
    
class CachedInWhat(Base):
    __tablename__ = "cachedinwhat"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    isfolio :Mapped[bool] = mapped_column(primary_key=True)
    owner: Mapped[str] = mapped_column(String(25), primary_key=True)
    

    symbol1: Mapped[str] = mapped_column(String(8), primary_key=True)
    symbol2: Mapped[str] = mapped_column(String(8), primary_key=True)

    starttimecache: Mapped[date] = mapped_column(Date)
    endtimecache: Mapped[date] = mapped_column(Date)

    dirty: Mapped[bool] = mapped_column()
    covariance: Mapped[float] = mapped_column(Float)

    __table_args__ = (
        ForeignKeyConstraint(
            [ "owner"],
            [ "portfolios.owner"]
        ),
        ForeignKeyConstraint(
            ["symbol1", "symbol2"],
            ["stock.symbol", "stock.symbol"]
        ),
    )

"""
End of ORM table definitoins
"""

USER = "SillyPenguin"
PASSWORD = "GUPPER"
HOST = "localhost"
PORT = "5432"
DATABASE = "postgres"
# replace user and password with ur own credentials which you will create when downloading mysql
DATABASE_URL = f"postgresql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DATABASE}"


engine = create_engine(DATABASE_URL, echo=False, pool_recycle=3600)

ormSession = sessionmaker(bind=engine)


def makeSession():
    with ormSession() as session:
        yield session


try:
    with engine.connect() as connection:
        print("oh yeah")
except Exception as e:
    print(f"ruhroh: {e}")
