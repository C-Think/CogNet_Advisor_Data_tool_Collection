"""CogNet Advisor - research data collection (survey v3, lean).

One submission = one (student, completed course) pair. The sheet stores ONLY what the CogNet app uses
(14 columns, same names as CogNet_Advisory_Data.csv) plus two columns this survey needs itself:
  * ILS_Raw    - the 44 answers, so a returning student skips the questionnaire (one profile per student)
  * Term_Taken - semester of the course, for the "same CGPA for a different semester" check
Consent, a completed course and the attention check are GATES: the form cannot be submitted without them,
so they are not stored. Student IDs are pseudonymised (salted hash) before saving.
"""
import datetime
import json

import gspread
import streamlit as st
from oauth2client.service_account import ServiceAccountCredentials

import survey_core as core


def secret(key, default=""):
    try:
        return st.secrets.get(key, default)
    except Exception:                      # no secrets file (local run)
        return default


SHEET_NAME = secret("sheet_name", "CogNet_Advisory_Data")
WORKSHEET = "responses"                    # new tab with the lean 16-column header (old tabs are left untouched)

# Pakistani universities with computing programmes. Names already used in CogNet_Advisory_Data.csv are kept
# EXACTLY as written there, because the anonymous student code is built from the university name.
UNIVERSITIES = sorted([
    "Aga Khan University", "Air University", "Bahria University", "COMSATS University Islamabad",
    "DHA Suffa University", "FAST-NUCES", "Ghulam Ishaq Khan Institute of Engineering Sciences and Technology",
    "Habib University", "Hamdard University", "IBA Karachi", "Institute of Business Management", "Iqra University",
    "Islamia University Bahawalpur", "Lahore University of Management Sciences",
    "Mehran University of Engineering & Technology", "Muhammad Ali Jinnah University", "NED University",
    "National University of Sciences & Technology", "Quaid-i-Azam University",
    "Shaheed Zulfiqar Ali Bhutto Institute of Science & Technology",
    "Sir Syed University of Engineering & Technology", "UET Lahore", "University of Central Punjab",
    "University of Engineering and Technology Peshawar", "University of Karachi", "University of Lahore",
    "University of Peshawar", "University of Sargodha", "University of Sindh",
    # further universities
    "Bahauddin Zakariya University", "Capital University of Science & Technology", "Dawood University of Engineering & Technology",
    "Forman Christian College", "Government College University Lahore", "Indus University",
    "Information Technology University", "International Islamic University Islamabad",
    "Karachi Institute of Economics and Technology", "National University of Modern Languages",
    "Riphah International University", "Salim Habib University", "Superior University", "University of Gujrat",
    "University of Management and Technology", "University of the Punjab", "Virtual University of Pakistan",
    "Ziauddin University", "Pakistan Institute of Engineering and Applied Sciences", "Abasyn University",
], key=str.lower) + ["Other (type the name)"]

COURSE_NAMES = sorted([
    "Programming Fundamentals", "Object Oriented Programming", "Data Structures and Algorithms",
    "Digital Logic Design", "Database Systems", "Computer Networks", "Artificial Intelligence",
    "Computer Organization and Assembly Language", "Operating Systems", "Software Engineering",
    "Information Security", "Design and Analysis of Algorithms", "Theory of Automata",
    "Advanced Database Management Systems", "Human Computer Interaction", "Computer Architecture",
    "Compiler Construction", "Parallel and Distributed Computing", "Cloud Computing", "Cyber Security",
    "Machine Learning", "Deep Learning", "Data Mining and Data Warehousing", "Big Data Analytics",
    "Web Engineering", "Mobile Application Development", "Computer Graphics", "Software Project Management",
    "Software Quality Assurance", "Internet of Things", "Blockchain Technologies", "Quantum Computing",
    "Network Infrastructure", "Digital Image Processing", "Web Technologies", "Theory of Programming Languages",
    "Numerical Computing"]) + ["Other / Not Listed"]

CONSENT_TEXT = """
**Purpose.** This survey is part of a PhD research project on personalised course recommendation
(CogNet Advisor). It asks about your learning preferences, a course you have **completed**, and your grade in it.

**What is stored.** Your student ID is converted to an anonymous code before saving; your name and raw ID are
not stored. Answers are used only for research and reported only in aggregate.

**Voluntary.** Taking part is voluntary and you may stop at any time. Contact the researcher to withdraw your data.

*Researcher: Erum Mumtaz, Faculty of Computing, Mohammad Ali Jinnah University, erummumtaz1991@gmail.com · Ethics approval: pending*
"""


# ============================================================ Google Sheets
@st.cache_resource
def get_ws():
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    gc_json = secret("google_credentials_json", "")       # easiest: the whole key file pasted as one block
    gc = secret("google_credentials", None)               # or: the fields written out as a TOML section
    if gc_json:
        creds = ServiceAccountCredentials.from_json_keyfile_dict(json.loads(gc_json), scope)
    elif gc:
        creds = ServiceAccountCredentials.from_json_keyfile_dict(dict(gc), scope)
    else:
        creds = ServiceAccountCredentials.from_json_keyfile_name("credentials.json", scope)
    book = gspread.authorize(creds).open(SHEET_NAME)
    try:
        ws = book.worksheet(WORKSHEET)
    except gspread.WorksheetNotFound:
        ws = book.add_worksheet(WORKSHEET, rows=2000, cols=len(core.COLUMNS))
        ws.append_row(core.COLUMNS)
    return ws


