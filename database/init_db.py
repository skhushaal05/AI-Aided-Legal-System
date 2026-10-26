from database.db import user
from database.main import Base, engine


def create_tables():
    Base.metadata.create_all(bind=engine)
