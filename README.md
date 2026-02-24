# Online Feature Store

A production-ready online feature store that ingests data from multiple sources (API and Excel) and provides a REST API to query customer features.

## Features

- **Multi-source Data Ingestion**:
  - API ingestion from external REST APIs
  - Excel file ingestion (offline batch processing)
  
- **Feature Storage**:
  - SQLite database (easily configurable for PostgreSQL)
  - Efficient indexing for fast customer queries
  - Feature versioning and metadata tracking

- **REST API**:
  - Query all features for a customer
  - Multiple response formats (JSON structured or flat)
  - Health check endpoint

## Project Structure

```
.
├── api/
│   └── main.py              # FastAPI application and endpoints
├── ingestion/
│   ├── api_ingestion.py     # API data ingestion logic
│   └── excel_ingestion.py   # Excel data ingestion logic
├── config.py                # Configuration management
├── database.py              # Database models and setup
├── requirements.txt         # Python dependencies
├── .env.example            # Environment variables template
└── README.md               # This file
```

## Installation

1. **Clone the repository and navigate to the project directory**

2. **Create a virtual environment**:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**:
```bash
cp .env.example .env
# Edit .env with your configuration
```

## Configuration

Edit the `.env` file with your settings:

- `DATABASE_URL`: Database connection string (default: SQLite)
- `API_HOST` and `API_PORT`: API server configuration
- `EXTERNAL_API_BASE_URL`: Base URL for external API ingestion
- `EXTERNAL_API_KEY`: API key for external API (if required)
- `EXCEL_UPLOAD_PATH`: Path for temporary Excel file storage

## Usage

### Start the API Server

```bash
python -m api.main
```

Or using uvicorn directly:
```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at `http://localhost:8000`

### API Endpoints

#### 1. Get Customer Features

Retrieve all features for a specific customer.

**Endpoint**: `GET /api/v1/customers/{customer_id}/features`

**Query Parameters**:
- `format` (optional): Response format - `json` (default) or `flat`

**Example Request**:
```bash
curl http://localhost:8000/api/v1/customers/CUST123/features
```

**Example Response (JSON format)**:
```json
{
  "customer_id": "CUST123",
  "features": [
    {
      "name": "age",
      "value": 35,
      "type": "numeric",
      "source": "api",
      "source_timestamp": "2024-01-15T10:30:00",
      "ingestion_timestamp": "2024-01-15T10:30:05",
      "metadata": {...}
    },
    {
      "name": "city",
      "value": "New York",
      "type": "text",
      "source": "excel",
      ...
    }
  ],
  "summary": {
    "total_features": 10,
    "sources": {
      "api": 5,
      "excel": 5
    }
  }
}
```

**Example Response (Flat format)**:
```json
{
  "customer_id": "CUST123",
  "features": {
    "age": {
      "value": 35,
      "type": "numeric",
      "source": "api",
      "last_updated": "2024-01-15T10:30:05"
    },
    "city": {
      "value": "New York",
      "type": "text",
      "source": "excel",
      "last_updated": "2024-01-15T10:30:10"
    }
  }
}
```

#### 2. Ingest Data from API

Ingest customer data from an external API.

**Endpoint**: `POST /api/v1/ingest/api/{customer_id}`

**Example Request**:
```bash
curl -X POST http://localhost:8000/api/v1/ingest/api/CUST123
```

**Example Response**:
```json
{
  "status": "success",
  "customer_id": "CUST123",
  "features_ingested": 15,
  "source": "api"
}
```

#### 3. Ingest Data from Excel

Upload and ingest customer data from an Excel file.

**Endpoint**: `POST /api/v1/ingest/excel`

**Form Data**:
- `file`: Excel file (.xlsx or .xls)
- `customer_id_column` (optional): Column name containing customer IDs (default: "customer_id")

**Example Request**:
```bash
curl -X POST \
  -F "file=@customers.xlsx" \
  -F "customer_id_column=customer_id" \
  http://localhost:8000/api/v1/ingest/excel
```

**Example Response**:
```json
{
  "status": "success",
  "file": "customers.xlsx",
  "statistics": {
    "total_rows": 100,
    "total_features": 500,
    "customers_processed": 100
  },
  "source": "excel"
}
```

#### 4. Health Check

**Endpoint**: `GET /api/v1/health`

**Example Request**:
```bash
curl http://localhost:8000/api/v1/health
```

## Excel File Format

The Excel file should have the following structure:

| customer_id | feature1 | feature2 | feature3 | ... |
|-------------|----------|----------|----------|-----|
| CUST001     | value1   | value2   | value3   | ... |
| CUST002     | value1   | value2   | value3   | ... |

- The first column should be `customer_id` (or specify the column name in the API request)
- Each additional column will be treated as a feature
- Multiple data types are supported (numeric, text, boolean, JSON)

## Database Schema

The feature store uses a single table `customer_features` with the following structure:

- `id`: Primary key
- `customer_id`: Customer identifier (indexed)
- `feature_name`: Name of the feature (indexed)
- `feature_value`: Feature value (stored as string for flexibility)
- `feature_type`: Type of feature (numeric, categorical, text, json, etc.)
- `source`: Data source (api, excel)
- `source_timestamp`: Timestamp from source data
- `ingestion_timestamp`: Timestamp when data was ingested
- `metadata`: Additional metadata (JSON)

## Development

### Running Tests

```bash
# Add test files and run
pytest
```

### Database Migration

For production, consider using Alembic for database migrations:

```bash
alembic init alembic
alembic revision --autogenerate -m "Initial migration"
alembic upgrade head
```

## Production Considerations

1. **Database**: Switch from SQLite to PostgreSQL for production
2. **Authentication**: Add API authentication/authorization
3. **Rate Limiting**: Implement rate limiting for API endpoints
4. **Monitoring**: Add logging and monitoring (e.g., Prometheus, Grafana)
5. **Caching**: Implement Redis caching for frequently accessed features
6. **Data Validation**: Add more robust data validation and schema enforcement
7. **Error Handling**: Enhance error handling and retry logic

## License

MIT License

