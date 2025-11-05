# Hyperliquid TWAP Indexer API

A comprehensive open-source solution for indexing and querying Hyperliquid TWAP (Time-Weighted Average Price) orders from historical data. This tool solves the problem of limited API access (only 2000 most recent fills) by pulling complete historical data from Hyperliquid's S3 bucket and providing a robust API for tax reporting and analysis.

## 🎯 Problem Statement

When trading TWAPs on Hyperliquid:
- The native API only returns the 2000 most recent TWAP fills
- Tax reporting requires complete historical data
- No existing indexing solution for TWAP orders

This project provides a complete solution by:
1. Fetching historical TWAP data from Hyperliquid's public S3 bucket
2. Storing it in a PostgreSQL database
3. Providing a REST API for querying by wallet address and timeframe
4. Automatically syncing new data daily

## ✨ Features

- **Complete Historical Data**: Access all TWAP fills, not just the last 2000
- **Fast Queries**: Indexed database for quick lookups by wallet and timeframe
- **TWAP Grouping**: Automatically groups fills by TWAP ID with aggregated statistics
- **REST API**: Clean, documented API with OpenAPI/Swagger support
- **Docker Ready**: Easy deployment with Docker Compose
- **Automated Sync**: Daily cron job to fetch new data
- **Tax-Friendly Format**: Output designed for tax reporting platforms

## 🚀 Quick Start

### Using Docker (Recommended)

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/hyperliquid-twap-api.git
   cd hyperliquid-twap-api
   ```

2. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env if needed (default configuration works out of the box)
   ```

3. **Start services**
   ```bash
   docker-compose up -d
   ```

4. **Run initial sync**
   ```bash
   docker-compose exec api python sync.py sync --days 30
   ```

5. **Access the API**
   - API: http://localhost:8000
   - Documentation: http://localhost:8000/docs
   - Health Check: http://localhost:8000/health

### Manual Setup

1. **Install PostgreSQL**
   ```bash
   # Ubuntu/Debian
   sudo apt-get install postgresql postgresql-contrib

   # Create database
   sudo -u postgres createdb hyperliquid_twaps
   sudo -u postgres createuser twap_user -P
   ```

2. **Install Python dependencies**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your database credentials
   ```

4. **Run initial sync**
   ```bash
   python sync.py sync --days 30
   ```

5. **Start the API**
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

6. **Start the scheduler (optional)**
   ```bash
   python scheduler.py
   ```

## 📡 API Endpoints

### Get TWAP Fills for a User

```bash
GET /twaps/{user_address}
```

**Query Parameters:**
- `start_time`: Start timestamp in milliseconds (optional)
- `end_time`: End timestamp in milliseconds (optional)
- `coin`: Filter by trading pair, e.g., "BTC" (optional)
- `limit`: Maximum results (default: 1000, max: 10000)
- `offset`: Pagination offset (default: 0)

**Example:**
```bash
curl "http://localhost:8000/twaps/0x1234567890123456789012345678901234567890?start_time=1704067200000&end_time=1735689600000"
```

### Get Grouped TWAPs

```bash
GET /twaps/{user_address}/grouped
```

Returns TWAP fills grouped by TWAP ID with aggregated statistics:
- Total fills per TWAP
- Volume-weighted average price
- Total size executed
- Total fees paid
- Time range

**Example:**
```bash
curl "http://localhost:8000/twaps/0x1234567890123456789012345678901234567890/grouped"
```

### Get Specific TWAP by ID

```bash
GET /twaps/{user_address}/twap/{twap_id}
```

**Example:**
```bash
curl "http://localhost:8000/twaps/0x1234567890123456789012345678901234567890/twap/12345"
```

### Get User Statistics

```bash
GET /twaps/{user_address}/stats
```

Returns aggregated statistics:
- Total unique TWAPs
- Total fills
- Total volume
- Total fees
- List of coins traded

**Example:**
```bash
curl "http://localhost:8000/twaps/0x1234567890123456789012345678901234567890/stats"
```

### Health Check

```bash
GET /health
```

### Sync Status

```bash
GET /sync/status
```

## 🔧 CLI Tools

### Sync Data

```bash
# Sync last 30 days (default)
python sync.py sync

# Sync last 7 days
python sync.py sync --days 7

# Sync from specific date
python sync.py sync --start-date 2024-01-01
```

### List Available Data

```bash
# List all available blocks
python sync.py list

