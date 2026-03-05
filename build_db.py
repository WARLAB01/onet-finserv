#!/usr/bin/env python3
"""
Build the onet-finserv SQLite database from O*NET 29.1 Excel files.
Filters to financial services occupations and drops statistical columns.
"""
import sqlite3
import os
import openpyxl
import json
import csv
from pathlib import Path

ONET_DIR = Path("data/onet_raw/db_29_1_excel")
DB_PATH = Path("onet_finserv.db")
CSV_DIR = Path("csv")

# ─── Financial Services SOC Code Prefixes ───
# We select occupations by prefix, then add specific codes
FINSERV_PREFIXES = [
    # Financial Managers
    "11-3031",  # Financial Managers
    # Top Executives
    "11-1011", "11-1021", "11-1031",  # CEO, General Mgr, Legislators
    # Other managers common in FinServ
    "11-2021", "11-2022",  # Marketing Managers, Sales Managers
    "11-3011", "11-3013",  # Administrative Services Mgrs, Facilities Mgrs
    "11-3021",  # Computer and IS Managers
    "11-3111",  # Compensation and Benefits Managers
    "11-3121",  # Human Resources Managers
    "11-3131",  # Training and Development Managers
    "11-9199",  # Managers, All Other
    # Business Operations Specialists
    "13-1041",  # Compliance Officers
    "13-1051",  # Cost Estimators
    "13-1071",  # Human Resources Specialists
    "13-1075",  # Labor Relations Specialists
    "13-1081",  # Logisticians
    "13-1082",  # Project Management Specialists
    "13-1111",  # Management Analysts
    "13-1141",  # Compensation/Benefits Analysts
    "13-1151",  # Training and Development Specialists
    "13-1161",  # Market Research Analysts
    "13-1199",  # Business Operations Specialists, All Other
    # Financial Specialists (all)
    "13-2011",  # Accountants and Auditors
    "13-2031",  # Budget Analysts
    "13-2041",  # Credit Analysts
    "13-2051",  # Financial and Investment Analysts
    "13-2052",  # Personal Financial Advisors
    "13-2053",  # Insurance Underwriters
    "13-2054",  # Financial Risk Specialists
    "13-2061",  # Financial Examiners
    "13-2071",  # Credit Counselors
    "13-2072",  # Loan Officers
    "13-2081",  # Tax Examiners and Collectors
    "13-2082",  # Tax Preparers
    "13-2099",  # Financial Specialists, All Other
    # IT Roles
    "15-1211",  # Computer Systems Analysts
    "15-1212",  # Information Security Analysts
    "15-1221",  # Computer and Information Research Scientists
    "15-1231",  # Computer Network Support
    "15-1232",  # Computer User Support
    "15-1241",  # Computer Network Architects
    "15-1242",  # Database Administrators
    "15-1243",  # Database Architects
    "15-1244",  # Network and Systems Administrators
    "15-1251",  # Computer Programmers
    "15-1252",  # Software Developers
    "15-1253",  # Software Quality Assurance Analysts
    "15-1254",  # Web Developers
    "15-1255",  # Web and Digital Interface Designers
    "15-1299",  # Computer Occupations, All Other (includes new codes)
    # Math/Stats/Data
    "15-2011",  # Actuaries
    "15-2031",  # Operations Research Analysts
    "15-2041",  # Statisticians
    "15-2051",  # Data Scientists
    "15-2099",  # Mathematical Science Occupations, All Other
    # Legal
    "23-1011",  # Lawyers
    "23-1012",  # Judicial Law Clerks
    "23-1022",  # Arbitrators, Mediators
    "23-2011",  # Paralegals and Legal Assistants
    # Communications
    "27-3031",  # Public Relations Specialists
    "27-3042",  # Technical Writers
    # Sales
    "41-3031",  # Securities, Commodities, Financial Services Sales
    "41-3091",  # Sales Representatives, Services
    "41-4012",  # Sales Reps, Wholesale (for institutional sales)
    # Office/Admin
    "43-1011",  # First-Line Supervisors, Office
    "43-3011",  # Bill and Account Collectors
    "43-3021",  # Billing and Posting Clerks
    "43-3031",  # Bookkeeping, Accounting, Auditing Clerks
    "43-3041",  # Gambling Cage Workers (trading floor ops parallel)
    "43-3051",  # Payroll and Timekeeping Clerks
    "43-3061",  # Procurement Clerks
    "43-3071",  # Tellers
    "43-4011",  # Brokerage Clerks
    "43-4041",  # Credit Authorizers
    "43-4051",  # Customer Service Representatives
    "43-4141",  # New Accounts Clerks
    "43-4161",  # Human Resources Assistants
    "43-4171",  # Receptionists
    "43-6011",  # Executive Secretaries
    "43-6014",  # Secretaries, General
    "43-9061",  # Office Clerks, General
    "43-9111",  # Statistical Assistants
]

