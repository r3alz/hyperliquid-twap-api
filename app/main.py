"""FastAPI application for Hyperliquid TWAP Indexer."""
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List, Optional
from datetime import datetime
from decimal import Decimal
import logging

from app.config import settings
from app.database import get_db, init_db
from app.models import TWAPFill, SyncState
from app.schemas import (
    TWAPFillResponse,
    TWAPGrouped,
    TWAPStatsResponse,
    SyncStatusResponse,
    HealthResponse
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description="API for querying Hyperliquid TWAP (Time-Weighted Average Price) order fills from historical data",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    logger.info("Initializing database...")
    init_db()
    logger.info("Database initialized successfully")


@app.get("/", tags=["Health"])
async def root():
    """Root endpoint with API information."""
    return {
        "name": settings.api_title,
        "version": settings.api_version,
        "description": "Hyperliquid TWAP Indexer API - Query TWAP fills by wallet and timeframe",
        "docs": "/docs",
        "endpoints": {
            "health": "/health",
            "twaps_by_user": "/twaps/{user_address}",
            "twaps_grouped": "/twaps/{user_address}/grouped",
            "twap_by_id": "/twaps/{user_address}/twap/{twap_id}",
            "stats": "/twaps/{user_address}/stats",
            "sync_status": "/sync/status"
        }
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check(db: Session = Depends(get_db)):
    """Health check endpoint."""
    try:
        # Check database connection
        total_fills = db.query(func.count(TWAPFill.tid)).scalar()

        # Get last sync time
        last_sync = db.query(SyncState).order_by(desc(SyncState.last_sync_time)).first()

        return HealthResponse(
            status="healthy",
            database="connected",
            totalFills=total_fills,
            lastSync=last_sync.last_sync_time if last_sync else None
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")


@app.get("/twaps/{user_address}", response_model=List[TWAPFillResponse], tags=["TWAP Queries"])
async def get_user_twaps(
    user_address: str,
    start_time: Optional[int] = Query(None, description="Start timestamp in milliseconds"),
    end_time: Optional[int] = Query(None, description="End timestamp in milliseconds"),
    coin: Optional[str] = Query(None, description="Filter by coin/trading pair"),
    limit: int = Query(1000, description="Maximum number of fills to return", le=10000),
    offset: int = Query(0, description="Number of fills to skip"),
    db: Session = Depends(get_db)
):
    """
    Get all TWAP fills for a specific user address.

    - **user_address**: Ethereum wallet address (0x...)
    - **start_time**: Optional start timestamp in milliseconds
    - **end_time**: Optional end timestamp in milliseconds
    - **coin**: Optional filter by trading pair (e.g., 'BTC', 'ETH')
    - **limit**: Maximum number of results (default 1000, max 10000)
    - **offset**: Pagination offset
    """
    # Normalize address to lowercase
    user_address = user_address.lower()

    # Build query
    query = db.query(TWAPFill).filter(TWAPFill.user == user_address)

    if start_time:
        query = query.filter(TWAPFill.time >= start_time)

    if end_time:
        query = query.filter(TWAPFill.time <= end_time)

    if coin:
        query = query.filter(TWAPFill.coin == coin.upper())

    # Order by time descending (most recent first)
    query = query.order_by(desc(TWAPFill.time))

    # Apply pagination
    query = query.offset(offset).limit(limit)

    # Execute query
    fills = query.all()

    if not fills:
        return []

    return [TWAPFillResponse(**fill.to_dict()) for fill in fills]


@app.get("/twaps/{user_address}/grouped", response_model=List[TWAPGrouped], tags=["TWAP Queries"])
async def get_user_twaps_grouped(
    user_address: str,
    start_time: Optional[int] = Query(None, description="Start timestamp in milliseconds"),
    end_time: Optional[int] = Query(None, description="End timestamp in milliseconds"),
    coin: Optional[str] = Query(None, description="Filter by coin/trading pair"),
    db: Session = Depends(get_db)
):
    """
    Get TWAP fills grouped by TWAP ID for a specific user.

    Returns aggregated information for each TWAP order including:
    - Total fills
    - Total size executed
    - Volume-weighted average price
    - Total fees
    - Time range

    - **user_address**: Ethereum wallet address (0x...)
    - **start_time**: Optional start timestamp in milliseconds
    - **end_time**: Optional end timestamp in milliseconds
    - **coin**: Optional filter by trading pair
    """
    # Normalize address
    user_address = user_address.lower()

    # Build query
    query = db.query(TWAPFill).filter(TWAPFill.user == user_address)

    if start_time:
        query = query.filter(TWAPFill.time >= start_time)

    if end_time:
        query = query.filter(TWAPFill.time <= end_time)

    if coin:
        query = query.filter(TWAPFill.coin == coin.upper())

    # Get all fills
    fills = query.order_by(TWAPFill.twap_id, TWAPFill.time).all()

    if not fills:
        return []

    # Group by TWAP ID
    twap_groups = {}
    for fill in fills:
        twap_id = fill.twap_id

        if twap_id not in twap_groups:
            twap_groups[twap_id] = []

        twap_groups[twap_id].append(fill)

    # Calculate aggregates for each TWAP
    result = []
    for twap_id, twap_fills in twap_groups.items():
        # Calculate total size and VWAP
        total_size = Decimal('0')
        total_value = Decimal('0')
        total_fees = Decimal('0')

        for fill in twap_fills:
            size = Decimal(fill.sz)
            price = Decimal(fill.px)
            total_size += size
            total_value += size * price

            if fill.fee:
                total_fees += Decimal(fill.fee)

        # Calculate volume-weighted average price
        avg_price = total_value / total_size if total_size > 0 else Decimal('0')

        grouped = TWAPGrouped(
            twapId=twap_id,
            user=twap_fills[0].user,
            coin=twap_fills[0].coin,
            totalFills=len(twap_fills),
            totalSize=str(total_size),
            averagePrice=str(avg_price),
            totalFees=str(total_fees),
            side=twap_fills[0].side,
            startTime=min(f.time for f in twap_fills),
            endTime=max(f.time for f in twap_fills),
            fills=[TWAPFillResponse(**fill.to_dict()) for fill in twap_fills]
        )

        result.append(grouped)

    # Sort by start time descending
    result.sort(key=lambda x: x.startTime, reverse=True)

    return result


@app.get("/twaps/{user_address}/twap/{twap_id}", response_model=TWAPGrouped, tags=["TWAP Queries"])
async def get_twap_by_id(
    user_address: str,
    twap_id: int,
    db: Session = Depends(get_db)
):
    """
    Get details for a specific TWAP order by its ID.

    - **user_address**: Ethereum wallet address (0x...)
    - **twap_id**: The TWAP order ID
    """
    # Normalize address
    user_address = user_address.lower()

    # Query fills for this TWAP
    fills = db.query(TWAPFill).filter(
        TWAPFill.user == user_address,
        TWAPFill.twap_id == twap_id
    ).order_by(TWAPFill.time).all()

    if not fills:
        raise HTTPException(
            status_code=404,
            detail=f"TWAP {twap_id} not found for user {user_address}"
        )

    # Calculate aggregates
    total_size = Decimal('0')
    total_value = Decimal('0')
    total_fees = Decimal('0')

    for fill in fills:
        size = Decimal(fill.sz)
        price = Decimal(fill.px)
        total_size += size
        total_value += size * price

        if fill.fee:
            total_fees += Decimal(fill.fee)

    avg_price = total_value / total_size if total_size > 0 else Decimal('0')

    return TWAPGrouped(
        twapId=twap_id,
        user=fills[0].user,
        coin=fills[0].coin,
        totalFills=len(fills),
        totalSize=str(total_size),
        averagePrice=str(avg_price),
        totalFees=str(total_fees),
        side=fills[0].side,
        startTime=min(f.time for f in fills),
        endTime=max(f.time for f in fills),
        fills=[TWAPFillResponse(**fill.to_dict()) for fill in fills]
    )


@app.get("/twaps/{user_address}/stats", response_model=TWAPStatsResponse, tags=["TWAP Queries"])
async def get_user_stats(
    user_address: str,
    start_time: Optional[int] = Query(None, description="Start timestamp in milliseconds"),
    end_time: Optional[int] = Query(None, description="End timestamp in milliseconds"),
    db: Session = Depends(get_db)
):
    """
    Get aggregated statistics for a user's TWAP trading activity.

    - **user_address**: Ethereum wallet address (0x...)
    - **start_time**: Optional start timestamp in milliseconds
    - **end_time**: Optional end timestamp in milliseconds
    """
    # Normalize address
    user_address = user_address.lower()

    # Build query
    query = db.query(TWAPFill).filter(TWAPFill.user == user_address)

    if start_time:
        query = query.filter(TWAPFill.time >= start_time)

    if end_time:
        query = query.filter(TWAPFill.time <= end_time)

    # Get all fills
    fills = query.all()

    if not fills:
        return TWAPStatsResponse(
            totalTwaps=0,
            totalFills=0,
            totalVolume="0",
            totalFees="0",
            coins=[]
        )

    # Calculate statistics
    unique_twaps = set(f.twap_id for f in fills)
    unique_coins = set(f.coin for f in fills)

    total_volume = Decimal('0')
    total_fees = Decimal('0')

    for fill in fills:
        size = Decimal(fill.sz)
        price = Decimal(fill.px)
        total_volume += size * price

        if fill.fee:
            total_fees += Decimal(fill.fee)

    return TWAPStatsResponse(
        totalTwaps=len(unique_twaps),
        totalFills=len(fills),
        totalVolume=str(total_volume),
        totalFees=str(total_fees),
        coins=sorted(list(unique_coins))
    )


@app.get("/sync/status", response_model=SyncStatusResponse, tags=["Sync"])
async def get_sync_status(db: Session = Depends(get_db)):
    """Get the current sync status."""
    sync_state = db.query(SyncState).order_by(desc(SyncState.last_sync_time)).first()

    if not sync_state:
        return SyncStatusResponse(
            status="never_synced"
        )

    return SyncStatusResponse(
        lastSyncedBlock=sync_state.last_synced_block,
        lastSyncedDate=sync_state.last_synced_date,
        lastSyncedHour=sync_state.last_synced_hour,
        lastSyncTime=sync_state.last_sync_time,
        status=sync_state.status,
        errorMessage=sync_state.error_message
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True
    )
