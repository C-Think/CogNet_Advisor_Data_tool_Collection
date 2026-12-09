import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pytest
import survey_core as c


def test_standard_ils_key_each_dimension_has_11_items():
    from collections import Counter
    assert Counter(c.item_dimension(n) for n in range(1, 45)) == {d: 11 for d in c.DIM_OF_ITEM.values()}
    assert c.item_dimension(42) == "SEN_INT" and c.item_dimension(4) == "SEQ_GLO"


def test_option_a_on_seq_glo_items_is_sequential():
    raw = "".join("a" if c.item_dimension(n) == "SEQ_GLO" else "b" for n in range(1, 45))
    p = c.score_ils(raw)
    assert p["ils_seq_glo"] == 11 and p["global"] == 0.0     # all-(a) on these items = fully SEQUENTIAL
    assert p["visual"] == 0.0 and p["sensing"] == 0.0 and p["active"] == 0.0


def test_item_text_check_option_a_is_sequential():
    stem, a, b = c.split_item(c.ITEMS[3])                    # item 4
    assert "details" in a and "overall structure" in b


def test_ils_rejects_incomplete():
    with pytest.raises(ValueError):
        c.score_ils("a" * 43)


def test_features_and_grades():
    ans = {k: ["Always", "Often", "Never"] for k in c.FEATURE_ITEMS}
    assert c.feature_scores(ans)["C_vis"] == round((1 + .75 + 0) / 3, 4)
    assert c.normalise_grade("B+", "Letter Grade (A, B, C, etc.)") == round(3.3 / 4, 4)
    assert c.normalise_grade(85, "Percentage (0-100%)") == 0.85
    with pytest.raises(ValueError):
        c.normalise_grade(None, "Percentage (0-100%)")       # v1 silently saved 0.0


def test_pseudonym_stable_and_not_raw():
    a = c.pseudonymise(" 01-134 ", "NUST", "salt")
    assert a == c.pseudonymise("01-134", "nust", "salt") and "134" not in a
    assert a != c.pseudonymise("01-134", "NUST", "other-salt")


def test_validate_requires_pre_course_gpa_or_first_semester():
    base = {"Consent": "yes", "Student_ID": "S_x", "University": "NUST", "Degree": "BS CS",
            "Course_Taken": "Operating Systems", "Term_Taken": "Fall 2025", "Course_Completed": "yes"}
    assert any("CGPA" in e for e in c.validate({**base, "GPA_Timing": "start_of_term", "GPA": None}))
    assert c.validate({**base, "GPA_Timing": "first_semester", "GPA": ""}) == []
    assert c.validate({**base, "GPA_Timing": "start_of_term", "GPA": 3.1}) == []
    assert c.validate({**base, "Course_Completed": "no", "GPA_Timing": "first_semester"})


def test_row_matches_columns():
    assert len(c.build_row({})) == len(c.COLUMNS) and c.COLUMNS[:6] == ["Timestamp", "Student_ID", "University",
                                                                          "Degree", "Year", "GPA"]
