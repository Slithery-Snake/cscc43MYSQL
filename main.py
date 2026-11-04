from  database import *;
from fastapi.middleware.cors import CORSMiddleware

from fastapi import FastAPI, Body, Depends
from pydantic import BaseModel


api = FastAPI()

"""
Starts of API schema definitions
"""
class UserScheme(BaseModel):
    
    user : str
    password : str
    class Config:
        from_attributes = True

class FriendResponse(BaseModel):
    
    friendName : str
    class Config:
        from_attributes = True


class SendFriendData(BaseModel):
    user:str
    friend:str
    class Config:
            from_attributes = True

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








@api.get("getFriends/{username}", response_model = list[FriendResponse])
def getFriends(username:str, db: Session=Depends(makeSession) ):
    
    s = select(Friends.username,Friends.recipient).where((Friends.username==username or Friends.recipient ==username) and Friends.status == 1)
    return db.scalars(s).all()
   

