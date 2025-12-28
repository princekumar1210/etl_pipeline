-- Initialize database schema
CREATE TABLE IF NOT EXISTS raw_data (
    id VARCHAR PRIMARY KEY,
    source_type VARCHAR(20) NOT NULL,
    source_id VARCHAR(255) NOT NULL,
    raw_data JSONB NOT NULL,
    ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ingestion_batch_id VARCHAR(100) NOT NULL,
    raw_record_hash VARCHAR(64) NOT NULL UNIQUE
);

CREATE INDEX IF NOT EXISTS idx_raw_data_source_batch ON raw_data(source_type, ingestion_batch_id);
CREATE INDEX IF NOT EXISTS idx_raw_data_hash ON raw_data(raw_record_hash);
CREATE INDEX IF NOT EXISTS idx_raw_data_timestamp ON raw_data(ingestion_timestamp);

CREATE TABLE IF NOT EXISTS normalized_data (
    id VARCHAR PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255),
    phone VARCHAR(50),
    address VARCHAR(500),
    city VARCHAR(100),
    state VARCHAR(100),
    country VARCHAR(100),
    postal_code VARCHAR(20),
    organization VARCHAR(255),
    source_type VARCHAR(20) NOT NULL,
    source_id VARCHAR(255) NOT NULL,
    external_id VARCHAR(255) UNIQUE,
    created_at TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_normalized_data_source ON normalized_data(source_type, source_id);
CREATE INDEX IF NOT EXISTS idx_normalized_data_external_id ON normalized_data(external_id);
CREATE INDEX IF NOT EXISTS idx_normalized_data_email ON normalized_data(email);
CREATE INDEX IF NOT EXISTS idx_normalized_data_name ON normalized_data(name);
CREATE INDEX IF NOT EXISTS idx_normalized_data_city ON normalized_data(city);
CREATE INDEX IF NOT EXISTS idx_normalized_data_country ON normalized_data(country);

CREATE TABLE IF NOT EXISTS ingestion_status (
    batch_id VARCHAR(100) PRIMARY KEY,
    source_type VARCHAR(20) NOT NULL,
    total_records INTEGER DEFAULT 0,
    successfully_processed INTEGER DEFAULT 0,
    failed_records INTEGER DEFAULT 0,
    skipped_duplicates INTEGER DEFAULT 0,
    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP,
    status VARCHAR(50) DEFAULT 'pending',
    error_message TEXT
);

CREATE INDEX IF NOT EXISTS idx_ingestion_status_source_type ON ingestion_status(source_type);
CREATE INDEX IF NOT EXISTS idx_ingestion_status_timestamp ON ingestion_status(start_time);

CREATE TABLE IF NOT EXISTS incremental_state (
    id VARCHAR PRIMARY KEY,
    source_type VARCHAR(20) NOT NULL UNIQUE,
    last_processed_timestamp TIMESTAMP,
    last_processed_id VARCHAR(255),
    last_successful_batch VARCHAR(100),
    checkpoint_data JSONB DEFAULT '{}',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_incremental_state_source ON incremental_state(source_type);
