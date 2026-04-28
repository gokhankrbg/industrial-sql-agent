-- ============================================================
-- Industrial Manufacturing Database Schema
-- Generated for: Industrial SQL Agent Case Study
-- ============================================================

-- Clean slate
DROP TABLE IF EXISTS quality_checks CASCADE;
DROP TABLE IF EXISTS maintenance_records CASCADE;
DROP TABLE IF EXISTS production_logs CASCADE;
DROP TABLE IF EXISTS machines CASCADE;

-- ─── Machines ───────────────────────────────────────────────

CREATE TABLE machines (
    machine_id      VARCHAR(10) PRIMARY KEY,
    machine_name    VARCHAR(50) NOT NULL,
    model           VARCHAR(100) NOT NULL,
    press_type      VARCHAR(20) NOT NULL,
    tonnage_kn      INTEGER NOT NULL,
    max_temperature_c DECIMAL(5,1),
    max_pressure_bar  DECIMAL(5,1),
    installation_date DATE NOT NULL,
    location        VARCHAR(50),
    status          VARCHAR(20) DEFAULT 'Active'
);

-- ─── Production Logs ────────────────────────────────────────

CREATE TABLE production_logs (
    log_id          SERIAL PRIMARY KEY,
    machine_id      VARCHAR(10) NOT NULL REFERENCES machines(machine_id),
    timestamp       TIMESTAMP NOT NULL,
    shift           VARCHAR(10) NOT NULL,
    temperature_c   DECIMAL(5,1) NOT NULL,
    pressure_bar    DECIMAL(5,1) NOT NULL,
    cycle_time_sec  DECIMAL(6,2) NOT NULL,
    parts_produced  INTEGER NOT NULL,
    energy_kwh      DECIMAL(8,2),
    defect_detected BOOLEAN DEFAULT FALSE,
    operator_id     VARCHAR(10)
);

CREATE INDEX idx_production_machine ON production_logs(machine_id);
CREATE INDEX idx_production_timestamp ON production_logs(timestamp);
CREATE INDEX idx_production_shift ON production_logs(shift);

-- ─── Maintenance Records ───────────────────────────────────

CREATE TABLE maintenance_records (
    record_id       SERIAL PRIMARY KEY,
    machine_id      VARCHAR(10) NOT NULL REFERENCES machines(machine_id),
    maintenance_date DATE NOT NULL,
    maintenance_type VARCHAR(50) NOT NULL,
    is_emergency    BOOLEAN DEFAULT FALSE,
    duration_hours  DECIMAL(5,1),
    cost_usd        DECIMAL(10,2),
    technician      VARCHAR(100),
    description     TEXT,
    parts_replaced  VARCHAR(100)
);

CREATE INDEX idx_maintenance_machine ON maintenance_records(machine_id);
CREATE INDEX idx_maintenance_date ON maintenance_records(maintenance_date);

-- ─── Quality Checks ────────────────────────────────────────

CREATE TABLE quality_checks (
    check_id            SERIAL PRIMARY KEY,
    machine_id          VARCHAR(10) NOT NULL REFERENCES machines(machine_id),
    check_date          DATE NOT NULL,
    inspector_id        VARCHAR(10),
    total_parts_inspected INTEGER NOT NULL,
    defects_found       INTEGER DEFAULT 0,
    defect_type         VARCHAR(50),
    defect_rate_pct     DECIMAL(5,2),
    pass_fail           VARCHAR(4) NOT NULL,
    notes               TEXT
);

CREATE INDEX idx_quality_machine ON quality_checks(machine_id);
CREATE INDEX idx_quality_date ON quality_checks(check_date);

-- ─── Load Data from CSV ────────────────────────────────────

COPY machines FROM '/docker-entrypoint-initdb.d/data/machines.csv'
    WITH (FORMAT csv, HEADER true);

COPY production_logs(machine_id, timestamp, shift, temperature_c, pressure_bar,
                     cycle_time_sec, parts_produced, energy_kwh, defect_detected, operator_id)
    FROM '/docker-entrypoint-initdb.d/data/production_logs.csv'
    WITH (FORMAT csv, HEADER true);

COPY maintenance_records(record_id, machine_id, maintenance_date, maintenance_type,
                         is_emergency, duration_hours, cost_usd, technician,
                         description, parts_replaced)
    FROM '/docker-entrypoint-initdb.d/data/maintenance_records.csv'
    WITH (FORMAT csv, HEADER true);

COPY quality_checks(check_id, machine_id, check_date, inspector_id,
                    total_parts_inspected, defects_found, defect_type,
                    defect_rate_pct, pass_fail, notes)
    FROM '/docker-entrypoint-initdb.d/data/quality_checks.csv'
    WITH (FORMAT csv, HEADER true);

-- ─── Sync SERIAL sequences ─────────────────────────────────

SELECT setval('production_logs_log_id_seq', (SELECT MAX(log_id) FROM production_logs));
SELECT setval('maintenance_records_record_id_seq', (SELECT MAX(record_id) FROM maintenance_records));
SELECT setval('quality_checks_check_id_seq', (SELECT MAX(check_id) FROM quality_checks));

-- ─── Summary ───────────────────────────────────────────────

DO $$
BEGIN
    RAISE NOTICE 'Database initialized successfully!';
    RAISE NOTICE 'Machines: %', (SELECT COUNT(*) FROM machines);
    RAISE NOTICE 'Production Logs: %', (SELECT COUNT(*) FROM production_logs);
    RAISE NOTICE 'Maintenance Records: %', (SELECT COUNT(*) FROM maintenance_records);
    RAISE NOTICE 'Quality Checks: %', (SELECT COUNT(*) FROM quality_checks);
END
$$;
