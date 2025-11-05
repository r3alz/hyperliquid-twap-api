"""S3 data fetcher for Hyperliquid TWAP fills."""
import boto3
import json
import lz4.frame
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
import logging

from app.config import settings
from app.models import TWAPFill, SyncState

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HyperliquidFetcher:
    """Fetcher for Hyperliquid TWAP data from S3."""

    def __init__(self):
        """Initialize the fetcher with S3 client."""
        self.s3_client = self._init_s3_client()
        self.bucket_name = settings.s3_bucket_name
        self.bucket_path = settings.s3_bucket_path

    def _init_s3_client(self):
        """Initialize S3 client with optional credentials."""
        config = {
            'region_name': settings.aws_region
        }

        if settings.aws_access_key_id and settings.aws_secret_access_key:
            config['aws_access_key_id'] = settings.aws_access_key_id
            config['aws_secret_access_key'] = settings.aws_secret_access_key

        return boto3.client('s3', **config)

    def list_available_blocks(self, prefix: str = "") -> List[str]:
        """List available block files in S3."""
        try:
            full_prefix = f"{self.bucket_path}/{prefix}" if prefix else self.bucket_path

            paginator = self.s3_client.get_paginator('list_objects_v2')
            pages = paginator.paginate(
                Bucket=self.bucket_name,
                Prefix=full_prefix,
                RequestPayer='requester'
            )

            files = []
            for page in pages:
                if 'Contents' in page:
                    for obj in page['Contents']:
                        if obj['Key'].endswith('.json.lz4') or obj['Key'].endswith('.json'):
                            files.append(obj['Key'])

            return sorted(files)
        except Exception as e:
            logger.error(f"Error listing S3 objects: {e}")
            return []

    def fetch_block_data(self, s3_key: str) -> Optional[List[Dict[str, Any]]]:
        """Fetch and decompress block data from S3."""
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=s3_key,
                RequestPayer='requester'
            )

            data = response['Body'].read()

            # Decompress if LZ4 compressed
            if s3_key.endswith('.lz4'):
                try:
                    data = lz4.frame.decompress(data)
                except Exception as e:
                    logger.warning(f"LZ4 decompression failed for {s3_key}: {e}, trying as plain JSON")

            # Parse JSON - could be JSONL (one JSON object per line) or JSON array
            content = data.decode('utf-8')
            fills = []

            # Try parsing as JSONL first
            for line in content.strip().split('\n'):
                if line.strip():
                    try:
                        fills.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass

            # If no fills found, try parsing as JSON array
            if not fills:
                try:
                    fills = json.loads(content)
                    if not isinstance(fills, list):
                        fills = [fills]
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse JSON from {s3_key}: {e}")
                    return None

            return fills

        except Exception as e:
            logger.error(f"Error fetching block data from {s3_key}: {e}")
            return None

    def extract_twap_fills(self, fills: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract only TWAP fills from the fills data."""
        twap_fills = []

        for item in fills:
            # Handle different data structures
            fill_data = item.get('fill', item)

            # Check if this is a TWAP fill (hash is all zeros and has twapId)
            hash_value = fill_data.get('hash', '')
            twap_id = item.get('twapId') or fill_data.get('twapId')

            is_twap = (
                hash_value == '0x0000000000000000000000000000000000000000000000000000000000000000'
                or twap_id is not None
            )

            if is_twap:
                # Normalize the structure
                normalized = {
                    'tid': fill_data.get('tid'),
                    'user': item.get('user') or fill_data.get('user'),
                    'twapId': twap_id,
                    'oid': fill_data.get('oid'),
                    'hash': hash_value,
                    'coin': fill_data.get('coin'),
                    'px': fill_data.get('px'),
                    'sz': fill_data.get('sz'),
                    'side': fill_data.get('side'),
                    'dir': fill_data.get('dir'),
                    'closedPnl': fill_data.get('closedPnl'),
                    'startPosition': fill_data.get('startPosition'),
                    'fee': fill_data.get('fee'),
                    'feeToken': fill_data.get('feeToken'),
                    'crossed': fill_data.get('crossed'),
                    'time': fill_data.get('time'),
                }

                # Only include if we have required fields
                if normalized['tid'] and normalized['twapId'] and normalized['user']:
                    twap_fills.append(normalized)

        return twap_fills

    def store_twap_fills(
        self,
        db: Session,
        twap_fills: List[Dict[str, Any]],
        block_number: Optional[int] = None
    ) -> int:
        """Store TWAP fills in the database."""
        stored_count = 0
        current_time = datetime.utcnow()

        for fill in twap_fills:
            try:
                # Check if fill already exists
                existing = db.query(TWAPFill).filter(
                    TWAPFill.tid == fill['tid']
                ).first()

                if existing:
                    continue  # Skip duplicates

                # Create new fill record
                db_fill = TWAPFill(
                    tid=fill['tid'],
                    user=fill['user'],
                    twap_id=fill['twapId'],
                    oid=fill['oid'],
                    hash=fill['hash'],
                    coin=fill['coin'],
                    px=fill['px'],
                    sz=fill['sz'],
                    side=fill['side'],
                    dir=fill.get('dir'),
                    closed_pnl=fill.get('closedPnl'),
                    start_position=fill.get('startPosition'),
                    fee=fill.get('fee'),
                    fee_token=fill.get('feeToken'),
                    crossed=fill.get('crossed'),
                    time=fill['time'],
                    block_number=block_number,
                    fetched_at=current_time
                )

                db.add(db_fill)
                stored_count += 1

            except Exception as e:
                logger.error(f"Error storing fill {fill.get('tid')}: {e}")
                continue

        try:
            db.commit()
            logger.info(f"Stored {stored_count} new TWAP fills")
        except Exception as e:
            db.rollback()
            logger.error(f"Error committing fills: {e}")
            raise

        return stored_count

    def sync_historical_data(
        self,
        db: Session,
        days_back: int = 30,
        start_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Sync historical data from S3."""
        logger.info(f"Starting historical sync for {days_back} days back")

        if start_date is None:
            start_date = datetime.utcnow() - timedelta(days=days_back)

        end_date = datetime.utcnow()
        current_date = start_date

        total_files_processed = 0
        total_fills_stored = 0
        errors = []

        while current_date <= end_date:
            date_str = current_date.strftime('%Y%m%d')
            logger.info(f"Processing date: {date_str}")

            # List all files for this date
            files = self.list_available_blocks(prefix=date_str)

            for file_key in files:
                try:
                    logger.info(f"Processing file: {file_key}")

                    # Fetch block data
                    block_data = self.fetch_block_data(file_key)

                    if block_data:
                        # Extract TWAP fills
                        twap_fills = self.extract_twap_fills(block_data)

                        # Extract block number from filename if possible
                        block_number = None
                        try:
                            # Filename format might be like: node_fills_by_block/20240101/12345.json.lz4
                            parts = file_key.split('/')
                            if len(parts) > 2:
                                block_number = int(parts[-1].split('.')[0])
                        except:
                            pass

                        # Store in database
                        if twap_fills:
                            count = self.store_twap_fills(db, twap_fills, block_number)
                            total_fills_stored += count
                            logger.info(f"Stored {count} TWAP fills from {file_key}")

                        total_files_processed += 1

                except Exception as e:
                    error_msg = f"Error processing {file_key}: {e}"
                    logger.error(error_msg)
                    errors.append(error_msg)

            current_date += timedelta(days=1)

        # Update sync state
        sync_state = SyncState(
            last_synced_date=end_date.strftime('%Y-%m-%d'),
            last_sync_time=datetime.utcnow(),
            status='success' if not errors else 'partial_success',
            error_message='; '.join(errors[:5]) if errors else None
        )
        db.add(sync_state)
        db.commit()

        return {
            'files_processed': total_files_processed,
            'fills_stored': total_fills_stored,
            'errors': errors,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat()
        }
