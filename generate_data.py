"""Generate customer records from three legacy systems of a bank that merged them.

    python generate_data.py

Writes data/raw/cbs_customers.csv (core banking), data/raw/los_borrowers.csv (loan system) and
data/raw/mob_users.csv (mobile app), and loads them, as text, into data/customers.db. Fixed seed.

Privacy: names are common Khmer names, combined at random. Phone numbers use 00 after the operator
prefix and emails use the reserved example.com, example.org and example.net domains, so they
should not belong to real people.

The answer file data/truth/truth_crosswalk.csv records which records belong to the same person.
Do not open it until you have finished matching.
"""
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW, DB = ROOT / "data" / "raw", ROOT / "data" / "customers.db"
sys.path.insert(0, str(ROOT / "src"))
import scenario as pp  # noqa: E402

rng = np.random.default_rng(20250618)
TODAY = pd.Timestamp("2026-06-30")

# Romanized Khmer names have no single spelling. Each name lists the spellings seen in real records.
GIVEN_F = {"Sokha": ["Sok Ha", "Sokkha", "Sokhar"], "Sreymom": ["Srey Mom", "Sreymum"], "Sophea": ["Sopheaa", "Sophia"],
           "Chanthy": ["Chanthi", "Chantey"], "Bopha": ["Bupha", "Bopa"], "Sreyneang": ["Srey Neang", "Sreyneng"],
           "Kunthea": ["Kun Thea", "Konthea"], "Malis": ["Maliss", "Malish"], "Phalla": ["Phala", "Phallaa"],
           "Socheata": ["So Cheata", "Sochetta"], "Theary": ["Thiri", "Theari"], "Leakhena": ["Leak Hena", "Leakena"],
           "Raksmey": ["Reaksmey", "Raksmei"], "Sovanna": ["Sovana", "Sowanna"], "Channary": ["Chan Nary", "Chanary"],
           "Pisey": ["Pisei", "Piseiy"], "Dalin": ["Daline", "Da Lin"], "Kanha": ["Kanhar", "Kana"]}
GIVEN_M = {"Dara": ["Darah", "Da Ra"], "Sokhom": ["Sok Hom", "Sokhum"], "Vannak": ["Vanak", "Van Nak"],
           "Sopheap": ["Sophep", "So Pheap"], "Piseth": ["Pisith", "Piset"], "Visal": ["Vesal", "Visall"],
           "Rithy": ["Rithi", "Ritthy"], "Bunthoeun": ["Bun Thoeun", "Bunthoen"], "Makara": ["Makkara", "Mak Ara"],
           "Samnang": ["Sam Nang", "Samnaang"], "Chamroeun": ["Chamreun", "Chom Roeun"], "Kosal": ["Kosall", "Ko Sal"],
           "Veasna": ["Veasana", "Vesna"], "Sovann": ["Sovan", "So Vann"], "Narith": ["Na Rith", "Nareth"],
           "Phearum": ["Phea Rum", "Pearum"], "Vuthy": ["Vuthi", "Voothy"], "Kimhong": ["Kim Hong", "Kimhung"]}
SURNAMES = {"Chea": ["Chia"], "Sok": ["Sokh"], "Heng": ["Hieng"], "Kim": ["Kym"], "Ly": ["Lee"], "Meas": ["Mias"],
            "Ouk": ["Ok"], "Touch": ["Toch"], "Pich": ["Pech"], "Chan": ["Chann"], "Seng": ["Sing"], "Prak": ["Prack"],
            "Nov": ["Nou"], "Phan": ["Phann"], "Yim": ["Yem"], "Keo": ["Kao"], "Hong": ["Hung"], "Mao": ["Mau"],
            "Lim": ["Lym"], "Tep": ["Teb"], "Sam": ["Samm"], "Ros": ["Ross"], "Uy": ["Ouy"], "Som": ["Sum"]}
