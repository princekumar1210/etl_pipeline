# ETL Pipeline - Complete Data Integration System

A production-ready, Dockerized ETL (Extract, Transform, Load) pipeline with a REST API backend. Ingests data from API and CSV sources, normalizes using Pydantic validation, stores in PostgreSQL, and exposes data via RESTful endpoints with comprehensive filtering and pagination.

## 🎯 Features

### Core ETL
- ✅ **Dual Data Sources**: API and CSV ingestion
- ✅ **Incremental Processing**: Only processes new/updated data
- ✅ **Data Validation**: Pydantic-based schema validation and type cleaning
- ✅ **Raw Data Storage**: Maintains raw data copies for audit trails
- ✅ **Deduplication**: Hash-based duplicate detection
- ✅ **Connection Pooling**: Optimized database connections
- ✅ **Retry Logic**: Automatic retry with exponential backoff
- ✅ **Comprehensive Logging**: File and console logging with rotation
- ✅ **Batch Processing**: Memory-efficient batch operations
- ✅ **Secure Auth**: Environment variable-based credential management

### Backend API
- ✅ **REST Endpoints**: `/data`, `/health`, `/stats`
- ✅ **Pagination**: Configurable page size (1-100 records)
- ✅ **Advanced Filtering**: By source, email, city, country, full-text search
- ✅ **Sorting**: By name, created_at, updated_at (asc/desc)
- ✅ **Request Tracking**: Unique request IDs + latency metrics
- ✅ **Health Monitoring**: DB connectivity + ETL status
- ✅ **FastAPI with OpenAPI**: Auto-generated documentation at `/docs`

### Docker & Deployment
- ✅ **Docker Compose**: PostgreSQL + API service orchestration
- ✅ **Make Commands**: Simple `make up/down/test` operations
- ✅ **Health Checks**: Automatic service health monitoring
- ✅ **Volume Management**: Data persistence across restarts

### Testing
- ✅ **Unit Tests**: Models, validation, connectors
- ✅ **Integration Tests**: ETL pipeline, database operations
- ✅ **API Tests**: Endpoint functionality, filtering, pagination
- ✅ **Error Scenarios**: Invalid input, missing data, deduplication

## Project Structure

```
etl_pipeline/
├── src/
│   ├── connectors/          # Data source connectors
│   │   ├── api_connector.py
│   │   └── csv_connector.py
│   ├── models/              # Pydantic schemas
│   │   └── schemas.py
│   ├── database/            # Database layer
│   │   ├── db.py
│   │   └── models.py
│   ├── config.py            # Configuration management
│   ├── logger.py            # Logging setup
│   └── pipeline.py          # Main orchestration
├── config/                  # Configuration files
├── data/                    # Data directory
├── tests/                   # Test suite
├── main.py                  # Entry point
├── requirements.txt         # Python dependencies
├── .env.example            # Environment template
└── README.md
```

## 🚀 Quick Start

### Using Docker (Recommended)

```bash
# Start all services
make up

# Run tests
make test

# View logs
make logs

# Stop services
make down
```

**That's it!** The system automatically:
- Starts PostgreSQL database
- Initializes tables and schema
- Runs the ETL pipeline
- Starts the REST API on port 8000

### Access Points
- **API Documentation**: http://localhost:8000/docs
- **Data Endpoint**: http://localhost:8000/data
- **Health Check**: http://localhost:8000/health
- **Statistics**: http://localhost:8000/stats

### Manual Setup (Without Docker)

1. **Navigate to project**:
```bash
cd c:\Users\Prince\Downloads\project\etl_pipeline
```

2. **Create virtual environment & install**:
```bash
python -m venv venv
venv\Scripts\activate  # Windows
# or
source venv/bin/activate  # macOS/Linux

pip install -r requirements.txt
```

3. **Configure environment**:
```bash
copy .env.example .env
```

Edit `.env` with your PostgreSQL credentials and API key:
```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=etl_db
DB_USER=postgres
DB_PASSWORD=your_password

API_KEY=your_api_key_here
API_BASE_URL=https://api.example.com
CSV_SOURCE_PATH=data/sample.csv
```

4. **Create PostgreSQL database**:
```bash
psql -U postgres
CREATE DATABASE etl_db;
```

5. **Run ETL pipeline**:
```bash
python main.py
```

