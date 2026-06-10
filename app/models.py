from sqlalchemy import create_engine, Column, Integer, String, Boolean, JSON, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import json

Base = declarative_base()

class Task(Base):
    """Task model for storing scheduled jobs"""
    __tablename__ = 'tasks'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    cron_expression = Column(String(100), nullable=False)
    function_path = Column(String(200), nullable=False)
    parameters = Column(JSON, default={})
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Convert task to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'cron_expression': self.cron_expression,
            'function_path': self.function_path,
            'parameters': self.parameters,
            'enabled': self.enabled,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f"<Task {self.name} ({self.cron_expression})>"

class TaskExecution(Base):
    """Optional: Store execution history"""
    __tablename__ = 'task_executions'
    
    id = Column(Integer, primary_key=True)
    task_id = Column(Integer, nullable=False)
    status = Column(String(20), default='pending')  # pending, running, success, failed
    result = Column(JSON, nullable=True)
    error = Column(String(500), nullable=True)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'task_id': self.task_id,
            'status': self.status,
            'result': self.result,
            'error': self.error,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }