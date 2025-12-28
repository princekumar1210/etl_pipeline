# ETL Pipeline - Getting Started Guide

## 5-Minute Quick Start

### Prerequisites
- Docker and Docker Compose installed
- Make utility (for convenience)
- Git (optional)

### Steps

1. **Start the system**:
```bash
cd c:\Users\Prince\Downloads\project\etl_pipeline
make up
```

2. **Wait for services to be healthy** (takes ~30 seconds)

3. **Check everything is working**:
```bash
make health
```

4. **Open API documentation**:
```bash
make api-docs
```

Or visit: http://localhost:8000/docs

5. **Try a data query**:
```bash
curl "http://localhost:8000/data?page_size=5"
```

6. **Stop when done**:
```bash
make down
```

---

## What's Running?

When you run `make up`:

1. **PostgreSQL Database** (port 5432)
   - Runs with sample schema
   - Automatically initialized with tables
   - Data persists in Docker volume

2. **ETL Service**
   - Automatically runs the ETL pipeline
   - Ingests from API and CSV sources
   - Stores data in PostgreSQL

3. **REST API** (port 8000)
   - FastAPI backend
   - Auto-documented at `/docs`
   - Three main endpoints:
     - `GET /data` - Query with filtering/pagination
     - `GET /health` - System status
     - `GET /stats` - Data statistics

---

## Common Commands

```bash
# Start services
make up

# Check health
make health

# View real-time logs
make logs

# Run tests
make test

# Query data
curl "http://localhost:8000/data?country=USA&page_size=10"

# Get statistics
curl http://localhost:8000/stats

# Stop services
make down

# Full cleanup
make clean
```

---

## Test Examples

### Test 1: View All Data
```bash
curl http://localhost:8000/data | python -m json.tool
```

### Test 2: Filter by Country
```bash
curl "http://localhost:8000/data?country=USA" | python -m json.tool
```

### Test 3: Search
```bash
curl "http://localhost:8000/data?search=john" | python -m json.tool
```

### Test 4: Pagination
```bash
curl "http://localhost:8000/data?page=2&page_size=5" | python -m json.tool
```

### Test 5: Sorting
```bash
curl "http://localhost:8000/data?sort_by=name&sort_order=asc" | python -m json.tool
```

### Test 6: Health Check
```bash
curl http://localhost:8000/health | python -m json.tool
```

### Test 7: Statistics
```bash
curl http://localhost:8000/stats | python -m json.tool
```

---

## Project Structure Explained

```
etl_pipeline/
├── src/                           # Source code
│   ├── api.py                    # ← REST API service
│   ├── pipeline.py               # ← ETL orchestration
│   ├── config.py                 # ← Settings management
│   ├── connectors/               # ← Data sources
│   │   ├── api_connector.py      # Fetch from API
│   │   └── csv_connector.py      # Read from CSV
│   ├── models/
│   │   └── schemas.py            # Pydantic validation
│   └── database/
│       ├── db.py                 # Database connection
│       └── models.py             # Database tables
├── tests/                         # Test suite
│   ├── test_api.py              # API tests
│   ├── test_integration.py       # ETL tests
│   ├── test_models.py            # Validation tests
│   └── test_connectors.py        # Connector tests
├── data/
│   └── sample.csv                # ← Add your CSV here
├── Dockerfile                     # Docker image
├── docker-compose.yml            # Service orchestration
├── Makefile                       # Build commands
├── main.py                        # ← Run ETL manually
└── requirements.txt              # Dependencies
```

---

## Understanding the Data Flow

```
Input Data
    ↓
API Connector  +  CSV Connector
    ↓              ↓
    └──→ Raw Data Table (audit trail)
            ↓
    Validation + Normalization
            ↓
    Normalized Data Table (structured)
            ↓
    REST API ←── Queries
            ↓
    Responses (filtered, paginated, sorted)
```

---

## API Overview

### `/data` Endpoint

Fetch normalized data with full filtering, sorting, and pagination.

**Parameters:**
- `page` - Which page (default: 1)
- `page_size` - How many per page (default: 10, max: 100)
- `source_type` - Filter by "api" or "csv"
- `email` - Search email
- `city` - Filter by city
- `country` - Filter by country
- `search` - Full-text search on name/email/org
- `sort_by` - Sort by: name, created_at, updated_at
- `sort_order` - asc or desc

**Example:**
```bash
# Get data from USA, sorted by name, page 2
curl "http://localhost:8000/data?country=USA&sort_by=name&page=2"
```

### `/health` Endpoint

Check system status.

**Returns:**
- Database connectivity
- ETL last-run status
- Response latency

```bash
curl http://localhost:8000/health
```

### `/stats` Endpoint

Get data statistics.

**Returns:**
- Total record count
- Records by source (api/csv)
- Records by country

```bash
curl http://localhost:8000/stats
```

---

## Customization

### Add Your Own CSV

1. Place CSV file at `data/source.csv`
2. Restart: `make restart`
3. Or just run: `make run-etl`

### Change API Endpoint

Edit `src/pipeline.py`, find `_process_api_source()` method:
```python
api_data = self.api_connector.fetch_data(
    endpoint="/your/endpoint/here",  # ← Change this
    since=since
)
```

### Change Data Mapping

Edit `_normalize_and_store()` in `src/pipeline.py`:
```python
normalized = NormalizedDataModel(
    name=record.get("your_field_name"),  # ← Map your fields
    email=record.get("your_email_field"),
    # ...
)
```

---

## Troubleshooting

### Services Won't Start
```bash
# Check Docker
docker ps

# View logs
make logs

# Rebuild
make clean && make up
```

### Can't Connect to Database
```bash
# Check PostgreSQL is running
docker-compose ps postgres

# Check connection
curl http://localhost:8000/health
```

### API Not Responding
```bash
# Check service
docker-compose ps etl-api

# See errors
make logs

# Test manually
curl http://localhost:8000/health
```

### Tests Failing
```bash
# Make sure services are running
make up

# Then run tests
make test
```

---

## Development

### Manual Setup (No Docker)

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Set environment
cp .env.example .env
# Edit .env with your settings

# Create PostgreSQL database
createdb etl_db

# Run ETL manually
python main.py

# Start API (in another terminal)
python -m uvicorn src.api:app --reload
```

### Run Tests Locally
```bash
pytest tests/ -v
```

### Debug Mode
```bash
# Edit .env
LOG_LEVEL=DEBUG

# Then run
python main.py
```

---

## Next Steps

1. ✅ Start with `make up`
2. ✅ Try the API at http://localhost:8000/docs
3. ✅ Run tests with `make test`
4. ✅ Explore the code in `src/`
5. ✅ Customize for your data sources
6. ✅ Deploy to production with Docker

---

## Need Help?

- **API Docs**: http://localhost:8000/docs
- **Check Logs**: `make logs`
- **Run Tests**: `make test`
- **View Status**: `make health`

Happy data pipelining! 🚀
