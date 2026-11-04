from  database import *;


from fastapi import FastAPI, Body, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict


api = FastAPI()

"""
Starts of API schema definitions

These are the API schema, they describe data sent and received from the frontend to the backend and vice versa

example you will a list of friends in the form of ORM, you convert them to Pydantic classes, which will automatically convert to JSON when sent to frontend

schemes can be used for multiple functions e.g. "FriendData" can be used to send a list a friends or a list of friend requests back to the frontend



"""
class LoginSend(BaseModel):
    
    model_config = ConfigDict(from_attributes=True)
    # the above will help in converting from ORM class to Pydantic later

    #the variable names should match the variable names in the ORM model which you are trying to capture


    usename : str
    password : str
   




class SingleUser(BaseModel):
    #this class doesn't have model_config since i intend to use this scheme to send frontend data to backend, not the other way around
    #must match name in the frontend. don't worry about this i will make sure they match. just use a convenient name if you are creating a scheme.
    username:str
   
    

class FriendData(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    username:str
    recipient:str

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






#THE BELOW FUNCTION USES THE ORM (to database operations with pure python) You can use pure sql as well.

#
#when you need to distinguish users, do the below. in real life this is stupid but we dont care
#basically, a user's browsier will identify themselves though just sending its username, we capture that variable through {username}
#this is a bad design cuz a bad actor can just fake being another user by changing the username in the url, but i don't think this matters since this is a database course not a cybersecurity course
@api.get("getFriends/{username}", response_model = list[FriendData]) #response model just says how will the data look when returned to the frontend
def getFriends(username:str, db: Session=Depends(makeSession) ):
    #most if not all functions should include the above variable which is db: Session=Depends(makeSession)
    # what this does is assign db a session by calling makeSession(). a session lets you do actual operations on the database SEE BELOW

    # this is an instruction to select all rows where the user is a sender/recipient for a friend request and the request is accepted i.e. status = 1
    # it also only selects the username and recipient columns
    # 
    s = select(Friends).where(((Friends.username==username) | (Friends.recipient ==username)) & (Friends.status == 1)).options(
        load_only(Friends.username, Friends.recipient)
    )

    #scalars just executes the selection defined above unpacks the result into a list of "Friends" objects defined in database.py
    #all gets all rows that the selection calcualted as opposed to .one() which just returns the first row
    #note that the "Friends" objects containts all data about the friends table:username, recipient, status
    #but we only selected username/recipient in the above
    #according to my good friend google, its just uninitiliazed, but if you try to access it, the library will make a call to get the actual value from the database

    #so now we just have a list of "Friends" objects, which we can use to display a list of friends
    ls = db.scalars(s).all()

    #convert to pydantic objects
    newls = [
    FriendData.model_validate(friend) 
     for friend in ls ] # for every ORM object in ls, convert it to a Pydantic obj (my pydnatic class exludes status about friends)
    #need to convert to pydantic cuz pydantic is converted to JSON when i return the list to the frontend (see response_model above)

    return newls #return the value yipee. looks complicated at frist but really nothing crazy

@api.post("sendFriendRequest/{username}")
def addFriend(username:str, friend: SingleUser, db: Session=Depends(makeSession)): #username is grabbed from the url, the friend variable is automatically grabbed from the POST request 
    # then converted to a list of "SingleUser objects"
    #as a reminder data can be sent to a server via the url and via the POST body. POST used for more than just a piece of data, like lists

    #check if already an existing friend request before adding a friend request
    s = select(Friends).where((Friends.username==username) & (Friends.recipient == friend.username)  | (Friends.username==friend.username) & (Friends.recipient == username)).options(
            load_only(Friends.username, Friends.recipient)
        )
    
    ls = db.scalars(s).all()
    if(len(ls) == 0):
        #inserting objects is just creating the ORM object then adding it to the database ohyea

        a = Friends(username, friend.username, 0)
        db.add(a)
        db.commit()
        return True #post requests can also return data just like get requets. here i just return based on success of sending a friend requet
    else:
        return False
    #already sent a request or invalid user or already friends!


@api.post("acceptFriendRequest/{username}")
def acceptFriend(username:str, recipient: SingleUser, db: Session=Depends(makeSession)): 
   

    req = db.get(Friends, (username, recipient))

    if req is not None:
        req.status = 1
        db.commit()
    
@api.post("denyFriendRequest/{username}")
def denyFriend(username:str, recipient: SingleUser, db: Session=Depends(makeSession)): 
   

    req = db.get(Friends, (username, recipient))

    if req is not None:
        if req.status == 0:
            db.delete(req)
            db.commit()


@api.get("getIncomingRequests/{username}", response_model = list[FriendData]) 
def getIncomingFriendRequests(username:str, db: Session=Depends(makeSession) ):
    
    s = select(Friends).where((Friends.recipient ==username)) & (Friends.status == 0).options(
        load_only(Friends.username, Friends.recipient)
    )

    
    ls = db.scalars(s).all()

  
    newls = [
    FriendData.model_validate(friend) 
     for friend in ls ] 
    return newls 