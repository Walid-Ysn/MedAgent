"""Scénarios 1/2/3 du cahier des charges (graphe LangGraph, LLM mocké)."""

import pytest

from langgraph.checkpoint.memory import MemorySaver

from app.graph import build_graph
from app.tools.patient_tools import CLINICAL_QUESTIONS

SCENARIOS = {
    "respiratory": {
        "initial_case": "Toux sèche depuis 4 jours, légère fièvre 37.8°C, fatigue.",
        "answers": [
            "Toux sèche, fièvre légère, 4 jours",
            "Pas de fièvre élevée, légers frissons",
            "Pas d'antécédents",
            "Pas de médicaments",
            "Pas de signaux d'alarme",
        ],
        "expect_red_flags": False,
    },
    "red_flags": {
        "initial_case": "Douleur thoracique intense ce matin, difficultés à respirer.",
        "answers": [
            "Douleur thoracique depuis ce matin",
            "Fièvre modérée",
            "Hypertension",
            "Aspirine occasionnelle",
            "Douleur thoracique, difficulté respiratoire sévère",
        ],
        "expect_red_flags": True,
    },
    "benign": {
        "initial_case": "Léger mal de gorge depuis hier soir, pas de fièvre.",
        "answers": [
            "Mal de gorge léger depuis hier",
            "Pas de fièvre",
            "Aucun antécédent",
            "Aucun médicament",
            "Non, aucun signal d'alarme",
        ],
        "expect_red_flags": False,
    },
}


def _run_question_loop(graph, config, initial_case: str, answers: list[str]):
    graph.update_state(
        config,
        {
            "messages": [],
            "question_count": 0,
            "patient_answers": [],
            "patient_initial_case": initial_case,
            "session_id": config["configurable"]["thread_id"],
            "status": "collecting_answers",
        },
    )

    for i, answer in enumerate(answers):
        for _ in graph.stream(None, config, stream_mode="values"):
            pass
        state = graph.get_state(config).values
        assert state.get("current_question") == CLINICAL_QUESTIONS[i]

        graph.update_state(
            config,
            {
                "patient_answers": state.get("patient_answers", [])
                + [
                    {
                        "question_index": i,
                        "question": state["current_question"],
                        "answer": answer,
                    }
                ],
                "question_count": i + 1,
            },
        )

    for _ in graph.stream(None, config, stream_mode="values"):
        pass

    return graph.get_state(config).values


@pytest.mark.parametrize("scenario_id", SCENARIOS.keys())
def test_scenario_full_intake_and_diagnostic(mock_llm, scenario_id):
    scenario = SCENARIOS[scenario_id]
    graph = build_graph(checkpointer=MemorySaver())
    thread_id = f"test-{scenario_id}"
    config = {"configurable": {"thread_id": thread_id}}

    state = _run_question_loop(
        graph, config, scenario["initial_case"], scenario["answers"]
    )

    assert len(state.get("patient_answers", [])) == 5
    assert state.get("diagnostic_summary")
    assert state.get("interim_care")
    assert "ne remplace pas" in state["interim_care"].lower() or "avis médical" in state["interim_care"].lower()

    all_text = " ".join(a["answer"] for a in state["patient_answers"]).lower()
    has_flags = any(
        kw in all_text
        for kw in ["douleur thoracique", "difficulté respiratoire", "sang", "perte de connaissance"]
    )
    if scenario["expect_red_flags"]:
        assert has_flags
        assert "ALARME" in state["interim_care"] or "urgent" in state["interim_care"].lower()
    else:
        assert not has_flags


def test_physician_hitl_and_report(mock_llm):
    graph = build_graph(checkpointer=MemorySaver())
    config = {"configurable": {"thread_id": "test-hitl"}}
    state = _run_question_loop(
        graph,
        config,
        SCENARIOS["benign"]["initial_case"],
        SCENARIOS["benign"]["answers"],
    )
    assert state.get("diagnostic_summary")

    graph.update_state(
        config,
        {"physician_treatment": "Gargarismes, paracétamol si douleur, repos."},
        as_node="physician_review",
    )
    graph.invoke(None, config)
    final = graph.get_state(config).values

    assert final.get("final_report")
    assert "ne remplace pas une consultation médicale" in final["final_report"].lower()