# Also include any .xx variant (e.g., 15-1299.07 Blockchain Engineers)
def is_finserv_code(code):
    """Check if an O*NET-SOC code is in our financial services scope."""
    for prefix in FINSERV_PREFIXES:
        if code.startswith(prefix):
            return True
    return False

# ─── Columns to drop from descriptor tables (statistical fields) ───
STAT_COLS_TO_DROP = {
    'N', 'Standard Error', 'Lower CI Bound', 'Upper CI Bound',
    'Recommend Suppress', 'Not Relevant', 'Domain Source'
}

def read_xlsx(filename, drop_stats=False):
    """Read an Excel file and return (headers, rows)."""
    filepath = ONET_DIR / filename
    if not filepath.exists():
        print(f"  WARNING: {filename} not found, skipping")
        return None, None
    wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    if not rows:
        return None, None
    headers = [str(h).strip() if h else f"col_{i}" for i, h in enumerate(rows[0])]
    data = rows[1:]

    if drop_stats:
        keep_idx = [i for i, h in enumerate(headers) if h not in STAT_COLS_TO_DROP]
        headers = [headers[i] for i in keep_idx]
        data = [tuple(row[i] for i in keep_idx) for row in data]

    return headers, data

def sanitize_col(name):
    """Convert column name to SQLite-friendly format."""
    return (name.lower()
            .replace('*', '')
            .replace('-', '_')
            .replace(' ', '_')
            .replace('/', '_')
            .replace('(', '')
            .replace(')', '')
            .replace('.', '')
            .replace(',', ''))

def create_table(conn, table_name, headers, data, filter_finserv=True):
    """Create a table and insert data, optionally filtering to FinServ codes."""
    cols = [sanitize_col(h) for h in headers]

    # Filter to financial services if table has onet_soc_code column
    soc_col_idx = None
    if filter_finserv:
        for i, c in enumerate(cols):
            if c in ('onet_soc_code', 'onetsoc_code'):
                soc_col_idx = i
                break

    if soc_col_idx is not None:
        data = [r for r in data if r[soc_col_idx] and is_finserv_code(str(r[soc_col_idx]))]

    # Determine column types (simple heuristic)
    col_defs = []
    for i, c in enumerate(cols):
        col_defs.append(f'"{c}" TEXT')

    drop_sql = f'DROP TABLE IF EXISTS "{table_name}"'
    create_sql = f'CREATE TABLE "{table_name}" ({", ".join(col_defs)})'

    conn.execute(drop_sql)
    conn.execute(create_sql)

    placeholders = ", ".join(["?" for _ in cols])
    insert_sql = f'INSERT INTO "{table_name}" VALUES ({placeholders})'

    # Convert all values to strings (or None)
    clean_data = []
    for row in data:
        clean_row = []
        for val in row:
            if val is None:
                clean_row.append(None)
            else:
                clean_row.append(str(val).strip())
        clean_data.append(clean_row)

    conn.executemany(insert_sql, clean_data)
    count = conn.execute(f'SELECT COUNT(*) FROM "{table_name}"').fetchone()[0]
    print(f"  {table_name}: {count} rows, {len(cols)} cols")
    return count

def export_csv(conn, table_name, csv_dir):
    """Export a table to CSV."""
    cursor = conn.execute(f'SELECT * FROM "{table_name}"')
    cols = [d[0] for d in cursor.description]
    rows = cursor.fetchall()

    filepath = csv_dir / f"{table_name}.csv"
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(cols)
        writer.writerows(rows)