6. **Start API service** (in separate terminal):
```bash
python -m uvicorn src.api:app --host 0.0.0.0 --port 8000
```

## 📋 Make Commands

Run commands with `make <command>`:

```bash
# Service Management
make up              # Start Docker services
make down            # Stop Docker services
make restart         # Restart services
make clean           # Remove containers and volumes

# Testing
make test            # Run all tests
make test-unit       # Unit tests only
make test-integration # Integration tests only
make test-api        # API endpoint tests

# Utilities
make logs            # View container logs
make shell           # Enter container shell
make db-shell        # Connect to PostgreSQL
make api-docs        # Open API documentation
make health          # Check system health
make stats           # Get ETL statistics
make query           # Query sample data
```

## 📊 API Endpoints

### GET `/data` - Retrieve Data with Filtering

**Query Parameters:**
- `page` (int, default=1): Page number
- `page_size` (int, default=10, max=100): Records per page
- `source_type` (string): Filter by "api" or "csv"
- `email` (string): Partial email match
- `city` (string): City name filter
- `country` (string): Country name filter
- `search` (string): Full-text search (name/email/organization)
- `sort_by` (string): "name", "created_at", "updated_at" (default: "updated_at")
- `sort_order` (string): "asc" or "desc" (default: "desc")

**Example Requests:**
```bash
# Get first page
curl http://localhost:8000/data

# Filter by country with pagination
curl "http://localhost:8000/data?country=USA&page=1&page_size=20"

# Full-text search sorted by name
curl "http://localhost:8000/data?search=acme&sort_by=name&sort_order=asc"

# Filter by source and city
curl "http://localhost:8000/data?source_type=api&city=New York"
```

**Response:**
```json
{
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2024-12-27T10:30:45.123456",
  "api_latency_ms": 45,
  "pagination": {
    "page": 1,
    "page_size": 10,
    "total_count": 1000,
    "total_pages": 100,
    "has_next": true,
    "has_previous": false
  },
  "filters": {
    "source_type": null,
    "email": null,
    "city": null,
    "country": "USA",
    "search": null
  },
  "sort": {
    "by": "updated_at",
    "order": "desc"
  },
  "data": [
    {
      "id": "uuid-123",
      "name": "John Doe",
      "email": "john@example.com",
      "phone": "555-0101",
      "city": "New York",
      "country": "USA",
      "organization": "Acme Corp",
      "source_type": "api",
      "created_at": "2024-01-15T10:00:00",
      "updated_at": "2024-01-15T10:00:00"
    }
  ]
}
```

### GET `/health` - System Health Check

Returns database connectivity and ETL status.

**Example Request:**
```bash
curl http://localhost:8000/health
```

**Response:**
```json
{
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "healthy",
  "timestamp": "2024-12-27T10:30:45.123456",
  "database": {
    "connected": true,
    "message": "PostgreSQL connection successful"
  },
  "etl": {
    "last_run": "2024-12-27T09:15:30",
    "last_status": "completed",
    "records_processed": 150
  },
  "api_latency_ms": 12
}
```

### GET `/stats` - Pipeline Statistics

Returns aggregated data statistics.

**Example Request:**
```bash
curl http://localhost:8000/stats
```

**Response:**
```json
{
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "api_latency_ms": 25,
  "data": {
    "total_records": 1000,
    "by_source": {
      "api": 600,
      "csv": 400
    },
    "by_country": {
      "USA": 800,
      "Canada": 150,
      "Mexico": 50
    }
  }
}
```

## 🏗️ Architecture

### Project Structure

```
etl_pipeline/
├── src/
│   ├── api.py                  # FastAPI backend service
│   ├── pipeline.py             # ETL orchestration
│   ├── config.py               # Configuration management
│   ├── logger.py               # Logging setup
│   ├── connectors/
│   │   ├── api_connector.py   # API data source
│   │   └── csv_connector.py   # CSV data source
│   ├── models/
│   │   └── schemas.py         # Pydantic validation
│   └── database/
│       ├── db.py              # Connection management
│       └── models.py          # ORM definitions
├── tests/
│   ├── test_models.py         # Schema validation tests
│   ├── test_connectors.py     # Connector tests
│   ├── test_api.py            # API endpoint tests
│   └── test_integration.py    # ETL integration tests
├── data/
│   └── sample.csv             # Sample data file
├── main.py                    # Entry point
├── Dockerfile                 # Container image
├── docker-compose.yml         # Service orchestration
├── Makefile                   # Build automation
├── requirements.txt           # Python dependencies
├── init.sql                   # Database initialization
└── README.md                  # This file
```

