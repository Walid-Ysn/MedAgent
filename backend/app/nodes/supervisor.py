from ..state import MedicalState
from ..tools.patient_tools import CLINICAL_QUESTIONS

TOTAL_QUESTIONS = len(CLINICAL_QUESTIONS)


def supervisor_node(state: MedicalState) -> MedicalState:
    """
    Supervisor node: orchestrates patient_intake (5 questions via tool),
    diagnostic analysis, physician HITL, and final report.
    """
    patient_answers = state.get("patient_answers", [])
    diagnostic_summary = state.get("diagnostic_summary", "")
    physician_treatment = state.get("physician_treatment", "")
    final_report = state.get("final_report", "")

    if len(patient_answers) < TOTAL_QUESTIONS:
        next_step = "patient_intake"
    elif not diagnostic_summary:
        next_step = "diagnostic_agent"
    elif not physician_treatment:
        next_step = "physician_review"
    elif not final_report:
        next_step = "report_agent"
    else:
        next_step = "FINISH"

    return {**state, "next": next_step}
