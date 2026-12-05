"""The resident discussion form and its answers for one saved review checkpoint.

Answers remain separate from supporting evidence. Empty choices stay empty,
and importing evidence never selects an assessment on the resident's behalf.
The form shares the existing review record and its finalization safeguards.
"""

from __future__ import annotations

import copy

from ccc import annual
from ccc import model as m


SECTIONS = (
    "Resident Reflection and Wellness",
    "Clinical Competency and Milestones",
    "Professional Development and Mentorship",
    "Clinical Readiness and Program Progression",
    "Program and Educational Feedback",
    "Final Review Summary and Action Plan",
)

YES_NO = ("Yes", "No")
LETTER_CONCERNS_OPTIONS = ("Concerns", "No concerns")
PROGRESSION_OPTIONS = (
    "Progressing as expected for level of training",
    "Progressing above expected level in selected areas",
    "Progressing with areas identified for focused growth",
    "Significant concerns requiring additional support or monitoring",
)


def _question(number: int, section: int, text: str,
              options: tuple[str, ...] = ()) -> dict:
    comments_key = ("strengths" if number == 4 else None if number == 20
                    else f"semiannual_q{number:02d}_comments")
    return {"number": number, "section": section, "text": text,
            "response_key": f"semiannual_q{number:02d}_response" if options else None,
            "comments_key": comments_key, "options": options}


QUESTIONS = (
    _question(1, 1,
              "Describe progress toward your individualized learning goals since the last review. "
              "Include specific accomplishments, ongoing challenges, and goals for the next 6 months."),
    _question(2, 1,
              "How is your overall well-being, work-life integration, and professional fulfillment? "
              "Are there barriers affecting your learning, wellness, or career development?"),
    _question(3, 2,
              "Were any areas identified during evaluations, coaching discussions, or CCC review that "
              "would benefit from additional support, focused coaching, or ongoing monitoring?", YES_NO),
    _question(4, 2,
              "What clinical, professional, or interpersonal strengths have been consistently "
              "demonstrated during this review period?"),
    _question(5, 2, "Review of Clinical Competency and Milestone Progression:", PROGRESSION_OPTIONS),
    _question(6, 3,
              "What are the resident’s current career interests, long-term professional goals, and "
              "anticipated areas of practice or fellowship interest?"),
    _question(7, 3,
              "Are there questions, concerns, or updates regarding the resident’s individualized "
              "curriculum, elective planning, or career development goals? (Include review of block "
              "schedule and progress toward individualized learning plans.)", YES_NO),
    _question(8, 3,
              "Review of coaching relationship and longitudinal advising progress. Have meetings been "
              "occurring regularly, and is the coaching relationship effectively supporting the "
              "resident’s professional growth, wellness, and career development?", YES_NO),
    _question(9, 3,
              "Has the resident established meaningful mentorship relationships outside of the coaching "
              "program (e.g., research, advocacy, quality improvement, education, leadership, or career "
              "advising)?", YES_NO),
    _question(10, 3,
              "Is the resident making appropriate progress toward scholarly activity, quality "
              "improvement, advocacy, research, teaching, or other academic and professional "
              "development goals?", YES_NO),
    _question(11, 3,
              "Are there concerns regarding workload, work hours, fatigue, efficiency, or overall "
              "balance that may be affecting the resident’s learning, well-being, or clinical "
              "performance?", YES_NO),
    _question(12, 3,
              "Are there concerns regarding completion of administrative, professional, or training "
              "requirements (e.g., certifications, licensure materials, evaluations, board preparation, "
              "scholarly requirements, or fellowship/job application processes)?", YES_NO),
    _question(13, 4,
              "Are there concerns regarding board preparation, In-Training Examination performance, "
              "test-taking strategy, or readiness for future certification examinations?", YES_NO),
    _question(14, 4,
              "Are there concerns regarding the resident’s continuity clinic experience, including "
              "relationship with the continuity preceptor, supervision, communication, or longitudinal "
              "clinical development?", YES_NO),
    _question(15, 4,
              "Review continuity clinic volume and patient continuity logs. Is the resident meeting "
              "continuity clinic requirements, maintaining appropriate longitudinal continuity, and "
              "achieving a balanced panel of adult and pediatric patients?", YES_NO),
    _question(16, 4,
              "Review procedural experience and procedure logs. Is the resident making appropriate "
              "progress toward procedural competency and expected procedural exposure for level of "
              "training?", YES_NO),
    _question(17, 4,
              "Is the resident progressing appropriately to advance to the next level of training?", YES_NO),
    _question(18, 5,
              "Does the resident have feedback, concerns, or suggestions regarding the program, "
              "curriculum, clinical experiences, rotations, educational environment, or overall "
              "training experience?", YES_NO),
    _question(19, 5,
              "Does the resident have feedback regarding didactic curriculum, conferences, board "
              "review, and other educational experiences (e.g., grand rounds, case conference, core "
              "lectures, simulation, and multidisciplinary conferences)?", YES_NO),
    _question(20, 6,
              "Summary of resident progress, areas of growth, and action plans for continued "
              "professional development:"),
)

