#!/usr/bin/env python3
"""CLI tool for syncing TWAP data from Hyperliquid S3 bucket."""
import argparse
import logging
from datetime import datetime, timedelta

from app.database import SessionLocal, init_db
from app.fetcher import HyperliquidFetcher
from app.config import settings

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def sync_data(days_back: int = None, start_date: str = None):
    """Sync TWAP data from S3."""
    logger.info("Starting TWAP data sync...")

    # Initialize database
    init_db()

    # Create database session
    db = SessionLocal()

    try:
        # Initialize fetcher
        fetcher = HyperliquidFetcher()

        # Parse start date if provided
        start_dt = None
        if start_date:
            try:
                start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            except ValueError:
                logger.error(f"Invalid date format: {start_date}. Use YYYY-MM-DD")
                return

        # Use configured backfill days if not specified
        if days_back is None:
            days_back = settings.backfill_days

        # Sync historical data
        result = fetcher.sync_historical_data(
            db=db,
            days_back=days_back,
            start_date=start_dt
        )

        logger.info(f"Sync completed successfully!")
        logger.info(f"Files processed: {result['files_processed']}")
        logger.info(f"Fills stored: {result['fills_stored']}")
        logger.info(f"Date range: {result['start_date']} to {result['end_date']}")

        if result['errors']:
            logger.warning(f"Encountered {len(result['errors'])} errors:")
            for error in result['errors'][:10]:  # Show first 10 errors
                logger.warning(f"  - {error}")

    except Exception as e:
        logger.error(f"Sync failed: {e}", exc_info=True)
        raise
    finally:
        db.close()


def list_blocks(prefix: str = ""):
    """List available block files in S3."""
    logger.info(f"Listing blocks with prefix: {prefix or '(none)'}")

    try:
        fetcher = HyperliquidFetcher()
        files = fetcher.list_available_blocks(prefix=prefix)

        logger.info(f"Found {len(files)} files:")
        for file_path in files[:50]:  # Show first 50
            logger.info(f"  {file_path}")

        if len(files) > 50:
            logger.info(f"  ... and {len(files) - 50} more")

    except Exception as e:
        logger.error(f"Failed to list blocks: {e}", exc_info=True)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Hyperliquid TWAP Data Sync Tool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Sync last 30 days (default)
  python sync.py sync

  # Sync last 7 days
  python sync.py sync --days 7

  # Sync from specific date
  python sync.py sync --start-date 2024-01-01

  # List available blocks
  python sync.py list

  # List blocks for specific date
  python sync.py list --prefix 20240115
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    # Sync command
    sync_parser = subparsers.add_parser('sync', help='Sync TWAP data from S3')
    sync_parser.add_argument(
        '--days',
        type=int,
        help=f'Number of days to sync (default: {settings.backfill_days})'
    )
    sync_parser.add_argument(
        '--start-date',
        type=str,
        help='Start date for sync (YYYY-MM-DD)'
    )

    # List command
    list_parser = subparsers.add_parser('list', help='List available blocks in S3')
    list_parser.add_argument(
        '--prefix',
        type=str,
        default='',
        help='Prefix to filter files (e.g., date like 20240115)'
    )

    args = parser.parse_args()

    if args.command == 'sync':
        sync_data(days_back=args.days, start_date=args.start_date)
    elif args.command == 'list':
        list_blocks(prefix=args.prefix)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
