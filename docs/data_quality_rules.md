# Data quality rules

Each rule has an ID, a dimension, the check, and a severity. **Critical** = the record cannot be used for that purpose, and must be fixed. **High** = fix in the next cleanup. **Medium** = standardize automatically. **Low** = monitor.

## Dimensions
| Dimension | Question it answers |
|---|---|
| Completeness | Is the value there? |
| Validity | Is it a possible value, in an allowed format? |
| Consistency | Is it written the same way everywhere? |
| Uniqueness | Is each real customer recorded once? |
| Accuracy | Is it true? Needs an outside source, such as the ID card. Usually checked by sample |

## Rules
| ID | Field | Dimension | Check | Severity |
|---|---|---|---|---|
| DQ-01 | Name | Completeness | Not empty | Critical |
| DQ-02 | Name | Consistency | No spaces at the ends or double spaces. Title case. Surname first | Medium |
| DQ-03 | Date of birth | Completeness | Not empty | High |
| DQ-04 | Date of birth | Validity | A real calendar date, after 1920-01-01, and the customer is at least 18 | High |
| DQ-05 | Date of birth | Consistency | Stored as YYYY-MM-DD | Medium |
| DQ-06 | National ID | Completeness | Not empty for CBS and LOS customers (required to open an account or a loan) | Critical |
| DQ-07 | National ID | Validity | Exactly 9 digits after removing spaces and dashes | High |
| DQ-08 | National ID | Uniqueness | One ID belongs to one golden customer | Critical |
| DQ-09 | Phone | Validity | Cambodian mobile: operator code + 6 or 7 digits | High |
| DQ-10 | Phone | Consistency | Stored as +855 followed by the number without the leading 0 | Medium |
| DQ-11 | Email | Validity | Matches `name@domain.tld`, no spaces or commas | Medium |
| DQ-12 | Email | Consistency | Lower case, no spaces | Low |
| DQ-13 | Province | Validity | One of the 25 official names, after mapping known variants | High |
| DQ-14 | Customer | Uniqueness | No two records in the same system for the same person | Critical |
| DQ-15 | Customer | Consistency | Records of the same person agree on date of birth and national ID | High |

## Standardization rules
| Field | Rule |
|---|---|
| Name | Trim, collapse spaces, title case. Keep the original spelling: do not "correct" Khmer names |
| Date of birth | Accept YYYY-MM-DD, DD/MM/YYYY, DD-Mon-YYYY, DD Month YYYY and YYYY/MM/DD. Store as a date. Reject impossible dates rather than guess |
| National ID | Remove spaces and dashes |
| Phone | Remove everything except digits. Remove 855 or the leading 0, then add +855 |
| Email | Lower case, remove spaces. Leave out invalid addresses. Do not guess the right domain |
| Province | Match ignoring case and extra spaces. Use a mapping table for other variants, maintained by the data steward |

## How the score is calculated
For each field: **Completeness** = filled / all records. **Validity** = valid / filled. **Consistency** = filled values already in the standard format / filled. **Uniqueness** = real customers / records. Report them before and after cleanup, by system.
