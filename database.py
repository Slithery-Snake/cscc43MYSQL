import sqlalchemy

from sqlalchemy.exc import IntegrityError
from sqlalchemy import create_engine, Integer, String, Double, Enum, ForeignKey, select,ForeignKeyConstraint
from sqlalchemy.orm import DeclarativeBase, sessionmaker, relationship,mapped_column,Mapped, Session, load_only
USER = "ROOT"
PASSWORD = "GUPPER"
HOST = "localhost"
PORT = "3306"
DATABASE = "csc43table"
#replace user and password with ur own credentials which you will create when downloading mysql
DATABASE_URL = f"mysql+pymysql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DATABASE}"

"""
Start of ORM table definitions

so these are just ways to define the actual tables in the MYSQL server
"""
class Base(DeclarativeBase):
    pass

class Users(Base):
    #allways define tablename, its the same name in the actual mysql server
    __tablename__ = "tableUsers"
    #mapped is a type hint the variable
    #mapped column is where you define what the actual data is
    #in the mysql server, a username is a 25 length string and is a primary key, that is expressed below 
    username: Mapped[str] = mapped_column(String(25), primary_key=True)
    password: Mapped[str] = mapped_column(String(25),nullable=False)


class Friends(Base):
    __tablename__ = "tableUsers"
    username: Mapped[str] = mapped_column(String(25), primary_key=True)
    recipient: Mapped[str] = mapped_column(String(25), primary_key=True)
    status : Mapped[int] = mapped_column()
    #the below is how you do composite foreign keys
    # "user" and "recipient" point to the variable names above
    # "tableUsers.username" and "tableUsers.username" refer to the foreign key values in the ACTUAL mysql server, not any python stuff, simliar to the __tablename__ variable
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