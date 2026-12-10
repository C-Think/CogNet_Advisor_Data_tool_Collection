"""Turn the survey's `responses` tab (downloaded as .xlsx or .csv) into the CogNet dataset format:
exactly the 14 columns the CogNet app reads, with the same names as CogNet_Advisory_Data.csv.

    python scripts/export_for_cognet.py CogNet_Advisory_Data.xlsx CogNet_real.csv
    python scripts/export_for_cognet.py CogNet_Advisory_Data.xlsx CogNet_combined.csv --append-to CogNet_Advisory_Data.csv

* Drops duplicate (student, course) pairs and rows with missing or out-of-range values (counts printed).
* Maps course names to the names already used in the dataset (e.g. "Operating Systems" -> "CS301 - Operating Systems").
* Survey rows keep Is_Real = TRUE; with --append-to, the existing rows keep their own Is_Real value
  (FALSE for simulated rows), so CogNet can report real-only results.
"""
import argparse
import re
import sys
import os

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from survey_core import COGNET_COLUMNS  # noqa: E402

UNIT = ["Visual", "Sensing", "Active", "Global", "C_vis", "C_prac", "C_struct", "Final_Grade"]
COURSE_CANON = {
    "programming fundamentals": "CS101 - Programming Fundamentals",
    "object oriented programming": "CS102 - Object-Oriented Programming",
    "data structures and algorithms": "CS201 - Data Structures and Algorithms",
    "database systems": "CS202 - Database Management Systems",
    "database management systems": "CS202 - Database Management Systems",
    "discrete mathematics": "CS203 - Discrete Mathematics",
    "operating systems": "CS301 - Operating Systems",
    "computer networks": "CS302 - Computer Networks",
    "software engineering": "CS303 - Software Engineering",
    "artificial intelligence": "CS401 - Artificial Intelligence",
    "machine learning": "CS402 - Machine Learning",
    "information security": "CS403 - Computer Security",
    "computer security": "CS403 - Computer Security",
    "cyber security": "CS403 - Computer Security",
    "final year project": "CS404 - Final Year Computing Project",
}


def canon_course(name):
    k = re.sub(r"[^a-z0-9]+", " ", str(name).lower().replace("&", " and ")).strip()
    return COURSE_CANON.get(k, str(name).strip())


def read_any(path):
    if str(path).lower().endswith((".xlsx", ".xls")):
        x = pd.ExcelFile(path)
        sheet = "responses" if "responses" in x.sheet_names else x.sheet_names[0]
        return pd.read_excel(x, sheet, dtype=str).fillna("")
    return pd.read_csv(path, dtype=str).fillna("")


def export(src, dst, append_to=None):
    d = read_any(src)
    missing = [c for c in COGNET_COLUMNS if c not in d.columns]
    if missing:
        raise SystemExit(f"{src}: missing columns {missing}. Download the 'responses' tab of the survey sheet.")
    n0 = len(d)
    d["Course_Taken"] = d["Course_Taken"].map(canon_course)
    d["Is_Real"] = "TRUE"
    num = d[UNIT + ["GPA"]].apply(pd.to_numeric, errors="coerce")
    bad = num.isna().any(axis=1) | ~num[UNIT].apply(lambda s: s.between(0, 1)).all(axis=1) | ~num["GPA"].between(0, 4)
    print(f"  dropped (missing / out-of-range values): {int(bad.sum())}")
    d = d[~bad]
    dup = d.duplicated(["Student_ID", "Course_Taken"], keep="first")
    print(f"  dropped (duplicate student-course): {int(dup.sum())}")
    out = d.loc[~dup, COGNET_COLUMNS]
    if append_to:
        old = pd.read_csv(append_to, dtype=str)
        out = pd.concat([old[COGNET_COLUMNS], out], ignore_index=True)
        print(f"appended to {append_to}: {len(old)} existing + {len(out) - len(old)} survey rows")
    out.to_csv(dst, index=False)
    new = d.loc[~dup]
    per = new.groupby("Student_ID").size()
    print(f"{n0} survey rows in, {len(new)} kept: {new['Student_ID'].nunique()} students, "
          f"{new['Course_Taken'].nunique()} courses, {new['University'].nunique()} universities; "
          f"students with 2+ courses: {int((per >= 2).sum())} -> {dst}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--append-to", default=None)
    a = ap.parse_args()
    export(a.src, a.dst, a.append_to)