@st.cache_data(ttl=60)
def get_rows():
    try:
        vals = get_ws().get_all_values()
    except Exception:
        return []
    if not vals:
        return []
    head = vals[0]
    return [dict(zip(head, r + [""] * (len(head) - len(r)))) for r in vals[1:]]


def existing_profile(pid):
    rows = [r for r in get_rows() if r.get("Student_ID") == pid and len(r.get("ILS_Raw", "")) == 44]
    return rows[-1] if rows else None


def already_submitted(pid, course):
    c = core.norm_course(course)
    return any(r.get("Student_ID") == pid and core.norm_course(r.get("Course_Taken")) == c for r in get_rows())


def courses_of(pid):
    return [r.get("Course_Taken") for r in get_rows() if r.get("Student_ID") == pid]


# ============================================================ page
st.set_page_config(page_title="CogNet Advisor - Research Survey", layout="centered")
st.title("CogNet Advisor research survey")
st.caption("Learning styles and course outcomes · one response per completed course · about 8 minutes the "
           "first time, 2 minutes for each further course")

salt = secret("id_salt", "")
if not salt:
    st.sidebar.warning("Admin: set `id_salt` in Streamlit secrets so student IDs are pseudonymised with a "
                       "private salt.")

if st.session_state.get("done"):
    st.success("Thank you, your response was saved. You can add another completed course now.")
    if st.button("Add another course", type="primary"):
        keep = {k: st.session_state[k] for k in ("sid", "uni_choice", "uni_other", "cur_year") if k in st.session_state}
        st.session_state.clear()
        st.session_state.update(keep)
        st.rerun()
    st.stop()

# ------------------------------------------------------------ 0. consent (gate)
with st.expander("Information and consent", expanded=True):
    st.markdown(CONSENT_TEXT)
if not st.checkbox("I have read the information above and agree to take part.", key="consent"):
    st.stop()

# ------------------------------------------------------------ 1. about you
st.header("1. About you")
c1, c2 = st.columns(2)
sid = c1.text_input("Student ID / roll number", key="sid",
                    help="Use the SAME ID every time you add a course. It is stored only as an anonymous code.")
uni_choice = c2.selectbox("University", UNIVERSITIES, index=None, key="uni_choice",
                          placeholder="Select your university", help="Type to search the list.")
uni = (c2.text_input("University name (full official name)", key="uni_other").strip()
       if uni_choice == "Other (type the name)" else (uni_choice or ""))
YEARS = ["1", "2", "3", "4", "5", "MS", "PhD"]
if not (sid.strip() and uni.strip()):
    st.info("Enter your student ID and university to continue.")
    st.stop()
pid = core.pseudonymise(sid, uni, salt)
prof_row = existing_profile(pid)
if prof_row:            # same student -> same year as the first submission (one consistent record)
    cur_year = str(prof_row.get("Year") or "1")
    c1.text_input("Current year of study", cur_year, disabled=True)
else:
    cur_year = c1.selectbox("Current year of study", YEARS, key="cur_year")
done_courses = courses_of(pid)
if done_courses:
    st.caption("Courses you have already submitted: " + ", ".join(done_courses))

# ------------------------------------------------------------ 2. learning style (once)
st.header("2. Learning-style questionnaire")
if prof_row:
    st.success("Your learning-style profile is already on file, so you do not need to answer these questions again.")
    ils_raw = prof_row["ILS_Raw"]
else:
    st.write("44 short questions. For each, choose the option that fits you **more often**. There are no right or "
             "wrong answers.")
    answers = []
    for n, text in enumerate(core.ITEMS, start=1):
        stem, a, b = core.split_item(text)
        ch = st.radio(f"**{n}.** {stem}", [f"(a) {a}", f"(b) {b}"], index=None, key=f"ils_{n}")
        answers.append(None if ch is None else ch[1])
    n_missing = sum(x is None for x in answers)
    ils_raw = "".join(answers) if n_missing == 0 else None
    if n_missing:
        st.warning(f"{n_missing} of 44 questions still unanswered.")

# ------------------------------------------------------------ 3. course
st.header("3. The course")
st.write("Choose a course you have **completed** and received a final grade for. Courses from your **first "
         "semester** cannot be used, because there was no CGPA before them.")
course_choice = st.selectbox("Course", COURSE_NAMES, index=None, key="course_choice", placeholder="Select a course")
course = (st.text_input("Course name", key="course_other") if course_choice == "Other / Not Listed"
          else (course_choice or ""))
