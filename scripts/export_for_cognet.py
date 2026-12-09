"""Convert the survey's responses_v2 sheet (downloaded as CSV) into CogNet_Advisory_Data format.

    python scripts/export_for_cognet.py responses_v2.csv CogNet_real_v2.csv

Keeps only rows with consent, a completed course and a passed attention check, and prints how many were dropped
and why. The first 15 columns match CogNet_Advisory_Data.csv; the causal-design fields follow.
"""
import sys

import pandas as pd

CORE = ["Student_ID", "Course_Taken", "Visual", "Sensing", "Active", "Global", "GPA", "C_vis", "C_prac",
        "C_struct", "Final_Grade", "Is_Real", "University", "Degree", "Year"]
EXTRA = ["Term_Taken", "Course_Code", "Instructor_Section", "Delivery_Mode", "Credit_Hours", "Syllabus_URL",
         "GPA_Timing", "Survey_Version", "Timestamp"]


def export(src, dst):
    d = pd.read_csv(src, dtype=str).fillna("")
    n0 = len(d)
    checks = {"no consent": d["Consent"].str.lower() != "yes",
              "course not completed": d["Course_Completed"].str.lower() != "yes",
              "failed attention check": d["Attention_Check_Passed"].str.upper() != "TRUE"}
    bad = pd.Series(False, index=d.index)
    for why, m in checks.items():
        print(f"  dropped ({why}): {int((m & ~bad).sum())}")
        bad |= m
    d = d[~bad]
    dup = d.duplicated(["Student_ID", "Course_Taken"], keep="first")
    print(f"  dropped (duplicate student-course): {int(dup.sum())}")
    d = d[~dup]
    out = d[CORE + [c for c in EXTRA if c in d.columns]]
    out.to_csv(dst, index=False)
    print(f"{n0} rows in, {len(out)} rows out, {out['Student_ID'].nunique()} students, "
          f"{out['Course_Taken'].nunique()} courses, {out['University'].nunique()} universities -> {dst}")
    per = out.groupby("Student_ID").size()
    print(f"courses per student: mean {per.mean():.2f}, students with 2+ courses: {int((per >= 2).sum())}")
    return out


if __name__ == "__main__":
    export(sys.argv[1], sys.argv[2])
