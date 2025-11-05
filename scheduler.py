#!/usr/bin/env python3
"""Scheduler for running TWAP data sync jobs."""
import logging
import time
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime

from app.database import SessionLocal, init_db
from app.fetcher import HyperliquidFetcher
from app.config import settings

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def run_sync_job():
    """Run the sync job."""
    logger.info("=" * 80)
    logger.info(f"Starting scheduled sync job at {datetime.now()}")
    logger.info("=" * 80)

    db = SessionLocal()

    try:
        fetcher = HyperliquidFetcher()

        # Sync last 2 days to catch any late-arriving data
        result = fetcher.sync_historical_data(
            db=db,
            days_back=2
        )

        logger.info("Sync job completed successfully!")
        logger.info(f"Files processed: {result['files_processed']}")
        logger.info(f"Fills stored: {result['fills_stored']}")

        if result['errors']:
            logger.warning(f"Encountered {len(result['errors'])} errors")

    except Exception as e:
        logger.error(f"Sync job failed: {e}", exc_info=True)
    finally:
        db.close()

    logger.info("=" * 80)


def main():
    """Main scheduler entry point."""
    logger.info("Starting Hyperliquid TWAP Scheduler")
    logger.info(f"Cron schedule: {settings.cron_schedule}")

    # Initialize database
    init_db()

    # Create scheduler
    scheduler = BlockingScheduler()

    # Parse cron schedule (format: "minute hour day month day_of_week")
    # Example: "0 2 * * *" = daily at 2 AM
    parts = settings.cron_schedule.split()

    if len(parts) != 5:
        logger.error(f"Invalid cron schedule: {settings.cron_schedule}")
        logger.error("Expected format: 'minute hour day month day_of_week'")
        return

    # Add job with cron trigger
    scheduler.add_job(
        run_sync_job,
        trigger=CronTrigger(
            minute=parts[0],
            hour=parts[1],
            day=parts[2],
            month=parts[3],
            day_of_week=parts[4]
        ),
        id='twap_sync_job',
        name='TWAP Data Sync',
        max_instances=1,
        coalesce=True
    )

    logger.info(f"Scheduler configured. Next run: {scheduler.get_jobs()[0].next_run_time}")

    # Run once immediately on startup
    logger.info("Running initial sync...")
    run_sync_job()

    # Start scheduler
    try:
        logger.info("Scheduler started. Press Ctrl+C to exit.")
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped")


if __name__ == '__main__':
    main()
