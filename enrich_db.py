#!/usr/bin/env python3
"""
Enrich the onet-finserv database with additional sources:
- ESCO skills crosswalk
- OOH crosswalk
- CIP crosswalk
- Curated: certifications/licenses
- Curated: modern role mapping
- Curated: certification competency areas
- NICE cybersecurity tasks & crosswalk
"""
import sqlite3
import csv
import openpyxl
from pathlib import Path

DB_PATH = Path("onet_finserv.db")
CSV_DIR = Path("csv")
DATA_DIR = Path("data")

def get_finserv_codes(conn):
    """Get all O*NET-SOC codes currently in the database."""
    rows = conn.execute("SELECT onet_soc_code FROM occupations").fetchall()
    return {r[0] for r in rows}

def export_csv(conn, table_name):
    cursor = conn.execute(f'SELECT * FROM "{table_name}"')
    cols = [d[0] for d in cursor.description]
    rows = cursor.fetchall()
    with open(CSV_DIR / f"{table_name}.csv", 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(cols)
        writer.writerows(rows)

def load_esco_crosswalk(conn, finserv_codes):
    """Load ESCO occupation-to-O*NET crosswalk, filtered to our codes."""
    print("\n=== ESCO CROSSWALK ===")
    filepath = DATA_DIR / "esco_onet_crosswalk.csv"
    if not filepath.exists():
        print("  ESCO crosswalk file not found, skipping")
        return

    rows = []
    with open(filepath, 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        all_rows = list(reader)
        # Find header row (row 16 has the actual column names)
        header_idx = None
        for i, row in enumerate(all_rows):
            if row and row[0] == 'O*NET Id':
                header_idx = i
                break
        if header_idx is None:
            print("  Could not find ESCO header row, skipping")
            return
        headers = all_rows[header_idx]
        for row in all_rows[header_idx+1:]:
            if len(row) < 7:
                continue
            onet_code = row[0].strip()
            if onet_code in finserv_codes:
                rows.append((
                    row[3].strip(),  # ESCO URI
                    row[4].strip(),  # ESCO Title
                    onet_code,
                    row[1].strip(),  # O*NET Title
                    row[6].strip(),  # Match type
                ))

    conn.execute("DROP TABLE IF EXISTS esco_crosswalk")
    conn.execute("""CREATE TABLE esco_crosswalk (
        esco_uri TEXT,
        esco_occupation TEXT,
        onet_soc_code TEXT,
        onet_occupation TEXT,
        relation_type TEXT
    )""")
    conn.executemany("INSERT INTO esco_crosswalk VALUES (?,?,?,?,?)", rows)
    print(f"  esco_crosswalk: {len(rows)} rows")

def load_ooh_crosswalk(conn, finserv_codes):
    """Load OOH Handbook crosswalk."""
    print("\n=== OOH CROSSWALK ===")
    filepath = DATA_DIR / "ooh_crosswalk.xlsx"
    if not filepath.exists():
        print("  OOH crosswalk file not found, skipping")
        return

    wb = openpyxl.load_workbook(filepath, read_only=True)
    ws = wb.active
    all_rows = list(ws.iter_rows(values_only=True))
    wb.close()

    # Headers are on row index 3
    headers = [str(h).strip() if h else f'col_{i}' for i, h in enumerate(all_rows[3])]
    print(f"  OOH headers: {headers}")

    rows = []
    for r in all_rows[4:]:
        if not r or not r[0]:
            continue
        vals = [str(v).strip() if v else '' for v in r]
        onet_code = vals[2]  # O*NET-SOC 2019 Code
        if onet_code in finserv_codes:
            rows.append(tuple(vals))

    conn.execute("DROP TABLE IF EXISTS ooh_crosswalk")
    conn.execute("""CREATE TABLE ooh_crosswalk (
        ooh_code TEXT,
        ooh_title TEXT,
        onet_soc_code TEXT,
        onet_soc_title TEXT,
        ooh_url TEXT
    )""")
    conn.executemany("INSERT INTO ooh_crosswalk VALUES (?,?,?,?,?)", rows)
    print(f"  ooh_crosswalk: {len(rows)} rows")

def load_cip_crosswalk(conn, finserv_codes):
    """Load CIP education program crosswalk."""
    print("\n=== CIP CROSSWALK ===")
    filepath = DATA_DIR / "cip_crosswalk.xlsx"
    if not filepath.exists():
        print("  CIP crosswalk file not found, skipping")
        return

    wb = openpyxl.load_workbook(filepath, read_only=True)
    ws = wb.active
    all_rows = list(ws.iter_rows(values_only=True))
    wb.close()

    # Headers are on row index 3
    headers = [str(h).strip() if h else f'col_{i}' for i, h in enumerate(all_rows[3])]
    print(f"  CIP headers: {headers}")

    rows = []
    for r in all_rows[4:]:
        if not r or not r[0]:
            continue
        vals = [str(v).strip() if v else '' for v in r]
        onet_code = vals[2]  # O*NET-SOC 2019 Code
        if onet_code in finserv_codes:
            rows.append(tuple(vals))

    conn.execute("DROP TABLE IF EXISTS cip_crosswalk")
    conn.execute("""CREATE TABLE cip_crosswalk (
        cip_code TEXT,
        cip_title TEXT,
        onet_soc_code TEXT,
        onet_soc_title TEXT
    )""")
    conn.executemany("INSERT INTO cip_crosswalk VALUES (?,?,?,?)", rows)
    print(f"  cip_crosswalk: {len(rows)} rows")

def build_certifications(conn):
    """Build curated certifications/licenses table."""
    print("\n=== CERTIFICATIONS & LICENSES ===")
    certs = [
        # (credential, type, issuing_body, required_or_preferred, regulatory, applicable SOC codes)
        ("SIE (Securities Industry Essentials)", "License", "FINRA", "Required", "Y",
         "41-3031.00,13-2051.00,13-2052.00,13-2072.00"),
        ("Series 7 (General Securities Representative)", "License", "FINRA", "Required", "Y",
         "41-3031.00,13-2051.00,13-2052.00"),
        ("Series 63 (Uniform Securities Agent State Law)", "License", "NASAA/FINRA", "Required", "Y",
         "41-3031.00,13-2051.00,13-2052.00"),
        ("Series 65 (Uniform Investment Adviser Law)", "License", "NASAA/FINRA", "Required", "Y",
         "13-2052.00"),
        ("Series 66 (Uniform Combined State Law)", "License", "NASAA/FINRA", "Preferred", "Y",
         "41-3031.00,13-2051.00,13-2052.00"),
        ("Series 24 (General Securities Principal)", "License", "FINRA", "Required", "Y",
         "11-3031.00"),
        ("Series 3 (National Commodities Futures)", "License", "FINRA/NFA", "Required", "Y",
         "41-3031.00,13-2051.00"),
        ("Series 79 (Investment Banking Representative)", "License", "FINRA", "Required", "Y",
         "13-2051.00,41-3031.00"),
        ("CFA (Chartered Financial Analyst)", "Designation", "CFA Institute", "Preferred", "N",
         "13-2051.00,13-2052.00,11-3031.00"),
        ("CFP (Certified Financial Planner)", "Certification", "CFP Board", "Preferred", "N",
         "13-2052.00"),
        ("CPA (Certified Public Accountant)", "License", "State Boards of Accountancy", "Required", "Y",
         "13-2011.00,11-3031.00"),
        ("FRM (Financial Risk Manager)", "Certification", "GARP", "Preferred", "N",
         "13-2054.00,13-2051.00"),
        ("CAIA (Chartered Alternative Investment Analyst)", "Designation", "CAIA Association", "Preferred", "N",
         "13-2051.00"),
        ("CAMS (Certified Anti-Money Laundering Specialist)", "Certification", "ACAMS", "Preferred", "N",
         "13-2061.00,13-1041.00"),
        ("CIA (Certified Internal Auditor)", "Certification", "IIA", "Preferred", "N",
         "13-2011.00"),
        ("CISA (Certified Information Systems Auditor)", "Certification", "ISACA", "Preferred", "N",
         "13-2011.00,15-1212.00"),
        ("CISSP (Certified Information Systems Security Professional)", "Certification", "ISC2", "Preferred", "N",
         "15-1212.00,15-1299.05"),
        ("PMP (Project Management Professional)", "Certification", "PMI", "Preferred", "N",
         "13-1082.00,13-1111.00"),
        ("CSC (Canadian Securities Course)", "License", "CSI (Canada)", "Required", "Y",
         "41-3031.00,13-2051.00,13-2052.00"),
        ("CIM (Chartered Investment Manager)", "Designation", "CSI (Canada)", "Preferred", "N",
         "13-2051.00,13-2052.00,11-3031.00"),
        ("SAS/Python/R Certification", "Certification", "Various", "Preferred", "N",
         "15-2051.00,15-2041.00"),
        ("AWS/Azure/GCP Cloud Certification", "Certification", "AWS/Microsoft/Google", "Preferred", "N",
         "15-1241.00,15-1244.00,15-1243.00"),
        ("CRISC (Certified in Risk and Information Systems Control)", "Certification", "ISACA", "Preferred", "N",
         "13-2054.00,15-1212.00"),
        ("SOC 2 Type II Examiner", "Certification", "AICPA", "Preferred", "N",
         "13-2011.00,15-1212.00"),
    ]

    conn.execute("DROP TABLE IF EXISTS certifications_licenses")
    conn.execute("""CREATE TABLE certifications_licenses (
        credential_name TEXT,
        credential_type TEXT,
        issuing_body TEXT,
        required_or_preferred TEXT,
        regulatory_requirement TEXT,
        applicable_onet_soc_codes TEXT
    )""")

    expanded_rows = []
    for c in certs:
        expanded_rows.append(c)

    conn.executemany("INSERT INTO certifications_licenses VALUES (?,?,?,?,?,?)", expanded_rows)
    print(f"  certifications_licenses: {len(expanded_rows)} rows")

def build_cert_competency_areas(conn):
    """Build certification competency areas (task proxies from exam outlines)."""
    print("\n=== CERTIFICATION COMPETENCY AREAS ===")
    areas = [
        # Series 7
        ("Series 7", "F1: Customer Prospecting & Relationship Building", "Contacts and builds relationships with current and potential customers; develops and distributes promotional and advertising material", "41-3031.00,13-2051.00,13-2052.00"),
        ("Series 7", "F2: Account Opening & Customer Profiling", "Opens accounts after obtaining and evaluating customers' financial profile and investment objectives", "41-3031.00,13-2051.00,13-2052.00"),
        ("Series 7", "F3: Product Suitability & Recommendations", "Provides customers with information about investments and makes suitable recommendations based on financial objectives and risk tolerance", "41-3031.00,13-2051.00,13-2052.00"),
        ("Series 7", "F4: Trade Execution & Order Handling", "Processes, completes, and confirms purchase and sale transactions; handles order types and settlement procedures", "41-3031.00,43-4011.00"),
        ("Series 7", "F5: Account Maintenance & Regulatory Compliance", "Maintains and services customer accounts; ensures compliance with regulations and firm procedures", "41-3031.00,13-1041.00"),
        # CFA
        ("CFA", "Ethical & Professional Standards", "Apply the Code of Ethics and Standards of Professional Conduct to investment analysis and portfolio management situations", "13-2051.00,13-2052.00"),
        ("CFA", "Quantitative Methods", "Apply statistical and quantitative tools to investment analysis including time value of money, probability, regression, and time-series analysis", "13-2051.00,15-2041.00"),
        ("CFA", "Economics", "Analyze macroeconomic and microeconomic factors affecting investment markets, currencies, and interest rates", "13-2051.00"),
        ("CFA", "Financial Statement Analysis", "Analyze financial statements to evaluate company performance, quality of earnings, and financial position for investment decisions", "13-2051.00,13-2011.00"),
        ("CFA", "Corporate Issuers", "Evaluate corporate governance, capital structure, capital budgeting, and working capital management decisions", "13-2051.00"),
        ("CFA", "Equity Investments", "Analyze and value equity securities using fundamental, technical, and quantitative approaches", "13-2051.00"),
        ("CFA", "Fixed Income", "Analyze and value fixed-income securities; assess credit risk, interest rate risk, and yield curve strategies", "13-2051.00"),
        ("CFA", "Derivatives", "Analyze and value derivative instruments including options, futures, forwards, and swaps for hedging and speculation", "13-2051.00,13-2054.00"),
        ("CFA", "Alternative Investments", "Evaluate alternative investment strategies including real estate, private equity, hedge funds, and commodities", "13-2051.00"),
        ("CFA", "Portfolio Management & Wealth Planning", "Construct and manage investment portfolios aligned to client objectives, risk tolerances, and constraints; develop investment policy statements", "13-2051.00,13-2052.00,11-3031.00"),
        # FRM (GARP)
        ("FRM", "Foundations of Risk Management", "Apply risk management frameworks, governance structures, and enterprise risk management principles", "13-2054.00"),
        ("FRM", "Quantitative Analysis", "Apply statistical tools, Monte Carlo simulation, and linear/non-linear models to risk measurement", "13-2054.00,15-2041.00"),
        ("FRM", "Financial Markets & Products", "Analyze derivatives, structured products, and fixed income instruments for risk management purposes", "13-2054.00,13-2051.00"),
        ("FRM", "Valuation & Risk Models", "Apply Value-at-Risk (VaR), Expected Shortfall, stress testing, and scenario analysis to quantify market risk exposures", "13-2054.00"),
        ("FRM", "Market Risk Measurement & Management", "Measure and manage market risk using parametric and non-parametric methods; assess model risk", "13-2054.00"),
        ("FRM", "Credit Risk Measurement & Management", "Analyze credit risk using structural and reduced-form models; assess counterparty risk and credit derivatives", "13-2054.00,13-2041.00"),
        ("FRM", "Operational Risk & Resilience", "Identify, assess, and mitigate operational risks including cyber risk, model risk, and business continuity", "13-2054.00,13-1041.00"),
        ("FRM", "Liquidity & Treasury Risk Management", "Manage liquidity risk, funding risk, and interest rate risk in the banking book", "13-2054.00,11-3031.00"),
        # CAMS (ACAMS)
        ("CAMS", "Money Laundering & Terrorist Financing Risks", "Identify money laundering methods, typologies, and terrorist financing patterns across financial products and services", "13-2061.00,13-1041.00"),
        ("CAMS", "AML/CFT Compliance Standards", "Apply regulatory frameworks including BSA, FATF recommendations, EU Anti-Money Laundering Directives, and FINTRAC (Canada)", "13-2061.00,13-1041.00"),
        ("CAMS", "KYC/CDD/EDD Processes", "Conduct customer due diligence, enhanced due diligence for high-risk clients, PEP screening, and beneficial ownership verification", "13-2061.00,43-4141.00"),
        ("CAMS", "Transaction Monitoring & SAR Filing", "Monitor customer transactions for suspicious activity; investigate alerts and file Suspicious Activity Reports (SARs) with FinCEN/FINTRAC", "13-2061.00"),
        ("CAMS", "Sanctions Screening & Compliance", "Screen transactions and customers against OFAC, EU, UN, and other sanctions lists; manage sanctions compliance programs", "13-2061.00,13-1041.00"),
        # CPA (AICPA)
        ("CPA", "Audit & Attestation", "Plan and perform audit engagements; evaluate internal controls; issue audit opinions on financial statements", "13-2011.00"),
        ("CPA", "Financial Accounting & Reporting", "Apply US GAAP and IFRS to prepare and analyze financial statements; account for complex transactions", "13-2011.00"),
        ("CPA", "Regulation (Tax & Business Law)", "Apply federal tax law to individuals and entities; understand business law, ethics, and federal regulatory requirements", "13-2011.00,13-2082.00"),
        ("CPA", "Business Environment & Concepts", "Analyze corporate governance, economic concepts, financial management, IT, and operations management", "13-2011.00,13-1111.00"),
    ]

    conn.execute("DROP TABLE IF EXISTS certification_competency_areas")
    conn.execute("""CREATE TABLE certification_competency_areas (
        credential_name TEXT,
        competency_area TEXT,
        competency_description TEXT,
        applicable_onet_soc_codes TEXT
    )""")
    conn.executemany("INSERT INTO certification_competency_areas VALUES (?,?,?,?)", areas)
    print(f"  certification_competency_areas: {len(areas)} rows")

def build_modern_role_mapping(conn):
    """Build the modern FinServ roles mapping."""
    print("\n=== MODERN ROLE MAPPING ===")
    roles = [
        # AI & Data
        ("AI/ML Engineer (Finance)", "15-2051.00", "AI & Data", "Builds production ML models for trading, fraud detection, credit scoring. Requires Python, TensorFlow/PyTorch, cloud ML platforms."),
        ("AI Governance / Responsible AI Lead", "15-2051.00", "AI & Data", "Oversees AI model fairness, bias testing, regulatory compliance (EU AI Act, SR 11-7, OCC model risk guidance)."),
        ("Chief AI Officer", "11-3021.00", "AI & Data", "C-suite role defining AI strategy. Emerged ~2024 at major banks. Reports to CEO/CTO."),
        ("NLP/Conversational AI Engineer", "15-2051.00", "AI & Data", "Builds chatbots, document processing, sentiment analysis models for financial services."),
        ("AI/ML Ops Engineer (MLOps)", "15-1244.00", "AI & Data", "Deploys and monitors ML models in production. Manages ML pipelines, model versioning, drift detection."),
        ("Quantitative Developer (Quant Dev)", "15-1252.00", "AI & Data", "Implements pricing models, risk engines, and execution algorithms. C++/Python/Java."),
        ("Quantitative Researcher", "15-2041.00", "AI & Data", "Develops alpha signals, statistical arbitrage models, and research frameworks."),
        ("RPA Developer (Finance)", "15-1252.00", "AI & Data", "Automates reconciliation, reporting, onboarding workflows using UiPath/Automation Anywhere/Power Automate."),
        ("Data Engineer (Finance)", "15-1243.00", "AI & Data", "Builds data pipelines for risk, regulatory reporting (CCAR, DFAST), and analytics platforms."),
        # FinTech & Digital
        ("FinTech Product Manager", "11-2021.00", "FinTech & Digital", "Owns digital banking/payments product roadmaps. Bridges tech teams and business stakeholders."),
        ("Crypto/Digital Assets Analyst", "13-2051.00", "FinTech & Digital", "Covers DeFi protocols, tokenization, stablecoins, digital asset custody. Emerging regulatory space."),
        ("Blockchain Engineer", "15-1299.07", "FinTech & Digital", "Develops smart contracts, DLT infrastructure. New O*NET code, may lack full profile data."),
        ("Digital Payments Specialist", "13-2099.00", "FinTech & Digital", "Manages payment rails: ACH, Fedwire, SWIFT, real-time payments (FedNow, RTP), ISO 20022 migration."),
        ("Open Banking/API Strategist", "15-1211.00", "FinTech & Digital", "Manages third-party data sharing under open banking frameworks (US: CFPB 1033, Canada: open banking consultations)."),
        # International Financial Services
        ("Global Custody Operations Analyst", "43-3031.00", "International", "Manages cross-border securities safekeeping, settlement, corporate actions, proxy voting for global assets."),
        ("Trade Settlement / Middle Office Analyst", "43-3031.00", "International", "Handles T+1/T+2 trade matching, fails management, SWIFT messaging, reconciliation across markets."),
        ("Correspondent Banking Relationship Manager", "41-3031.00", "International", "Manages nostro/vostro relationships with foreign banks. Critical for cross-border payments and trade finance."),
        ("FATCA/CRS Compliance Analyst", "13-1041.00", "International", "US FATCA + OECD Common Reporting Standard for cross-border tax information exchange."),
        ("Sanctions Screening Analyst", "13-2061.00", "International", "Screens transactions against OFAC, EU, UN, OSFI sanctions lists. Manages alert investigation and escalation."),
        ("Cross-Border Payments Specialist", "13-2099.00", "International", "Manages international wire transfers, FX settlement, correspondent banking, and payment compliance."),
        ("Transfer Pricing Analyst", "13-2011.00", "International", "Intercompany pricing for multinational financial services entities under OECD BEPS guidelines."),
        ("International Tax Specialist", "13-2011.00", "International", "Treaty analysis, withholding tax, BEPS compliance, Pillar Two minimum tax implementation."),
        ("Foreign Exchange (FX) Trader/Analyst", "13-2051.00", "International", "Spot/forward/options FX for institutional clients. Manages FX risk and hedging strategies."),
        ("Global Markets Operations", "43-3031.00", "International", "Post-trade processing for multi-market, multi-currency portfolios. DTCC, Euroclear, Clearstream interfaces."),
        # Compliance & Risk (expanded)
        ("BSA/AML Investigator", "13-2061.00", "Compliance & Risk", "Files SARs with FinCEN/FINTRAC, investigates suspicious activity, manages case files."),
        ("Model Risk Analyst", "13-2054.00", "Compliance & Risk", "Validates quantitative models per SR 11-7/OCC 2011-12. Reviews model assumptions, backtesting, outcomes analysis."),
        ("Third-Party Risk Manager", "13-1111.00", "Compliance & Risk", "Assesses vendor risk per OCC guidance on third-party relationships. Due diligence, ongoing monitoring, exit planning."),
        ("ESG/Sustainability Analyst", "13-2051.00", "Compliance & Risk", "SEC climate disclosure rules, ISSB standards, ESG rating integration into investment processes."),
        ("Data Privacy Officer", "13-1041.00", "Compliance & Risk", "Manages compliance with CCPA, GDPR, PIPEDA (Canada), GLBA privacy requirements."),
        ("RegTech Specialist", "15-1211.00", "Compliance & Risk", "Implements regulatory technology solutions for compliance automation, regulatory reporting, surveillance."),
        ("Operational Resilience Manager", "13-1111.00", "Compliance & Risk", "Manages business continuity per DORA (EU), FCA/PRA (UK), OCC resilience expectations, OSFI (Canada)."),
        ("Cloud Security Architect", "15-1212.00", "Compliance & Risk", "Cloud security for regulated environments. SOC 2, FedRAMP, OSFI B-13 (Canada) cloud guidelines."),
        ("Financial Crime Intelligence Analyst", "13-2061.00", "Compliance & Risk", "Strategic intelligence on money laundering typologies, terrorist financing, proliferation finance."),
        ("KYC/CDD Analyst", "43-4141.00", "Compliance & Risk", "Customer onboarding due diligence, PEP screening, beneficial ownership verification, periodic reviews."),
    ]

    conn.execute("DROP TABLE IF EXISTS modern_role_mapping")
    conn.execute("""CREATE TABLE modern_role_mapping (
        modern_role_title TEXT,
        best_fit_onet_soc_code TEXT,
        role_category TEXT,
        description TEXT
    )""")
    conn.executemany("INSERT INTO modern_role_mapping VALUES (?,?,?,?)", roles)
    print(f"  modern_role_mapping: {len(roles)} rows")

def build_nice_cyber(conn):
    """Build NICE cybersecurity work roles crosswalk and tasks relevant to FinServ."""
    print("\n=== NICE CYBERSECURITY ROLES & TASKS ===")

    # NICE Work Roles relevant to Financial Services (subset of 52)
    nice_roles = [
        ("SP-RSK-001", "Authorizing Official/Designating Representative", "Oversee, Govern", "15-1212.00", "Senior official authorizing IT systems; certifies risk acceptance for financial systems"),
        ("OV-MGT-001", "Information Systems Security Manager", "Oversee, Govern", "15-1212.00", "Manages cybersecurity program; ensures compliance with NYDFS 23 NYCRR 500, FFIEC, PCI-DSS"),
        ("OV-MGT-002", "Communications Security (COMSEC) Manager", "Oversee, Govern", "15-1212.00", "Manages secure communications; critical for trading floor and cross-border banking communications"),
        ("PR-CDA-001", "Cyber Defense Analyst", "Protect, Defend", "15-1212.00", "Analyzes cybersecurity threats to financial systems; monitors SIEM alerts and threat intelligence"),
        ("PR-INF-001", "Cyber Defense Infrastructure Support Specialist", "Protect, Defend", "15-1212.00", "Maintains and secures network infrastructure for financial services environments"),
        ("PR-CIR-001", "Cyber Defense Incident Responder", "Protect, Defend", "15-1212.00", "Responds to cybersecurity incidents affecting financial systems; manages incident lifecycle"),
        ("PR-VAM-001", "Vulnerability Assessment Analyst", "Protect, Defend", "15-1212.00", "Conducts vulnerability assessments of financial services IT infrastructure and applications"),
        ("AN-TGT-001", "Threat/Warning Analyst", "Analyze", "15-1212.00", "Analyzes cyber threat landscape for financial sector; tracks threat actors targeting banks"),
        ("AN-ASA-001", "All-Source Analyst", "Analyze", "15-1212.00", "Integrates multiple intelligence sources to assess threats to financial infrastructure"),
        ("SP-ARC-001", "Security Architect", "Securely Provision", "15-1299.05", "Designs security architecture for financial services platforms, cloud migration, API security"),
        ("SP-DEV-001", "Secure Software Assessor", "Securely Provision", "15-1253.00", "Assesses software security for banking applications, trading platforms, mobile banking apps"),
        ("SP-SYS-001", "Information Systems Security Developer", "Securely Provision", "15-1252.00", "Develops secure financial applications with encryption, secure coding, OWASP compliance"),
        ("OM-DTA-001", "Database Administrator", "Operate, Maintain", "15-1242.00", "Manages database security for financial data; implements encryption at rest and in transit"),
        ("OM-NET-001", "Network Operations Specialist", "Operate, Maintain", "15-1244.00", "Operates and monitors network infrastructure for financial services"),
        ("IN-FOR-001", "Cyber Crime Investigator", "Investigate", "15-1299.06", "Investigates cyber crimes targeting financial institutions; supports law enforcement coordination"),
        ("IN-FOR-002", "Digital Forensics Analyst", "Investigate", "15-1299.06", "Collects and analyzes digital evidence related to financial fraud and cyber incidents"),
        ("OV-TEA-001", "Cyber Instructional Curriculum Developer", "Oversee, Govern", "13-1151.00", "Develops cybersecurity awareness training for financial services employees"),
        ("OV-SPP-001", "Cyber Workforce Developer and Manager", "Oversee, Govern", "11-3021.00", "Plans and manages the cybersecurity workforce for financial organizations"),
        ("SP-RSK-002", "Security Control Assessor", "Securely Provision", "15-1212.00", "Assesses security controls effectiveness; supports SOC 2 audits and regulatory examinations"),
        ("OV-LGA-001", "Cyber Legal Advisor", "Oversee, Govern", "23-1011.00", "Provides legal guidance on cybersecurity regulations, breach notification, and privacy laws"),
    ]

    conn.execute("DROP TABLE IF EXISTS nice_cyber_crosswalk")
    conn.execute("""CREATE TABLE nice_cyber_crosswalk (
        nice_work_role_id TEXT,
        nice_work_role_name TEXT,
        nice_category TEXT,
        onet_soc_code TEXT,
        finserv_context TEXT
    )""")
    conn.executemany("INSERT INTO nice_cyber_crosswalk VALUES (?,?,?,?,?)", nice_roles)
    print(f"  nice_cyber_crosswalk: {len(nice_roles)} rows")

    # NICE Task statements (curated subset relevant to FinServ)
    nice_tasks = [
        ("T0001", "SP-RSK-001", "Advise senior management on risk levels and security posture of financial systems"),
        ("T0002", "SP-RSK-001", "Authorize system operation and accept residual risk for financial IT systems"),
        ("T0003", "OV-MGT-001", "Develop and maintain cybersecurity policies aligned with FFIEC, NYDFS, PCI-DSS requirements"),
        ("T0004", "OV-MGT-001", "Manage cybersecurity incidents and coordinate response with regulators (OCC, SEC, NYDFS)"),
        ("T0005", "OV-MGT-001", "Ensure compliance with GLBA Safeguards Rule and financial sector cybersecurity regulations"),
        ("T0006", "PR-CDA-001", "Monitor SIEM systems for anomalous activity in trading systems, payment networks, and banking applications"),
        ("T0007", "PR-CDA-001", "Analyze network traffic and system logs to identify threats to financial data and customer PII"),
        ("T0008", "PR-CDA-001", "Correlate threat intelligence with alerts from financial services threat sharing organizations (FS-ISAC)"),
        ("T0009", "PR-CIR-001", "Execute incident response procedures for data breaches affecting customer financial data"),
        ("T0010", "PR-CIR-001", "Coordinate breach notification with legal, compliance, and regulators per state/federal requirements"),
        ("T0011", "PR-CIR-001", "Perform containment, eradication, and recovery for compromised financial systems"),
        ("T0012", "PR-VAM-001", "Conduct vulnerability scans and penetration tests on internet banking, mobile apps, and trading platforms"),
        ("T0013", "PR-VAM-001", "Assess vulnerabilities in third-party vendor systems and APIs per OCC vendor risk guidance"),
        ("T0014", "SP-ARC-001", "Design zero-trust architectures for financial services cloud and hybrid environments"),
        ("T0015", "SP-ARC-001", "Architect encryption and key management solutions for data at rest and in transit"),
        ("T0016", "SP-ARC-001", "Design API security frameworks for open banking and third-party data sharing"),
        ("T0017", "SP-DEV-001", "Assess OWASP Top 10 vulnerabilities in financial services web applications"),
        ("T0018", "SP-SYS-001", "Implement secure authentication and authorization for customer-facing financial applications"),
        ("T0019", "IN-FOR-001", "Investigate unauthorized access to customer accounts and financial fraud schemes"),
        ("T0020", "IN-FOR-002", "Collect and preserve digital evidence from compromised banking systems for regulatory investigation"),
        ("T0021", "AN-TGT-001", "Track advanced persistent threats (APTs) targeting the financial services sector"),
        ("T0022", "AN-TGT-001", "Develop threat profiles for nation-state and cybercriminal groups targeting banks"),
        ("T0023", "SP-RSK-002", "Conduct security control assessments supporting SOC 1/SOC 2 audits for financial institutions"),
        ("T0024", "OV-LGA-001", "Advise on cybersecurity breach notification requirements across US states and Canadian provinces"),
        ("T0025", "OV-TEA-001", "Develop phishing simulation programs and security awareness training for financial services staff"),
    ]

    conn.execute("DROP TABLE IF EXISTS nice_tasks")
    conn.execute("""CREATE TABLE nice_tasks (
        nice_task_id TEXT,
        nice_work_role_id TEXT,
        task_statement TEXT
    )""")
    conn.executemany("INSERT INTO nice_tasks VALUES (?,?,?)", nice_tasks)
    print(f"  nice_tasks: {len(nice_tasks)} rows")

def build_task_trends(conn):
    """Build task trend overlay from WEF Future of Jobs analysis."""
    print("\n=== TASK TRENDS ===")
    trends = [
        ("Routine transaction processing", "Declining/Automating", "43-3071.00,43-4011.00,43-3021.00,43-3031.00", "WEF Future of Jobs 2025"),
        ("Manual data entry and reconciliation", "Declining/Automating", "43-3031.00,43-3021.00,43-9061.00", "WEF Future of Jobs 2025"),
        ("Basic customer service inquiries", "Declining/Automating", "43-4051.00,43-3071.00", "WEF Future of Jobs 2025"),
        ("Standardized report generation", "Declining/Automating", "13-2011.00,43-9111.00", "WEF Future of Jobs 2025"),
        ("AI model development and training", "Growing", "15-2051.00,15-1252.00", "WEF Future of Jobs 2025"),
        ("AI model oversight and governance", "Growing", "13-2054.00,13-1041.00,15-2051.00", "WEF Future of Jobs 2025"),
        ("Cybersecurity threat analysis", "Growing", "15-1212.00", "WEF Future of Jobs 2025"),
        ("Regulatory technology implementation", "Growing", "15-1211.00,13-1041.00", "WEF Future of Jobs 2025"),
        ("ESG analysis and reporting", "Growing", "13-2051.00,13-1041.00", "WEF Future of Jobs 2025"),
        ("Digital asset management and analysis", "Growing", "13-2051.00", "WEF Future of Jobs 2025"),
        ("Cloud infrastructure management", "Growing", "15-1241.00,15-1244.00,15-1212.00", "WEF Future of Jobs 2025"),
        ("Data privacy and consent management", "Growing", "13-1041.00,15-1212.00", "WEF Future of Jobs 2025"),
        ("Cross-border regulatory compliance", "Growing", "13-1041.00,13-2061.00", "WEF Future of Jobs 2025"),
        ("Advanced analytics and data science", "Growing", "15-2051.00,15-2041.00,15-2031.00", "WEF Future of Jobs 2025"),
        ("Real-time payment processing management", "Growing", "13-2099.00", "WEF Future of Jobs 2025"),
        ("Client advisory and relationship management", "Stable", "13-2052.00,41-3031.00", "WEF Future of Jobs 2025"),
        ("Complex audit and assurance", "Stable", "13-2011.00", "WEF Future of Jobs 2025"),
        ("Strategic risk assessment", "Stable", "13-2054.00,11-3031.00", "WEF Future of Jobs 2025"),
        ("Legal and regulatory interpretation", "Stable", "23-1011.00,13-1041.00", "WEF Future of Jobs 2025"),
        ("Investment research and analysis", "Stable", "13-2051.00", "WEF Future of Jobs 2025"),
    ]

    conn.execute("DROP TABLE IF EXISTS task_trends")
    conn.execute("""CREATE TABLE task_trends (
        task_category TEXT,
        trend TEXT,
        affected_onet_soc_codes TEXT,
        source TEXT
    )""")
    conn.executemany("INSERT INTO task_trends VALUES (?,?,?,?)", trends)
    print(f"  task_trends: {len(trends)} rows")

def main():
    conn = sqlite3.connect(str(DB_PATH))
    finserv_codes = get_finserv_codes(conn)
    print(f"Working with {len(finserv_codes)} financial services occupations")

    load_esco_crosswalk(conn, finserv_codes)
    load_ooh_crosswalk(conn, finserv_codes)
    load_cip_crosswalk(conn, finserv_codes)
    build_certifications(conn)
    build_cert_competency_areas(conn)
    build_modern_role_mapping(conn)
    build_nice_cyber(conn)
    build_task_trends(conn)

    conn.commit()

    # Export new tables to CSV
    print("\n=== EXPORTING NEW CSVs ===")
    new_tables = [
        "esco_crosswalk", "ooh_crosswalk", "cip_crosswalk",
        "certifications_licenses", "certification_competency_areas",
        "modern_role_mapping", "nice_cyber_crosswalk", "nice_tasks", "task_trends"
    ]
    for t in new_tables:
        try:
            export_csv(conn, t)
            count = conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
            print(f"  {t}.csv: {count} rows")
        except Exception as e:
            print(f"  {t}: ERROR - {e}")

    # Full summary
    print("\n=== FULL DATABASE SUMMARY ===")
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [r[0] for r in cursor.fetchall()]
    total = 0
    for t in tables:
        count = conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
        total += count
        print(f"  {t}: {count}")
    print(f"\nTotal rows across {len(tables)} tables: {total}")

    conn.close()

if __name__ == "__main__":
    main()
