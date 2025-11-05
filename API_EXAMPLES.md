# API Usage Examples

This document provides detailed examples of how to use the Hyperliquid TWAP Indexer API.

## Table of Contents

- [Authentication](#authentication)
- [Basic Queries](#basic-queries)
- [Filtering and Pagination](#filtering-and-pagination)
- [Grouped TWAPs](#grouped-twaps)
- [Statistics](#statistics)
- [Integration Examples](#integration-examples)

## Authentication

The API currently does not require authentication. All endpoints are publicly accessible.

## Basic Queries

### Get All TWAPs for a User

```bash
curl -X GET "http://localhost:8000/twaps/0x1234567890123456789012345678901234567890" \
  -H "accept: application/json"
```

**Python Example:**

```python
import requests

user_address = "0x1234567890123456789012345678901234567890"
response = requests.get(f"http://localhost:8000/twaps/{user_address}")

if response.status_code == 200:
    fills = response.json()
    print(f"Found {len(fills)} TWAP fills")
    for fill in fills:
        print(f"TWAP {fill['twapId']}: {fill['sz']} {fill['coin']} @ ${fill['px']}")
else:
    print(f"Error: {response.status_code}")
```

**JavaScript Example:**

```javascript
const userAddress = "0x1234567890123456789012345678901234567890";

fetch(`http://localhost:8000/twaps/${userAddress}`)
  .then(response => response.json())
  .then(fills => {
    console.log(`Found ${fills.length} TWAP fills`);
    fills.forEach(fill => {
      console.log(`TWAP ${fill.twapId}: ${fill.sz} ${fill.coin} @ $${fill.px}`);
    });
  })
  .catch(error => console.error('Error:', error));
```

## Filtering and Pagination

### Filter by Time Range

Get TWAPs from January 1, 2024 to January 31, 2024:

```bash
START_TIME=$(($(date -d "2024-01-01" +%s) * 1000))
END_TIME=$(($(date -d "2024-02-01" +%s) * 1000))

curl -X GET "http://localhost:8000/twaps/0x1234567890123456789012345678901234567890?start_time=${START_TIME}&end_time=${END_TIME}"
```

**Python Example:**

```python
from datetime import datetime
import requests

user_address = "0x1234567890123456789012345678901234567890"
start_time = int(datetime(2024, 1, 1).timestamp() * 1000)
end_time = int(datetime(2024, 2, 1).timestamp() * 1000)

response = requests.get(
    f"http://localhost:8000/twaps/{user_address}",
    params={
        "start_time": start_time,
        "end_time": end_time
    }
)

fills = response.json()
print(f"Found {len(fills)} fills in January 2024")
```

### Filter by Coin

Get only BTC TWAPs:

```bash
curl -X GET "http://localhost:8000/twaps/0x1234567890123456789012345678901234567890?coin=BTC"
```

### Pagination

Get results in batches:

```bash
# First page (0-999)
curl -X GET "http://localhost:8000/twaps/0x1234567890123456789012345678901234567890?limit=1000&offset=0"

# Second page (1000-1999)
curl -X GET "http://localhost:8000/twaps/0x1234567890123456789012345678901234567890?limit=1000&offset=1000"
```

**Python Pagination Example:**

```python
import requests

def get_all_twaps(user_address, batch_size=1000):
    """Fetch all TWAP fills using pagination."""
    all_fills = []
    offset = 0

    while True:
        response = requests.get(
            f"http://localhost:8000/twaps/{user_address}",
            params={"limit": batch_size, "offset": offset}
        )

        fills = response.json()
        if not fills:
            break

        all_fills.extend(fills)
        offset += batch_size

        print(f"Fetched {len(fills)} fills (total: {len(all_fills)})")

        if len(fills) < batch_size:
            break

    return all_fills

# Usage
user_address = "0x1234567890123456789012345678901234567890"
all_fills = get_all_twaps(user_address)
print(f"Total fills: {len(all_fills)}")
```

## Grouped TWAPs

### Get TWAPs Grouped by TWAP ID

```bash
curl -X GET "http://localhost:8000/twaps/0x1234567890123456789012345678901234567890/grouped"
```

**Python Example - Calculate Total Trading Volume:**

```python
import requests
from decimal import Decimal

user_address = "0x1234567890123456789012345678901234567890"
response = requests.get(f"http://localhost:8000/twaps/{user_address}/grouped")

grouped_twaps = response.json()

total_volume = Decimal('0')
total_fees = Decimal('0')

for twap in grouped_twaps:
    size = Decimal(twap['totalSize'])
    avg_price = Decimal(twap['averagePrice'])
    volume = size * avg_price

    total_volume += volume
    total_fees += Decimal(twap['totalFees'])

    print(f"TWAP {twap['twapId']}: {twap['coin']}")
    print(f"  Fills: {twap['totalFills']}")
    print(f"  Size: {twap['totalSize']}")
    print(f"  Avg Price: ${twap['averagePrice']}")
    print(f"  Volume: ${volume:.2f}")
    print(f"  Fees: ${twap['totalFees']}")
    print()

print(f"Total Volume: ${total_volume:.2f}")
print(f"Total Fees: ${total_fees:.2f}")
```

### Get Specific TWAP by ID

```bash
curl -X GET "http://localhost:8000/twaps/0x1234567890123456789012345678901234567890/twap/12345"
```

## Statistics

### Get User Trading Statistics

```bash
curl -X GET "http://localhost:8000/twaps/0x1234567890123456789012345678901234567890/stats"
```

**Response Example:**

```json
{
  "totalTwaps": 45,
  "totalFills": 2160,
  "totalVolume": "125430.50",
  "totalFees": "125.43",
  "coins": ["BTC", "ETH", "SOL", "ARB"]
}
```

**Python Example:**

```python
import requests

user_address = "0x1234567890123456789012345678901234567890"
response = requests.get(f"http://localhost:8000/twaps/{user_address}/stats")

stats = response.json()

print(f"Trading Statistics for {user_address}")
print(f"=" * 60)
print(f"Total TWAP Orders: {stats['totalTwaps']}")
print(f"Total Fills: {stats['totalFills']}")
print(f"Total Volume: ${stats['totalVolume']}")
print(f"Total Fees Paid: ${stats['totalFees']}")
print(f"Assets Traded: {', '.join(stats['coins'])}")
print(f"Average Fills per TWAP: {stats['totalFills'] / stats['totalTwaps']:.1f}")
```

## Integration Examples

### Export to CSV for Tax Software

```python
import requests
import csv
from datetime import datetime

def export_twaps_to_csv(user_address, output_file, year=2024):
    """Export TWAPs to CSV format for tax reporting."""

    # Get date range for the year
    start_time = int(datetime(year, 1, 1).timestamp() * 1000)
    end_time = int(datetime(year + 1, 1, 1).timestamp() * 1000)

    # Fetch grouped TWAPs
    response = requests.get(
        f"http://localhost:8000/twaps/{user_address}/grouped",
        params={"start_time": start_time, "end_time": end_time}
    )

    grouped_twaps = response.json()

    # Write to CSV
    with open(output_file, 'w', newline='') as csvfile:
        fieldnames = [
            'TWAP_ID', 'Coin', 'Side', 'Total_Size', 'Avg_Price',
            'Total_Value', 'Total_Fees', 'Start_Time', 'End_Time',
            'Num_Fills'
        ]
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

        writer.writeheader()
        for twap in grouped_twaps:
            from decimal import Decimal
            size = Decimal(twap['totalSize'])
            price = Decimal(twap['averagePrice'])
            value = size * price

            side = 'Buy' if twap['side'] == 'B' else 'Sell'

            writer.writerow({
                'TWAP_ID': twap['twapId'],
                'Coin': twap['coin'],
                'Side': side,
                'Total_Size': twap['totalSize'],
                'Avg_Price': twap['averagePrice'],
                'Total_Value': str(value),
                'Total_Fees': twap['totalFees'],
                'Start_Time': datetime.fromtimestamp(twap['startTime'] / 1000).isoformat(),
                'End_Time': datetime.fromtimestamp(twap['endTime'] / 1000).isoformat(),
                'Num_Fills': twap['totalFills']
            })

    print(f"Exported {len(grouped_twaps)} TWAPs to {output_file}")

# Usage
export_twaps_to_csv(
    "0x1234567890123456789012345678901234567890",
    "twaps_2024.csv",
    year=2024
)
```

### Calculate PnL by Asset

```python
import requests
from decimal import Decimal
from collections import defaultdict

def calculate_pnl_by_asset(user_address):
    """Calculate realized PnL by asset from TWAP fills."""

    response = requests.get(f"http://localhost:8000/twaps/{user_address}")
    fills = response.json()

    pnl_by_asset = defaultdict(lambda: Decimal('0'))

    for fill in fills:
        if fill['closedPnl']:
            pnl = Decimal(fill['closedPnl'])
            coin = fill['coin']
            pnl_by_asset[coin] += pnl

    print("Realized PnL by Asset:")
    print("=" * 40)

    total_pnl = Decimal('0')
    for coin, pnl in sorted(pnl_by_asset.items()):
        print(f"{coin:10s}: ${pnl:>15.2f}")
        total_pnl += pnl

    print("=" * 40)
    print(f"{'Total':10s}: ${total_pnl:>15.2f}")

    return dict(pnl_by_asset)

# Usage
calculate_pnl_by_asset("0x1234567890123456789012345678901234567890")
```

### Monthly Trading Report

```python
import requests
from datetime import datetime, timedelta
from collections import defaultdict
from decimal import Decimal

def generate_monthly_report(user_address, year, month):
    """Generate a monthly trading report."""

    # Calculate date range
    start_date = datetime(year, month, 1)
    if month == 12:
        end_date = datetime(year + 1, 1, 1)
    else:
        end_date = datetime(year, month + 1, 1)

    start_time = int(start_date.timestamp() * 1000)
    end_time = int(end_date.timestamp() * 1000)

    # Fetch data
    response = requests.get(
        f"http://localhost:8000/twaps/{user_address}/grouped",
        params={"start_time": start_time, "end_time": end_time}
    )

    grouped_twaps = response.json()

    # Analyze data
    stats_by_coin = defaultdict(lambda: {
        'count': 0,
        'volume': Decimal('0'),
        'fees': Decimal('0')
    })

    for twap in grouped_twaps:
        coin = twap['coin']
        size = Decimal(twap['totalSize'])
        price = Decimal(twap['averagePrice'])
        volume = size * price

        stats_by_coin[coin]['count'] += 1
        stats_by_coin[coin]['volume'] += volume
        stats_by_coin[coin]['fees'] += Decimal(twap['totalFees'])

    # Print report
    print(f"\n{'=' * 60}")
    print(f"Monthly Trading Report: {start_date.strftime('%B %Y')}")
    print(f"{'=' * 60}\n")

    print(f"Total TWAP Orders: {len(grouped_twaps)}")
    print(f"\nBreakdown by Asset:")
    print(f"{'-' * 60}")
    print(f"{'Asset':<10} {'TWAPs':>8} {'Volume':>15} {'Fees':>12}")
    print(f"{'-' * 60}")

    total_volume = Decimal('0')
    total_fees = Decimal('0')

    for coin in sorted(stats_by_coin.keys()):
        stats = stats_by_coin[coin]
        print(f"{coin:<10} {stats['count']:>8} ${stats['volume']:>14.2f} ${stats['fees']:>11.2f}")
        total_volume += stats['volume']
        total_fees += stats['fees']

    print(f"{'-' * 60}")
    print(f"{'TOTAL':<10} {len(grouped_twaps):>8} ${total_volume:>14.2f} ${total_fees:>11.2f}")
    print(f"{'=' * 60}\n")

# Usage
generate_monthly_report(
    "0x1234567890123456789012345678901234567890",
    year=2024,
    month=1
)
```

### Health Check and Monitoring

```python
import requests
from datetime import datetime, timedelta

def check_api_health():
    """Check API health and sync status."""

    # Health check
    health_response = requests.get("http://localhost:8000/health")
    health = health_response.json()

    print("API Health Check")
    print("=" * 50)
    print(f"Status: {health['status']}")
    print(f"Database: {health['database']}")
    print(f"Total Fills Indexed: {health['totalFills']:,}")

    if health['lastSync']:
        last_sync = datetime.fromisoformat(health['lastSync'].replace('Z', '+00:00'))
        time_since_sync = datetime.now() - last_sync
        print(f"Last Sync: {last_sync.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Time Since Last Sync: {time_since_sync}")

        # Warn if sync is stale
        if time_since_sync > timedelta(days=2):
            print("⚠️  WARNING: Data may be stale (last sync > 2 days ago)")

    # Sync status
    sync_response = requests.get("http://localhost:8000/sync/status")
    sync = sync_response.json()

    print(f"\nSync Status: {sync.get('status', 'Unknown')}")
    if sync.get('errorMessage'):
        print(f"Last Error: {sync['errorMessage']}")

    print("=" * 50)

# Usage
check_api_health()
```

## Error Handling

### Handle API Errors Gracefully

```python
import requests
from requests.exceptions import RequestException

def safe_api_call(user_address):
    """Make API call with proper error handling."""

    try:
        response = requests.get(
            f"http://localhost:8000/twaps/{user_address}",
            timeout=30
        )

        response.raise_for_status()  # Raise exception for 4xx/5xx status codes

        return response.json()

    except requests.exceptions.Timeout:
        print("Error: Request timed out")
        return None

    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to API")
        return None

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            print(f"No data found for address {user_address}")
        else:
            print(f"HTTP Error: {e.response.status_code}")
        return None

    except RequestException as e:
        print(f"Request failed: {e}")
        return None

    except ValueError as e:
        print(f"Invalid JSON response: {e}")
        return None

# Usage
fills = safe_api_call("0x1234567890123456789012345678901234567890")
if fills:
    print(f"Successfully retrieved {len(fills)} fills")
```

## Rate Limiting Considerations

Currently, the API does not implement rate limiting, but it's good practice to:

1. Add delays between requests when fetching data for multiple users
2. Use pagination for large datasets
3. Cache responses when appropriate
4. Handle retries with exponential backoff

```python
import time
import requests

def fetch_with_retry(url, max_retries=3, backoff=2):
    """Fetch with exponential backoff retry."""

    for attempt in range(max_retries):
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            if attempt == max_retries - 1:
                raise

            wait_time = backoff ** attempt
            print(f"Request failed, retrying in {wait_time}s...")
            time.sleep(wait_time)
```

---

For more examples and detailed API documentation, visit the interactive docs at http://localhost:8000/docs
