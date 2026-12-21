# Data dictionary

A bank has merged three legacy systems. Each holds customers in its own way, and many people appear in more than one system. All data is synthetic. Files are in `data/raw/`. The same tables, with every value as text, are in `data/customers.db`.

| System | File | Used for | Records come from |
|---|---|---|---|
| **CBS**, core banking | `cbs_customers.csv` | Accounts and deposits, since 2014 | Branch staff, who check the ID card |
| **LOS**, loan origination | `los_borrowers.csv` | Loans, since 2014 | Loan officers |
| **MOB**, mobile app | `mob_users.csv` | Mobile banking, since 2020 | Customers, who type their own details |

## cbs_customers.csv
| Column | Meaning |
|---|---|
| cif_no | Customer number in core banking (key) |
| full_name | Surname, then given name |
| gender | F or M |
| date_of_birth | Date of birth |
| national_id | Khmer national ID card number, 9 digits |
| phone, email | Contact details |
| province | Province of residence |
| open_date | First account opened |
| last_updated | Last change to the record |

## los_borrowers.csv
| Column | Meaning |
|---|---|
| borrower_id | Borrower number (key) |
| last_name, first_name | Surname and given name, stored separately |
| sex | Female or Male |
| dob | Date of birth |
| id_card_no | National ID card number |
| mobile, email_address | Contact details |
| province_name | Province of residence |
| created_at, updated_at | Record created and last changed |

## mob_users.csv
| Column | Meaning |
|---|---|
| user_id | App user number (key) |
| name | Name as the customer typed it |
| birth_date | Date of birth |
| national_id | National ID, optional in the app |
| phone_number, email | Contact details. The phone number is the app login |
| province | Province of residence |
| registered_at, last_login | First and latest use of the app |

## Official provinces (25)
Phnom Penh, Kandal, Siem Reap, Battambang, Kampong Cham, Preah Sihanouk, Takeo, Banteay Meanchey, Kampong Speu, Prey Veng, Svay Rieng, Kampot, Kampong Chhnang, Kampong Thom, Pursat, Tboung Khmum, Kratie, Koh Kong, Kep, Pailin, Oddar Meanchey, Preah Vihear, Stung Treng, Ratanakiri, Mondulkiri.

## Notes
- **Names:** Khmer names are written in Latin letters in several ways (Sokha, Sok Ha, Sokkha). None of them is wrong.
- **Phones:** Cambodian mobile numbers are 0 + a 2-digit operator code + 6 or 7 digits. In international format, +855 replaces the 0.
- **Privacy:** names are combined at random. Phone numbers use 00 after the operator code, and emails use the reserved example.com, example.org and example.net domains, so they should not belong to real people.
- `data/clean/` is where the cleaned output goes: golden records, a crosswalk from source records to golden records, and a review queue.
