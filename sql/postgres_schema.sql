-- PostgreSQL version: a raw (staging) schema with text columns, and the clean master table.

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS master;

CREATE TABLE raw.cbs_customers (cif_no TEXT, full_name TEXT, gender TEXT, date_of_birth TEXT, national_id TEXT,
    phone TEXT, email TEXT, province TEXT, open_date TEXT, last_updated TEXT);
CREATE TABLE raw.los_borrowers (borrower_id TEXT, last_name TEXT, first_name TEXT, sex TEXT, dob TEXT, id_card_no TEXT,
    mobile TEXT, email_address TEXT, province_name TEXT, created_at TEXT, updated_at TEXT);
CREATE TABLE raw.mob_users (user_id TEXT, name TEXT, birth_date TEXT, national_id TEXT, phone_number TEXT, email TEXT,
    province TEXT, registered_at TEXT, last_login TEXT);

-- After cleanup: one row per real customer, with rules the database enforces.
CREATE TABLE master.province (
    province_name VARCHAR(40) PRIMARY KEY
);

CREATE TABLE master.customer (
    golden_id      CHAR(7) PRIMARY KEY,
    full_name      VARCHAR(120) NOT NULL,
    gender         CHAR(1) CHECK (gender IN ('F', 'M')),
    date_of_birth  DATE CHECK (date_of_birth BETWEEN DATE '1920-01-01' AND CURRENT_DATE - INTERVAL '18 years'),
    national_id    CHAR(9) CHECK (national_id ~ '^[0-9]{9}$'),
    phone          VARCHAR(13) CHECK (phone ~ '^\+855[0-9]{8,9}$'),
    email          VARCHAR(120) CHECK (email ~ '^[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)+$'),
    province       VARCHAR(40) REFERENCES master.province (province_name),
    source_systems VARCHAR(20) NOT NULL,
    records        INTEGER NOT NULL CHECK (records >= 1)
);

-- A national ID should belong to one customer only. NULLs are allowed for customers without an ID.
CREATE UNIQUE INDEX ux_customer_national_id ON master.customer (national_id) WHERE national_id IS NOT NULL;

CREATE TABLE master.crosswalk (
    system    VARCHAR(3) NOT NULL,
    source_id VARCHAR(20) NOT NULL,
    golden_id CHAR(7) NOT NULL REFERENCES master.customer (golden_id),
    PRIMARY KEY (system, source_id)
);

-- \copy raw.cbs_customers FROM 'data/raw/cbs_customers.csv' WITH (FORMAT csv, HEADER true)
-- \copy raw.los_borrowers FROM 'data/raw/los_borrowers.csv' WITH (FORMAT csv, HEADER true)
-- \copy raw.mob_users FROM 'data/raw/mob_users.csv' WITH (FORMAT csv, HEADER true)