# List blocks for specific date
python sync.py list --prefix 20240115
```

## 🗄️ Database Schema

### TWAPFill Table

Stores individual TWAP fill records with the following key fields:

- `tid`: Trade ID (primary key)
- `user`: User wallet address (indexed)
- `twap_id`: TWAP order ID (indexed)
- `coin`: Trading pair
- `px`: Fill price
- `sz`: Fill size
- `side`: B (Buy) or S (Sell)
- `time`: Timestamp in milliseconds (indexed)
- `fee`: Trading fee
- And more...

### SyncState Table

Tracks synchronization status and progress.

## 🔄 Data Flow

1. **S3 Bucket**: Hyperliquid stores historical fill data at `s3://hl-mainnet-node-data/node_fills_by_block`
2. **Fetcher**: Python script downloads and decompresses LZ4-compressed JSON files
3. **Parser**: Extracts TWAP fills (identified by hash of 0x000... and presence of twapId)
4. **Database**: Stores fills in PostgreSQL with proper indexing
5. **API**: FastAPI serves data via REST endpoints
6. **Scheduler**: Daily cron job fetches latest data

## 🏗️ Architecture

```
┌─────────────────┐
│  Hyperliquid    │
│  S3 Bucket      │
│  (Public)       │
└────────┬────────┘
         │
         │ Fetch (with requester pays)
         │
         ▼
┌─────────────────┐
│   Fetcher       │
│   (Python)      │
│   - Downloads   │
│   - Decompresses│
│   - Parses      │
└────────┬────────┘
         │
         │ Store
         │
         ▼
┌─────────────────┐
│  PostgreSQL     │
│  Database       │
│  - Indexed      │
│  - Efficient    │
└────────┬────────┘
         │
         │ Query
         │
         ▼
┌─────────────────┐
│   FastAPI       │
│   REST API      │
│   - /twaps/*    │
│   - /stats      │
└─────────────────┘
         │
         │ HTTP
         │
         ▼
┌─────────────────┐
│   Tax Platform  │
│   (e.g. Awaken) │
└─────────────────┘
```

## ⚙️ Configuration

All configuration is done via environment variables (`.env` file):

```env
# Database
DATABASE_URL=postgresql://twap_user:twap_password@localhost:5432/hyperliquid_twaps

# AWS (optional - bucket is public with requester pays)
# AWS_ACCESS_KEY_ID=your_key
# AWS_SECRET_ACCESS_KEY=your_secret
# AWS_REGION=us-east-1

# API
API_HOST=0.0.0.0
API_PORT=8000

# Scheduler
CRON_ENABLED=true
CRON_SCHEDULE=0 2 * * *  # Daily at 2 AM

# Data Fetching
S3_BUCKET_NAME=hl-mainnet-node-data
S3_BUCKET_PATH=node_fills_by_block
BACKFILL_DAYS=30
```

## 💰 Cost Considerations

The Hyperliquid S3 bucket uses **requester pays** model:
- You pay for data transfer from S3
- Approximately $0.09 per GB transferred (AWS standard rates)
- Historical data size varies by date
- Ongoing daily sync costs are minimal (MBs per day)

To use the service:
1. You need an AWS account
2. Configure AWS credentials (or use IAM role if running on EC2)
3. Data transfer costs will be billed to your AWS account

## 🧪 Testing

### Test with example wallet

```bash
# Replace with actual wallet address that has TWAPs
curl "http://localhost:8000/twaps/0xYourWalletAddress/grouped"
```

### Check sync status

```bash
curl "http://localhost:8000/sync/status"
```

### View API documentation

Visit http://localhost:8000/docs for interactive API testing with Swagger UI.

## 📊 Example Response

### Grouped TWAP Response

```json
[
  {
    "twapId": 12345,
    "user": "0x1234567890123456789012345678901234567890",
    "coin": "BTC",
    "totalFills": 48,
    "totalSize": "0.5",
    "averagePrice": "42150.25",
    "totalFees": "2.50",
    "side": "B",
    "startTime": 1704067200000,
    "endTime": 1704070800000,
    "fills": [
      {
        "tid": 118906512037719,
        "user": "0x1234567890123456789012345678901234567890",
        "twapId": 12345,
        "oid": 90542681,
        "hash": "0x0000000000000000000000000000000000000000000000000000000000000000",
        "coin": "BTC",
        "px": "42150.00",
        "sz": "0.01",
        "side": "B",
        "dir": "Open Long",
        "fee": "0.05",
        "feeToken": "USDC",
        "time": 1704067230000
      }
      // ... more fills
    ]
  }
]
```

## 🤝 Contributing

This is an open-source project! Contributions are welcome:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📝 License

MIT License - feel free to use this for any purpose, including commercial tax platforms.

## 🙏 Acknowledgments

- Built for the Hyperliquid community
- Inspired by the need for better tax reporting tools
- Thanks to Hyperliquid for providing public S3 bucket access

## 📧 Support

For issues, questions, or feature requests:
- Open an issue on GitHub
- Contact the maintainers

## 🔮 Future Enhancements

- [ ] Support for multiple chains/networks
- [ ] Real-time websocket updates
- [ ] CSV export functionality
- [ ] Integration examples for popular tax platforms
- [ ] Performance metrics and monitoring
- [ ] Historical price data integration

## ⚠️ Disclaimer

This software is provided as-is for informational and tax reporting purposes. Always verify data accuracy with official sources. Not financial or tax advice.

---

Built with ❤️ for the Hyperliquid community
