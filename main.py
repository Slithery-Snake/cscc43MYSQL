from database import *
from datetime import datetime

from fastapi import FastAPI, Body, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, AliasChoices, Field

api = FastAPI()

"""
Starts of API schema definitions

These are the API schema, they describe data sent and received from the frontend to the backend and vice versa

example you will a list of friends in the form of ORM, you convert them to Pydantic classes, which will automatically convert to JSON when sent to frontend

schemes can be used for multiple functions e.g. "FriendData" can be used to send a list a friends or a list of friend requests back to the frontend



"""
#uvicorn main:api --reload --host 127.0.0.1 --port 8000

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


class StockPort(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(validation_alias=AliasChoices("pid", "sid"))
    username: str


class StockAddRem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str = Field(validation_alias=AliasChoices("pid", "sid"))
    username: str
    symbol: str
    shares: int


class PortAddRem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(validation_alias=AliasChoices("pid", "sid"))
    username: str
    symbol: str
    shares: int
    costPStock: float
    ispurchase: bool
    time: date


class StockListShare(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(validation_alias=AliasChoices("pid", "sid"))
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
    model_config = ConfigDict(from_attributes=True)
    symbol: str
    time: date
    open: float
    high: float
    low: float
    close: float
    volume: int


class StockStatRequest(BaseModel):
    symbol: str
    time: date
    startDate: date
    endDate: date

class CovRquest(BaseModel):
    isPort:bool
    id:int
    symbol: str
    time: date
    startDate: date
    endDate: date


class VarianceBetaResponse(BaseModel):
    variance: float
    beta: float
class CovarianceResponse(BaseModel):
    symbol1:str
    symbol2:str

    cov:float

"""
End of API schema definitions
"""
api.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


#TESTED
@api.get("/test")
def testy():
    return True
# THE BELOW FUNCTION USES THE ORM (to database operations with pure python) You can use pure sql as well.


#TESTED
# when you need to distinguish users, do the below. in real life this is stupid but we dont care
# basically, a user's browsier will identify themselves though just sending its username, we capture that variable through {username}
# this is a bad design cuz a bad actor can just fake being another user by changing the username in the url, but i don't think this matters since this is a database course not a cybersecurity course
@api.get("/getFriends/{username}", response_model=list[FriendData]
)  # response model just says how will the data look when returned to the frontend
def getFriends(username: str, db: Session = Depends(makeSession)):
    # most if not all functions should include the above variable which is db: Session=Depends(makeSession)
    # what this does is assign db a session by calling makeSession(). a session lets you do actual operations on the database SEE BELOW

    # this is an instruction to select all rows where the user is a sender/recipient for a friend request and the request is accepted i.e. status = 1
    # it also only selects the username and recipient columns
    #
    s = (
        select(Friends)
        .where(
            ((Friends.sender == username) | (Friends.recipient == username))
            & (Friends.status == 1)
        )
        .options(load_only(Friends.sender, Friends.recipient))
    )

    # scalars just executes the selection defined above unpacks the result into a list of "Friends" objects defined in database.py
    # all gets all rows that the selection calcualted as opposed to .one() which just returns the first row
    # note that the "Friends" objects containts all data about the friends table:username, recipient, status
    # but we only selected username/recipient in the above
    # according to my good friend google, its just uninitiliazed, but if you try to access it, the library will make a call to get the actual value from the database

    # so now we just have a list of "Friends" objects, which we can use to display a list of friends
    ls = db.scalars(s).all()

    # convert to pydantic objects
    newls = [
        FriendData.model_validate(friend) for friend in ls
    ]  # for every ORM object in ls, convert it to a Pydantic obj (my pydnatic class exludes status about friends)
    # need to convert to pydantic cuz pydantic is converted to JSON when i return the list to the frontend (see response_model above)

    return newls  # return the value yipee. looks complicated at frist but really nothing crazy

#TESTED
@api.post("/sendFriendRequest/{username}")
def addFriend(
    username: str, friend: SingleUser, db: Session = Depends(makeSession)
):  # username is grabbed from the url, the friend variable is automatically grabbed from the POST request
    # then converted to a list of "SingleUser objects"
    # as a reminder data can be sent to a server via the url and via the POST body. POST used for more than just a piece of data, like lists

    # check if already an existing friend request before adding a friend request
    
    s = (
        select(Friends)
        .where(
            (Friends.sender == username) & (Friends.recipient == friend.username)
            | (Friends.sender == friend.username) & (Friends.recipient == username)
        )
        .options(load_only(Friends.sender, Friends.recipient))
    )

    ls = db.scalars(s).all()
    print("len is %")
    try:
        if len(ls) == 0:
            # inserting objects is just creating the ORM object then adding it to the database ohyea

            a = Friends(username, friend.username, 0)
            db.add(a)
            db.commit()
    except IntegrityError as e:
        db.rollback()
        print("non existing user")
        return True  # post requests can also return data just like get requets. here i just return based on success of sending a friend requet
    else:
        return False
    # already sent a request or invalid user or already friends!

#TESTED
@api.post("/acceptFriendRequest/{username}")
def acceptFriend(
    username: str, recipient: SingleUser, db: Session = Depends(makeSession)
):

    req = db.get(Friends, (recipient.username, username))

    if req is not None:
        if req.status == 0:
            req.status = 1
            db.commit()
            return True
        else:
            print("already friends")
    else:
        print("no such incoming request")
    return False

#tested

@api.post("/denyFriendRequest/{username}")
def denyFriend(
    username: str, recipient: SingleUser, db: Session = Depends(makeSession)
):

    req = db.get(Friends, (recipient.username, username))

    if req is not None:
        
        if req.status == 0:
            db.delete(req)
            db.commit()
            return True
        print("already friends or no rquest")
    return False

#TESTED
@api.get("/getIncomingRequests/{username}", response_model=list[FriendData])
def getIncomingFriendRequests(username: str, db: Session = Depends(makeSession)):

    s = (
        select(Friends)
        .where((Friends.recipient == username) & (Friends.status == 0))
        .options(load_only(Friends.sender, Friends.recipient))
    )

    ls = db.scalars(s).all()

    newls = [FriendData.model_validate(item) for item in ls]
    return newls

#TESTED sorta
# UNFINSIHED, more cleanup for later (maybe resolved)
@api.post("/removeFriend/{username}")
def removeFriend(
    username: str, recipient: SingleUser, db: Session = Depends(makeSession)
):
    req = db.get(Friends, (recipient.username, username))
    if req is None:
        req = db.get(Friends, (username, recipient.username))
    ### delete shared with and reviews
    if req is not None:
        if req.status == 1:
            db.delete(req)
            db.commit()
        delShared = delete(SharedWith).where( or_ (and_(SharedWith.owner==username, SharedWith.friend == recipient.username),and_(SharedWith.friend==username, SharedWith.owner == recipient.username) ))
        delReview = delete(Reviews).where( or_ (and_(Reviews.owner==username, Reviews.author == recipient.username),and_(Reviews.author==username, Reviews.owner == recipient.username) ))
        db.execute(delShared)
        db.execute(delReview)
        db.commit()
        return True
    print("no friend connection found")
    return False


@api.post("/createUser") #TESTED
def createUser(data: LoginSend, db: Session = Depends(makeSession)):
    req = db.get(Users, (data.username))
    if req is None:
        u = Users(data.username, data.password)
        db.add(u)
        db.commit()
        return True
    return False

# TESTED
@api.post("/validateUser")
def validateUser(data: LoginSend, db: Session = Depends(makeSession)):
    req = db.get(Users, (data.username))
    if req is not None and req.password == data.password:
        return True
    return False

#TESTED
@api.post("/createStocklist/{username}")
def createStockList(username: str, db: Session = Depends(makeSession)):
    sl = StockLists(owner=username, is_public=True)
    db.add(sl)
    db.commit()
    return True
#TESTED
@api.post("/createStockListPriv/{username}")
def createStockList(username: str, db: Session = Depends(makeSession)):
    sl = StockLists(owner=username, is_public=False)
    db.add(sl)
    db.commit()
    return True
#TESTED sorta
# STILL NEED MORE CLEANUP, UNFINISHED (resovled)
@api.post("/deleteStockList/{username}")
def deleteStocklist(username: str, data: StockPort, db: Session = Depends(makeSession)):
    #delete reviews, shared with, and stored in
    req = db.get(StockLists, (data.id, username))
    if req is not None:
        db.delete(req)
        db.commit()
        delShared = delete(SharedWith).where( and_(SharedWith.owner ==username, SharedWith.sid == data.id ))
        delReview = delete(Reviews).where(and_(Reviews.owner == username, Reviews.sid == data.id))
        delStoredIn = delete(StoredInStocklist).where(and_(StoredInStocklist.sid == data.id, StoredInStocklist.owner == username ))
        delCacheStock = delete(CachedInWhat).where(and_(CachedInWhat.isfolio == False),CachedInWhat.id == data.id,CachedInWhat.owner == username )
        db.execute(delCacheStock)
        db.execute(delShared)
        db.execute(delReview)
        db.execute(delStoredIn)
        db.commit()
        return True
    return False

#Tested
@api.post("/changeShareStockList/{username}/{a}")
def changeShareStocklist(
    username: str, a: str, data: StockAddRem, db: Session = Depends(makeSession)
):
    req = db.get(StockLists, (data.id,username))
    print(username)
    print(a)
    print("asdfa")
    add = int(a)
    if req is not None:
        isAlrIn = db.get(StoredInStocklist, (data.id, username, data.symbol,))
        if isAlrIn is None:
            if add == 1:
                toAdd = StoredInStocklist(
                    data.id, data.username, data.symbol, data.shares
                )
                db.add(toAdd)
                db.commit()
            else:
                return False
        else:
            if add == 1:
                isAlrIn.shares += data.shares
                db.commit()
            else:
                temp = isAlrIn.shares - data.shares
                if temp > 0:
                    isAlrIn.shares = temp
                    db.commit()
                else:
                    db.delete(isAlrIn)
                    db.commit()
        return True
    return False


def checkIsFriend(person: str, otherPerson: str, db: Session):
    s = select(Friends).where(
        (
            (Friends.sender == person) & (Friends.recipient == otherPerson)
            | (Friends.sender == otherPerson) & (Friends.recipient == person)
        )
        & (Friends.status == 1)
    )
    ls = db.scalars(s).all()
    return len(ls) > 0


@api.post("/shareStockList/{username}")
def shareStockList(
    username: str, data: StockListShare, db: Session = Depends(makeSession)
):
    isFr = checkIsFriend(username, data.recipient)
    # verify friend
    req = db.get(SharedWith, (data.id, username, data.recipient))
    if req is None & isFr:
        sh = SharedWith(data.id, username, data.recipient)
        db.add(sh)
        db.commit()
        return True
    return False


@api.get("/getSharedStockLists/{username}", response_model=list[StockPort])
def getSharedStockLists(username: str, db: Session = Depends(makeSession)):

    sharedMe = select(SharedWith).where(SharedWith.friend == username)
    s = select(StockLists).join(
        sharedMe,
        and_(StockLists.owner == sharedMe.owner, StockLists.sid == sharedMe.sid),
    )
    ls = db.scalars(s).all()

    newls = [StockPort.model_validate(item) for item in ls]
    return newls


@api.get("/getPublicStockLists/{username}", response_model=list[StockPort])
def getPublicStockLists(username: str, db: Session = Depends(makeSession)):

    s = select(StockLists).where(
        and_(StockLists.is_public == True, StockLists.owner != username)
    )
    ls = db.scalars(s).all()

    newls = [StockPort.model_validate(item) for item in ls]
    return


@api.post("/leaveAReview/{username}")
def leaveReview(username: str, data: ReviewAttempt, db: Session = Depends(makeSession)):

    ch1 = db.get(SharedWith(data.sid, data.owner, data.author))
    if ch1 is not None:
        toAdd = Reviews(data.owner, data.sid, data.author, data.text)
        db.add(toAdd)
        db.commit()


@api.post("/deleteAReview/{username}")
def deleteReview(
    username: str, data: ReviewAttempt, db: Session = Depends(makeSession)
):

    ch1 = db.get(SharedWith(data.sid, data.owner, data.author))
    if ch1 is not None:
        toDel = db.get(Reviews, (data.owner, data.sid, data.author, data.text))
        db.delete(toDel)
        db.commit()


@api.get("/getMyReviews/{username}", response_model=list[ReviewAttempt])
def myReviews(username: str, db: Session = Depends(makeSession)):

    s = select(Reviews).where(Reviews.author == username)
    ls = db.scalars(s).all()
    newls = [ReviewAttempt.model_validate(item) for item in ls]
    return


@api.post("/createPortfolio/{username}")
def createPortfolio(
    username: str, isPublic: bool = Body(embed=True), db: Session = Depends(makeSession)
):
    sl = Portfolios(owner=username, cash=0)
    db.add(sl)
    db.commit(sl)


# STILL NEED MORE CLEANUP, UNFINISHED (resolved)
@api.post("/deltePortfolio/{username}")
def deletePortfolio(username: str, id: int, db: Session = Depends(makeSession)):

    req = db.get(Portfolios, (username, id))

    if req is not None:
        db.delete(req)
        db.commit()
        delStoredIn = delete(StoredInPortfolio).where(and_(StoredInPortfolio.sid == id, StoredInPortfolio.owner == username ))
        delCacheStock = delete(CachedInWhat).where(and_(CachedInWhat.isfolio == True),CachedInWhat.id == id,CachedInWhat.owner == username )
        db.execute(delCacheStock)
        db.execute(delStoredIn)
        db.commit()

        return True
    return False


def recordTransaction(username: str, data: PortAddRem, db: Session):
    chck = db.get(PortTransaction, (username, data.id, data.symbol, data.time))
    if chck is None:
        toAdd = PortTransaction(
            username,
            data.id,
            data.symbol,
            data.time,
            data.shares,
            data.shares,
            data.costPStock,
            data.ispurchase,
        )
        db.add(toAdd)
        db.commit()


@api.post("/changeShareFolio/{username}")
def changeShareFolio(
    username: str, data: PortAddRem, db: Session = Depends(makeSession)
):
    req = db.get(Portfolios, (username, data.id))
    add = 0
    if data.ispurchase == True:
        add = 1
    if req is not None:
        isAlrIn = db.get(StoredInPortfolio, (data.id, data.symbol, username))
        if isAlrIn is None:
            if add == 1:
                toAdd = StoredInPortfolio(
                    data.id, data.username, data.symbol, data.shares
                )
                db.add(toAdd)
                db.commit()
                recordTransaction(username, data, db)
            else:
                return False
        else:
            if add == 1:
                isAlrIn.shares += data.shares
                db.commit()
            else:
                temp = isAlrIn.shares - data.shares
                if temp > 0:
                    isAlrIn.shares = temp
                    db.commit()
                else:
                    db.delete(isAlrIn)
                    db.commit()
            recordTransaction(username, data, db)
        return True
    return False


@api.post("/changeCashFolio/{username}")
def changeCashFolio(
    username: str, data: PortfolioMoneyAdd, db: Session = Depends(makeSession)
):
    chck = db.get(Portfolios, (db.pid, username))
    if chck is not None:
        chck.cash += data.cash


@api.post("/addNewStockHistory")
def addNewStockHistory(data: StockHistoryScheme, db: Session = Depends(makeSession)):
    over = db.get(StockHistory, (data.symbol, data.time))
    toAdd = StockHistory(
        data.symbol, data.time, data.open, data.high, data.low, data.close, data.volume
    )
    if over is not None:
        db.delete(over)
    db.add(toAdd)
    stockDirty = db.get(Stock,(data.symbol))
    stockDirty.dirty = True
    covDirtyDel = delete(CachedInWhat).where(or_(CachedInWhat.symbol1 == data.symbol, CachedInWhat.symbol2 == data.symbol ))
    db.execute(covDirtyDel)
    db.commit()

#
# unfinshed, still need beta + variance
#Tested
@api.post("/compileStock")
def compileStock(db: Session = Depends(makeSession)):
    s = select(StockHistory.symbol).distinct()
    
    ls = db.scalars(s).all()
    a = datetime.strptime("2013-02-08", "%Y-%m-%d").date()
    print(a)
    for item in ls:
        ch = db.get(Stock, item)
        
        if ch is None:
            toAdd = Stock(item, 0,0, True, a,a)
            db.add(toAdd)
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
    cacheTry = db.get(Stock,data.symbol )
    if cacheTry.dirty == False and cacheTry.startTimeCache == data.startDate and cacheTry.endTimeCache == data.endDate:
        cacheRet = VarianceBetaResponse(cacheTry.variance,cacheTry.beta)
        return cacheRet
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
    )

    stock_variance, market_variance, covariance = db.execute(stats).one()

    beta = covariance / market_variance
    cacheTry.dirty = False
    cacheTry.variance = stock_variance
    cacheTry.beta = beta
    db.commit()
    return VarianceBetaResponse(stock_variance, beta)
@api.post("/matrix/{username}", response_model=list[CovarianceResponse])
def getCovMatrix(username:str, data: CovRquest, db: Session = Depends(makeSession)):
    result : list[CovarianceResponse] = []
    if data.isPort:
        uniqStock = select(StoredInPortfolio.symbol).distinct().where(and_(StoredInPortfolio.owner ==username,StoredInPortfolio.pid == data.id))
    else: 
        uniqStock = select(StoredInStocklist.symbol).distinct().where(and_(StoredInStocklist.owner ==username,StoredInStocklist.sid == data.id))
        ls = db.scalars(uniqStock).all()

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
        
    market_returns = (
                select(returns.c.time, func.avg(returns.c.stock_return).label("market_return"))
                .where(
                    returns.c.time.between(data.startDate, data.endDate),
                    returns.c.stock_return.is_not(None),
                )
                .group_by(returns.c.time)
                .subquery()
            )
    for item in ls:
        cacheTry = db.get(CachedInWhat,(data.id, data.isPort,username, data.symbol, item ))
        if cacheTry is not None and cacheTry.dirty == False and cacheTry.startTimeCache == data.startDate and cacheTry.endTimeCache == data.endDate:
            toAdd = CovarianceResponse(cacheTry.covariance,cacheTry.symbol1,cacheTry.symbol2)
    
        #sym1
        stock_returns1 = (
                    select(returns.c.time, returns.c.stock_return)
                    .where(
                        returns.c.symbol == data.symbol,
                        returns.c.time.between(data.startDate, data.endDate),
                        returns.c.stock_return.is_not(None),
                    )
                    .subquery()
                )
            #symb2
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
            select(stock_returns1.c.stock_return, stock_returns2.c.market_return)
            .join(stock_returns1, stock_returns2.c.time == stock_returns1.c.time)
            .subquery()
        )
    
        stats = select(
            func.covar_samp(paired.c.stock_return1, paired.c.stock_returns2),
        )
    
        covariance = db.execute(stats).one()
        if cacheTry is not None:
            cacheTry.dirty = False
            cacheTry.startTimeCache = data.startDate
            cacheTry.endTimeCache = data.endDate
            cacheTry.covariance = covariance
        else:
            toCache  = CachedInWhat(data.id,data.isPort,username,data.sybmol,item,data.startDate,data.endDate,False,covariance)
            db.add(toCache)
            db.commit()
        appa = CovarianceResponse(data.symbol,item, covariance)
        result.append(appa)
    return appa