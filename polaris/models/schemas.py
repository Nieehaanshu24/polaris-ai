from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from db.database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String, nullable=True)  # Nullable for Google OAuth users
    full_name = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    auth_provider = Column(String, default="local")  # "local" or "google"

    sessions = relationship("ScreeningSession", back_populates="user", cascade="all, delete-orphan")

class ScreeningSession(Base):
    __tablename__ = "screening_sessions"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    job_description = Column(Text, nullable=True)
    template_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    results_json = Column(Text, nullable=True)  # TEXT to store JSON serialized results

    user = relationship("User", back_populates="sessions")

class GoogleOAuthToken(Base):
    __tablename__ = "google_oauth_tokens"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    access_token = Column(Text, nullable=False)
    refresh_token = Column(Text, nullable=True)
    expires_at = Column(DateTime, nullable=False)
    google_email = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User")

class IngestedFile(Base):
    __tablename__ = "ingested_files"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=True)
    file_type = Column(String, nullable=True)  # "Resume", "Job Description"
    source = Column(String, nullable=False)  # "Local", "Google Drive", "Google Sheets", "Google Docs"
    external_id = Column(String, nullable=True)  # Google Drive file ID
    status = Column(String, default="Queued")  # "Queued", "Processing", "Completed", "Failed"
    error_message = Column(Text, nullable=True)
    extracted_text = Column(Text, nullable=True)
    results_json = Column(Text, nullable=True)  # Full screening result JSON
    created_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)
    candidate_id = Column(String, nullable=True)  # ID in session results
    overall_score = Column(Integer, nullable=True)
    candidate_name = Column(String, nullable=True)
    shortlist_recommendation = Column(String, nullable=True)

    user = relationship("User")