PROVINCES = {  # official name: (share of customers, other spellings)
    "Phnom Penh": (0.30, ["PHNOM PENH", "Phnum Penh", "PP", "phnom penh", "P. Penh"]),
    "Kandal": (0.07, ["KANDAL", "Kandaal"]), "Siem Reap": (0.07, ["Siemreap", "Siem Riep", "SIEM REAP"]),
    "Battambang": (0.06, ["Batdambang", "BTB", "battambang"]), "Kampong Cham": (0.06, ["Kompong Cham", "K. Cham", "Kg Cham"]),
    "Preah Sihanouk": (0.04, ["Sihanoukville", "Kampong Som", "Sihanouk"]), "Takeo": (0.04, ["Takev", "TAKEO"]),
    "Banteay Meanchey": (0.03, ["B. Meanchey", "Banteay Mean Chey"]), "Kampong Speu": (0.03, ["Kompong Speu", "Kg Speu"]),
    "Prey Veng": (0.03, ["Prey Veaeng", "PREY VENG"]), "Svay Rieng": (0.025, ["Svay Rieng ", "Svayrieng"]),
    "Kampot": (0.025, ["Kampott", "KAMPOT"]), "Kampong Chhnang": (0.02, ["Kompong Chhnang", "Kg Chhnang"]),
    "Kampong Thom": (0.02, ["Kompong Thom", "Kg Thom"]), "Pursat": (0.02, ["Pouthisat", "PURSAT"]),
    "Tboung Khmum": (0.02, ["Tbong Khmum", "Tboung Khmom"]), "Siem Reap Town": (0.0, []),
    "Kratie": (0.015, ["Kracheh", "KRATIE"]), "Koh Kong": (0.012, ["Kaoh Kong", "Koh-Kong"]),
    "Kep": (0.008, ["Kaeb"]), "Pailin": (0.008, ["Pailinn"]), "Oddar Meanchey": (0.01, ["Otdar Meanchey", "O. Meanchey"]),
    "Preah Vihear": (0.01, ["Preah Vihea", "P. Vihear"]), "Stung Treng": (0.01, ["Steung Treng", "Stoeng Treng"]),
    "Ratanakiri": (0.01, ["Rattanakiri", "Ratanak Kiri"]), "Mondulkiri": (0.008, ["Mondol Kiri", "Mondulkiry"]),
}
PROVINCES.pop("Siem Reap Town")
OPERATORS = ["010", "011", "012", "015", "016", "017", "061", "069", "070", "076", "077", "078", "081", "085",
             "086", "087", "088", "089", "092", "093", "095", "096", "097", "098", "099"]
DOMAINS = ["example.com", "example.org", "example.net"]


def make_people():
    n = pp.TRUE_CUSTOMERS
    gender = rng.choice(["F", "M"], n, p=[0.52, 0.48])
    given = np.where(gender == "F", rng.choice(list(GIVEN_F), n), rng.choice(list(GIVEN_M), n))
    names = list(PROVINCES)
    share = np.array([PROVINCES[p][0] for p in names])
    dob = pd.Timestamp("1951-01-01") + pd.to_timedelta(rng.integers(0, 54 * 365, n), "D")
    ids = rng.choice(np.arange(100_000_000, 999_999_999), n, replace=False).astype(str)
    phones = rng.choice(len(OPERATORS) * 10_000, n * 2, replace=False)
    phones = [f"{OPERATORS[p // 10_000]}00{p % 10_000:04d}" for p in phones]
    people = pd.DataFrame({"true_id": np.arange(1, n + 1), "gender": gender, "surname": rng.choice(list(SURNAMES), n), "given": given,
                           "dob": dob, "national_id": ids, "province": rng.choice(names, n, p=share / share.sum()), "phone": phones[:n]})
    # Some customers moved: their newest record has a new province and phone, older records keep the old ones.
    people["moved"] = rng.random(n) < pp.MOVED
    people["old_province"] = np.where(people.moved, rng.choice(names, n, p=share / share.sum()), people.province)
    people["old_phone"] = np.where(people.moved, phones[n:], people.phone)
    people["email_user"] = [f"{g.lower().replace(' ', '')}.{s.lower()}{rng.integers(1, 999)}" for g, s in zip(people.given, people.surname)]
    people["email"] = people.email_user + "@" + rng.choice(DOMAINS, n)
    # Trap 1: different people who share a name and a birth date.
    a = rng.choice(n, pp.SAME_NAME_SAME_DOB_PAIRS * 2, replace=False)
    for x, y in zip(a[::2], a[1::2]):
        people.loc[y, ["surname", "given", "gender", "dob"]] = people.loc[x, ["surname", "given", "gender", "dob"]].to_numpy()
    return people


def spell(name, table, p):
    return rng.choice(table[name]) if rng.random() < p and name in table else name


def write_name(person, system):
    given = spell(person.given, GIVEN_F | GIVEN_M, pp.NAME_VARIANT)
    surname = spell(person.surname, SURNAMES, pp.SURNAME_VARIANT)
    if rng.random() < pp.UPPER_CASE[system]:
        given, surname = given.upper(), surname.upper()
    if rng.random() < pp.EXTRA_SPACES:
        given = given + rng.choice([" ", "  "]) if rng.random() < 0.5 else given.replace(" ", "  ") + " "
    return surname, given


