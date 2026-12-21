"""Customer master data cleanup: standardize, match, build golden records, score quality.

    python src/dq_pipeline.py

Writes golden_customers.csv, crosswalk.csv and review_queue.csv to data/clean/.
The rules are explained in docs/data_quality_rules.md.

Steps
  1. common_layout()  put the three systems into one table with the same columns
  2. standardize()    one clean, comparable value for every field, plus a flag when a value is invalid
  3. candidate_pairs() only compare records that share something (blocking), not all 200 million pairs
  4. score_pairs()    add points for each agreeing field and remove points for each conflict
  5. clusters()       records linked by a match belong to one customer
  6. golden_records() choose the best value for each field (survivorship)
  7. dq_scores()      completeness, validity, consistency and uniqueness, before and after
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
from rapidfuzz.distance import JaroWinkler

PROJECT = Path(__file__).resolve().parent.parent
RAW, CLEAN = PROJECT / "data" / "raw", PROJECT / "data" / "clean"
AS_OF = pd.Timestamp("2026-06-30")
MATCH_AT, REVIEW_AT = 6.5, 4.0          # chosen with the precision and recall table in notebooks/analysis.ipynb
SOURCE_PRIORITY = {"CBS": 1, "LOS": 2, "MOB": 3}   # identity checked at a branch first, self-registered last

# ------------------------------------------------------------------ reference data
PROVINCES = ["Phnom Penh", "Kandal", "Siem Reap", "Battambang", "Kampong Cham", "Preah Sihanouk", "Takeo", "Banteay Meanchey",
             "Kampong Speu", "Prey Veng", "Svay Rieng", "Kampot", "Kampong Chhnang", "Kampong Thom", "Pursat", "Tboung Khmum",
             "Kratie", "Koh Kong", "Kep", "Pailin", "Oddar Meanchey", "Preah Vihear", "Stung Treng", "Ratanakiri", "Mondulkiri"]
# Spellings that are not just case or spacing differences. Kept as a table that the data steward maintains.
PROVINCE_ALIASES = {"pp": "Phnom Penh", "p. penh": "Phnom Penh", "phnum penh": "Phnom Penh", "kandaal": "Kandal",
                    "siemreap": "Siem Reap", "siem riep": "Siem Reap", "batdambang": "Battambang", "btb": "Battambang",
                    "kompong cham": "Kampong Cham", "k. cham": "Kampong Cham", "kg cham": "Kampong Cham",
                    "sihanoukville": "Preah Sihanouk", "kampong som": "Preah Sihanouk", "sihanouk": "Preah Sihanouk",
                    "takev": "Takeo", "b. meanchey": "Banteay Meanchey", "banteay mean chey": "Banteay Meanchey",
                    "kompong speu": "Kampong Speu", "kg speu": "Kampong Speu", "prey veaeng": "Prey Veng", "svayrieng": "Svay Rieng",
                    "kampott": "Kampot", "kompong chhnang": "Kampong Chhnang", "kg chhnang": "Kampong Chhnang",
                    "kompong thom": "Kampong Thom", "kg thom": "Kampong Thom", "pouthisat": "Pursat", "tbong khmum": "Tboung Khmum",
                    "tboung khmom": "Tboung Khmum", "kracheh": "Kratie", "kaoh kong": "Koh Kong", "koh-kong": "Koh Kong", "kaeb": "Kep",
                    "pailinn": "Pailin", "otdar meanchey": "Oddar Meanchey", "o. meanchey": "Oddar Meanchey", "preah vihea": "Preah Vihear",
                    "p. vihear": "Preah Vihear", "steung treng": "Stung Treng", "stoeng treng": "Stung Treng", "rattanakiri": "Ratanakiri",
                    "ratanak kiri": "Ratanakiri", "mondol kiri": "Mondulkiri", "mondulkiry": "Mondulkiri"}
OPERATORS = {"10", "11", "12", "15", "16", "17", "61", "69", "70", "76", "77", "78", "81", "85", "86", "87", "88", "89",
             "92", "93", "95", "96", "97", "98", "99"}
EMAIL = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)+$")
KNOWN_DOMAINS = {"example.com", "example.org", "example.net"}


# ------------------------------------------------------------------ 1. one layout
def load_raw():
    return {name: pd.read_csv(RAW / f"{name}.csv", dtype=str, keep_default_na=False)
            for name in ("cbs_customers", "los_borrowers", "mob_users")}


def common_layout(raw):
    cbs, los, mob = raw["cbs_customers"], raw["los_borrowers"], raw["mob_users"]
    parts = [
        pd.DataFrame({"system": "CBS", "source_id": cbs.cif_no, "name": cbs.full_name, "gender": cbs.gender, "dob": cbs.date_of_birth,
                      "national_id": cbs.national_id, "phone": cbs.phone, "email": cbs.email, "province": cbs.province,
                      "updated": pd.to_datetime(cbs.last_updated, format="%Y-%m-%d %H:%M")}),
        pd.DataFrame({"system": "LOS", "source_id": los.borrower_id, "name": los.last_name + " " + los.first_name,
                      "gender": los.sex.str[0], "dob": los.dob, "national_id": los.id_card_no, "phone": los.mobile,
                      "email": los.email_address, "province": los.province_name, "updated": pd.to_datetime(los.updated_at, format="%d/%m/%Y")}),
        pd.DataFrame({"system": "MOB", "source_id": mob.user_id, "name": mob.name, "gender": "", "dob": mob.birth_date,
                      "national_id": mob.national_id, "phone": mob.phone_number, "email": mob.email, "province": mob.province,
                      "updated": pd.to_datetime(mob.last_login, format="%Y-%m-%dT%H:%M:%S")}),
    ]
    return pd.concat(parts, ignore_index=True)


# ------------------------------------------------------------------ 2. standardize
def name_key(text):
    """A spelling-tolerant key: lower case, no spaces, ee and y written as i, no doubled letters, no silent final h or r."""
    k = re.sub(r"[^a-z]", "", text.lower()).replace("ee", "i").replace("y", "i")
    k = re.sub(r"(.)\1+", r"\1", k)
    return re.sub(r"(?<=[aeiou])[hr]$", "", k)


def parse_dob(text):
    """Return (dates, problems) for a column of text. Several formats are accepted; impossible dates are rejected."""
    text = text.str.strip()
    dates = pd.Series(pd.NaT, index=text.index, dtype="datetime64[ns]")
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%b-%Y", "%d %B %Y", "%Y/%m/%d"):
        dates = dates.fillna(pd.to_datetime(text, format=fmt, errors="coerce"))
    problem = np.select([text == "", dates.isna(), dates.dt.year < 1920, dates > AS_OF, dates > AS_OF - pd.DateOffset(years=18)],
                        ["missing", "not a real date", "placeholder or too old", "in the future", "under 18"], "")
    return dates.where(problem == ""), pd.Series(problem, index=text.index)


def clean_phone(text):
    digits = re.sub(r"\D", "", text)
    if digits.startswith("855"):
        digits = digits[3:]
    digits = digits.lstrip("0")
    if digits[:2] in OPERATORS and len(digits) in (8, 9) and not re.fullmatch(r"0+", digits[2:]):
        return "+855" + digits
    return ""


def clean_email(text):
    e = text.strip().lower().replace(" ", "")
    return e if EMAIL.match(e) else ""


def clean_province(text):
    t = re.sub(r"\s+", " ", text).strip()
    for p in PROVINCES:
        if t.lower() == p.lower():
            return p
    return PROVINCE_ALIASES.get(t.lower(), "")


def standardize(df):
    df = df.copy()
    tidy = df.name.str.replace(r"\s+", " ", regex=True).str.strip().str.title()
    tokens = tidy.str.split(" ")
    # The loan system stores the surname separately, so it gives a reliable list of surnames.
    surnames = df.loc[df.system == "LOS", "name"].str.split().str[0].map(name_key).value_counts()
    surnames = set(surnames[surnames >= 5].index)

    def split(t):
        if len(t) > 1 and name_key(t[0]) not in surnames and name_key(t[-1]) in surnames:
            return t[-1], " ".join(t[:-1])           # app users sometimes type the given name first
        return t[0], " ".join(t[1:])

    parts = tokens.map(split)
    df["surname"], df["given"] = parts.str[0], parts.str[1]
    df["name_clean"] = df.surname + " " + df.given
    df["surname_key"], df["given_key"] = df.surname.map(name_key), df.given.map(name_key)
    df["dob_clean"], df["dob_problem"] = parse_dob(df.dob)
    ids = df.national_id.str.replace(r"[\s-]", "", regex=True)
    df["id_clean"] = ids.where(ids.str.fullmatch(r"\d{9}"), "")
    df["phone_clean"] = df.phone.map(clean_phone)
    df["email_clean"] = df.email.map(clean_email)
    df["email_domain_known"] = df.email_clean.str.split("@").str[1].isin(KNOWN_DOMAINS)
    df["province_clean"] = df.province.map(clean_province)
    df["gender"] = df.gender.replace("", np.nan)
    return df


# ------------------------------------------------------------------ 3-5. match
def candidate_pairs(df):
    """Blocking: two records are compared only if they share at least one of these keys."""
    keys = [
        df.id_clean.where(df.id_clean != ""),
        df.phone_clean.where(df.phone_clean != ""),
        df.email_clean.where(df.email_clean != ""),
        df.dob_clean.dt.strftime("%Y%m%d") + df.given_key.str[:2],
        df.surname_key + "|" + df.given_key + "|" + df.province_clean,
    ]
    pairs = []
    for key in keys:
        k = pd.DataFrame({"key": key, "i": df.index}).dropna()
        k = k[k.key.groupby(k.key).transform("size").between(2, 60)]       # huge blocks are not useful keys
        m = k.merge(k, on="key")
        pairs.append(m.loc[m.i_x < m.i_y, ["i_x", "i_y"]])
    return pd.concat(pairs).drop_duplicates().to_numpy()


def similarity(a, b):
    return np.array([JaroWinkler.normalized_similarity(x, y) for x, y in zip(a, b)])


def score_pairs(df, pairs):
    """Points for agreement, minus points for conflict. Missing values count as neither."""
    a, b = df.loc[pairs[:, 0]].reset_index(drop=True), df.loc[pairs[:, 1]].reset_index(drop=True)
    s = pd.DataFrame({"i": pairs[:, 0], "j": pairs[:, 1]})
    same_order = 0.4 * similarity(a.surname_key, b.surname_key) + 0.6 * similarity(a.given_key, b.given_key)
    swapped = 0.4 * similarity(a.surname_key, b.given_key) + 0.6 * similarity(a.given_key, b.surname_key)
    s["name_sim"] = np.maximum(same_order, swapped)              # in case the surname was not recognised

    def compare(col, empty=""):
        both = (a[col] != empty) & (b[col] != empty) & a[col].notna() & b[col].notna()
        return np.where(~both, 0, np.where(a[col] == b[col], 1, -1))

    s["id"], s["phone"], s["email"], s["province"] = compare("id_clean"), compare("phone_clean"), compare("email_clean"), compare("province_clean")
    both = a.dob_clean.notna() & b.dob_clean.notna()
    swapped = (a.dob_clean.dt.day == b.dob_clean.dt.month) & (a.dob_clean.dt.month == b.dob_clean.dt.day) & (a.dob_clean.dt.year == b.dob_clean.dt.year)
    s["dob"] = np.select([~both, a.dob_clean == b.dob_clean, swapped], [0, 1, 0.5], -1)
    s["score"] = (np.select([s.name_sim >= 0.93, s.name_sim >= 0.85, s.name_sim >= 0.75], [3, 1.5, 0], -3)
                  + np.select([s.dob == 1, s.dob == 0.5, s.dob == -1], [3, 1, -4], 0)
                  + np.select([s.id == 1, s.id == -1], [4, -3], 0)
                  + np.select([s.phone == 1, s.phone == -1], [3, -1], 0)    # a different phone is weak evidence: people change numbers
                  + 3 * (s.email == 1) + 0.5 * (s.province == 1))
    return s


def clusters(n, matches):
    """Union-find: records joined by any chain of matches get the same cluster number."""
    parent = np.arange(n)

    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, j in matches:
        ri, rj = root(i), root(j)
        if ri != rj:
            parent[max(ri, rj)] = min(ri, rj)
    return np.array([root(x) for x in range(n)])


# ------------------------------------------------------------------ 6. golden record
def most_common(df, col):
    """Survivorship for identity fields: the value found in most records of the customer.
    Ties go to the most trusted system, then to the newest record."""
    v = df[df[col].notna() & (df[col].astype(str) != "")]
    v = v.assign(n=v.groupby(["cluster", col])[col].transform("size"))
    v = v.sort_values(["cluster", "n", "priority", "updated"], ascending=[True, False, True, False])
    return v.drop_duplicates("cluster").set_index("cluster")[col]


def newest(df, col):
    """Survivorship for contact fields: the valid value from the most recently updated record."""
    v = df[df[col] != ""].sort_values("updated")
    return v.drop_duplicates("cluster", keep="last").set_index("cluster")[col]


def golden_records(df):
    df = df.assign(priority=df.system.map(SOURCE_PRIORITY))
    top = df.sort_values(["cluster", "priority", "updated"], ascending=[True, True, False]).drop_duplicates("cluster").set_index("cluster")
    gold = pd.DataFrame({"full_name": top.name_clean})                    # name as verified by the most trusted system
    gold["gender"] = most_common(df, "gender")
    gold["date_of_birth"] = most_common(df, "dob_clean")
    gold["national_id"] = most_common(df, "id_clean")
    for col in ("phone", "email", "province"):
        gold[col] = newest(df, f"{col}_clean")
    groups = df.groupby("cluster")
    gold["source_systems"] = groups.system.agg(lambda x: "+".join(sorted(set(x))))
    gold["records"], gold["last_updated"] = groups.size(), groups.updated.max()
    gold = gold.fillna({"gender": "", "national_id": "", "phone": "", "email": "", "province": ""})
    gold = gold.reset_index().sort_values(["last_updated", "cluster"], ignore_index=True)
    gold.insert(0, "golden_id", [f"G{i + 1:06d}" for i in range(len(gold))])
    return gold


# ------------------------------------------------------------------ 7. quality scores
def dq_scores(before, after):
    """Percentages for each dimension. Before = every source record as received. After = golden records."""
    def block(df, fields):
        out = {}
        for name, (value, valid, standard) in fields.items():
            filled = df[value].notna() & (df[value].astype(str).str.strip() != "")
            out[name] = {"Completeness": 100 * filled.mean(), "Validity": 100 * (valid & filled).sum() / max(filled.sum(), 1),
                         "Consistency": 100 * (standard & filled).sum() / max(filled.sum(), 1)}
        return pd.DataFrame(out).T

    b = before
    fields_before = {
        "Name": ("name", b.name.str.strip() != "", b.name == b.name_clean),
        "Date of birth": ("dob", b.dob_clean.notna(), b.dob.str.fullmatch(r"\d{4}-\d{2}-\d{2}")),
        "National ID": ("national_id", b.id_clean != "", b.national_id.str.fullmatch(r"\d{9}")),
        "Phone": ("phone", b.phone_clean != "", b.phone == b.phone_clean),
        "Email": ("email", b.email_clean != "", b.email == b.email_clean),
        "Province": ("province", b.province_clean != "", b.province.isin(PROVINCES)),
    }
    a = after
    fields_after = {
        "Name": ("full_name", a.full_name != "", pd.Series(True, index=a.index)),
        "Date of birth": ("date_of_birth", a.date_of_birth.notna(), pd.Series(True, index=a.index)),
        "National ID": ("national_id", a.national_id != "", pd.Series(True, index=a.index)),
        "Phone": ("phone", a.phone != "", pd.Series(True, index=a.index)),
        "Email": ("email", a.email != "", pd.Series(True, index=a.index)),
        "Province": ("province", a.province != "", pd.Series(True, index=a.index)),
    }
    t = pd.concat({"Before": block(b, fields_before), "After": block(a, fields_after)}, axis=1)
    unique = pd.DataFrame({("Before", "Uniqueness"): [100 * before.cluster.nunique() / len(before)], ("After", "Uniqueness"): [100.0]}, index=["Customer"])
    return t, unique


# ------------------------------------------------------------------ run everything
def run(match_at=MATCH_AT, review_at=REVIEW_AT):
    df = standardize(common_layout(load_raw()))
    scored = score_pairs(df, candidate_pairs(df))
    df["cluster"] = clusters(len(df), scored.loc[scored.score >= match_at, ["i", "j"]].to_numpy())
    gold = golden_records(df)
    df["golden_id"] = df.cluster.map(dict(zip(gold.cluster, gold.golden_id)))
    return df, scored, gold


def main():
    df, scored, gold = run()
    CLEAN.mkdir(parents=True, exist_ok=True)
    gold.drop(columns=["cluster", "last_updated"]).assign(date_of_birth=gold.date_of_birth.dt.strftime("%Y-%m-%d")).to_csv(CLEAN / "golden_customers.csv", index=False)
    df[["system", "source_id", "golden_id"]].to_csv(CLEAN / "crosswalk.csv", index=False)
    review = scored[(scored.score >= REVIEW_AT) & (scored.score < MATCH_AT)].copy()
    for side, col in (("a", "i"), ("b", "j")):
        rec = df.loc[review[col], ["system", "source_id", "name_clean", "dob_clean", "id_clean", "phone_clean"]]
        review[[f"{side}_{c}" for c in rec.columns]] = rec.to_numpy()
    review.drop(columns=["i", "j"]).sort_values("score", ascending=False).to_csv(CLEAN / "review_queue.csv", index=False)
    print(f"{len(df):,} source records -> {len(gold):,} golden records. {len(review):,} pairs for a person to review.")


if __name__ == "__main__":
    main()
