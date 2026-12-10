# CogNet Advisor: research data collection survey (v3, lean)

One submission = one **(student, completed course)** pair, saved to the tab `responses` of the Google Sheet
`CogNet_Advisory_Data` (created automatically with its header on first use; older tabs are not touched).

## What is stored (16 columns)
* The **14 columns the CogNet app reads**, same names as `CogNet_Advisory_Data.csv`:
  `Student_ID, Course_Taken, Visual, Sensing, Active, Global, GPA, C_vis, C_prac, C_struct, Final_Grade, University, Year, Is_Real`
* Two columns the survey itself needs: `Term_Taken` (CGPA-per-semester check) and `ILS_Raw` (the 44 answers, so a
  returning student keeps one profile and skips the questionnaire).

Consent, "course completed" and the attention check are **gates**: the form cannot be submitted without them,
so they are not stored. Student IDs are pseudonymised with a private salt; raw IDs are never saved.

## Scoring
Standard Felder-Soloman ILS key: 11 items per scale; option (a) = Active / Sensing / Visual / Sequential.
`Global` is the share of Global answers. Course features = mean of 3 frequency items each (Never 0 ... Always 1).
CGPA is the CGPA at the **start** of the semester the course was taken; first-semester courses are not accepted.

## Setup (Streamlit secrets)
`id_salt` (long random string, never change it) and `google_credentials_json` (the whole service-account key file
between triple single quotes); optional `sheet_name`. See `docs/secrets.toml.example`.

## Into CogNet
Download the sheet (.xlsx), then:
```
python scripts/export_for_cognet.py CogNet_Advisory_Data.xlsx CogNet_combined.csv --append-to CogNet_Advisory_Data.csv
```
Output: exactly the 14 CogNet columns; survey rows have `Is_Real = TRUE`, existing simulated rows keep `FALSE`.

## Tests
`python -m pytest -q tests`
