"""Check the SQL answers and the cleanup pipeline against the true answer.

    python src/run_checks.py [--show]
"""
import sys

import pandas as pd

import dq_pipeline as dq
import scenario as pp
from sql_runner import PROJECT, connect, run_all, titles

failures = 0


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))


def main():
    r = run_all(connect())
    if "--show" in sys.argv:
        pd.set_option("display.width", 200, "display.max_columns", 30, "display.max_rows", 100)
        for key, title in titles().items():
            print(f"\n=== {key} {title}\n{r[key].to_string(index=False)}")
    raw = dq.load_raw()
    print("SQL against pandas")
    q = r["Q01"].set_index("system")
    check("Record counts match the files", [q.records["CBS"], q.records["LOS"], q.records["MOB"]] == [len(raw[t]) for t in raw])
    cbs = raw["cbs_customers"]
    check("Q04 placeholder count matches pandas", r["Q04"].set_index("problem").records["placeholder or too old"] == (cbs.date_of_birth == "1900-01-01").sum())
    q10 = r["Q10"]
    check("Q10 finds the scenario shared IDs", q10.nid.nunique() >= pp.SHARED_ID_PAIRS * 0.9, f"{q10.nid.nunique()} IDs")

    print("\nCleanup pipeline")
    df, scored, gold = dq.run()
    truth = pd.read_csv(PROJECT / "data" / "truth" / "truth_crosswalk.csv", dtype=str)
    m = df.merge(truth, on=["system", "source_id"], how="left")
    check("Every record has a true owner", m.true_id.notna().all())
    people = m.groupby("golden_id").true_id.nunique()
    check("No golden record mixes two real people", (people == 1).all(), f"{(people > 1).sum()} mixed")
    sizes = m.true_id.value_counts()
    true_pairs = (sizes * (sizes - 1) // 2).sum()
    both = m.groupby(["golden_id", "true_id"]).size()
    recall = (both * (both - 1) // 2).sum() / true_pairs
    check("At least 95% of duplicate pairs found", recall >= 0.95, f"{100 * recall:.1f}%")
    check("Golden records within 3% of real customers", abs(len(gold) - truth.true_id.nunique()) / truth.true_id.nunique() < 0.03,
          f"{len(gold):,} against {truth.true_id.nunique():,}")
    tid = m.true_id.to_numpy()
    shared = scored[(scored.id == 1) & (tid[scored.i] != tid[scored.j])]
    check("Shared-ID trap pairs stay below the threshold", len(shared) > 0 and (shared.score < dq.MATCH_AT).all())
    twins = scored[(scored.name_sim > 0.97) & (scored.dob == 1) & (tid[scored.i] != tid[scored.j])]
    check("Same-name-and-birth-date pairs stay below the threshold", len(twins) > 0 and (twins.score < dq.MATCH_AT).all())

    print("\nGolden record accuracy")
    tc = pd.read_csv(PROJECT / "data" / "truth" / "truth_customers.csv", dtype=str)
    g = m.groupby("golden_id").true_id.first().reset_index().merge(gold, on="golden_id").merge(tc, on="true_id", suffixes=("", "_true"))
    dob_ok = (g.date_of_birth.dt.strftime("%Y-%m-%d") == g.dob).mean()
    check("Birth date right for at least 95%", dob_ok >= 0.95, f"{100 * dob_ok:.1f}%")
    prov_ok = (g.province == g.province_true).mean()
    check("Current province right for at least 95%", prov_ok >= 0.95, f"{100 * prov_ok:.1f}%")
    check("Every golden value is valid", g.phone.str.fullmatch(r"(\+855\d{8,9})?").all() and g.province.isin(dq.PROVINCES + [""]).all()
          and g.national_id.str.fullmatch(r"(\d{9})?").all())
    scores, _ = dq.dq_scores(df, gold)
    check("Consistency improves for every field", (scores[("After", "Consistency")] >= scores[("Before", "Consistency")]).all())
    print(f"\n{'All checks passed.' if not failures else f'{failures} check(s) failed.'}")
    sys.exit(failures > 0)


if __name__ == "__main__":
    main()
