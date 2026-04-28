"""
Industrial Manufacturing Synthetic Data Generator
==================================================
Generates 6 months of realistic press machine production data across 10 machines.

Tables:
  - machines: Press machine specifications
  - production_logs: Hourly metrics (temperature, pressure, cycle time, output)
  - maintenance_records: Scheduled & unscheduled maintenance events
  - quality_checks: Daily quality inspections with defect tracking

Output: 4 CSV files + init.sql for PostgreSQL import
"""

import os
import random
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
from faker import Faker

# ─── Configuration ──────────────────────────────────────────────────────────

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
fake = Faker()
Faker.seed(SEED)

OUTPUT_DIR = "data"
START_DATE = datetime(2025, 7, 1, 0, 0, 0)   # 6 months of data
END_DATE = datetime(2025, 12, 31, 23, 0, 0)
NUM_MACHINES = 10

# Machine specifications (press machines)
MACHINE_MODELS = [
    ("Schuler TwinServo 25000",  2500, "Hydraulic"),
    ("Komatsu H2W500",           500,  "Mechanical"),
    ("AIDA DSF-N2-8000",         800,  "Servo"),
    ("Müller Weingarten ZE 1600", 1600, "Hydraulic"),
    ("Chin Fong GTX-1100",       1100, "Mechanical"),
    ("Nidec Minster P2H-300",    300,  "High-Speed"),
    ("Seyi SN2-400",             400,  "Servo"),
    ("Yamada Dobby NXT-60",      60,   "High-Speed"),
    ("Fagor Arrasate S4E-2000",  2000, "Servo"),
    ("Stamtec S2-110",           110,  "Mechanical"),
]

MAINTENANCE_TYPES = [
    "Scheduled Oil Change",
    "Die Replacement",
    "Hydraulic Seal Repair",
    "Electrical System Check",
    "Calibration",
    "Bearing Replacement",
    "Clutch/Brake Adjustment",
    "Cooling System Flush",
    "Emergency Repair",
    "Preventive Inspection",
]

DEFECT_TYPES = [
    "Surface Crack",
    "Dimensional Deviation",
    "Burr Formation",
    "Wrinkle",
    "Springback",
    "Thinning",
    "None",
    "None",
    "None",  # bias towards no defects
    "None",
]


# ─── 1. Generate Machines ──────────────────────────────────────────────────

def generate_machines() -> pd.DataFrame:
    """Create 10 press machines with realistic specifications."""
    machines = []
    for i in range(NUM_MACHINES):
        model_name, tonnage, press_type = MACHINE_MODELS[i]
        machines.append({
            "machine_id": f"PM-{i+1:03d}",
            "machine_name": f"Press Machine {i+1}",
            "model": model_name,
            "press_type": press_type,
            "tonnage_kn": tonnage,
            "max_temperature_c": round(np.random.uniform(140, 180), 1),
            "max_pressure_bar": round(np.random.uniform(220, 280), 1),
            "installation_date": fake.date_between(
                start_date=datetime(2018, 1, 1),
                end_date=datetime(2023, 6, 30)
            ).isoformat(),
            "location": f"Hall {chr(65 + i // 3)}, Bay {i % 3 + 1}",
            "status": "Active",
        })
    return pd.DataFrame(machines)


# ─── 2. Generate Production Logs ───────────────────────────────────────────

