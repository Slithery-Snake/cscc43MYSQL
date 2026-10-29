import sqlalchemy

from sqlalchemy.exc import IntegrityError
from sqlalchemy import create_engine, Integer, String, Double, Enum, ForeignKey, select
from sqlalchemy.orm import DeclarativeBase, sessionmaker, relationship,mapped_column,Mapped
USER = "ROOT"
PASSWORD = "GUPPER"
HOST = "localhost"
PORT = "3306"
DATABASE = "csc43table"

DATABASE_URL = f"mysql+pymysql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DATABASE}"



engine = create_engine(
    DATABASE_URL, 
    echo=True,        
    pool_recycle=3600   
)

try:
    with engine.connect() as connection:
        print("oh yeah")
except Exception as e:
    print(f"ruhroh: {e}")