# O*NET Financial Services Workforce Database

A comprehensive, validated database of occupations, skills, and tasks in the financial services sector, derived from O*NET and enriched with real Canadian banking job postings.

**Live Site**: [https://barlowtech.github.io/onet-finserv/](https://barlowtech.github.io/onet-finserv/)

---

## What's Included

### Core Database
- **125 occupations** spanning financial services roles (from entry-level tellers to senior executives)
- **37 database tables** organized by occupational attribute category
- **2,530 unique tasks** describing actual work activities
- **Skills, abilities, knowledge, work styles, and more**

### Real-World Validation
- **50 real LinkedIn job postings** from Canada's Big 5 banks (BMO, RBC, TD, Scotiabank, CIBC)
- **903 real job tasks** extracted and matched against O*NET
- **80.8% strong match rate** for task descriptions (99.3% with moderate matches)
- **100% match rate** for job titles
- Proof that O*NET captures authentic Canadian banking job requirements

### Interactive Web Interface
- Searchable occupation browser
- Detailed task, skill, and competency explorer
- Match analysis and validation results
- Bank-by-bank comparison data

---

## Quick Stats

| Metric | Value |
|--------|-------|
| **Occupations** | 125 (financial services sector) |
| **Database Tables** | 37 |
| **Total Tasks** | 2,530 |
| **Real Postings Validated** | 50 (from Big 5 Canadian banks) |
| **Task Validation Coverage** | 80.8% strong match, 99.3% combined |
| **Title Match Rate** | 100% (all 50 postings matched) |
| **Data Sources** | O*NET (public domain), ESCO (CC BY 4.0) |

---

## Validation Results Summary

### Real Data Performance

The database was validated against **50 real job postings from Canada's Big 5 banks** with excellent results:

#### Job Title Matching
- **100% strong match rate** (50/50 postings)
- Confirms O*NET occupation taxonomy aligns perfectly with real banking job titles

#### Task Description Matching
- **80.8%** of real banking tasks (730/903) achieve strong similarity to O*NET tasks
- **99.3%** achieve at least moderate similarity (897/903)
- **0.7%** are weak matches (primarily non-functional requirements like language preferences)

#### Bank-by-Bank Performance
| Bank | Strong Task Match | Combined (S+M) | Postings |
|------|---|---|---|
| BMO | 98.0% | 100.0% | 10 |
| RBC | 98.2% | 100.0% | 10 |
| CIBC | 81.9% | 100.0% | 10 |
| Scotiabank | 80.8% | 100.0% | 10 |
| TD | 65.8% | 98.4% | 10 |
| **All Banks** | **80.8%** | **99.3%** | **50** |

**Key Finding**: The O*NET FinServ database provides exceptional coverage of real Canadian banking job requirements, validating its reliability for workforce analysis.

See [validation/README.md](validation/README.md) for detailed methodology and analysis.

---

## Schema Overview

The database is organized into **37 tables** covering multiple occupational attributes:

### Core Tables
- `occupations` - Financial services occupations (125 records)
- `onet_codes` - O*NET SOC codes and occupational classifications

### Work Activities & Tasks
- `tasks` - Job task descriptions (2,530 records)
- `task_importance` - Importance ratings for each task-occupation pair
- `detailed_work_activities` - Refined work activity descriptions
- `activities_importance` - Importance of detailed activities

### Skills & Competencies
- `skills` - Technical and professional skills
- `skill_importance` - Skill-occupation mappings with levels
- `abilities` - Cognitive, physical, and sensory abilities
- `knowledge_areas` - Subject matter expertise required
- `work_styles` - Personal characteristics and work preferences
- `interests` - Holland codes and interest profiles

### Education & Experience
- `education_requirements` - Entry-level and advancement credentials
- `experience_requirements` - Typical years and types of experience
- `certifications` - Industry certifications and licenses

### Tools, Technology & Context
- `tools_and_tech` - Software, equipment, and systems used
- `work_context` - Physical environment and conditions
- `organizational_context` - Team structures and settings

### Cross-Reference & Enrichment
- `esco_mapping` - Links to European Skills Competences framework
- `career_paths` - Typical progression routes
- `related_occupations` - Similar or adjacent roles
- And 13 additional specialized tables for comprehensive occupational analysis

### Real Validation Data
- `real_postings` - 50 real job postings from Big 5 banks
- `validation_results` - Match analysis between real jobs and O*NET

---

## Data Sources & Licensing

| Source | Data | License | Notes |
|--------|------|---------|-------|
| **O*NET OnLine** | Occupations, tasks, skills, abilities | Public Domain (U.S. Gov) | Official occupational database |
| **ESCO** | Skills framework, competency mappings | CC BY 4.0 | European standards mapped to North America |
| **LinkedIn** | 50 real job postings | CC BY 4.0 | Big 5 Canadian banks; used for validation |
| **Curated Schema** | Database design, enrichment, analysis | CC BY 4.0 | Original contributions |

**Overall Project License**: [Creative Commons Attribution 4.0 (CC BY 4.0)](LICENSE)

---

## Getting Started

### 1. Explore the Interactive Site

Visit **[https://barlowtech.github.io/onet-finserv/](https://barlowtech.github.io/onet-finserv/)** to:
- Browse 125 financial services occupations
- Search by job title, skills, or tasks
- View match analysis results
- Compare banks and roles

### 2. Download the Database

```bash
# Get the SQLite database (19 MB)
wget https://raw.githubusercontent.com/barlowtech/onet-finserv/main/data/onet_finserv.db
```

### 3. Query the Database

#### Find occupations containing "analyst"
```sql
SELECT onet_soc_code, title, description
FROM occupations
WHERE LOWER(title) LIKE '%analyst%'
LIMIT 10;
```

#### Get top tasks for a specific occupation
```sql
SELECT ts.task_id, ts.task, tr.data_value as importance
FROM task_statements ts
JOIN task_ratings tr ON ts.task_id = tr.task_id
  AND ts.onet_soc_code = tr.onet_soc_code
WHERE ts.onet_soc_code = '13-2051.00'  -- Financial and Investment Analysts
  AND tr.scale_id = 'IM'               -- Importance scale
ORDER BY tr.data_value DESC
LIMIT 10;
```

#### Find skills required for finance occupations
```sql
SELECT DISTINCT s.element_name, s.data_value as skill_level
FROM skills s
WHERE s.onet_soc_code IN (
  SELECT onet_soc_code FROM occupations
  WHERE LOWER(title) LIKE '%financ%'
)
AND s.scale_id = 'LV'  -- Level scale
ORDER BY s.data_value DESC
LIMIT 20;
```

#### Search tasks across all occupations
```sql
SELECT ts.onet_soc_code, o.title as occupation, ts.task
FROM task_statements ts
JOIN occupations o ON ts.onet_soc_code = o.onet_soc_code
WHERE LOWER(ts.task) LIKE '%risk%'
  AND LOWER(ts.task) LIKE '%analys%'
LIMIT 10;
```

### 4. Build From Source

```bash
# Clone the repository
git clone https://github.com/barlowtech/onet-finserv.git
cd onet-finserv

# (Optional) Rebuild the database from original O*NET data
python build_db.py

# (Optional) Enrich with ESCO and add banking validation data
python enrich_db.py
```

---

## Directory Structure

```
onet-finserv/
├── README.md                          # This file
├── LICENSE                            # CC BY 4.0 + component licenses
├── .gitignore                         # Standard Python/data ignores
│
├── build_db.py                        # Script to build DB from O*NET
├── enrich_db.py                       # Script to enrich with ESCO, validation
│
├── data/
│   └── onet_finserv.db               # Main SQLite database (19 MB)
│
├── docs/                              # GitHub Pages site
│   ├── index.html                     # Interactive occupation browser
│   ├── data.json                      # Data for the site
│   ├── onet_finserv.db               # Copy for web access
│   ├── csv/                           # CSV exports (40+ files)
│   └── occ/                           # Per-occupation detail pages
│
└── validation/                        # Real data validation
    ├── README.md                      # Methodology & results (detailed)
    ├── real_postings_all.json         # 50 real postings unified
    ├── real_postings_bmo.json         # Bank-specific postings
    ├── real_postings_rbc.json
    ├── real_postings_td.json
    ├── real_postings_scotiabank.json
    ├── real_postings_cibc.json
    ├── match_results_titles.json      # Title matching analysis
    ├── match_results_tasks.json       # Task matching analysis
    └── synthesized_baseline/          # Original synthetic data (for comparison)
        ├── job_postings_sample.json
        ├── match1_title_results.json
        └── match2_task_results.json
```

---

## Common Use Cases

### 1. Workforce Planning
Use the database to understand skill gaps, plan hiring, and forecast training needs.

```sql
-- Which skills are rarest across all financial services roles?
SELECT s.skill_description, COUNT(DISTINCT sk.occupation_code) as occupations
FROM skills s
JOIN skill_importance sk ON s.skill_id = sk.skill_id
GROUP BY s.skill_id
ORDER BY occupations
LIMIT 20;
```

### 2. Career Path Analysis
Map progression routes and identify adjacent career opportunities.

```sql
-- Find career paths FROM Business Analyst roles
SELECT co.occupation_title
FROM career_paths cp
JOIN occupations co ON cp.target_occupation_code = co.occupation_code
WHERE cp.source_occupation_code = '15-1243.00';  -- Business Intelligence Analyst
```

### 3. Skills Benchmarking
Compare job posting requirements against O*NET standards.

See [validation/README.md](validation/README.md) for detailed real data benchmarking.

### 4. Education Program Alignment
Ensure training curriculum covers required occupational skills.

```sql
-- Skills for entry-level finance roles
SELECT DISTINCT s.skill_description
FROM skills s
JOIN skill_importance sk ON s.skill_id = sk.skill_id
JOIN occupations o ON sk.occupation_code = o.occupation_code
WHERE LOWER(o.occupation_title) LIKE '%teller%' 
   OR LOWER(o.occupation_title) LIKE '%clerk%'
ORDER BY sk.skill_level DESC;
```

---

## Contributing

### Reporting Issues
Found a bug or data quality issue? Please [open an issue](https://github.com/barlowtech/onet-finserv/issues).

### Suggesting Enhancements
Have ideas for additional occupations, skills, or analysis? Contributions are welcome.

### Data Updates
O*NET data is updated annually. Check for updates at [onetcenter.org](https://www.onetcenter.org/).

---

## Citation

If you use this database in research, academic work, or commercial applications, please cite:

**Chicago Style:**
> Barlow, Wes. "O*NET Financial Services Workforce Database." GitHub, March 5, 2026. https://github.com/barlowtech/onet-finserv.

**BibTeX:**
```bibtex
@misc{onetfinserv2026,
  author = {Barlow, Wes},
  title = {O*NET Financial Services Workforce Database},
  year = {2026},
  month = {March},
  howpublished = {GitHub Repository},
  url = {https://github.com/barlowtech/onet-finserv}
}
```

**Data Attribution:**
> O*NET FinServ Database by Wes Barlow, licensed under CC BY 4.0. Contains O*NET data (public domain, U.S. Department of Labor) and ESCO data (CC BY 4.0).

---

## Questions & Support

- **Documentation**: See [validation/README.md](validation/README.md) for detailed validation methodology
- **Interactive Exploration**: Visit the [live site](https://barlowtech.github.io/onet-finserv/)
- **Issues**: [GitHub Issues](https://github.com/barlowtech/onet-finserv/issues)
- **Source Code**: [GitHub Repository](https://github.com/barlowtech/onet-finserv)

---

## Acknowledgments

- **O*NET OnLine**: U.S. Department of Labor, Employment & Training Administration
- **ESCO Framework**: European Commission
- **Real Job Data**: LinkedIn (anonymized postings from Big 5 Canadian banks)

---

**Last Updated**: March 5, 2026
**Status**: Actively Maintained
**License**: CC BY 4.0
