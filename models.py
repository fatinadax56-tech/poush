import json
from sqlalchemy import Column, Integer, String, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine

Base = declarative_base()

class Subscription(Base):
    __tablename__ = 'subscriptions'
    id = Column(Integer, primary_key=True)
    endpoint = Column(Text, unique=True, nullable=False)
    p256dh = Column(String, nullable=False)
    auth = Column(String, nullable=False)
    user_agent = Column(Text)
    tags = Column(Text)  # JSON string
    is_active = Column(Boolean, default=True)
    created_at = Column(String, default=None)
    last_ok_at = Column(String, nullable=True)

    def __init__(self, endpoint, p256dh, auth, user_agent=None, tags=None, is_active=True):
        from datetime import datetime, timezone
        self.endpoint = endpoint
        self.p256dh = p256dh
        self.auth = auth
        self.user_agent = user_agent
        self.tags = tags or '[]'
        self.is_active = is_active
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.last_ok_at = None


def init_db(engine=None, database_url='sqlite:///./push.db'):
    if engine is None:
        engine = create_engine(database_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    return engine
