"""Database models for marketing-os using SQLAlchemy."""

from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, DateTime, Text, JSON, 
    Boolean, ForeignKey, Index, UniqueConstraint
)
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func

Base = declarative_base()


class EmailEvent(Base):
    """Model for storing SendGrid email events."""
    __tablename__ = "email_events"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), nullable=False, index=True)
    event_type = Column(String(50), nullable=False, index=True)
    timestamp = Column(Integer, nullable=False, index=True)
    sg_event_id = Column(String(255), nullable=True, index=True)
    sg_message_id = Column(String(255), nullable=True, index=True)
    
    # Optional event metadata
    url = Column(Text, nullable=True)
    user_agent = Column(Text, nullable=True)
    ip = Column(String(45), nullable=True)
    response = Column(Text, nullable=True)
    reason = Column(Text, nullable=True)
    category = Column(String(100), nullable=True)
    
    # Raw event data for reference
    raw_data = Column(JSON, nullable=True)
    
    # Processing metadata
    processed_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True)
    
    # Indexes for common queries
    __table_args__ = (
        Index('idx_email_events_timestamp', 'timestamp'),
        Index('idx_email_events_email_type', 'email', 'event_type'),
        UniqueConstraint('sg_event_id', name='uq_sg_event_id'),
    )
    
    def __repr__(self):
        return f"<EmailEvent(id={self.id}, email={self.email}, event_type={self.event_type})>"


class Campaign(Base):
    """Model for marketing campaigns."""
    __tablename__ = "campaigns"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    status = Column(String(50), default="draft", nullable=False)  # draft, active, paused, completed
    campaign_type = Column(String(50), nullable=True)  # email, marketo, integrated
    
    # External platform references
    sendgrid_campaign_id = Column(String(255), nullable=True)
    marketo_program_id = Column(Integer, nullable=True)
    
    # Timing
    start_date = Column(DateTime, nullable=True)
    end_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Campaign settings
    settings = Column(JSON, nullable=True)
    
    # Relationships
    leads = relationship("Lead", secondary="campaign_leads", back_populates="campaigns")
    
    def __repr__(self):
        return f"<Campaign(id={self.id}, name={self.name}, status={self.status})>"


class Lead(Base):
    """Model for marketing leads (unified across SendGrid and Marketo)."""
    __tablename__ = "leads"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    
    # Basic lead information
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    company = Column(String(255), nullable=True)
    title = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    
    # Address information
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    zip_code = Column(String(20), nullable=True)
    country = Column(String(100), nullable=True)
    
    # External platform references
    marketo_lead_id = Column(Integer, nullable=True, unique=True)
    sendgrid_contact_id = Column(String(255), nullable=True)
    
    # Lead status and scoring
    status = Column(String(50), default="active", nullable=False)  # active, inactive, bounced, unsubscribed
    lead_score = Column(Integer, default=0, nullable=False)
    
    # Custom fields
    custom_fields = Column(JSON, nullable=True)
    
    # Timing
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    activities = relationship("LeadActivity", back_populates="lead", cascade="all, delete-orphan")
    campaigns = relationship("Campaign", secondary="campaign_leads", back_populates="leads")
    
    def __repr__(self):
        return f"<Lead(id={self.id}, email={self.email}, status={self.status})>"


class LeadActivity(Base):
    """Model for tracking lead activities across platforms."""
    __tablename__ = "lead_activities"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False, index=True)
    
    # Activity details
    activity_type = Column(String(100), nullable=False, index=True)  # email_open, email_click, form_submit, etc.
    platform = Column(String(50), nullable=False)  # sendgrid, marketo, web
    description = Column(Text, nullable=True)
    
    # Activity data
    activity_data = Column(JSON, nullable=True)
    
    # Timing
    occurred_at = Column(DateTime, nullable=False, index=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    lead = relationship("Lead", back_populates="activities")
    
    # Indexes for common queries
    __table_args__ = (
        Index('idx_lead_activities_lead_type', 'lead_id', 'activity_type'),
        Index('idx_lead_activities_platform', 'platform'),
    )
    
    def __repr__(self):
        return f"<LeadActivity(id={self.id}, lead_id={self.lead_id}, activity_type={self.activity_type})>"


# Association table for many-to-many relationship between leads and campaigns
from sqlalchemy import Table

campaign_leads = Table(
    'campaign_leads',
    Base.metadata,
    Column('campaign_id', Integer, ForeignKey('campaigns.id'), primary_key=True),
    Column('lead_id', Integer, ForeignKey('leads.id'), primary_key=True),
    Column('added_at', DateTime, default=func.now(), nullable=False),
    Column('status', String(50), default="active", nullable=False),  # active, removed, completed
)