def write_dob(dob, system):
    u = rng.random()
    if u < pp.DOB_MISSING[system]:
        return ""
    if system == "CBS" and u < pp.DOB_MISSING[system] + pp.DOB_PLACEHOLDER:
        return "1900-01-01"
    if rng.random() < pp.DOB_FUTURE:
        dob = dob.replace(year=dob.year + 100 if dob.year < 1960 else 2032)          # 2032 is a leap year, like any birth date
    if rng.random() < pp.DOB_IMPOSSIBLE_DAY:
        return {"CBS": f"{dob.year}-02-30", "LOS": f"31/04/{dob.year}", "MOB": f"{dob.year}-02-29" if dob.year % 4 else f"{dob.year}-04-31"}[system]
    if system == "CBS":
        return dob.strftime("%Y-%m-%d")
    if system == "LOS":
        return dob.strftime("%d/%m/%Y")
    if dob.day <= 12 and rng.random() < pp.DOB_SWAPPED:
        dob = dob.replace(month=dob.day, day=dob.month)
    return dob.strftime(rng.choice(["%Y-%m-%d", "%d-%b-%Y", "%d %B %Y", "%Y/%m/%d"], p=[0.5, 0.25, 0.1, 0.15]))


def write_phone(number, system):
    if rng.random() < pp.PHONE_MISSING[system]:
        return ""
    if rng.random() < pp.PHONE_INVALID:
        return rng.choice(["N/A", "0", "12345", "000000000", "-"])
    local = number[1:]
    styles = {"CBS": [f"{number[:3]} {number[3:6]} {number[6:]}", number, f"({number[:3]}) {number[3:6]}-{number[6:]}"],
              "LOS": [f"+855 {local[:2]} {local[2:5]} {local[5:]}", f"855{local}", f"855-{local[:2]}-{local[2:5]}-{local[5:]}", number],
              "MOB": [f"+855{local}", f"+855{local}", number]}
    return str(rng.choice(styles[system]))


def write_email(person, system):
    if rng.random() >= pp.EMAIL_HAS[system]:
        return ""
    email = person.email
    if system == "MOB" and rng.random() < 0.3:          # app users often register a second address
        email = f"{person.email_user}{rng.integers(10, 99)}@{rng.choice(DOMAINS)}"
    u = rng.random()
    if u < pp.EMAIL_INVALID:
        user, domain = email.split("@")
        return str(rng.choice([f"{user}.{domain}", f"{user}@", f"{user}@{domain.split('.')[0]}", f"{user}@{domain.replace('.', ',')}", f"{user} @{domain}"]))
    if u < pp.EMAIL_INVALID + pp.EMAIL_DOMAIN_TYPO:
        email = email.replace("example", rng.choice(["exmple", "examle", "exampel"]))
    if rng.random() < 0.1:
        email = email.upper() if rng.random() < 0.5 else " " + email
    return email


def write_province(province, system):
    if rng.random() < pp.PROVINCE_VARIANT[system] and PROVINCES[province][1]:
        return str(rng.choice(PROVINCES[province][1]))
    return province


def write_id(national_id, system):
    if rng.random() < pp.ID_MISSING[system]:
        return ""
    if rng.random() < pp.ID_TYPO:
        k = rng.integers(0, 9)
        national_id = national_id[:k] + str((int(national_id[k]) + rng.integers(1, 9)) % 10) + national_id[k + 1:]
    if system == "LOS" and rng.random() < 0.4:
        return f"{national_id[:3]}-{national_id[3:6]}-{national_id[6:]}" if rng.random() < 0.5 else f"{national_id[:3]} {national_id[3:6]} {national_id[6:]}"
    return national_id


