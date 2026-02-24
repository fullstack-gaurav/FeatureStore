from sqlalchemy import create_engine, Column, String, Float, Integer, DateTime, JSON, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from config import settings

Base = declarative_base()


class CustomerFeature(Base):
    __tablename__ = "customer_features"
    
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(String, index=True, nullable=False)
    feature_name = Column(String, nullable=False)
    feature_value = Column(String, nullable=True)  # Store as string for flexibility
    feature_type = Column(String, nullable=False)  # 'numeric', 'categorical', 'text', 'json'
    source = Column(String, nullable=False)  # 'api', 'excel'
    source_timestamp = Column(DateTime, default=datetime.utcnow)
    ingestion_timestamp = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    metadata = Column(JSON, nullable=True)  # Store additional metadata
    
    # Composite index for efficient customer queries
    __table_args__ = (
        Index('idx_customer_feature', 'customer_id', 'feature_name'),
    )


# Create engine and session
engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