def generate_production_logs(machines_df: pd.DataFrame) -> pd.DataFrame:
    """Generate hourly production data for each machine over 6 months."""
    print("  Generating production logs (this may take a moment)...")

    hours = pd.date_range(start=START_DATE, end=END_DATE, freq="h")
    records = []

    for _, machine in machines_df.iterrows():
        mid = machine["machine_id"]
        tonnage = machine["tonnage_kn"]

        # Each machine has its own baseline characteristics
        base_temp = np.random.uniform(70, 95)
        base_pressure = np.random.uniform(100, 160)
        base_cycle_time = np.random.uniform(2.5, 8.0)  # seconds per stroke
        base_output = int(3600 / base_cycle_time * np.random.uniform(0.6, 0.85))

        for hour in hours:
            # Skip some hours (machine downtime ~5%)
            if np.random.random() < 0.05:
                continue

            # Night shift has lower output (22:00 - 06:00)
            is_night = hour.hour >= 22 or hour.hour < 6
            shift = "Night" if is_night else ("Day" if hour.hour < 14 else "Evening")

            # Temperature varies with ambient + machine load
            # Higher temps in afternoon, seasonal variation
            seasonal_factor = 1 + 0.1 * np.sin(2 * np.pi * (hour.month - 7) / 12)
            hourly_factor = 1 + 0.05 * np.sin(2 * np.pi * (hour.hour - 6) / 24)
            temp = base_temp * seasonal_factor * hourly_factor + np.random.normal(0, 3)
            temp = np.clip(temp, 60, 120)

            # Pressure: mostly stable with occasional spikes
            pressure = base_pressure + np.random.normal(0, 5)
            if np.random.random() < 0.02:  # 2% chance of pressure spike
                pressure += np.random.uniform(15, 40)
            pressure = np.clip(pressure, 80, 200)

            # Cycle time: slower at night, degrades slightly over time
            age_factor = 1 + 0.0005 * (hour - START_DATE).days
            night_factor = 1.15 if is_night else 1.0
            cycle_time = base_cycle_time * age_factor * night_factor + np.random.normal(0, 0.3)
            cycle_time = max(cycle_time, 1.0)

            # Parts produced this hour
            output = int(base_output * (1 / night_factor) * np.random.uniform(0.85, 1.1))
            output = max(output, 0)

            # Energy consumption correlates with tonnage and output
            energy_kwh = (tonnage * 0.015 + output * 0.02) * np.random.uniform(0.9, 1.1)

            # Defect flag — higher chance when temp/pressure are extreme
            defect_probability = 0.03  # 3% base
            if temp > 110:
                defect_probability += 0.05
            if pressure > 180:
                defect_probability += 0.04
            if cycle_time > base_cycle_time * 1.3:
                defect_probability += 0.03
            has_defect = np.random.random() < defect_probability

            records.append({
                "machine_id": mid,
                "timestamp": hour,
                "shift": shift,
                "temperature_c": round(temp, 1),
                "pressure_bar": round(pressure, 1),
                "cycle_time_sec": round(cycle_time, 2),
                "parts_produced": output,
                "energy_kwh": round(energy_kwh, 2),
                "defect_detected": has_defect,
                "operator_id": f"OP-{np.random.randint(1, 31):03d}",
            })

    return pd.DataFrame(records)


# ─── 3. Generate Maintenance Records ──────────────────────────────────────

def generate_maintenance_records(machines_df: pd.DataFrame) -> pd.DataFrame:
    """Generate ~500 maintenance events: mix of scheduled and emergency."""
    print("  Generating maintenance records...")

    records = []
    record_id = 1

    for _, machine in machines_df.iterrows():
        mid = machine["machine_id"]
        current_date = START_DATE

        while current_date < END_DATE:
            # Scheduled maintenance every 2-4 weeks
            days_to_next = int(np.random.uniform(14, 28))
            current_date += timedelta(days=days_to_next)

            if current_date >= END_DATE:
                break

            mtype = random.choice(MAINTENANCE_TYPES)
            is_emergency = mtype == "Emergency Repair" or np.random.random() < 0.15
            duration_hours = round(np.random.uniform(1, 8) if not is_emergency
                                   else np.random.uniform(4, 24), 1)
            cost = round(np.random.uniform(200, 2500) if not is_emergency
                         else np.random.uniform(2000, 15000), 2)

            records.append({
                "record_id": record_id,
                "machine_id": mid,
                "maintenance_date": current_date.date().isoformat(),
                "maintenance_type": mtype,
                "is_emergency": is_emergency,
                "duration_hours": duration_hours,
                "cost_usd": cost,
                "technician": fake.name(),
                "description": _maintenance_description(mtype, mid),
                "parts_replaced": random.choice([
                    "None", "Hydraulic Seals", "Die Set", "Bearings",
                    "Clutch Plate", "Oil Filter", "Brake Pads",
                    "Electrical Contactor", "Cooling Fan Belt"
                ]),
            })
            record_id += 1

    return pd.DataFrame(records)


def _maintenance_description(mtype: str, machine_id: str) -> str:
    """Generate a realistic maintenance description."""
    descriptions = {
        "Scheduled Oil Change": f"Performed scheduled hydraulic oil change on {machine_id}. Oil analysis within spec.",
        "Die Replacement": f"Replaced worn die set on {machine_id}. New die alignment verified.",
        "Hydraulic Seal Repair": f"Replaced leaking hydraulic cylinder seals on {machine_id}.",
        "Electrical System Check": f"Performed PLC diagnostics and wiring inspection on {machine_id}. No faults found.",
        "Calibration": f"Recalibrated tonnage monitor and position sensors on {machine_id}.",
        "Bearing Replacement": f"Replaced main shaft bearings on {machine_id} due to vibration alert.",
        "Clutch/Brake Adjustment": f"Adjusted clutch engagement and brake gap on {machine_id}.",
        "Cooling System Flush": f"Flushed and refilled cooling system on {machine_id}. Thermostat replaced.",
        "Emergency Repair": f"Emergency downtime on {machine_id}. Root cause analysis pending.",
        "Preventive Inspection": f"Completed monthly preventive inspection checklist for {machine_id}.",
    }
    return descriptions.get(mtype, f"Maintenance performed on {machine_id}.")


# ─── 4. Generate Quality Checks ───────────────────────────────────────────