def make_records(people):
    rows = []
    for system, (coverage, second) in pp.COVERAGE.items():
        held = people[rng.random(len(people)) < coverage]
        held = pd.concat([held, held.sample(frac=second, random_state=7)]).sort_values("true_id", kind="stable")
        for person in held.itertuples():
            created = pd.Timestamp("2014-01-01") + pd.Timedelta(days=int(rng.integers(0, 12 * 365 - 200)))
            if system == "MOB":
                created = max(created, pd.Timestamp("2020-03-01") + pd.Timedelta(days=int(rng.integers(0, 900))))
            updated = created + pd.Timedelta(days=int(rng.integers(0, max(1, (TODAY - created).days))))
            recent = updated > pd.Timestamp("2023-06-30")         # a moved customer is up to date only in recent records
            province = person.province if recent or not person.moved else person.old_province
            phone = person.phone if recent or not person.moved else person.old_phone
            surname, given = write_name(person, system)
            rows.append({"system": system, "true_id": person.true_id, "surname": surname, "given": given,
                         "given_first": rng.random() < pp.GIVEN_FIRST[system], "gender": person.gender,
                         "dob": write_dob(person.dob, system), "national_id": write_id(person.national_id, system),
                         "phone": write_phone(phone, system), "email": write_email(person, system),
                         "province": write_province(province, system), "created": created, "updated": updated})
    records = pd.DataFrame(rows)
    # Trap 2: a few loan records carry another customer's ID card number.
    los = records.index[(records.system == "LOS") & (records.national_id != "")]
    for a, b in rng.choice(los, (pp.SHARED_ID_PAIRS, 2), replace=False):
        records.loc[b, "national_id"] = records.loc[a, "national_id"]
    return records.sample(frac=1, random_state=11, ignore_index=True)


def by_system(records):
    """Shape each system's export the way that system stores data."""
    cbs = records[records.system == "CBS"].reset_index(drop=True)
    los = records[records.system == "LOS"].reset_index(drop=True)
    mob = records[records.system == "MOB"].reset_index(drop=True)
    out = {
        "cbs_customers": pd.DataFrame({
            "cif_no": [f"CIF{n:07d}" for n in rng.choice(9_000_000, len(cbs), replace=False) + 1_000_000],
            "full_name": cbs.surname + " " + cbs.given, "gender": cbs.gender, "date_of_birth": cbs.dob,
            "national_id": cbs.national_id, "phone": cbs.phone, "email": cbs.email, "province": cbs.province,
            "open_date": cbs.created.dt.strftime("%Y-%m-%d"), "last_updated": cbs.updated.dt.strftime("%Y-%m-%d %H:%M")}),
        "los_borrowers": pd.DataFrame({
            "borrower_id": [f"B-{n:06d}" for n in rng.choice(900_000, len(los), replace=False) + 100_000],
            "last_name": los.surname, "first_name": los.given, "sex": los.gender.map({"F": "Female", "M": "Male"}),
            "dob": los.dob, "id_card_no": los.national_id, "mobile": los.phone, "email_address": los.email,
            "province_name": los.province, "created_at": los.created.dt.strftime("%d/%m/%Y"), "updated_at": los.updated.dt.strftime("%d/%m/%Y")}),
        "mob_users": pd.DataFrame({
            "user_id": rng.choice(9_000_000, len(mob), replace=False) + 1_000_000,
            "name": np.where(mob.given_first, mob.given + " " + mob.surname, mob.surname + " " + mob.given),
            "birth_date": mob.dob, "national_id": mob.national_id, "phone_number": mob.phone, "email": mob.email,
            "province": mob.province, "registered_at": mob.created.dt.strftime("%Y-%m-%dT%H:%M:%S"),
            "last_login": (mob.updated + pd.to_timedelta(rng.integers(0, 86_400, len(mob)), "s")).dt.strftime("%Y-%m-%dT%H:%M:%S")}),
    }
    keys = {"cbs_customers": "cif_no", "los_borrowers": "borrower_id", "mob_users": "user_id"}
    truth = pd.concat([pd.DataFrame({"system": s[:3].upper(), "source_id": out[t][keys[t]].astype(str), "true_id": d.true_id.to_numpy()})
                       for t, s, d in [("cbs_customers", "CBS", cbs), ("los_borrowers", "LOS", los), ("mob_users", "MOB", mob)]])
    return out, truth


def main():
    people = make_people()
    tables, truth = by_system(make_records(people))
    RAW.mkdir(parents=True, exist_ok=True)
    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    con.executescript((ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))
    for name, df in tables.items():
        df.to_csv(RAW / f"{name}.csv", index=False)
        pd.read_csv(RAW / f"{name}.csv", dtype=str, keep_default_na=False).to_sql(name, con, if_exists="append", index=False)
        print(f"{name:<15}{len(df):>8,} rows")
    con.close()
    truth.to_csv(ROOT / "data" / "truth" / "truth_crosswalk.csv", index=False)
    people[["true_id", "surname", "given", "gender", "dob", "national_id", "province", "phone"]].to_csv(ROOT / "data" / "truth" / "truth_customers.csv", index=False)
    print(f"{'total':<15}{sum(len(t) for t in tables.values()):>8,} records for {truth.true_id.nunique():,} real customers")


if __name__ == "__main__":
    main()
