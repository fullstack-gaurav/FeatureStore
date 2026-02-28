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
