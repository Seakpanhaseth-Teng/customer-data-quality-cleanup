-- SQLite tables for the three legacy exports. generate_data.py loads every value as text, exactly as
-- received, so the profiling queries see the real problems. Empty values are empty strings ('').

CREATE TABLE cbs_customers (          -- core banking system, one row per customer number (CIF)
    cif_no        TEXT,
    full_name     TEXT,
    gender        TEXT,
    date_of_birth TEXT,
    national_id   TEXT,
    phone         TEXT,
    email         TEXT,
    province      TEXT,
    open_date     TEXT,
    last_updated  TEXT
);

CREATE TABLE los_borrowers (          -- loan origination system, one row per borrower
    borrower_id   TEXT,
    last_name     TEXT,
    first_name    TEXT,
    sex           TEXT,
    dob           TEXT,
    id_card_no    TEXT,
    mobile        TEXT,
    email_address TEXT,
    province_name TEXT,
    created_at    TEXT,
    updated_at    TEXT
);

CREATE TABLE mob_users (              -- mobile banking app, one row per registered user
    user_id       TEXT,
    name          TEXT,
    birth_date    TEXT,
    national_id   TEXT,
    phone_number  TEXT,
    email         TEXT,
    province      TEXT,
    registered_at TEXT,
    last_login    TEXT
);