### Data Flow

```
API Source ──────┐
                 ├──> Raw Data Storage ──> Validation ──> Normalized Storage
CSV Source ──────┘
                   (Deduplication)
                   (Incremental State Tracking)
                   (Status Recording)
                        │
                        └──> REST API
                             ├── /data (Filtered, Paginated)
                             ├── /health (DB + ETL Status)
                             └── /stats (Aggregated Stats)
```

### Database Schema

#### `raw_data` - Unmodified source records
```sql
CREATE TABLE raw_data (
    id VARCHAR PRIMARY KEY,
    source_type VARCHAR(20),           -- 'api' or 'csv'
    source_id VARCHAR(255),            -- Record ID from source
    raw_data JSONB,                    -- Complete original record
    ingestion_timestamp TIMESTAMP,
    ingestion_batch_id VARCHAR(100),   -- Batch identifier
    raw_record_hash VARCHAR(64)        -- SHA256 for deduplication
);
```

#### `normalized_data` - Unified schema
```sql
CREATE TABLE normalized_data (
    id VARCHAR PRIMARY KEY,
    name VARCHAR(255),
    email VARCHAR(255),
    phone VARCHAR(50),
    address VARCHAR(500),
    city VARCHAR(100),
    state VARCHAR(100),
    country VARCHAR(100),
    postal_code VARCHAR(20),
    organization VARCHAR(255),
    source_type VARCHAR(20),
    source_id VARCHAR(255),
    external_id VARCHAR(255) UNIQUE,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    metadata JSONB
);
```

#### `ingestion_status` - Pipeline execution tracking
```sql
CREATE TABLE ingestion_status (
    batch_id VARCHAR(100) PRIMARY KEY,
    source_type VARCHAR(20),
    total_records INTEGER,
    successfully_processed INTEGER,
    failed_records INTEGER,
    skipped_duplicates INTEGER,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    status VARCHAR(50),                -- 'pending', 'processing', 'completed', 'failed'
    error_message TEXT
);
```

#### `incremental_state` - Processing checkpoint
```sql
CREATE TABLE incremental_state (
    id VARCHAR PRIMARY KEY,
    source_type VARCHAR(20) UNIQUE,
    last_processed_timestamp TIMESTAMP, -- For incremental fetches
    last_processed_id VARCHAR(255),
    last_successful_batch VARCHAR(100),
    checkpoint_data JSONB,
    updated_at TIMESTAMP
);
```

## ⚙️ Configuration

### Environment Variables

Create `.env` file (copy from `.env.example`):

```bash
# Database
DB_HOST=localhost
DB_PORT=5432
DB_NAME=etl_db
DB_USER=postgres
DB_PASSWORD=postgres_password

# API
API_KEY=your_secure_api_key_here
API_BASE_URL=https://api.example.com

# Application
CSV_SOURCE_PATH=data/sample.csv
LOG_LEVEL=INFO              # DEBUG, INFO, WARNING, ERROR
BATCH_SIZE=1000            # Records per commit
MAX_RETRIES=3              # API retry attempts
RETRY_DELAY=5              # Seconds between retries
```

### Docker Customization

Edit `docker-compose.yml` to:
- Change PostgreSQL version
- Modify port mappings
- Update API key via environment
- Adjust volume mounts

## 🧪 Testing

### Run All Tests
```bash
make test
```

### Run Specific Test Suite
```bash
# Unit tests (models, validation, connectors)
make test-unit

# Integration tests (ETL pipeline, database)
make test-integration

# API endpoint tests
make test-api
```

### Test Coverage

**Unit Tests** (`test_models.py`, `test_connectors.py`):
- ✅ CSV connector file validation
- ✅ Data validation (email, name, postal code)
- ✅ Record hash calculation
- ✅ Field normalization
- ✅ Error handling (invalid files, missing data)

**Integration Tests** (`test_integration.py`):
- ✅ Pipeline initialization
- ✅ Database connectivity
- ✅ Raw data storage
- ✅ Data normalization
- ✅ Deduplication logic
- ✅ Incremental state tracking
- ✅ Ingestion status recording
- ✅ Validation failure handling

