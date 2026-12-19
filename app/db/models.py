from sqlalchemy import Column, Integer, String, ForeignKey, Numeric, DateTime, Boolean
from sqlalchemy.sql import func
from app.db.session import Base

# User Table
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password = Column(String(255), nullable=False)


# Account Table
class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    account_number = Column(String(20), unique=True, nullable=False)
    balance = Column(Numeric(15, 2), default=0, nullable=False)
    account_type = Column(String(50), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)   


# Transaction Table
class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id"))
    transaction_type = Column(String(50), nullable=False)
    amount = Column(Numeric(15, 2), nullable=False)
    description = Column(String(255))
    status = Column(String(30), default="pending")
    requested_by = Column(Integer)             
    approved_by = Column(Integer)              
    thread_id = Column(String(100))               
    created_at = Column(DateTime, server_default=func.now())

# Event Table - webhook se aane wale events
class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String(50), unique=True, nullable=False)
    payload = Column(String(500))
    status = Column(String(20), default="pending")
    tries = Column(Integer, default=0)
    error = Column(String(255))
    created_at = Column(DateTime, server_default=func.now())