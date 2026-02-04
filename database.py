from datetime import datetime
from sqlalchemy import BigInteger, Boolean, Column, Float, ForeignKey, Integer, String, Text, DateTime, func
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, relationship
from config import Config

config = Config()

# Create async engine
engine = create_async_engine(
    config.database_url,
    echo=False,
    pool_pre_ping=True,
)

# Create async session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


class URL(Base):
    """URL tracking table"""
    __tablename__ = "urls"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    url = Column(Text, nullable=False, unique=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    check_interval = Column(Integer, nullable=False, default=60)  # seconds
    notification_chat_id = Column(BigInteger, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    
    # Relationships
    health_checks = relationship("HealthCheck", back_populates="url_obj", cascade="all, delete-orphan")
    check_failures = relationship("CheckFailure", back_populates="url_obj", cascade="all, delete-orphan", uselist=False)


class HealthCheck(Base):
    """Health check results table"""
    __tablename__ = "health_checks"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    url_id = Column(Integer, ForeignKey("urls.id", ondelete="CASCADE"), nullable=False, index=True)
    status_code = Column(Integer, nullable=True)
    response_time = Column(Float, nullable=True)  # milliseconds
    is_success = Column(Boolean, nullable=False)
    error_message = Column(Text, nullable=True)
    checked_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)
    
    # Relationships
    url_obj = relationship("URL", back_populates="health_checks")


class CheckFailure(Base):
    """Track consecutive failures for notifications"""
    __tablename__ = "check_failures"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    url_id = Column(Integer, ForeignKey("urls.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    failure_count = Column(Integer, nullable=False, default=0)
    last_notified_at = Column(DateTime, nullable=True)
    
    # Relationships
    url_obj = relationship("URL", back_populates="check_failures")


async def get_session() -> AsyncSession:
    """Get async database session"""
    async with async_session_maker() as session:
        yield session


async def init_db():
    """Initialize database tables"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def calculate_uptime(url_id: int, session: AsyncSession) -> float:
    """
    Calculate uptime percentage for a URL
    Returns: uptime percentage (0-100) or 0.0 if no checks exist
    """
    from sqlalchemy import select, func
    
    # Count total checks
    total_stmt = select(func.count(HealthCheck.id)).where(HealthCheck.url_id == url_id)
    total_result = await session.execute(total_stmt)
    total_checks = total_result.scalar() or 0
    
    if total_checks == 0:
        return 0.0
    
    # Count successful checks
    success_stmt = select(func.count(HealthCheck.id)).where(
        HealthCheck.url_id == url_id,
        HealthCheck.is_success == True
    )
    success_result = await session.execute(success_stmt)
    successful_checks = success_result.scalar() or 0
    
    # Calculate percentage
    uptime_percentage = (successful_checks / total_checks) * 100.0
    return round(uptime_percentage, 2)
