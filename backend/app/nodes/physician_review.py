from ..state import MedicalState


def physician_review_node(state: MedicalState) -> MedicalState:
    """
    Human-in-the-Loop node.

    The graph is compiled with interrupt_before=["physician_review"], so execution
    PAUSES before this node runs. The API flow is:

    1. After DiagnosticAgent finishes, graph.stream() stops at this node.
    2. GET /consultation/{thread_id} returns diagnostic_summary + interim_care.
    3. Physician submits treatment via POST /consultation/resume {physician_treatment: "..."}.
    4. API calls graph.update_state(config, {"physician_treatment": ..., "status": "generating_report"}, as_node="physician_review")
    5. API calls graph.invoke(None, config) to continue to ReportAgent.

    This function body only executes in direct test mode.
    """
    return {
        **state,
        "status": "generating_report",
    }
