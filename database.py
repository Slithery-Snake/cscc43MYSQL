import sqlalchemy

from sqlalchemy.exc import IntegrityError
from sqlalchemy import create_engine, Integer, String, Double, Enum, ForeignKey, select,ForeignKeyConstraint
from sqlalchemy.orm import DeclarativeBase, sessionmaker, relationship,mapped_column,Mapped, Session
USER = "ROOT"
PASSWORD = "GUPPER"
HOST = "localhost"
PORT = "3306"
DATABASE = "csc43table"

DATABASE_URL = f"mysql+pymysql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DATABASE}"

"""
Start of ORM table definitions

"""
class Base(DeclarativeBase):
    pass

class Users(Base):
    __tablename__ = "tableUsers"
    username: Mapped[str] = mapped_column(String(25), primary_key=True)
    password: Mapped[str] = mapped_column(String(25),nullable=False)
class Friends(Base):
    __tablename__ = "tableUsers"
    username: Mapped[str] = mapped_column(String(25), primary_key=True)
    recipient: Mapped[str] = mapped_column(String(25), primary_key=True)
    status : Mapped[int] = mapped_column()
    __table_args__ = (
        ForeignKeyConstraint(
            ["user", "recipient"],      
            ["tableUsers.username", "tableUsers.username"]  
        ),
    )
"""
End of ORM table definitoins
"""

engine = create_engine(
    DATABASE_URL, 
    echo=True,        
    pool_recycle=3600   
)

ormSession = sessionmaker(bind=engine)

def makeSession():
    with ormSession() as session:
        yield session


try:
    with engine.connect() as connection:
        print("oh yeah")
except Exception as e:
    print(f"ruhroh: {e}")