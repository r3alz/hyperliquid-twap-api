"""Database models for TWAP fills."""
from sqlalchemy import Column, String, Numeric, BigInteger, Boolean, Integer, Index
from sqlalchemy.dialects.postgresql import TIMESTAMP
from app.database import Base


class TWAPFill(Base):
    """Model for storing TWAP fill data."""

    __tablename__ = "twap_fills"

    # Primary key - use trade ID as unique identifier
    tid = Column(BigInteger, primary_key=True, index=True)

    # User address (the trader)
    user = Column(String(42), nullable=False, index=True)

    # TWAP identifier
    twap_id = Column(BigInteger, nullable=False, index=True)

    # Order identifier
    oid = Column(BigInteger, nullable=False)

    # Transaction hash (will be all zeros for TWAP fills)
    hash = Column(String(66), nullable=False)

    # Trade details
    coin = Column(String(50), nullable=False)
    px = Column(String(50), nullable=False)  # Price as string to maintain precision
    sz = Column(String(50), nullable=False)  # Size as string to maintain precision
    side = Column(String(1), nullable=False)  # 'B' for Buy, 'S' for Sell
    dir = Column(String(50))  # Direction: 'Open Long', 'Close Short', etc.

    # Financial details
    closed_pnl = Column(String(50))  # Closed PnL as string
    start_position = Column(String(50))  # Position before fill
    fee = Column(String(50))  # Fee amount as string
    fee_token = Column(String(10))  # Fee token (usually USDC)

    # Flags
    crossed = Column(Boolean)

    # Timestamp (milliseconds since epoch)
    time = Column(BigInteger, nullable=False, index=True)

    # Metadata
    block_number = Column(BigInteger)  # Block number from S3 path
    fetched_at = Column(TIMESTAMP, nullable=False)  # When we fetched this data

    # Create composite indexes for common queries
    __table_args__ = (
        Index('idx_user_time', 'user', 'time'),
        Index('idx_user_twap_id', 'user', 'twap_id'),
        Index('idx_twap_id_time', 'twap_id', 'time'),
    )

    def to_dict(self):
        """Convert model to dictionary."""
        return {
            'tid': self.tid,
            'user': self.user,
            'twapId': self.twap_id,
            'oid': self.oid,
            'hash': self.hash,
            'coin': self.coin,
            'px': self.px,
            'sz': self.sz,
            'side': self.side,
            'dir': self.dir,
            'closedPnl': self.closed_pnl,
            'startPosition': self.start_position,
            'fee': self.fee,
            'feeToken': self.fee_token,
            'crossed': self.crossed,
            'time': self.time,
            'blockNumber': self.block_number,
        }


class SyncState(Base):
    """Model for tracking sync state."""

    __tablename__ = "sync_state"

    id = Column(Integer, primary_key=True)
    last_synced_block = Column(BigInteger)
    last_synced_date = Column(String(10))  # Format: YYYY-MM-DD
    last_synced_hour = Column(Integer)
    last_sync_time = Column(TIMESTAMP, nullable=False)
    status = Column(String(50))  # 'success', 'error', 'in_progress'
    error_message = Column(String(500))
