import uuid
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from langgraph.checkpoint.memory import MemorySaver

from .graph import build_graph

# Local FastAPI needs an in-process checkpointer for thread state
graph = build_graph(checkpointer=MemorySaver())
from .state import MedicalState
from .tools.patient_tools import CLINICAL_QUESTIONS, ask_patient_question

TOTAL_QUESTIONS = len(CLINICAL_QUESTIONS)

app = FastAPI(
    title="Clinical Orientation API",
    description="Multi-agent clinical orientation system — academic project. Does NOT replace medical consultation.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class StartSessionResponse(BaseModel):
    session_id: str
    message: str


class StartConsultationRequest(BaseModel):
    thread_id: str
    patient_initial_case: str


class ResumeConsultationRequest(BaseModel):
    thread_id: str
    answer: Optional[str] = None
    physician_treatment: Optional[str] = None


class ConsultationState(BaseModel):
    thread_id: str
    status: str
    question_count: int
    current_question: Optional[str] = None
    diagnostic_summary: Optional[str] = None
    interim_care: Optional[str] = None
    physician_treatment: Optional[str] = None
    final_report: Optional[str] = None


def get_config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


def get_current_state(thread_id: str) -> MedicalState:
    config = get_config(thread_id)
    snapshot = graph.get_state(config)
    return snapshot.values if snapshot else {}


def run_until_interrupt(thread_id: str) -> MedicalState:
    """Runs the graph until the next interrupt (patient question or physician review)."""
    config = get_config(thread_id)
    # Use stream to ensure all nodes in the path are executed until the next interrupt
    for _ in graph.stream(None, config, stream_mode="values"):
        pass
    return get_current_state(thread_id)


def _question_for_index(index: int) -> str:
    return ask_patient_question.invoke({"question_index": index})


@app.post("/sessions/start", response_model=StartSessionResponse)
def start_session():
    session_id = str(uuid.uuid4())
    return StartSessionResponse(
        session_id=session_id,
        message="Session créée. Utilisez POST /consultation/start pour démarrer la consultation.",
    )


@app.post("/consultation/start")
def start_consultation(req: StartConsultationRequest):
    """
    Starts a consultation: initializes state and runs the graph until the first
    patient_intake interrupt (question 1 via ask_patient_question tool).
    """
    config = get_config(req.thread_id)
    initial_state: MedicalState = {
        "messages": [],
        "question_count": 0,
        "patient_answers": [],
        "patient_initial_case": req.patient_initial_case,
        "session_id": req.thread_id,
        "status": "collecting_answers",
    }

    graph.update_state(config, initial_state)
    state = run_until_interrupt(req.thread_id)

    return {
        "thread_id": req.thread_id,
        "status": state.get("status", "collecting_answers"),
        "question_count": state.get("question_count", 0),
        "current_question": state.get("current_question") or _question_for_index(0),
        "total_questions": TOTAL_QUESTIONS,
        "message": "Consultation démarrée. Répondez via POST /consultation/resume.",
    }


@app.post("/consultation/resume")
def resume_consultation(req: ResumeConsultationRequest):
    config = get_config(req.thread_id)
    state = get_current_state(req.thread_id)

    if not state:
        raise HTTPException(status_code=404, detail="Thread non trouvé. Démarrez d'abord une consultation.")

    status = state.get("status", "collecting_answers")
    patient_answers = state.get("patient_answers", [])
    
    # CASE 1: Processing a patient answer
    if req.answer is not None:
        # If we already have all answers but the status is still collecting_answers, 
        # it might be a retry or a race condition. We should just try to run the diagnostic.
        if len(patient_answers) >= TOTAL_QUESTIONS:
            state = run_until_interrupt(req.thread_id)
        else:
            current_index = len(patient_answers)
            question_text = state.get("current_question") or _question_for_index(current_index)

            updated_answers = patient_answers + [
                {
                    "question_index": current_index,
                    "question": question_text,
                    "answer": req.answer,
                }
            ]

            graph.update_state(
                config,
                {
                    "patient_answers": updated_answers,
                    "question_count": len(updated_answers),
                },
            )

            state = run_until_interrupt(req.thread_id)
            patient_answers = updated_answers

        # After running, check if we need more questions or if we are done
        if len(patient_answers) < TOTAL_QUESTIONS:
            return {
                "thread_id": req.thread_id,
                "status": "collecting_answers",
                "question_count": len(patient_answers),
                "current_question": state.get("current_question"),
                "total_questions": TOTAL_QUESTIONS,
                "message": f"Question {len(patient_answers) + 1}/{TOTAL_QUESTIONS}",
            }
        else:
            # We have all answers, check if diagnostic is ready
            diagnostic_summary = state.get("diagnostic_summary")
            if diagnostic_summary:
                return {
                    "thread_id": req.thread_id,
                    "status": "awaiting_physician",
                    "diagnostic_summary": diagnostic_summary,
                    "interim_care": state.get("interim_care"),
                    "message": "Synthèse clinique générée. En attente de la revue du médecin traitant.",
                }
            else:
                # If diagnostic_summary is missing but we have all answers, 
                # something might have stalled. Force status update and return.
                raise HTTPException(status_code=500, detail="L'analyse diagnostique a échoué ou est en cours. Veuillez réessayer.")

    # CASE 2: Processing physician treatment
    elif req.physician_treatment is not None:
        if status not in ("awaiting_physician", "generating_report"):
             raise HTTPException(status_code=400, detail=f"Le médecin ne peut pas intervenir au statut '{status}'.")
             
        graph.update_state(
            config,
            {
                "physician_treatment": req.physician_treatment,
                "status": "generating_report",
            },
            as_node="physician_review",
        )

        graph.invoke(None, config)
        current = get_current_state(req.thread_id)
        return {
            "thread_id": req.thread_id,
            "status": "done",
            "final_report": current.get("final_report"),
            "message": "Rapport final généré.",
        }

    raise HTTPException(
        status_code=400,
        detail=f"Action invalide pour le statut '{status}'. Fournissez 'answer' ou 'physician_treatment'.",
    )


@app.get("/consultation/{thread_id}", response_model=ConsultationState)
def get_consultation(thread_id: str):
    state = get_current_state(thread_id)
    if not state:
        raise HTTPException(status_code=404, detail="Consultation non trouvée.")

    answers = state.get("patient_answers", [])
    qc = len(answers)
    if qc < TOTAL_QUESTIONS and not state.get("current_question"):
        current_q = _question_for_index(qc)
    else:
        current_q = state.get("current_question")

    return ConsultationState(
        thread_id=thread_id,
        status=state.get("status", "unknown"),
        question_count=qc,
        current_question=current_q if qc < TOTAL_QUESTIONS else None,
        diagnostic_summary=state.get("diagnostic_summary"),
        interim_care=state.get("interim_care"),
        physician_treatment=state.get("physician_treatment"),
        final_report=state.get("final_report"),
    )


@app.get("/consultation/{thread_id}/report")
def get_report(thread_id: str):
    state = get_current_state(thread_id)
    if not state:
        raise HTTPException(status_code=404, detail="Consultation non trouvée.")

    final_report = state.get("final_report")
    if not final_report:
        raise HTTPException(status_code=202, detail="Rapport pas encore disponible.")

    return {
        "thread_id": thread_id,
        "final_report": final_report,
        "disclaimer": "Ce système ne remplace pas une consultation médicale.",
    }


@app.get("/health")
def health():
    return {"status": "ok", "service": "Clinical Orientation API"}
