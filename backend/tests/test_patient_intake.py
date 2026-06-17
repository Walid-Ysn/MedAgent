from app.nodes.patient_intake import patient_intake_node
from app.nodes.supervisor import supervisor_node
from app.tools.patient_tools import ask_patient_question, CLINICAL_QUESTIONS


def test_ask_patient_question_tool_returns_five_questions():
    for i in range(5):
        assert ask_patient_question.invoke({"question_index": i}) == CLINICAL_QUESTIONS[i]
    assert "Toutes les questions" in ask_patient_question.invoke({"question_index": 99})


def test_patient_intake_uses_tool_for_each_index():
    state = {"patient_answers": [], "messages": []}
    out = patient_intake_node(state)
    assert out["current_question"] == CLINICAL_QUESTIONS[0]
    assert out["question_count"] == 0
    assert out["status"] == "collecting_answers"

    state2 = {
        "patient_answers": [{"question_index": 0, "answer": "a"}],
        "messages": [],
    }
    out2 = patient_intake_node(state2)
    assert out2["current_question"] == CLINICAL_QUESTIONS[1]


def test_supervisor_routes_to_intake_until_five_answers():
    base = {"diagnostic_summary": "", "physician_treatment": "", "final_report": ""}
    assert supervisor_node({**base, "patient_answers": []})["next"] == "patient_intake"
    assert supervisor_node({**base, "patient_answers": [{}] * 4})["next"] == "patient_intake"
    assert supervisor_node({**base, "patient_answers": [{}] * 5})["next"] == "diagnostic_agent"
