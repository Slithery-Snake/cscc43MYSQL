from fastapi.middleware.cors import CORSMiddleware
import database
from fastapi import FastAPI, Body
from pydantic import BaseModel


api = FastAPI()


class ProfessorScheme(BaseModel):
    professorid:int
    name: str
    class Config:
        from_attributes = True


api.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8001"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@api.get("/ftb")
def frontToBackTest():

    return database.GetProfs()


@api.get("/profs", response_model=list[ProfessorScheme])
def getProfs():

    grab = database.GetProfs()
    
    return grab

@api.post("/makeprofs")
def sendProfs(data: ProfessorScheme = Body(...)):
    print(data.name)
    database.MakeProf(data.name)

   

# uvicorn main:api --reload --host 127.0.0.1 --port 8000
# python -m http.server --cgi 8001
