# Customer Master Data Quality and Cleanup

**A bank merged three legacy systems. How many customers does it really have, and can their data be trusted?**

| | |
|---|---|
| **Domain** | Banking, master data management, data governance |
| **Data** | 20,060 customer records from three systems (core banking, loans, mobile app) describing about 11,000 real people |
| **Tools** | Python (pandas, RapidFuzz), SQL (SQLite, PostgreSQL), data quality rules, data governance |
| **Deliverables** | Profiling, data quality rule catalogue, matching pipeline, golden records, governance notes |
| **Relevant roles** | Data Management, Data Quality Analyst, Data Analyst, MIS |

## Summary

After a merger, the same customer often appears two or three times: with a different spelling (*Sokha / Sok Ha / Sokkha*), a phone number in another format, a missing ID or a birth date that cannot be right. This project profiles the data, writes the rules, matches the duplicates and builds **one trusted "golden record" per customer**.

| Measure | Result |
|---|---|
| Source records → golden records | 20,060 → 11,324 |
| Matching precision | **100%** (no two different people merged) |
| Matching recall | 97.4% of true duplicate pairs found |
| Pairs sent to a person for review | 262 |
| Phone number consistency | 19% → 100% |
| Golden birth date correct | 97.5% (the rest are missing or invalid in every source) |

Because the data is simulated, the true owner of every record is known, so precision and recall are measured exactly rather than estimated.

## Key findings

1. **44% of records are duplicates.** 20,060 records describe about 11,300 customers.
2. **The biggest problem is consistency, not missing data.** Phones come in more than seven formats, and almost half of the app's province values are not official names.
3. **Each system is complete where its own process needs it.** Core banking and loans require an ID card; the app has a national ID for only 20% of users, so matching app users relies on phone, email, name and birth date.
4. **Matching on one field is unsafe.** 20 loan records carry another customer's national ID (a data-entry error), and some different people share a name and birth date. Matching on ID alone, or on name and birth date alone, would merge different people.
5. **107 birth dates are 1900-01-01,** a placeholder from an earlier migration. Treated as real, these customers would be 126 years old in any age analysis.

## How the matching works

1. **Standardize** every field: trim and fix the case of names, convert phones to `+855…`, parse every date format, map province spellings to the official names.
2. **Block:** compare only records that share a key (ID, phone, email, birth date with the start of the name, or name and province). This keeps 34,594 of 201 million possible pairs and still 99.6% of the true duplicates.
3. **Score** each pair with points: agreement adds evidence (name similarity with Jaro-Winkler, birth date, ID, phone, email, province) and conflicts remove it.
4. **Choose the threshold with precision and recall.** At 6.5 points no merge is wrong and 97% of duplicates are found. In a bank a wrong merge can show one customer another person's account, so the threshold sits on the safe side. Pairs scoring 4 to 6.5 go to a review queue.
5. **Cluster** matched pairs into customers and **build golden records** with written survivorship rules: identity fields from the system that checks the ID card, contact fields from the most recent record. A crosswalk links every source record to its golden record.

## Charts

![Precision and recall by threshold](docs/images/precision_recall_threshold.png)

![Match score distribution](docs/images/match_score_distribution.png)

![Data quality before and after cleanup](docs/images/quality_before_after.png)

## Governance

Cleaning once is not enough. [docs/governance_notes.md](docs/governance_notes.md) sets out data ownership (owner, steward, custodian), the golden-record and matching policies, controls at the point of entry (drop-down lists, phone verification, a duplicate search before creating a customer) and a monthly quality scorecard. Every rule is catalogued in [docs/data_quality_rules.md](docs/data_quality_rules.md) with its quality dimension, check and severity.

## Repository structure

```
customer-data-quality-cleanup/
├── data/
│   ├── raw/                   # core banking, loans and app customer files as exported
│   ├── clean/                 # golden_customers, crosswalk (source → golden), review_queue
│   └── truth/                 # true owner of every record, used only to measure accuracy
├── docs/
│   ├── data_quality_rules.md  # rule catalogue: dimension, check, severity
│   ├── governance_notes.md    # ownership, stewardship, prevention
│   ├── data_dictionary.md
│   └── images/
├── notebooks/analysis.ipynb   # profiling, matching evaluation, golden records, before and after
├── sql/
│   ├── schema.sql
│   ├── postgres_schema.sql    # target master tables with constraints
│   └── analysis.sql           # profiling questions
├── src/
│   ├── dq_pipeline.py         # standardize, block, score, cluster, golden records, scorecard
│   ├── sql_runner.py          # runs analysis.sql block by block
│   ├── run_checks.py          # 13 automated checks
│   └── scenario.py            # settings for the simulated data
└── generate_data.py
```

## Skills demonstrated

- **Data profiling** across completeness, validity, consistency and uniqueness
- **Standardization** of names, phones, dates and addresses
- **Record linkage:** blocking, fuzzy matching (Jaro-Winkler), points-based scoring, clustering
- **Evaluation** with precision and recall, and a documented threshold decision
- **Master data management:** survivorship rules, crosswalk, review queue
- **Data governance:** ownership, rule catalogue, preventive controls, PostgreSQL constraints

## How to run

Requires Python 3.11 or newer.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows. On macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt

python generate_data.py          # rebuilds the data and the SQLite database (fixed seed: same result every time)
python src/dq_pipeline.py       # writes golden records, crosswalk and review queue to data/clean/
jupyter lab notebooks/analysis.ipynb
python src/run_checks.py         # automated checks of the results
```

## About the data

All data is synthetic, generated by `generate_data.py` with a fixed seed. It is designed to be realistic for Cambodia: romanized Khmer names, real provinces, riel and US dollars, +855 phone numbers. The business scenario behind it (trends, events and data problems) is set in `src/scenario.py`. No real people or organisations are included. Emails use the reserved example.com, example.org and example.net domains.

## Limitations

- In real work the true answer is unknown; the threshold would be set with a hand-labelled sample of a few hundred pairs.
- About 3% of duplicates are still missed, mostly customers whose contact details all changed.
- Accuracy (is a value true?) can only be confirmed against outside sources such as ID cards.
