from dotenv import load_dotenv

load_dotenv()

from langgraph.graph import StateGraph, END

from app.state import MedicalState
from app.nodes.supervisor import supervisor_node
from app.nodes.patient_intake import patient_intake_node
from app.nodes.diagnostic_agent import diagnostic_agent_node
from app.nodes.physician_review import physician_review_node
from app.nodes.report_agent import report_agent_node


def route_supervisor(state: MedicalState) -> str:
    """Routes from supervisor to the next node based on state.next."""
    next_step = state.get("next", "patient_intake")
    if next_step == "FINISH":
        return END
    return next_step


def build_graph(checkpointer=None):
    """
    Builds and compiles the LangGraph clinical orientation workflow.

    - LangGraph Studio / `langgraph dev`: use build_graph() without checkpointer
      (persistence is provided by the platform).
    - FastAPI local API: pass MemorySaver() for thread state via get_state/update_state.
    """
    builder = StateGraph(MedicalState)

    builder.add_node("supervisor", supervisor_node)
    builder.add_node("patient_intake", patient_intake_node)
    builder.add_node("diagnostic_agent", diagnostic_agent_node)
    builder.add_node("physician_review", physician_review_node)
    builder.add_node("report_agent", report_agent_node)

    builder.set_entry_point("supervisor")

    builder.add_conditional_edges(
        "supervisor",
        route_supervisor,
        {
            "patient_intake": "patient_intake",
            "diagnostic_agent": "diagnostic_agent",
            "physician_review": "physician_review",
            "report_agent": "report_agent",
            END: END,
        },
    )

    builder.add_edge("patient_intake", "supervisor")
    builder.add_edge("diagnostic_agent", "supervisor")
    builder.add_edge("physician_review", "supervisor")
    builder.add_edge("report_agent", "supervisor")

    compile_kwargs = {
        "interrupt_after": ["patient_intake"],
        "interrupt_before": ["physician_review"],
    }
    if checkpointer is not None:
        compile_kwargs["checkpointer"] = checkpointer

    return builder.compile(**compile_kwargs)


# Exported for langgraph.json / LangGraph Studio (no custom checkpointer)
graph = build_graph()
