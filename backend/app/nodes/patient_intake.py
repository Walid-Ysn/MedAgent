from langchain_core.messages import AIMessage
from ..state import MedicalState
from ..tools.patient_tools import ask_patient_question, CLINICAL_QUESTIONS

TOTAL_QUESTIONS = len(CLINICAL_QUESTIONS)


def patient_intake_node(state: MedicalState) -> MedicalState:
    """
    Patient intake loop: uses ask_patient_question tool for each of the 5 mandatory questions.
    The graph interrupts after this node; the API resumes with the patient's answer.
    """
    patient_answers = state.get("patient_answers", [])
    next_index = len(patient_answers)

    if next_index >= TOTAL_QUESTIONS:
        return {**state, "status": "running_diagnostic"}

    question_text = ask_patient_question.invoke({"question_index": next_index})

    updated_messages = state.get("messages", []) + [
        AIMessage(content=f"Question {next_index + 1}/{TOTAL_QUESTIONS} : {question_text}")
    ]

    return {
        **state,
        "messages": updated_messages,
        "current_question": question_text,
        "question_count": next_index,
        "status": "collecting_answers",
    }