**API Tests** (`test_api.py`):
- ✅ Health check endpoint
- ✅ Data retrieval with pagination
- ✅ Filtering (source, email, city, country, search)
- ✅ Sorting (ascending/descending)
- ✅ Combined filters
- ✅ Stats endpoint
- ✅ Error handling
- ✅ Request ID and latency tracking

## 🔧 Customization

### Adding New Data Sources

1. Create connector in `src/connectors/`:
```python
class NewConnector:
    def __init__(self, config):
        pass
    
    def fetch_data(self):
        return []  # List of dicts
```

2. Update `src/pipeline.py`:
```python
def _process_new_source(self, incremental: bool = True) -> int:
    # Fetch and process data
    pass
```

3. Add to pipeline run method

### Modifying Validation Rules

Edit `src/models/schemas.py` `NormalizedDataModel`:

```python
@field_validator("field_name")
@classmethod
def validate_field(cls, v):
    # Custom validation
    return v
```

### Customizing API Filters

Edit `/data` endpoint in `src/api.py` to add new filters:

```python
if custom_filter:
    query = query.filter(NormalizedData.field == custom_filter)
```

### Customizing CSV Field Mapping

Edit `_normalize_and_store()` in `src/pipeline.py`:

```python
name=record.get("your_name_field"),
email=record.get("your_email_field"),
# ... more mappings
```

## 📊 Monitoring & Logs

### View Logs
```bash
# Real-time logs
make logs

# Find log file
ls logs/
```

### Check System Health
```bash
# Via make command
make health

# Direct curl
curl http://localhost:8000/health | python -m json.tool
```

### Query Pipeline Status
```sql
-- Last 10 ingestion runs
SELECT batch_id, source_type, total_records, status, start_time 
FROM ingestion_status 
ORDER BY start_time DESC 
LIMIT 10;

-- Current incremental state
SELECT source_type, last_processed_timestamp, last_successful_batch
FROM incremental_state;

-- Data distribution
SELECT source_type, COUNT(*) as count
FROM normalized_data
GROUP BY source_type;
```

### Sample Data Queries
```bash
# Get first 10 records
curl "http://localhost:8000/data?page_size=10"

# Find all records from USA
curl "http://localhost:8000/data?country=USA"

# Search for organization
curl "http://localhost:8000/data?search=acme"

# Sort by creation date
curl "http://localhost:8000/data?sort_by=created_at&sort_order=asc"
```

## 🐛 Troubleshooting

### Services Won't Start
```bash
# Check Docker daemon
docker ps

# View detailed logs
make logs

# Rebuild from scratch
make clean && make up
```

### Database Connection Error
```bash
# Verify PostgreSQL is running
docker-compose ps postgres

# Test connection manually
docker-compose exec postgres psql -U postgres -d etl_db -c "SELECT 1"
```

### API Not Responding
```bash
# Check API service status
docker-compose ps etl-api

# View API logs
docker-compose logs etl-api

# Test endpoint
curl http://localhost:8000/health
```

### Incremental Processing Not Working
```bash
# Reset incremental state
docker-compose exec -T postgres psql -U postgres -d etl_db -c "TRUNCATE TABLE incremental_state;"

# Rerun pipeline
make run-etl
```

### CSV Parse Errors
- Verify CSV is UTF-8 encoded
- Check column names match expected schema
- Review validation errors in logs: `logs/etl_pipeline_*.log`

### Duplicate Records Still Appearing
- Hash collision (extremely rare)
- Different batch runs, not duplicates within batch
- Check `raw_data.raw_record_hash` for uniqueness

## 📚 Additional Resources

- **FastAPI Docs**: http://localhost:8000/docs (when running)
- **PostgreSQL Docs**: https://www.postgresql.org/docs/
- **Pydantic Docs**: https://docs.pydantic.dev/
- **SQLAlchemy Docs**: https://docs.sqlalchemy.org/

## 🔒 Security Notes

- Store API keys in `.env` file (not committed to version control)
- `.env.example` shows structure without sensitive data
- Database credentials should be changed for production
- API endpoints accept standard HTTP requests (add authentication in production)
- Raw data stored for audit trails (consider data retention policy)

## 📝 License

MIT

## 🤝 Support

For issues or questions:
1. Check logs in `logs/` directory
2. Verify `.env` configuration
3. Review database tables for data integrity
4. Check API response with request ID for tracing