# These retain the same keys used by Yearly progress and Resident review. They
# can be edited together with the answers, without making competing summaries.
SHARED_FIELDS = {
    **annual.NARRATIVE_FIELDS,
    "action_plan": "Action plan and how progress will be assessed",
    "mentor": "Person supporting the action plan",
    "follow_up_date": "Action plan follow-up date",
    "next_review_date": "Next review date",
    "coach_name": "Faculty coach",
    "rotation_summary": "Rotations and learning experiences",
    "abstracts": "Abstracts and presentations",
    "publications": "Publications and scholarship",
    "advocacy": "Advocacy and service",
    "ccc_letter_concerns": "CCC letter concerns",
}
RESPONSE_OPTIONS = {question["response_key"]: question["options"]
                    for question in QUESTIONS if question["response_key"]}
RESPONSE_OPTIONS["ccc_letter_concerns"] = LETTER_CONCERNS_OPTIONS
ALLOWED_FIELDS = frozenset(SHARED_FIELDS) | frozenset(
    key for question in QUESTIONS
    for key in (question["response_key"], question["comments_key"]) if key
)


def save_review_answers(state: dict, resident_id: str, data: dict, actor: str) -> dict:
    """Merge supplied form answers into the exact existing review, or a new draft.

    Omitted fields retain their values. A blank or None clears a supplied field.
    Only known form fields can be supplied. Dates follow the ordinary review
    rules, and a finalized review must be reopened before any edit is allowed.
    """
    if not isinstance(data, dict):
        raise m.ValidationError("Enter answers using the semi-annual review form.")
    pgy, half, academic_year = annual._review_identity(
        data.get("pgy"), data.get("half"), data.get("academic_year"))
    if data.get("resident_id", resident_id) != resident_id:
        raise m.ValidationError("The selected review belongs to another resident.")
    old = annual.review_for_checkpoint(state, resident_id, pgy, half, academic_year)
    if data.get("id") and (old is None or data["id"] != old["id"]):
        raise m.ValidationError(
            "The selected review no longer matches this resident and checkpoint. Open the review again.")
    if old and old["status"] == "Final":
        raise m.ValidationError("This review is finalized. Reopen it with a reason before editing.")
    supplied = data.get("fields", {})
    if not isinstance(supplied, dict) or any(key not in ALLOWED_FIELDS for key in supplied):
        raise m.ValidationError("Only the semi-annual review answers can be saved from this form.")
    if any(value is not None and not isinstance(value, str) for value in supplied.values()):
        raise m.ValidationError("Enter answers as text, or leave a response blank.")
    fields = {key: "" if value is None else value.strip() for key, value in supplied.items()}
    for key, value in fields.items():
        if key in RESPONSE_OPTIONS and value and value not in RESPONSE_OPTIONS[key]:
            raise m.ValidationError("Choose one of the listed answers, or leave the response blank.")
    item = copy.deepcopy(old) if old else {}
    item.update(pgy=pgy, half=half, academic_year=academic_year)
    for key in ("period_start", "period_end", "review_date"):
        if key in data:
            item[key] = data[key]
        elif key not in item:
            raise m.ValidationError("Choose the review period and meeting date before saving.")
    item.setdefault("fields", {}).update(fields)
    return m.validate_state(m.save_review(state, resident_id, item, actor))