c1, c2 = st.columns(2)
season = c1.selectbox("Semester taken", ["Spring", "Summer", "Fall"], index=None, key="season")
t_year = c2.number_input("Year taken", min_value=2015, max_value=datetime.date.today().year, value=None,
                         step=1, key="t_year")
completed = st.radio("Did you complete this course and receive a final grade?", ["yes", "no"], index=None,
                     horizontal=True, key="completed")
if completed == "no":
    st.error("Only completed courses with a final grade can be submitted. Please choose another course.")
    st.stop()
if course and already_submitted(pid, course):
    st.error(f"You have already submitted '{course}'. Each course can be submitted once per student.")
    st.stop()

# ------------------------------------------------------------ 4. CGPA before the course
st.header("4. Your CGPA before this course")
gpa = st.number_input("Your CGPA at the START of that semester (0-4)", min_value=0.0, max_value=4.0, value=None,
                      step=0.01, key="gpa", help="Not your current CGPA: the one you had before taking this course.")
prev = [r for r in get_rows() if r.get("Student_ID") == pid and r.get("GPA") not in ("", None)]
this_term = f"{season} {t_year}" if season and t_year else ""
if gpa is not None and this_term:
    same = [r for r in prev if r.get("Term_Taken") != this_term and abs(float(r["GPA"]) - float(gpa)) < 1e-9]
    if same:
        st.warning(f"You entered the same CGPA ({gpa:.2f}) as for {same[0].get('Term_Taken')}. Your CGPA at the start "
                   f"of {this_term} is usually different. Please check, then continue if it is correct.")
    clash = [r for r in prev if r.get("Term_Taken") == this_term and abs(float(r["GPA"]) - float(gpa)) > 1e-9]
    if clash:
        st.warning(f"For {this_term} you earlier entered a CGPA of {float(clash[0]['GPA']):.2f}. Courses in the same "
                   f"semester should have the same starting CGPA.")

# ------------------------------------------------------------ 5. course features
st.header("5. How was the course taught?")
st.write("How often did each of these happen in **this course**?")
feat_ans, att = {}, None
flat = [(k, i, s) for k, items in core.FEATURE_ITEMS.items() for i, s in enumerate(items)]
for j, (k, i, s) in enumerate(flat):
    v = st.radio(s, core.FREQ, index=None, horizontal=True, key=f"f_{k}_{i}")
    feat_ans.setdefault(k, []).append(v)
    if j == 4:
        att = st.radio(core.ATTENTION_ITEM, core.FREQ, index=None, horizontal=True, key="attention")

# ------------------------------------------------------------ 6. grade
st.header("6. Your final grade in this course")
fmt = st.selectbox("Grade format", ["Letter Grade (A, B, C, etc.)", "Percentage (0-100%)", "4.0 GPA Scale"],
                   key="fmt")
if fmt.startswith("Letter"):
    graw = st.selectbox("Letter grade", list(core.LETTER), index=None, key="graw_l")
elif fmt.startswith("Percentage"):
    graw = st.number_input("Percentage", min_value=0.0, max_value=100.0, value=None, step=0.5, key="graw_p")
else:
    graw = st.number_input("Grade points (0-4)", min_value=0.0, max_value=4.0, value=None, step=0.01, key="graw_g")

# ------------------------------------------------------------ submit
st.divider()
if st.button("Submit", type="primary", use_container_width=True):
    errs = []
    if not ils_raw:
        errs.append("Answer all 44 learning-style questions.")
    if any(v is None for vals in feat_ans.values() for v in vals) or att is None:
        errs.append("Answer all statements in section 5.")
    elif att != core.ATTENTION_ANSWER:
        errs.append("Please read the statements in section 5 again carefully and check your answers.")
    if completed != "yes":
        errs.append("Confirm that you completed the course and received a final grade.")
    try:
        final_grade = core.normalise_grade(graw, fmt)
    except ValueError as e:
        errs.append(str(e))
        final_grade = None
    rec = {"Student_ID": pid, "University": uni.strip(), "Year": cur_year, "Course_Taken": course.strip(),
           "Term_Taken": this_term, "GPA": gpa}
    errs += core.validate(rec)
    if errs:
        for e in errs:
            st.error(e)
        st.stop()
    prof = core.score_ils(ils_raw)
    feats = core.feature_scores(feat_ans)
    rec.update({"Visual": prof["visual"], "Sensing": prof["sensing"], "Active": prof["active"],
                "Global": prof["global"], "C_vis": feats["C_vis"], "C_prac": feats["C_prac"],
                "C_struct": feats["C_struct"], "Final_Grade": final_grade, "Is_Real": "TRUE", "ILS_Raw": ils_raw})
    get_rows.clear()
    if already_submitted(pid, course):                       # re-check right before writing
        st.error(f"You have already submitted '{course}'.")
        st.stop()
    try:
        get_ws().append_row(core.build_row(rec), value_input_option="RAW")
    except Exception as e:
        st.error(f"Could not save your response ({type(e).__name__}). Please try again in a minute.")
        st.stop()
    get_rows.clear()
    st.session_state.done = True
    st.rerun()
