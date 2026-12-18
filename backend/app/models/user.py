import enum
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from backend.app.database.session import Base

class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    CANDIDATE = "CANDIDATE"
    SUPERVISOR = "SUPERVISOR"
    WORKER = "WORKER"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    phone = Column(String, unique=True, index=True, nullable=True)  # Mandatory for workers/candidates; primary login key
    email = Column(String, unique=True, index=True, nullable=True)  # Optional for candidates/workers; required for admin
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.CANDIDATE, nullable=False)
    is_active = Column(Boolean, default=True)
    token_version = Column(Integer, default=1, nullable=False)
    admin_otp_hash = Column(String, nullable=True)
    admin_otp_expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    candidate_profile = relationship("CandidateProfile", back_populates="user", uselist=False)
    supervisor_profile = relationship("SupervisorProfile", back_populates="user", uselist=False)
    worker_profile = relationship("WorkerProfile", back_populates="user", uselist=False)
