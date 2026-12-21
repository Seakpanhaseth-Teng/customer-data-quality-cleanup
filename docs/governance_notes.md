# Data governance notes: customer master data

Cleaning the data once is not enough. Without owners and controls, the same problems return within months.

## Ownership
| Role | Who | Responsible for |
|---|---|---|
| **Data owner** | Head of Retail Banking | Approves the rules and accepts the remaining risk |
| **Data steward** | Customer Data Team in Operations | Maintains reference tables (provinces, name variants), works the review queue, monitors scores |
| **Data custodian** | IT, database team | Runs the jobs, keeps backups, controls access |
| **Data producers** | Branch staff, loan officers, app customers | Enter data correctly at the start |

## Golden record policy
| Field | Trusted source, in order | Why |
|---|---|---|
| Name, national ID, date of birth | CBS, then LOS, then the app | Branch staff check the ID card. App users type their own details |
| Phone, email, province | The most recently updated record | People move and change numbers |

Every golden record keeps a crosswalk to its source records, so any value can be traced back.

## Matching policy
- Two records are merged automatically only when the evidence is strong. **A wrong merge is worse than a missed one**: it can show one customer another person's balance.
- Close cases go to a review queue. A steward decides, and the decision is recorded.
- A national ID is strong evidence, but not proof: data entry errors put the same ID on different people.

## Prevention: fix it where it starts
| Problem | Control at entry |
|---|---|
| Invalid phone | The form accepts only a valid Cambodian mobile number, and the app sends a one-time code to confirm it |
| Invalid email | Format check and a confirmation email |
| Province spellings | A drop-down list, not free text |
| Impossible birth dates | Date picker. Age must be 18 or more |
| Placeholder birth dates | Not allowed. Leave empty and flag instead |
| Duplicates | Before creating a customer, search by national ID and phone, and show possible matches |
| ID card number | 9-digit check. Scan the card where possible |

## Monitoring
- A monthly scorecard of the rules in [data_quality_rules.md](data_quality_rules.md), by system and by branch.
- Targets: 98% validity for national ID and date of birth, 95% for phone, no new duplicates within a system.
- Branches below target get feedback and training, not blame.

## Privacy
Customer data is personal data. Give access only to people who need it, keep raw extracts out of email and shared drives, and mask national IDs and phone numbers in reports that do not need them.