def generate_quality_checks(
    machines_df: pd.DataFrame,
    production_df: pd.DataFrame
) -> pd.DataFrame:
    """Generate daily quality inspection records linked to production data."""
    print("  Generating quality checks...")

    records = []
    check_id = 1
    days = pd.date_range(start=START_DATE, end=END_DATE, freq="D")

    for _, machine in machines_df.iterrows():
        mid = machine["machine_id"]

        for day in days:
            # Get the day's production data for this machine
            day_mask = (production_df["machine_id"] == mid) & \
                       (production_df["timestamp"].dt.date == day.date())
            day_data = production_df[day_mask]

            if day_data.empty:
                continue

            total_parts = day_data["parts_produced"].sum()
            defect_hours = day_data["defect_detected"].sum()

            # Sample size: inspect 5-15% of production
            sample_size = max(10, int(total_parts * np.random.uniform(0.05, 0.15)))

            # Defect rate correlates with detected defects in production
            base_defect_rate = 0.02  # 2% baseline
            if defect_hours > 2:
                base_defect_rate += 0.03
            if day_data["temperature_c"].max() > 110:
                base_defect_rate += 0.02

            defects_found = int(sample_size * base_defect_rate * np.random.uniform(0.5, 1.5))
            defects_found = max(0, defects_found)

            defect_type = random.choice(DEFECT_TYPES) if defects_found > 0 else "None"

            records.append({
                "check_id": check_id,
                "machine_id": mid,
                "check_date": day.date().isoformat(),
                "inspector_id": f"QC-{np.random.randint(1, 11):03d}",
                "total_parts_inspected": sample_size,
                "defects_found": defects_found,
                "defect_type": defect_type,
                "defect_rate_pct": round(defects_found / sample_size * 100, 2) if sample_size > 0 else 0.0,
                "pass_fail": "PASS" if (defects_found / sample_size) < 0.05 else "FAIL",
                "notes": _quality_notes(defect_type, defects_found),
            })
            check_id += 1

    return pd.DataFrame(records)


def _quality_notes(defect_type: str, count: int) -> str:
    """Generate QC notes based on findings."""
    if defect_type == "None" or count == 0:
        return "All inspected parts within specification."
    return f"Found {count} parts with {defect_type.lower()}. Batch flagged for review."


# ─── 5. Generate SQL Init Script ──────────────────────────────────────────

def generate_init_sql():
    """Create init.sql with schema definition and COPY commands."""
    print("  Generating init.sql...")

    sql = """-- ============================================================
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
"""

    with open("init.sql", "w") as f:
        f.write(sql)


# ─── Main ──────────────────────────────────────────────────────────────────

def main():
    print("Industrial Manufacturing Data Generator")
    print("=" * 50)

    # Create output directory
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Step 1: Machines
    print("\n[1/5] Generating machines...")
    machines_df = generate_machines()
    machines_df.to_csv(f"{OUTPUT_DIR}/machines.csv", index=False)
    print(f"  Done: {len(machines_df)} machines created")

    # Step 2: Production Logs
    print("\n[2/5] Generating production logs (6 months × 10 machines)...")
    production_df = generate_production_logs(machines_df)
    production_df.to_csv(f"{OUTPUT_DIR}/production_logs.csv", index=False)
    print(f"  Done: {len(production_df):,} production log entries created")

    # Step 3: Maintenance Records
    print("\n[3/5] Generating maintenance records...")
    maintenance_df = generate_maintenance_records(machines_df)
    maintenance_df.to_csv(f"{OUTPUT_DIR}/maintenance_records.csv", index=False)
    print(f"  Done: {len(maintenance_df)} maintenance records created")

    # Step 4: Quality Checks
    print("\n[4/5] Generating quality checks...")
    quality_df = generate_quality_checks(machines_df, production_df)
    quality_df.to_csv(f"{OUTPUT_DIR}/quality_checks.csv", index=False)
    print(f"  Done: {len(quality_df):,} quality check records created")

    # Step 5: SQL Init Script
    print("\n[5/5] Generating SQL init script...")
    generate_init_sql()
    print(f"  Done: init.sql created")

    # Summary
    print("\n" + "=" * 50)
    print("Data Generation Summary")
    print(f"  Output directory: ./{OUTPUT_DIR}/")
    print(f"  Machines:           {len(machines_df):>8,}")
    print(f"  Production Logs:    {len(production_df):>8,}")
    print(f"  Maintenance Records:{len(maintenance_df):>8,}")
    print(f"  Quality Checks:     {len(quality_df):>8,}")
    print(f"\n  Date Range: {START_DATE.date()} → {END_DATE.date()}")
    print(f"  Avg Temp Range: {production_df['temperature_c'].min():.1f}°C – {production_df['temperature_c'].max():.1f}°C")
    print(f"  Avg Pressure Range: {production_df['pressure_bar'].min():.1f} – {production_df['pressure_bar'].max():.1f} bar")
    print(f"  Overall Defect Rate: {production_df['defect_detected'].mean() * 100:.2f}%")
    print("\nNext step: docker-compose up -d")


if __name__ == "__main__":
    main()