def main():
    CSV_DIR.mkdir(exist_ok=True)

    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")

    # ─── Core occupation table ───
    print("\n=== CORE: Occupation Data ===")
    h, d = read_xlsx("Occupation Data.xlsx")
    if h:
        create_table(conn, "occupations", h, d, filter_finserv=True)

    # ─── Descriptor tables (drop stats) ───
    descriptor_files = {
        "Knowledge.xlsx": "knowledge",
        "Skills.xlsx": "skills",
        "Abilities.xlsx": "abilities",
        "Work Activities.xlsx": "work_activities",
        "Work Context.xlsx": "work_context",
        "Work Styles.xlsx": "work_styles",
        "Work Values.xlsx": "work_values",
        "Interests.xlsx": "interests",
    }
    print("\n=== DESCRIPTOR TABLES ===")
    for filename, table_name in descriptor_files.items():
        h, d = read_xlsx(filename, drop_stats=True)
        if h:
            create_table(conn, table_name, h, d, filter_finserv=True)

    # ─── Education/Training ───
    print("\n=== EDUCATION & TRAINING ===")
    h, d = read_xlsx("Education, Training, and Experience.xlsx", drop_stats=True)
    if h:
        create_table(conn, "education_training", h, d, filter_finserv=True)

    h, d = read_xlsx("Education, Training, and Experience Categories.xlsx")
    if h:
        create_table(conn, "education_training_categories", h, d, filter_finserv=False)

    h, d = read_xlsx("Job Zones.xlsx")
    if h:
        create_table(conn, "job_zones", h, d, filter_finserv=True)

    h, d = read_xlsx("Job Zone Reference.xlsx")
    if h:
        create_table(conn, "job_zone_reference", h, d, filter_finserv=False)

    # ─── Task tables ───
    print("\n=== TASK TABLES ===")
    h, d = read_xlsx("Task Statements.xlsx")
    if h:
        create_table(conn, "task_statements", h, d, filter_finserv=True)

    h, d = read_xlsx("Task Ratings.xlsx", drop_stats=True)
    if h:
        create_table(conn, "task_ratings", h, d, filter_finserv=True)

    h, d = read_xlsx("Emerging Tasks.xlsx")
    if h:
        create_table(conn, "emerging_tasks", h, d, filter_finserv=True)

    h, d = read_xlsx("Task Categories.xlsx")
    if h:
        create_table(conn, "task_categories", h, d, filter_finserv=False)

    h, d = read_xlsx("Tasks to DWAs.xlsx")
    if h:
        create_table(conn, "tasks_to_dwas", h, d, filter_finserv=True)

    # ─── Technology & Tools ───
    print("\n=== TECHNOLOGY & TOOLS ===")
    h, d = read_xlsx("Technology Skills.xlsx")
    if h:
        create_table(conn, "technology_skills", h, d, filter_finserv=True)

    h, d = read_xlsx("Tools Used.xlsx")
    if h:
        create_table(conn, "tools_used", h, d, filter_finserv=True)

    # ─── Title tables ───
    print("\n=== TITLES ===")
    h, d = read_xlsx("Alternate Titles.xlsx")
    if h:
        create_table(conn, "alternate_titles", h, d, filter_finserv=True)

    h, d = read_xlsx("Sample of Reported Titles.xlsx")
    if h:
        create_table(conn, "reported_titles", h, d, filter_finserv=True)

    # ─── Relationships ───
    print("\n=== RELATIONSHIPS ===")
    h, d = read_xlsx("Related Occupations.xlsx")
    if h:
        # Filter: keep if EITHER the source OR related code is in our set
        cols = [sanitize_col(x) for x in h]
        soc_idx = None
        related_idx = None
        for i, c in enumerate(cols):
            if c == 'onetsoc_code' or c == 'onet_soc_code':
                soc_idx = i
            if 'related' in c and 'code' in c:
                related_idx = i
        if soc_idx is not None:
            d = [r for r in d if (r[soc_idx] and is_finserv_code(str(r[soc_idx])))]
        create_table(conn, "related_occupations", h, d, filter_finserv=False)

    # ─── Reference tables (no filtering) ───
    print("\n=== REFERENCE TABLES ===")
    ref_files = {
        "Content Model Reference.xlsx": "content_model_reference",
        "Scales Reference.xlsx": "scales_reference",
        "UNSPSC Reference.xlsx": "unspsc_reference",
        "DWA Reference.xlsx": "dwa_reference",
        "IWA Reference.xlsx": "iwa_reference",
    }
    for filename, table_name in ref_files.items():
        h, d = read_xlsx(filename)
        if h:
            create_table(conn, table_name, h, d, filter_finserv=False)

    conn.commit()

    # ─── Export all tables to CSV ───
    print("\n=== EXPORTING CSVs ===")
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [r[0] for r in cursor.fetchall()]
    for t in tables:
        export_csv(conn, t, CSV_DIR)
        print(f"  Exported {t}.csv")

    # ─── Summary ───
    print("\n=== SUMMARY ===")
    occ_count = conn.execute("SELECT COUNT(DISTINCT \"onetsoc_code\") FROM occupations").fetchone()[0]
    print(f"Total occupations: {occ_count}")
    for t in tables:
        count = conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
        print(f"  {t}: {count}")

    conn.close()
    print(f"\nDatabase written to: {DB_PATH}")
    print(f"CSVs written to: {CSV_DIR}/")

if __name__ == "__main__":
    main()
