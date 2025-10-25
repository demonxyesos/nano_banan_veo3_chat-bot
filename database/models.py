from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float
from sqlalchemy.orm import declarative_base, relationship
import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, nullable=False)
    balance = Column(Float, default=0)
    rules_accepted = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    generations = relationship("Generation", back_populates="user")

    def credit(self, amount: float):
        if amount <= 0:
            raise ValueError("Credit amount must be positive")
        self.balance += amount

    def debit(self, amount: float):
        if amount <= 0:
            raise ValueError("Debit amount must be positive")
        if self.balance < amount:
            raise ValueError("Insufficient balance")
        self.balance -= amount

class Generation(Base):
    __tablename__ = 'generations'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    type = Column(String)  # 'image' or 'video'
    content_url = Column(String)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="generations")

class Message(Base):
    __tablename__ = 'messages'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    role = Column(String, nullable=False)  # 'user' | 'assistant' | 'system'
    content = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Settings(Base):
    __tablename__ = 'settings'

    id = Column(Integer, primary_key=True, index=True)
    image_price_usd = Column(Float, default=1.0)
    video_price_usd = Column(Float, default=1.0)

class Transaction(Base):
    __tablename__ = 'transactions'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    amount = Column(Float, nullable=False)  # in USD units
    currency = Column(String, default='USD')
    type = Column(String, nullable=False)  # 'debit' | 'credit'
    reference = Column(String, nullable=True)  # e.g., generation id or filename
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class AdminAction(Base):
    __tablename__ = 'admin_actions'

    id = Column(Integer, primary_key=True, index=True)
    admin_id = Column(Integer, nullable=False)
    action = Column(String, nullable=False)
    details = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)