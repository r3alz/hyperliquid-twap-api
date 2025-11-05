"""Pydantic schemas for API request/response validation."""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class TWAPFillResponse(BaseModel):
    """Response schema for a single TWAP fill."""

    tid: int = Field(..., description="Trade ID")
    user: str = Field(..., description="User wallet address")
    twapId: int = Field(..., description="TWAP order ID")
    oid: int = Field(..., description="Order ID")
    hash: str = Field(..., description="Transaction hash")
    coin: str = Field(..., description="Trading pair")
    px: str = Field(..., description="Fill price")
    sz: str = Field(..., description="Fill size")
    side: str = Field(..., description="Side: B (Buy) or S (Sell)")
    dir: Optional[str] = Field(None, description="Direction: Open Long, Close Short, etc.")
    closedPnl: Optional[str] = Field(None, description="Realized PnL")
    startPosition: Optional[str] = Field(None, description="Position before fill")
    fee: Optional[str] = Field(None, description="Trading fee")
    feeToken: Optional[str] = Field(None, description="Fee token")
    crossed: Optional[bool] = Field(None, description="Whether order crossed the spread")
    time: int = Field(..., description="Timestamp in milliseconds")
    blockNumber: Optional[int] = Field(None, description="Block number")

    class Config:
        from_attributes = True


class TWAPGrouped(BaseModel):
    """Response schema for grouped TWAP fills by TWAP ID."""

    twapId: int = Field(..., description="TWAP order ID")
    user: str = Field(..., description="User wallet address")
    coin: str = Field(..., description="Trading pair")
    totalFills: int = Field(..., description="Total number of fills in this TWAP")
    totalSize: str = Field(..., description="Total size executed")
    averagePrice: str = Field(..., description="Volume-weighted average price")
    totalFees: str = Field(..., description="Total fees paid")
    side: str = Field(..., description="Side: B (Buy) or S (Sell)")
    startTime: int = Field(..., description="First fill timestamp")
    endTime: int = Field(..., description="Last fill timestamp")
    fills: List[TWAPFillResponse] = Field(..., description="All fills for this TWAP")


class TWAPStatsResponse(BaseModel):
    """Response schema for TWAP statistics."""

    totalTwaps: int = Field(..., description="Total number of unique TWAPs")
    totalFills: int = Field(..., description="Total number of fills")
    totalVolume: str = Field(..., description="Total volume in USDC")
    totalFees: str = Field(..., description="Total fees paid")
    coins: List[str] = Field(..., description="List of coins traded")


class SyncStatusResponse(BaseModel):
    """Response schema for sync status."""

    lastSyncedBlock: Optional[int] = Field(None, description="Last synced block number")
    lastSyncedDate: Optional[str] = Field(None, description="Last synced date")
    lastSyncedHour: Optional[int] = Field(None, description="Last synced hour")
    lastSyncTime: Optional[datetime] = Field(None, description="Last sync timestamp")
    status: Optional[str] = Field(None, description="Sync status")
    errorMessage: Optional[str] = Field(None, description="Error message if any")

    class Config:
        from_attributes = True


class HealthResponse(BaseModel):
    """Response schema for health check."""

    status: str = Field(..., description="Service status")
    database: str = Field(..., description="Database connection status")
    totalFills: int = Field(..., description="Total fills in database")
    lastSync: Optional[datetime] = Field(None, description="Last sync time")
