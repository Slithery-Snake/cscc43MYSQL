from database import *
from datetime import datetime, timedelta
from fastapi import FastAPI, Body, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, AliasChoices, Field
import matplotlib
import matplotlib.pyplot as plt

from sklearn.linear_model import LinearRegression
from io import BytesIO
import numpy as np

api = FastAPI()
matplotlib.use("Agg")

"""
Start of API schema definitions
These are the API schema, they describe data sent and received from the frontend to the backend and vice versa
example you will a list of friends in the form of ORM, you convert them to Pydantic classes, which will automatically convert to JSON when sent to frontend
schemes can be used for multiple functions e.g. "FriendData" can be used to send a list a friends or a list of friend requests back to the frontend
"""
# uvicorn main:api --reload --host 127.0.0.1 --port 8000


class LoginSend(BaseModel):
    # the above will help in converting from ORM class to Pydantic later
    # the variable names should match the variable names in the ORM model which you are trying to capture
    username: str
    password: str


class SingleUser(BaseModel):
    # this class doesn't have model_config since i intend to use this scheme to send frontend data to backend, not the other way around
    # must match name in the frontend. don't worry about this i will make sure they match. just use a convenient name if you are creating a scheme.
    username: str


class FriendData(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    sender: str

    recipient: str


class SingleStock(BaseModel):
    stock: str


class StockPort(BaseModel):
    id: int
    username: str


class StockPortExtra(BaseModel):
    id: int
    username: str
    ispub: bool


class PortResp(BaseModel):

    id: int
    username: str
    cash: float


class StockAddRem(BaseModel):

    id: int
    username: str
    symbol: str
    shares: int


class PortAddRem(BaseModel):
    id: int
    username: str
    symbol: str
    shares: int
    costPStock: float
    ispurchase: bool
    time: datetime


class StockListShare(BaseModel):
    id: int
    username: str
    recipient: str


class ReviewAttempt(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    owner: str
    sid: int
    author: str
    text: str


class PortfolioMoneyAdd(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    pid: int
    cash: float
    isAdd: bool


class StockHistoryScheme(BaseModel):
    symbol: str
    time: date
    open: float
    high: float
    low: float
    close: float
    volume: int


class StockStatRequest(BaseModel):
    symbol: str
    startDate: date
    endDate: date


# Decided to choose range to be an int that represents the number of days to predict into the future
# So range = 1 means one day, 30 is a month, 365 is a year, etc.
class StockPredictRequest(BaseModel):
    symbol: str
    range: int


class CovRquest(BaseModel):
    isPort: bool
    id: int
    symbol: str
    startDate: date
    endDate: date


class VarianceBetaResponse(BaseModel):
    variance: float
    beta: float


class TransactionResponse(BaseModel):
    symbol: str
    time: datetime
    shares: int
    cost: float
    ispurchase: bool


class CovarianceResponse(BaseModel):
    symbol1: str
    symbol2: str
    cov: float


class StoredInResponse(BaseModel):
    symbol: str
    share: int


"""
End of API schema definitions
"""

api.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8001", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# TESTED
@api.get("/test")
def testy():
    return True


@api.post("/createUser")  # TESTED
def createUser(data: LoginSend, db: Session = Depends(makeSession)):
    print("we reached login")
    # req = db.get(Users, (data.username))
    try:
        result = (
            db.execute(
                text("""
            SELECT *
            FROM tableusers
            WHERE username = :username
        """),
                {"username": data.username},
            )
            .mappings()
            .one_or_none()
        )
    except MultipleResultsFound:
        return False
    if result is None:
        # u = Users(data.username, data.password)
        result = db.execute(
            text("""
        INSERT INTO tableusers (username, password)
        VALUES (:username, :password)
    """),
            {"username": data.username, "password": data.password},
        )

        db.commit()
        return True
    return False


# TESTED
@api.post("/validateUser")
def validateUser(data: LoginSend, db: Session = Depends(makeSession)):

    # req = db.get(Users, (data.username))

    try:
        result = (
            db.execute(
                text("""
            SELECT *
            FROM tableusers
            WHERE username = :username
        """),
                {"username": data.username},
            )
            .mappings()
            .one_or_none()
        )
    except MultipleResultsFound:
        return False

    if result is not None and result["password"] == data.password:
        return True
    return False


# THE BELOW FUNCTION USES THE ORM (to database operations with pure python) You can use pure sql as well.


# TESTED
# when you need to distinguish users, do the below. in real life this is stupid but we dont care
# basically, a user's browsier will identify themselves though just sending its username, we capture that variable through {username}
# this is a bad design cuz a bad actor can just fake being another user by changing the username in the url, but i don't think this matters since this is a database course not a cybersecurity course
@api.get(
    "/getFriends/{username}", response_model=list[FriendData]
)  # response model just says how will the data look when returned to the frontend
def getFriends(username: str, db: Session = Depends(makeSession)):
    # most if not all functions should include the above variable which is db: Session=Depends(makeSession)
    # what this does is assign db a session by calling makeSession(). a session lets you do actual operations on the database SEE BELOW

    # this is an instruction to select all rows where the user is a sender/recipient for a friend request and the request is accepted i.e. status = 1
    # it also only selects the username and recipient columns
    #
    # s = (select(Friends).where(((Friends.sender == username) | (Friends.recipient == username))& (Friends.status == 1)).options(load_only(Friends.sender, Friends.recipient)))
    result = (
        db.execute(
            text("""
            SELECT *
            FROM friends
            WHERE (sender = :username
            OR recipient = :username)
            AND status = 1
        """),
            {"username": username},
        )
        .mappings()
        .all()
    )

    # scalars just executes the selection defined above unpacks the result into a list of "Friends" objects defined in database.py
    # all gets all rows that the selection calcualted as opposed to .one() which just returns the first row
    # note that the "Friends" objects containts all data about the friends table:username, recipient, status
    # but we only selected username/recipient in the above
    # according to my good friend google, its just uninitiliazed, but if you try to access it, the library will make a call to get the actual value from the database

    # so now we just have a list of "Friends" objects, which we can use to display a list of friends
    # ls = db.scalars(s).all()

    # convert to pydantic objects
    newls = [
        FriendData(sender=friend["sender"], recipient=friend["recipient"])
        for friend in result
    ]  # for every ORM object in ls, convert it to a Pydantic obj (my pydnatic class exludes status about friends)
    # need to convert to pydantic cuz pydantic is converted to JSON when i return the list to the frontend (see response_model above)

    return newls  # return the value yipee. looks complicated at frist but really nothing crazy


# TESTED
@api.post("/sendFriendRequest/{username}")
def addFriend(
    username: str, friend: SingleUser, db: Session = Depends(makeSession)
):  # username is grabbed from the url, the friend variable is automatically grabbed from the POST request
    # then converted to a list of "SingleUser objects"
    # as a reminder data can be sent to a server via the url and via the POST body. POST used for more than just a piece of data, like lists

    # check if already an existing friend request before adding a friend request

    # s = db.get(Friends, (username, friend.username))
    try:
        result = (
            db.execute(
                text("""
            SELECT *
            FROM friends
            WHERE sender = :sender
            AND recipient =:accepter
        """),
                {"sender": username, "accepter": friend.username},
            )
            .mappings()
            .one_or_none()
        )
    except MultipleResultsFound:
        return False
    print("len is %")

    try:
        if username != friend.username:
            if result is None:
                # inserting objects is just creating the ORM object then adding it to the database ohyea

                # a = Friends(username, friend.username, 0)
                # db.add(a)
                result = db.execute(
                    text("""
        INSERT INTO friends (sender, recipient, status)
        VALUES (:sender, :recipient, :status)
        RETURNING *
    """),
                    {"sender": username, "recipient": "friend.username", "status": 0},
                )

                db.commit()
                return True
            elif result["status"] == -1 and (
                datetime.now() - result["time"]
            ) > timedelta(minutes=5):
                # s.status = 0
                result = db.execute(
                    text("""
                UPDATE friends
                SET status = :stat
                WHERE sender = :sender
                AND recipient = :accepter
                    
                """),
                    {"stat": 0, "sender": username, "accepter": friend.username},
                )

                db.commit()
                return True
    except IntegrityError as e:
        db.rollback()
        print("non existing user")
        # post requests can also return data just like get requets. here i just return based on success of sending a friend requet
    return False
    # already sent a request or invalid user or already friends!


# TESTED
@api.post("/acceptFriendRequest/{username}")
def acceptFriend(
    username: str, recipient: SingleUser, db: Session = Depends(makeSession)
):
    # req = db.get(Friends, (recipient.username, username))

    try:
        result = (
            db.execute(
                text("""
            SELECT *
            FROM friends
            WHERE sender = :sender
            AND recipient =:accepter
        """),
                {"sender": recipient.username, "accepter": username},
            )
            .mappings()
            .one_or_none()
        )
    except MultipleResultsFound:
        return False

    if result is not None:
        if result["status"] == 0:
            # req.status = 1
            result = db.execute(
                text("""
        UPDATE friends
        SET status = :stat
        WHERE sender = :sender
        AND recipient = :accepter
       
    """),
                {"stat": 1, "sender": recipient.username, "accepter": username},
            )
            db.commit()
            return True
        else:
            print("already friends")
    else:
        print("no such incoming request")
    return False


# tested
@api.post("/denyFriendRequest/{username}")
def denyFriend(
    username: str, recipient: SingleUser, db: Session = Depends(makeSession)
):

    # req = db.get(Friends, (recipient.username, username))
    try:
        result = (
            db.execute(
                text("""
            SELECT *
            FROM friends
            WHERE sender =:sender
            AND recipient =:recipient
        """),
                {"sender": recipient.username, "recipient": username},
            )
            .mappings()
            .one_or_none()
        )
    except MultipleResultsFound:
        return False
    if result is not None:

        if result["status"] == 0:

            result = db.execute(
                text("""
                UPDATE friends
                SET status = :stat,
                time = :time
                WHERE sender = :sender
                AND recipient = :accepter
                
            """),
                {
                    "stat": -1,
                    "sender": recipient.username,
                    "accepter": username,
                    "time": datetime.now(),
                },
            )
            # req.status = -1
            # req.time = datetime.now()
            db.commit()
            return True
        print("already friends or no rquest")

    return False


# TESTED
@api.get("/getIncomingRequests/{username}", response_model=list[FriendData])
def getIncomingFriendRequests(username: str, db: Session = Depends(makeSession)):

    # s = (select(Friends).where((Friends.recipient == username) & (Friends.status == 0)).options(load_only(Friends.sender, Friends.recipient)))
    result = (
        db.execute(
            text("""
        SELECT *
        FROM friends
        WHERE recipient = :username
        AND status = :status
    """),
            {"username": username, "status": 0},
        )
        .mappings()
        .all()
    )

    newls = [
        FriendData(sender=item["sender"], recipient=item["recipient"])
        for item in result
    ]
    return newls


# TESTED sorta
# UNFINSIHED, more cleanup for later (maybe resolved)
@api.post("/removeFriend/{username}")
def removeFriend(
    username: str, recipient: SingleUser, db: Session = Depends(makeSession)
):
    # req = db.get(Friends, (recipient.username, username))
    try:
        result = (
            db.execute(
                text("""
            SELECT *
            FROM friends
            WHERE sender =:sender
            AND recipient =:recipient
        """),
                {"sender": recipient.username, "recipient": username},
            )
            .mappings()
            .one_or_none()
        )
    except MultipleResultsFound:
        result = None

        # req = db.get(Friends, (username, recipient.username))
    if result is None:
        try:
            result = (
                db.execute(
                    text("""
                SELECT *
                FROM friends
                WHERE sender =:sender
                AND recipient =:recipient
            """),
                    {"sender": username, "recipient": recipient.username},
                )
                .mappings()
                .one_or_none()
            )
        except MultipleResultsFound:
            result = None
    print(result)
    ### delete shared with and reviews
    if result is not None:
        if result["status"] == 1:
            print("trying del")
            # req.status = -1
            # req.time = datetime.now()
            result = db.execute(
                text("""
        UPDATE friends
        SET status =:status,
        time =:time
        WHERE sender =:sender
        AND recipient =:recipient
    """),
                {
                    "status": -1,
                    "time": (datetime.now()),
                    "sender": result["sender"],
                    "recipient": result["recipient"],
                },
            )

            db.commit()

        """ delShared = delete(SharedWith).where(
            or_(
                and_(
                    SharedWith.owner == username,
                    SharedWith.friend == recipient.username,
                ),
                and_(
                    SharedWith.friend == username,
                    SharedWith.owner == recipient.username,
                ),
            )
        )
        delReview = delete(Reviews).where(
            or_(
                and_(Reviews.owner == username, Reviews.author == recipient.username),
                and_(Reviews.author == username, Reviews.owner == recipient.username),
            )
        ) """
        # db.execute(delShared)
        # db.execute(delReview)
        db.execute(
            text("""
        DELETE FROM sharedwith
        WHERE (owner =:username AND friend =:recipient)
        OR
        (owner =:recipient AND friend =:username)
    """),
            {"username": username, "recipient": recipient.username},
        )
        db.execute(
            text("""
                DELETE FROM reviews
                WHERE (owner =:username AND author =:recipient)
                OR
                (owner =:recipient AND author =:username)
            """),
            {"username": username, "recipient": recipient.username},
        )
        db.commit()
        return True
    print("no friend connection found")
    return False


# TESTED
@api.post("/createStocklist/{username}")
def createStockList(username: str, db: Session = Depends(makeSession)):
    # sl = StockLists(owner=username, is_public=True)
    # db.add(sl)
    result = db.execute(
        text("""
        INSERT INTO stocklists ( owner, is_public)
        VALUES (:owner, :is_public)
        RETURNING *
    """),
        {"owner": username, "is_public": True},
    )

    db.commit()
    return True


# TESTED
@api.post("/createStockListPriv/{username}")
def createStockList(username: str, db: Session = Depends(makeSession)):
    result = db.execute(
        text("""
            INSERT INTO stocklists ( owner, is_public)
            VALUES (:owner, :is_public)
            RETURNING *
        """),
        {"owner": username, "is_public": False},
    )

    db.commit()
    return True


# TESTED sorta
# STILL NEED MORE CLEANUP, UNFINISHED (resovled)
@api.post("/deleteStockList/{username}")
def deleteStocklist(username: str, data: StockPort, db: Session = Depends(makeSession)):
    # delete reviews, shared with, and stored in
    # req = db.get(StockLists, (data.id, username))
    try:
        result = (
            db.execute(
                text("""
            SELECT *
            FROM stocklists
            WHERE sid =:sid
            AND owner =:owner
        """),
                {"sid": data.id, "owner": username},
            )
            .mappings()
            .one_or_none()
        )
    except MultipleResultsFound:
        result = None
    if result is not None:
        """
        delShared = delete(SharedWith).where(
            and_(SharedWith.owner == username, SharedWith.sid == data.id)
        )
        delReview = delete(Reviews).where(
            and_(Reviews.owner == username, Reviews.sid == data.id)
        )
        delStoredIn = delete(StoredInStocklist).where(
            and_(StoredInStocklist.sid == data.id, StoredInStocklist.owner == username)
        )
        delCacheStock = delete(CachedInWhat).where(
            and_(CachedInWhat.isfolio == False),
            CachedInWhat.id == data.id,
            CachedInWhat.owner == username,
        )
        db.execute(delCacheStock)
        db.execute(delShared)
        db.execute(delReview)
        db.execute(delStoredIn)

        db.commit()
        db.delete(req)
        db.commit()
        """
        db.execute(
            text("""
                DELETE FROM sharedwith
                WHERE owner =:username AND sid =:sid
            """),
            {"username": username, "sid": data.id},
        )

        db.execute(
            text("""
                        DELETE FROM reviews
                        WHERE owner =:username AND sid =:sid
                    """),
            {"username": username, "sid": data.id},
        )
        db.execute(
            text("""
                        DELETE FROM storedinstocklist
                        WHERE owner =:username AND sid =:sid
                    """),
            {"username": username, "sid": data.id},
        )
        db.commit()
        db.execute(
            text("""
                    DELETE FROM cachedinwhat
                    WHERE isfolio=:isfolio AND id=:id AND owner=:owner
                """),
            {"owner": username, "id": data.id, "isfolio": False},
        )
        db.commit()

        return True
    return False


@api.get("/getStoredInStocklist/{username}/{a}", response_model=list[StoredInResponse])
def getShareStocklist(username: str, a: str, db: Session = Depends(makeSession)):
    print("storeidnreq")
    # s = select(StoredInStocklist).where(and_(StoredInStocklist.owner == username, StoredInStocklist.sid == int(a)))
    # ls = db.scalars(s).all()
    result = (
        db.execute(
            text("""
            SELECT *
            FROM storedinstocklist
            WHERE owner = :username
            AND sid = :sid
        """),
            {"username": username, "sid": int(a)},
        )
        .mappings()
        .all()
    )

    newls = [
        StoredInResponse(symbol=item["symbol"], share=item["shares"]) for item in result
    ]
    return newls


@api.get("/getStoredInFolio/{username}/{a}", response_model=list[StoredInResponse])
def getShareStocklist(username: str, a: str, db: Session = Depends(makeSession)):
    print("storeidnreq")
    # s = select(StoredInPortfolio).where(and_(StoredInPortfolio.owner == username, StoredInPortfolio.pid == int(a)))
    # ls = db.scalars(s).all()
    result = (
        db.execute(
            text("""
                SELECT *
                FROM storedinportofolio
                WHERE owner = :username
                AND pid = :pid
            """),
            {"username": username, "pid": int(a)},
        )
        .mappings()
        .all()
    )

    newls = [
        StoredInResponse(symbol=item["symbol"], share=item["shares"]) for item in result
    ]
    return newls


# TESTED
@api.post("/changeShareStockList/{username}")
def changeShareStocklist(
    username: str, data: StockAddRem, db: Session = Depends(makeSession)
):
    # req = db.get(StockLists, (data.id, username))
    try:
        result = (
            db.execute(
                text("""
            SELECT *
            FROM stocklists
            WHERE sid =:sid
            AND owner =:owner
        """),
                {"sid": data.id, "owner": username},
            )
            .mappings()
            .one_or_none()
        )
    except MultipleResultsFound:
        result = None
    add = 1
    if data.shares < 0:
        add = 0
        data.shares *= -1

    if result is not None:
        # isAlrIn = db.get(StoredInStocklist, (data.id,username,data.symbol,),)
        try:
            isAlrIn = (
                db.execute(
                    text("""
                SELECT *
                FROM storedinstocklist
                WHERE sid =:sid
                AND owner =:owner
                AND symbol =:symbol
            """),
                    {"sid": data.id, "owner": username, "symbol": data.symbol},
                )
                .mappings()
                .one_or_none()
            )
        except MultipleResultsFound:
            result = None
        if isAlrIn is None:
            if add == 1:
                # toAdd = StoredInStocklist(data.id, data.username, data.symbol, data.shares )
                # db.add(toAdd)
                print("try add stock")
                db.execute(
                    text("""
                    INSERT INTO storedinstocklist ( sid, owner,symbol,shares)
                    VALUES (:sid, :owner,:symbol,:shares)
                    RETURNING *
                """),
                    {
                        "sid": data.id,
                        "owner": data.username,
                        "symbol": data.symbol,
                        "shares": data.shares,
                    },
                )
                db.commit()
            else:
                return False
        else:
            if add == 1:
                # isAlrIn.shares += data.shares
                db.execute(
                    text("""
            UPDATE storedinstocklist
            SET shares = shares + :datashares
            WHERE sid = :sid
            AND owner = :owner
            AND symbol = :symbol
                
            """),
                    {
                        "datashares": data.shares,
                        "sid": data.id,
                        "owner": username,
                        "symbol": data.symbol,
                    },
                )
                db.commit()
            else:
                temp = isAlrIn["shares"] - data.shares
                if temp > 0:
                    # isAlrIn.shares = temp
                    db.execute(
                        text("""
                    UPDATE storedinstocklist
                    SET shares = :datashares
                    WHERE sid = :sid
                    AND owner = :owner
                    AND symbol = :symbol
                        
                    """),
                        {
                            "datashares": temp,
                            "sid": data.id,
                            "owner": username,
                            "symbol": data.symbol,
                        },
                    )
                    db.commit()
                else:
                    # db.delete(isAlrIn)
                    db.execute(
                        text("""
                    DELETE FROM storedinstocklist
                    WHERE sid =:sid
                    AND owner =:owner
                    AND symbol =:symbol"""),
                        {"sid": data.id, "owner": username, "symbol": data.symbol},
                    )

                    db.commit()
        return True
    return False


def checkIsFriend(person: str, otherPerson: str, db: Session):
    # s = select(Friends).where(((Friends.sender == person) & (Friends.recipient == otherPerson) | (Friends.sender == otherPerson) & (Friends.recipient == person))& (Friends.status == 1))
    # ls = db.scalars(s).all()
    result = db.execute(
        text("""
                SELECT *
                FROM friends
                WHERE (sender =:sender
                AND recipient =:recipient)
                OR
                (sender =:recipient
                AND recipient =:sender)
                AND status =:status
            """),
        {"sender": person, "recipient": otherPerson, "status": 1},
    ).all()
    return len(result) > 0


# TESTED
@api.post("/shareStockList/{username}")
def shareStockList(
    username: str, data: StockListShare, db: Session = Depends(makeSession)
):
    isFr = checkIsFriend(username, data.recipient, db)
    # verify friend
    # req = db.get(SharedWith, (data.id, username, data.recipient))
    try:
        result = (
            db.execute(
                text("""
            SELECT *
            FROM sharedwith
            WHERE sid =:sid
            AND owner =:owner
            AND friend =:friend
        """),
                {"sid": data.id, "owner": username, "friend": data.recipient},
            )
            .mappings()
            .one_or_none()
        )
    except MultipleResultsFound:
        result = None
    if result is None and isFr == True:
        # sh = SharedWith(data.id, username, data.recipient)
        # db.add(sh)
        db.execute(
            text("""
            INSERT INTO sharedwith (sid, owner, friend)
            VALUES (:sid, :owner, :friend)
        """),
            {"sid": data.id, "owner": username, "friend": data.recipient},
        )
        db.commit()
        return True
    return False


# TESTED
@api.get("/getSharedStockLists/{username}", response_model=list[StockPort])
def getSharedStockLists(username: str, db: Session = Depends(makeSession)):
    """sharedMe = select(SharedWith).where(SharedWith.friend == username).subquery()
    s = select(StockLists).join(
        sharedMe,
        and_(StockLists.owner == sharedMe.c.owner, StockLists.sid == sharedMe.c.sid),
    )
    ls = db.scalars(s).all()
    """
    result = (
        db.execute(
            text("""
        SELECT sl.*
        FROM stocklists sl
        JOIN sharedwith sw
            ON sl.owner = sw.owner
            AND sl.sid = sw.sid
        WHERE sw.friend = :username
    """),
            {"username": username},
        )
        .mappings()
        .all()
    )
    newls = [StockPort(id=item.sid, username=item.owner) for item in result]
    return newls


# TESTED
@api.get("/getPublicStockLists/{username}", response_model=list[StockPort])
def getPublicStockLists(username: str, db: Session = Depends(makeSession)):
    # s = select(StockLists).where(and_(StockLists.is_public == True, StockLists.owner != username))ls = db.scalars(s).all()

    # newls = [StockPort(id=item.sid, username=item.owner) for item in ls]
    result = (
        db.execute(
            text("""
            SELECT *
            FROM stocklists
            WHERE is_public = :pub
               AND owner <> :username
        """),
            {"username": username, "pub": True},
        )
        .mappings()
        .all()
    )

    newls = [StockPort(id=item["sid"], username=item["owner"]) for item in result]
    return newls


# TESTED
@api.get("/getMyStockList/{username}", response_model=list[StockPortExtra])
def getMyStockLists(username: str, db: Session = Depends(makeSession)):

    # s = select(StockLists).where(and_(StockLists.owner == username)) ls = db.scalars(s).all()
    result = (
        db.execute(
            text("""
            SELECT *
            FROM stocklists
            WHERE owner = :username
        """),
            {"username": username},
        )
        .mappings()
        .all()
    )

    newls = [
        StockPortExtra(id=item["sid"], username=item["owner"], ispub=item["is_public"])
        for item in result
    ]
    return newls


# TESTED
@api.post("/leaveAReview/{username}")
def leaveReview(username: str, data: ReviewAttempt, db: Session = Depends(makeSession)):
    # superch = db.get(StockLists, (data.sid, data.owner))

    # ch1 = db.get(SharedWith, (data.sid, data.owner, data.author))
    superch = (
        db.execute(
            text("""
            SELECT *
            FROM stocklists
            WHERE sid = :sid AND owner = :owner
        """),
            {"sid": data.sid, "owner": data.owner},
        )
        .mappings()
        .one_or_none()
    )

    ch1 = (
        db.execute(
            text("""
            SELECT *
            FROM sharedwith
            WHERE sid = :sid
              AND owner = :owner
              AND friend = :author
        """),
            {"sid": data.sid, "owner": data.owner, "author": data.author},
        )
        .mappings()
        .one_or_none()
    )

    if superch is not None and ((ch1 is not None and superch["is_public"] == False)or superch["is_public"] == True):
        # ch2 = db.get(Reviews, (data.owner, data.sid, data.author))
        ch2 = (
            db.execute(
                text("""
            SELECT *
            FROM reviews
            WHERE owner = :owner
              AND sid = :sid
              AND author = :author
        """),
                {"owner": data.owner, "sid": data.sid, "author": data.author},
            )
            .mappings().one_or_none()
        )
        print('making ch2')
        print(ch2)
        if ch2 is None:
            # toAdd = Reviews(data.sid, data.owner, data.author, data.text)
            print("adding review new")
            db.execute(
                text("""
                INSERT INTO reviews (sid, owner, author, text)
                 VALUES (:sid, :owner, :author, :text)
            """),
                {
                    "sid": data.sid,
                    "owner": data.owner,
                    "author": data.author,
                    "text": data.text,
                },
            )
            db.commit()
            return True
        else:
            db.execute(
                text("""
            UPDATE reviews
            SET text = :text
            WHERE owner = :owner
              AND sid = :sid
              AND author = :author
        """),
                {
                    "sid": data.sid,
                    "owner": data.owner,
                    "author": data.author,
                    "text": data.text
                },
            )
            db.commit()
    return False


# TESTED
@api.post("/deleteAReview/{username}")
def deleteReview(
    username: str, data: ReviewAttempt, db: Session = Depends(makeSession)
):

    
   # superch = db.get(StockLists, (data.sid, data.owner))
    #ch1 = db.get(SharedWith, (data.sid, data.owner, data.author))
    superch = db.execute(
        text("""
            SELECT *
            FROM stocklists
            WHERE sid = :sid AND owner = :owner
        """),
        {"sid": data.sid, "owner": data.owner}
    ).mappings().one_or_none()

    ch1 = db.execute(
        text("""
            SELECT *
            FROM sharedwith
            WHERE sid = :sid
              AND owner = :owner
              AND friend = :friend
        """),
        {"sid": data.sid, "owner": data.owner, "friend": data.author}
    ).mappings().one_or_none
    if superch is not None and (
        (ch1 is not None and superch["is_public"] == False) or superch["is_public"] == True):
        #ch2 = db.get(Reviews, (data.owner, data.sid, data.author))
        #if ch2 is not None:
            #db.delete(ch2)
           # db.commit()
            #return True
        result = db.execute(
        text("""
            DELETE FROM reviews
            WHERE owner = :owner
              AND sid = :sid
              AND author = :author
        """),
        {"owner": data.owner, "sid": data.sid, "author": data.author})  
        
        db.commit() 
        return True
    return False


class ReviewResponse(BaseModel):
    author: str
    text: str


# TESTED
@api.get("/getReviewOn/{username}/{id}", response_model=list[ReviewAttempt])
def deleteReview(username: str, id: str, db: Session = Depends(makeSession)):

    s = select(Reviews).where(and_(Reviews.owner == username, Reviews.sid == int(id)))
    ls = db.scalars(s).all()
    newls = [ReviewAttempt.model_validate(item) for item in ls]
    return newls


# TESTED
@api.get("/getMyReviews/{username}", response_model=list[ReviewAttempt])
def myReviews(username: str, db: Session = Depends(makeSession)):
   # s = select(Reviews).where(Reviews.author == username)
    #ls = db.scalars(s).all()
    result = db.execute(
        text("""
            SELECT sid, owner, author, text
            FROM reviews
            WHERE owner = :username
              AND sid = :sid
        """),
        {"username": username, "sid": int(id)}).mappings().all()
    
    newls = [ReviewResponse(author=["author"], text=item["text"]) for item in result]
    return newls


# TESTED
@api.post("/createPortfolio/{username}")
def createPortfolio(username: str, db: Session = Depends(makeSession)):
    #sl = Portfolios(owner=username, cash=0)
    #db.add(sl)
    db.execute(
        text("""
            INSERT INTO portfolios (owner, cash)
            VALUES (:owner, 0)
        """),
        {"owner": username})
    db.commit()
    return True


# TESTED
# STILL NEED MORE CLEANUP, UNFINISHED (resolved)
@api.post("/deletePortfolio/{username}")
def deletePortfolio(username: str, data: StockPort, db: Session = Depends(makeSession)):
    #req = db.get(Portfolios, (data.id, username))
    req = db.execute(
        text("""
            SELECT *
            FROM portfolios
            WHERE pid = :pid AND owner = :owner
        """),
        {"pid": data.id, "owner": username}
    ).mappings().one_or_none()
    if req is not None:
        """
        delStoredIn = delete(StoredInPortfolio).where(and_(StoredInPortfolio.pid == data.id, StoredInPortfolio.owner == username))
        delCacheStock = delete(CachedInWhat).where(and_(CachedInWhat.isfolio == True),CachedInWhat.id == data.id,CachedInWhat.owner == username,)
        delTransact = delete(PortTransaction).where(and_(PortTransaction.pid == data.id, PortTransaction.owner == username))
        db.execute(delCacheStock)
        db.execute(delStoredIn)
        db.execute(delTransact)
        db.commit()
        db.delete(req)
        db.commit() """
        db.execute(
        text("""
            DELETE FROM storedinportofolio
            WHERE pid = :pid AND owner = :owner
        """),
        {"pid": data.id, "owner": username})

        db.execute(
            text("""
                DELETE FROM cachedinwhat
                WHERE isfolio = :isfolio
                AND id = :pid
                AND owner = :owner
            """),
            {"pid": data.id, "owner": username,"isfolio":True})
        db.execute(
            text("""
                DELETE FROM porttransaction
                WHERE pid = :pid AND owner = :owner
            """),
            {"pid": data.id, "owner": username})

        db.execute(
            text("""
                DELETE FROM portfolios
                WHERE pid = :pid AND owner = :owner
            """), {"pid": data.id, "owner": username})

        db.commit()
        return True
    return False


# TESTED
@api.get("/getMyFolio/{username}", response_model=list[StockPort])
def getMyFolio(username: str, db: Session = Depends(makeSession)):

    #s = select(Portfolios).where(and_(Portfolios.owner == username))
    #ls = db.scalars(s).all()
    ls = db.execute(
        text("""
            SELECT pid, owner, cash
            FROM portfolios
            WHERE owner = :username
        """),
        {"username": username}).mappings().all()

    newls = [PortResp(id=item["pid"], username=item["owner"], cash=item["cash"]) for item in ls]
    return newls


@api.get("/getMyFolioCash/{username}/{a}", response_model=float)
def getMyFolioCash(username: str, a: str, db: Session = Depends(makeSession)):
    print("requested cash")
    id = int(a)
    #s = db.get(Portfolios, (id, username))
    s = db.execute(
        text("""
            SELECT *
            FROM portfolios
            WHERE pid = :pid AND owner = :owner
        """),
        {"pid": id, "owner": username}
    ).mappings().one_or_none()
    hello = float(s["cash"])
    return hello


def recordTransaction(username: str, data: PortAddRem, db: Session):
    """chck = db.get(PortTransaction, (username, data.id, data.symbol, data.time, data.ispurchase) )
    if chck is None:
        toAdd = PortTransaction(username,data.id,data.symbol,data.time,data.shares,data.costPStock * data.shares,data.ispurchase,)
        db.add(toAdd)
        db.commit()
    else:
        chck.shares += data.shares
        chck.cost += data.shares * data.costPStock
        db.commit() """
    s = db.execute(
            text("""
                SELECT *
                FROM porttransaction
                WHERE pid = :pid AND owner = :owner AND symbol =:symbol AND time =:time AND ispurchase =:ispurchase
            """),
            {"pid": data.id, "owner": username, "symbol":data.symbol, "time":data.time, "ispurchase":data.ispurchase}).mappings().one_or_none()
    if s is None:
        db.execute(
            text("""
                INSERT INTO porttransaction
                    (owner, pid, symbol, time, shares, cost, ispurchase)
                VALUES
                    (:owner, :pid, :symbol, :time, :shares, :cost, :ispurchase)
            """),
            {
                "owner": username,
                "pid": data.id,
                "symbol": data.symbol,
                "time": data.time,
                "shares": data.shares,
                "cost": data.shares * data.costPStock,
                "ispurchase": data.ispurchase
            }
        )
    else:
        db.execute(
            text("""
            
                UPDATE porttransaction
                SET shares = shares+ :shares, cost=cost + :cost
                WHERE pid = :pid AND owner = :owner AND symbol =:symbol AND time =:time AND ispurchase =:ispurchase
            """),
            {"pid": data.id, "owner": username, "symbol":data.symbol, "time":data.time, "ispurchase":data.ispurchase, "shares":data.shares, "cost":data.shares *data.costPStock})
    db.commit()
    return True


# TESTED
@api.post("/changeShareFolio/{username}")
def changeShareFolio(
    username: str, data: PortAddRem, db: Session = Depends(makeSession)
):
    #req = db.get(Portfolios, (data.id, username))
    req = db.execute(
        text("""
            SELECT *
            FROM portfolios
            WHERE pid = :pid AND owner = :owner
        """),
        {"pid": data.id, "owner": username}
    ).mappings().one_or_none()
    add = 0
    if data.ispurchase == True:
        add = 1
    else:
        data.shares *= -1
    if req is not None:


        #isAlrIn = db.get(StoredInPortfolio, (username, data.id, data.symbol))

        isAlrIn = db.execute(
        text("""
            SELECT *
            FROM storedinportofolio
            WHERE owner = :owner
              AND pid = :pid
              AND symbol = :symbol
        """),
        {"owner": username, "pid": data.id, "symbol": data.symbol}).mappings().one_or_none()
        if isAlrIn is None:
            if add == 1:
                #toAdd = StoredInPortfolio(data.username, data.id, data.symbol, data.shares)
                db.execute(
            text("""
                INSERT INTO storedinportofolio (owner, pid, symbol, shares)
                VALUES (:owner, :pid, :symbol, :shares)
            """),
            {
                "owner": data.username,
                "pid": data.id,
                "symbol": data.symbol,
                "shares": data.shares
            }
        )
                db.commit()
                recordTransaction(username, data, db)
            else:
                return False
        else:
            if add == 1:
                #isAlrIn.shares += data.shares
                db.execute(
            text("""
                UPDATE storedinportofolio
                SET shares = shares + :shares
                WHERE owner = :owner
                  AND pid = :pid
                  AND symbol = :symbol
            """),
            {
                "shares": data.shares,
                "owner": username,
                "pid": data.id,
                "symbol": data.symbol
            })
                db.commit()
            else:
                temp = isAlrIn["shares"] - data.shares
                if temp > 0:
                    #isAlrIn.shares = temp
                    db.execute(
                text("""
                    UPDATE storedinportofolio
                    SET shares = :remaining
                    WHERE owner = :owner
                      AND pid = :pid
                      AND symbol = :symbol
                """),
                {
                    "remaining": temp,
                    "owner": username,
                    "pid": data.id,
                    "symbol": data.symbol
                })
                    db.commit()
                else:
                    #db.delete(isAlrIn)
                    db.execute(
                text("""
                    DELETE FROM storedinportofolio
                    WHERE owner = :owner
                      AND pid = :pid
                      AND symbol = :symbol
                """),
                {"owner": username, "pid": data.id, "symbol": data.symbol})
                    db.commit()
            recordTransaction(username, data, db)
        return True
    return False


# TESTED
@api.get(
    "/getTransactionHistory/{username}/{a}", response_model=list[TransactionResponse]
)
def getTransactionHistory(username: str, a: str, db: Session = Depends(makeSession)):
    print("helo")
    id = int(a)
    #chck = db.get(Portfolios, (id, username))
    chck = db.execute(
        text("""
            SELECT *
            FROM portfolios
            WHERE pid = :pid AND owner = :owner
        """),
        {"pid": id, "owner": username}
    ).mappings().one_or_none
    if chck is not None:
        """s = (
            select(PortTransaction).where(
                and_(PortTransaction.owner == username), PortTransaction.pid == id
            )).order_by(PortTransaction.time.desc())
        ls = db.scalars(s).all()"""
        ls = db.execute(
        text("""
            SELECT symbol, time, shares, cost, ispurchase
            FROM porttransaction
            WHERE owner = :owner AND pid = :pid
            ORDER BY time DESC
        """),
        {"owner": username, "pid": id}
    ).mappings().all()
        newls = [
            TransactionResponse(
                symbol=item.symbol,
                time=item.time,
                shares=item.shares,
                cost=item.cost,
                ispurchase=item.ispurchase,
            )
            for item in ls
        ]
        return newls
    fake: list[TransactionResponse] = []
    return fake


# TESTED
@api.post("/changeCashFolio/{username}")
def changeCashFolio(
    username: str, data: PortfolioMoneyAdd, db: Session = Depends(makeSession)
):
    #chck = db.get(Portfolios, (data.pid, username))
    chck = db.execute(
        text("""
            SELECT *
            FROM portfolios
            WHERE pid = :pid AND owner = :owner
        """),
        {"pid": data.pid, "owner": username}
    ).mappings().one_or_none
    if chck is not None:
        if data.isAdd:
            #chck.cash += data.cash
             db.execute(
            text("""
                UPDATE portfolios
                SET cash = cash + :amount
                WHERE pid = :pid AND owner = :owner
            """),
            {"amount": data.cash, "pid": data.pid, "owner": username}
        )
        else:
            #chck.cash -= data.cash
             db.execute(
            text("""
                UPDATE portfolios
                SET cash = cash - :amount
                WHERE pid = :pid AND owner = :owner
            """),
            {"amount": data.cash, "pid": data.pid, "owner": username}
        )
        db.commit()
        return True
    else:
        return False


# TESTED
@api.post("/addNewStockHistory")
def addNewStockHistory(data: StockHistoryScheme, db: Session = Depends(makeSession)):
    #over = db.get(StockHistory, (data.symbol, data.time))
    #toAdd = StockHistory(data.symbol, data.time, data.open, data.high, data.low, data.close, data.volume)
    over = db.execute(
            text("""
                SELECT *
                FROM stockhistory
                WHERE symbol = :symbol AND time = :time
            """),
            {"symbol": data.symbol, "time": data.time}
        ).mappings().one_or_none
    print("hello")
    if over is not None:
        #db.delete(over)
        db.execute(
        text("""
            DELETE FROM stockhistory
            WHERE symbol = :symbol AND time = :time
                        """),
                {"symbol": data.symbol, "time": data.time}
    )
        db.commit()
    #db.add(toAdd)
    db.execute(text("""
            INSERT INTO stockhistory
                (symbol, time, open, high, low, close, volume)
            VALUES
                (:symbol, :time, :open, :high, :low, :close, :volume)
        """),
        {
            "symbol": data.symbol,
            "time": data.time,
            "open": data.open,
            "high": data.high,
            "low": data.low,
            "close": data.close,
            "volume": data.volume
        })
    db.commit()
   
    #stockDirty = db.get(Stock, (data.symbol))
    #stockDirty.dirty = True
    db.execute(
        text("""
            UPDATE stock
            SET dirty = TRUE
            WHERE symbol = :symbol
        """),
        {"symbol": data.symbol}
    )
    #covDirtyDel = delete(CachedInWhat).where(or_(CachedInWhat.symbol1 == data.symbol, CachedInWhat.symbol2 == data.symbol))
    db.execute(
        text("""
            DELETE FROM cachedinwhat
            WHERE symbol1 = :symbol OR symbol2 = :symbol
        """),
        {"symbol": data.symbol}
    )
    db.commit()
    compileStock(db=db)
    return True


# TESTED
@api.get("/getStockHistory/{sym}", response_model=list[StockHistoryScheme])
def addNewStockHistory(sym: str, db: Session = Depends(makeSession)):
    """history = union(
        select(
            StockHistory.symbol,
            StockHistory.time,
            StockHistory.open,
            StockHistory.high,
            StockHistory.low,
            StockHistory.close,
            StockHistory.volume,
        ).where(StockHistory.symbol == sym),
        select(
            StockReadOnlyHistory.symbol,
            StockReadOnlyHistory.time,
            StockReadOnlyHistory.open,
            StockReadOnlyHistory.high,
            StockReadOnlyHistory.low,
            StockReadOnlyHistory.close,
            StockReadOnlyHistory.volume,
        ).where(StockReadOnlyHistory.symbol == sym),
    )

    ordered = history.order_by(desc(history.c.time))
    ls = db.execute(ordered).all()"""
    ls = db.execute(
        text("""
            SELECT symbol, time, open, high, low, close, volume
            FROM stockhistory
            WHERE symbol = :symbol

            UNION

            SELECT symbol, time, open, high, low, close, volume
            FROM stockreadonlyhistory
            WHERE symbol = :symbol

            ORDER BY time DESC
        """),
        {"symbol": sym}
    ).mappings().all()
    newls = [
        StockHistoryScheme(
            symbol=item["symbol"],
            time=item["time"],
            open=item["open"],
            high=item["high"],
            low=item["low"],
            close=item["close"],
            volume=item["volume"],
        )
        for item in ls
    ]
    return newls


@api.get("/individualStock", response_model=list[SingleStock])
def individualStock(db: Session = Depends(makeSession)):
    #s = select(Stock)
    #ls = db.scalars(s).all()
    ls = db.execute(
        text("SELECT symbol FROM stock")).mappings().all()
    newls = [SingleStock(stock=item["symbol"]) for item in ls]
    return newls


# unfinshed, still need beta + variance
# Tested
@api.post("/compileStock")
def compileStock(db: Session = Depends(makeSession)):
    #s = select(StockHistory.symbol).distinct()

    #ls = db.scalars(s).all()
    a = datetime.strptime("2005-12-04", "%Y-%m-%d").date()
    print(a)
    ls = db.execute(
        text("""
            SELECT DISTINCT symbol
            FROM stockhistory
        """)
    ).mappings().all()
    for item in ls:
        #ch = db.get(Stock, item)
        ch = db.execute(
            text("""
                SELECT *
                FROM stock
                WHERE symbol = :symbol
            """),
            {"symbol": item["symbol"]}
        ).mappings().one_or_none()
        if ch is None:
            #toAdd = Stock(item, 0, 0, True, a, a)
            #db.add(toAdd)
            db.execute(
                text("""
                    INSERT INTO stock
                        (symbol, dirty, variance, beta, starttimecache, endtimecache)
                    VALUES
                        (:symbol, 0, 0, TRUE, :start_date, :end_date)
                """),
                {
                    "symbol": item["symbol"],
                    "start_date": a,
                    "end_date": a
                }
            )
            db.commit()


"""
def getVariationAndBeta(data: StockStatRequest, db: Session = Depends(makeSession)):
    unq = union_all(
        select(StockHistory),
        select(StockReadOnlyHistory),
    ).subquery()
    alias = aliased(StockHistory, unq)

    s = select(func.var_samp(alias.time, alias.close)).where(
        and_(
            StockHistory.time.between(data.startDate, data.endDate),
            StockHistory.symbol == data.symbol,
        )
    )
    variance = (db.scalar(s))[1]

    mVariance = getMarketVariance(data, db)

    mgropu = select(alias.time, func.avg(alias.close).label("close")).group_by(
        alias.time
    )
    cs = select(func.covar_samp(s.close, mgropu.close, type_=Float))
    covar = db.scalar(cs)
    beta = covar / mVariance

    ret = VarianceBetaResponse(variance, beta)
    return ret


def getMarketVariance(data: StockStatRequest, db: Session):
    unq = union_all(
        select(StockHistory),
        select(StockReadOnlyHistory),
    ).subquery()
    alias = aliased(StockHistory, unq)
    s = select(func.var_samp(alias.close)).where(
        and_(StockHistory.time.between(data.startDate, data.endDate))
    )
    var = db.scalar(s)
    return var
"""


# must disclose that I had LLM assist in debugging and learning about lag
@api.post("/variationAndBeta", response_model=VarianceBetaResponse)
def getVariationAndBeta(data: StockStatRequest, db: Session = Depends(makeSession)):
    #cacheTry = db.get(Stock, data.symbol)
    cacheTry = db.execute(
        text("""
            SELECT *
            FROM stock
            WHERE symbol = :symbol
        """),
        {"symbol": data.symbol}
    ).mappings().one_or_none()
    if ( cacheTry is not None and
        cacheTry["dirty"] == False
        and cacheTry["starttimecache"] == data.startDate
        and cacheTry["endtimecache"] == data.endDate
    ):
        cacheRet = VarianceBetaResponse(variance=cacheTry.variance, beta=cacheTry.beta)
        print("cache hit, heheehaw")
        return cacheRet
    """
    history = union(
        select(StockHistory.symbol, StockHistory.time, StockHistory.close),
        select(
            StockReadOnlyHistory.symbol,
            StockReadOnlyHistory.time,
            StockReadOnlyHistory.close,
        ),).subquery()

    previous_close = func.lag(history.c.close).over(
        partition_by=history.c.symbol, order_by=history.c.time
    )
    # order by time cuz want yesterdays value copmared
    # partition by symbol cuz don't want to get another stocks highest time when getting first time of a stock
    returns = select(
        history.c.symbol,
        history.c.time,
        ((history.c.close / previous_close) - 1).label("stock_return"),
    ).subquery()

    # average market value per day
    market_returns = (
        select(returns.c.time, func.avg(returns.c.stock_return).label("market_return"))
        .where(
            returns.c.time.between(data.startDate, data.endDate),
            returns.c.stock_return.is_not(None),
        )
        .group_by(returns.c.time)
        .subquery()
    )

    stock_returns = (
        select(returns.c.time, returns.c.stock_return)
        .where(
            returns.c.symbol == data.symbol,
            returns.c.time.between(data.startDate, data.endDate),
            returns.c.stock_return.is_not(None),
        )
        .subquery()
    )

    paired = (
        select(stock_returns.c.stock_return, market_returns.c.market_return)
        .join(market_returns, stock_returns.c.time == market_returns.c.time)
        .subquery()
    )

    stats = select(
        func.var_samp(paired.c.stock_return),
        func.var_samp(paired.c.market_return),
        func.covar_samp(paired.c.stock_return, paired.c.market_return),
    ) """
    stats = db.execute(
        text("""
            WITH history AS (
                SELECT symbol, time, close
                FROM stockhistory

                UNION

                SELECT symbol, time, close
                FROM stockreadonlyhistory
            ),
            returns AS (
                SELECT
                    symbol,
                    time,
                    (close / LAG(close) OVER (
                        PARTITION BY symbol
                        ORDER BY time
                    )) - 1 AS stock_return
                FROM history
            ),
            market_returns AS (
                SELECT
                    time,
                    AVG(stock_return) AS market_return
                FROM returns
                WHERE time BETWEEN :start_date AND :end_date
                  AND stock_return IS NOT NULL
                GROUP BY time
            ),
            stock_returns AS (
                SELECT time, stock_return
                FROM returns
                WHERE symbol = :symbol
                  AND time BETWEEN :start_date AND :end_date
                  AND stock_return IS NOT NULL
            ),
            paired AS (
                SELECT
                    stock_returns.stock_return,
                    market_returns.market_return
                FROM stock_returns
                JOIN market_returns
                  ON stock_returns.time = market_returns.time
            )
            SELECT
                VAR_SAMP(stock_return) AS stock_variance,
                VAR_SAMP(market_return) AS market_variance,
                COVAR_SAMP(stock_return, market_return) AS covariance
            FROM paired
        """),
        {
            "symbol": data.symbol,
            "start_date": data.startDate,
            "end_date": data.endDate
        }
    ).mappings().one()

    #stock_variance, market_variance, covariance = db.execute(stats).one()
    stock_variance = stats["stock_variance"]
    market_variance = stats["market_variance"]
    covariance = stats["covariance"]
    if market_variance is None or market_variance ==0:
        beta = 0
    else:
        beta = covariance / market_variance
    if stock_variance is None:
        stock_variance = 0
    #cacheTry.dirty = False cacheTry.variance = stock_variance cacheTry.beta = beta cacheTry.starttimecache = data.startDate cacheTry.endtimecache = data.endDate
    db.execute(
        text("""
            UPDATE stock
            SET dirty = FALSE,
                variance = :variance,
                beta = :beta,
                starttimecache = :start_date,
                endtimecache = :end_date
            WHERE symbol = :symbol
        """),
        {
            "variance": stock_variance,
            "beta": beta,
            "start_date": data.startDate,
            "end_date": data.endDate,
            "symbol": data.symbol
        }
    )
    db.commit()
    return VarianceBetaResponse(variance=stock_variance, beta=beta)


# TESTED
@api.post("/matrix/{username}", response_model=list[CovarianceResponse])
def getCovMatrix(username: str, data: CovRquest, db: Session = Depends(makeSession)):
    result: list[CovarianceResponse] = []
    print("matrix attempt")
    if data.isPort:
        """uniqStock = (
            select(StoredInPortfolio.symbol)
            .distinct()
            .where(
                and_(
                    StoredInPortfolio.owner == username,
                    StoredInPortfolio.pid == data.id,
                )
            )
        )"""
        ls = db.execute(
            text("""
                SELECT DISTINCT symbol
                FROM storedinportofolio
                WHERE owner = :owner AND pid = :id
            """),
            {"owner": username, "id": data.id}
        ).scalars().all()
    else:
        """uniqStock = (
            select(StoredInStocklist.symbol)
            .distinct()
            .where(
                and_(
                    StoredInStocklist.owner == username,
                    StoredInStocklist.sid == data.id,
                )
            )
        )"""
        ls = db.execute(
                text("""
                    SELECT DISTINCT symbol
                    FROM storedinstocklist
                    WHERE owner = :owner AND sid = :id
                """),
                {"owner": username, "id": data.id}
            ).mappings().all()

    #ls = db.scalars(uniqStock).all()
    """
    history = union(
        select(StockHistory.symbol, StockHistory.time, StockHistory.close),
        select(
            StockReadOnlyHistory.symbol,
            StockReadOnlyHistory.time,
            StockReadOnlyHistory.close,
        ),
    ).subquery()

    previous_close = func.lag(history.c.close).over(
        partition_by=history.c.symbol, order_by=history.c.time
    )

    returns = select(
        history.c.symbol,
        history.c.time,
        ((history.c.close / previous_close) - 1).label("stock_return"),
    ).subquery()

    for item in ls:
        cacheTry = db.get(
            CachedInWhat, (data.id, data.isPort, username, data.symbol, item)
        )
        if (
            cacheTry is not None
            and cacheTry.dirty == False
            and cacheTry.starttimecache == data.startDate
            and cacheTry.endtimecache == data.endDate
        ):
            toAdd = CovarianceResponse(
                cov=cacheTry.covariance,
                symbol1=cacheTry.symbol1,
                symbol2=cacheTry.symbol2,
            )
            result.append(toAdd)
            print("we got a cache hit")
            continue
        # sym1
        stock_returns1 = (
            select(returns.c.time, returns.c.stock_return)
            .where(
                returns.c.symbol == data.symbol,
                returns.c.time.between(data.startDate, data.endDate),
                returns.c.stock_return.is_not(None),
            )
            .subquery()
        )
        # symb2
        stock_returns2 = (
            select(returns.c.time, returns.c.stock_return)
            .where(
                returns.c.symbol == item,
                returns.c.time.between(data.startDate, data.endDate),
                returns.c.stock_return.is_not(None),
            )
            .subquery()
        )

        paired = (
            select(
                stock_returns1.c.stock_return.label("ret1"),
                stock_returns2.c.stock_return.label("ret2"),
            )
            .join(stock_returns1, stock_returns2.c.time == stock_returns1.c.time)
            .subquery()
        )

        stats = select(
            func.covar_samp(paired.c.ret1, paired.c.ret2),
        )

        covariance = db.execute(stats).scalar_one()
        save = covariance
        if covariance is None:
            #  print (f"covariance is   {covariance}")
            covariance = 0
        #  print("invalid date so we set to 0")

        if cacheTry is not None:
            cacheTry.dirty = False
            cacheTry.starttimecache = data.startDate
            cacheTry.endtimecache = data.endDate
            cacheTry.covariance = covariance
        else:

            toCache = CachedInWhat(
                id=data.id,
                isfolio=data.isPort,
                owner=username,
                symbol1=data.symbol,
                symbol2=item,
                starttimecache=data.startDate,
                endtimecache=data.endDate,
                dirty=False,
                covariance=covariance,
            )
            db.add(toCache)
            db.commit()
        appa = CovarianceResponse(symbol1=data.symbol, symbol2=item, cov=covariance)
        result.append(appa)"""
    for symbol2 in ls:
        cache = db.execute(
            text("""
                SELECT covariance, symbol1, symbol2, dirty,
                       starttimecache, endtimecache
                FROM cachedinwhat
                WHERE id = :id
                  AND isfolio = :isfolio
                  AND owner = :owner
                  AND symbol1 = :symbol1
                  AND symbol2 = :symbol2
            """),
            {
                "id": data.id,
                "isfolio": data.isPort,
                "owner": username,
                "symbol1": data.symbol,
                "symbol2": symbol2
            }
        ).mappings().one_or_none()

        if (
            cache is not None
            and cache["dirty"] is False
            and cache["starttimecache"] == data.startDate
            and cache["endtimecache"] == data.endDate
        ):
            result.append(
                CovarianceResponse(
                    cov=cache["covariance"],
                    symbol1=cache["symbol1"],
                    symbol2=cache["symbol2"]
                )
            )
            continue

        stats = db.execute(
            text("""
                WITH history AS (
                    SELECT symbol, time, close
                    FROM stockhistory

                    UNION

                    SELECT symbol, time, close
                    FROM stockreadonlyhistory
                ),
                returns AS (
                    SELECT
                        symbol,
                        time,
                        (close / LAG(close) OVER (
                            PARTITION BY symbol
                            ORDER BY time
                        )) - 1 AS stock_return
                    FROM history
                ),
                stock_returns1 AS (
                    SELECT time, stock_return
                    FROM returns
                    WHERE symbol = :symbol1
                      AND time BETWEEN :start_date AND :end_date
                      AND stock_return IS NOT NULL
                ),
                stock_returns2 AS (
                    SELECT time, stock_return
                    FROM returns
                    WHERE symbol = :symbol2
                      AND time BETWEEN :start_date AND :end_date
                      AND stock_return IS NOT NULL
                ),
                paired AS (
                    SELECT
                        stock_returns1.stock_return AS ret1,
                        stock_returns2.stock_return AS ret2
                    FROM stock_returns1
                    JOIN stock_returns2
                      ON stock_returns1.time = stock_returns2.time
                )
                SELECT COVAR_SAMP(ret1, ret2) AS covariance
                FROM paired
            """),
            {
                "symbol1": data.symbol,
                "symbol2": symbol2,
                "start_date": data.startDate,
                "end_date": data.endDate
            }
        ).scalar_one_or_none()

        covariance = stats if stats is not None else 0

        if cache is not None:
            db.execute(
                text("""
                    UPDATE cachedinwhat
                    SET dirty = FALSE,
                        starttimecache = :start_date,
                        endtimecache = :end_date,
                        covariance = :covariance
                    WHERE id = :id
                      AND isfolio = :isfolio
                      AND owner = :owner
                      AND symbol1 = :symbol1
                      AND symbol2 = :symbol2
                """),
                {
                    "start_date": data.startDate,
                    "end_date": data.endDate,
                    "covariance": covariance,
                    "id": data.id,
                    "isfolio": data.isPort,
                    "owner": username,
                    "symbol1": data.symbol,
                    "symbol2": symbol2
                }
            )
        else:
            db.execute(
                text("""
                    INSERT INTO cachedinwhat
                        (id, isfolio, owner, symbol1, symbol2,
                         starttimecache, endtimecache, dirty, covariance)
                    VALUES
                        (:id, :isfolio, :owner, :symbol1, :symbol2,
                         :start_date, :end_date, FALSE, :covariance)
                """),
                {
                    "id": data.id,
                    "isfolio": data.isPort,
                    "owner": username,
                    "symbol1": data.symbol,
                    "symbol2": symbol2,
                    "start_date": data.startDate,
                    "end_date": data.endDate,
                    "covariance": covariance
                }
            )

        db.commit()

        result.append(
            CovarianceResponse(
                symbol1=data.symbol,
                symbol2=symbol2,
                cov=covariance
            )
        )
    return result


@api.post("/predict")
def predictFutureStock(data: StockPredictRequest, db: Session = Depends(makeSession)):
    historicClosingPrices = db.execute(
        text("""
            SELECT close
            FROM (
                SELECT close, time
                FROM stockhistory
                WHERE symbol = :symbol

                UNION

                SELECT close, time
                FROM stockreadonlyhistory
                WHERE symbol = :symbol
            ) AS history
            ORDER BY time ASC
        """),
        {"symbol": data.symbol}
    ).scalars().all()

    

    xAxis = np.array(range(1, len(historicClosingPrices) + 1)).reshape(-1, 1)
    yAxis = np.array(historicClosingPrices)

    model = LinearRegression()
    model.fit(xAxis, yAxis)

    xAxisFuture = np.array(
        range(
            len(historicClosingPrices) + 1, len(historicClosingPrices) + 1 + data.range
        )
    ).reshape(-1, 1)
    predictions = model.predict(xAxisFuture)

    plt.plot(xAxis.flatten(), yAxis, color="blue", label="Historical Prices")

    plt.plot(
        xAxisFuture.flatten(), predictions, color="green", label="Predicted Prices"
    )

    plt.xlabel("Day")
    plt.ylabel("Closing Price")
    plt.legend()
    plt.grid(True)

    img = BytesIO()
    plt.savefig(img, format="png", bbox_inches="tight")
    img.seek(0)
    plt.close()

    return Response(content=img.getvalue(), media_type="image/png")
