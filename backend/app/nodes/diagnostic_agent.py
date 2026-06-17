import json
#from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from ..state import MedicalState
from ..tools.patient_tools import (
    CLINICAL_QUESTIONS,
    analyze_red_flags,
    recommend_interim_care,
)

#llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)
llm = ChatGroq(model="llama-3.3-70b-versatile") 

DIAGNOSTIC_SYSTEM_PROMPT = """Tu es un agent clinique préliminaire dans un système d'orientation médicale académique.
Tu analyses les réponses du patient pour produire une synthèse clinique préliminaire.
Tu ne poses PAS de diagnostic définitif. Tu produis une ORIENTATION CLINIQUE PRÉLIMINAIRE uniquement.
Tes conclusions doivent rester prudentes, factuelles, et clairement préliminaires.
"""


def diagnostic_agent_node(state: MedicalState) -> MedicalState:
    """
    Diagnostic agent: processes all 5 patient answers and produces:
    - diagnostic_summary: preliminary clinical synthesis
    - interim_care: prudent interim care recommendations
    """
    patient_answers = state.get("patient_answers", [])
    initial_case = state.get("patient_initial_case", "Cas non spécifié")

    # Build the Q&A context
    qa_text = f"Cas initial présenté par le patient : {initial_case}\n\n"
    for i, qa in enumerate(patient_answers):
        question = CLINICAL_QUESTIONS[i] if i < len(CLINICAL_QUESTIONS) else f"Question {i+1}"
        answer = qa.get("answer", "Pas de réponse")
        qa_text += f"Q{i+1}: {question}\nRéponse: {answer}\n\n"

    all_answers_text = " ".join(qa.get("answer", "") for qa in patient_answers)
    red_flags = analyze_red_flags.invoke({"patient_answers": all_answers_text})
    has_red_flags = red_flags["has_red_flags"]
    flags_found = red_flags["flags_found"]

    # Generate diagnostic summary via LLM
    messages = [
        SystemMessage(content=DIAGNOSTIC_SYSTEM_PROMPT),
        HumanMessage(content=f"""Voici les informations collectées auprès du patient :

{qa_text}

{'⚠️ SIGNAUX D\'ALARME DÉTECTÉS : ' + ', '.join(flags_found) if has_red_flags else ''}

Produis une synthèse clinique préliminaire structurée incluant :
1. Résumé des symptômes principaux
2. Contexte médical (antécédents, médicaments)
3. Évaluation préliminaire du tableau clinique
4. Niveau d'urgence estimé (faible / modéré / élevé)
5. Points nécessitant l'attention du médecin traitant

Rappel : ceci est une ORIENTATION CLINIQUE PRÉLIMINAIRE, pas un diagnostic.
""")
    ]

    response = llm.invoke(messages)
    diagnostic_summary = response.content

    # Generate interim care recommendations
    interim_care = recommend_interim_care.invoke({
        "symptoms_summary": initial_case,
        "has_red_flags": has_red_flags
    })

    updated_messages = state.get("messages", []) + [
        AIMessage(content=f"Synthèse clinique produite. Signaux d'alarme : {'Oui' if has_red_flags else 'Non'}.")
    ]

    return {
        **state,
        "messages": updated_messages,
        "diagnostic_summary": diagnostic_summary,
        "interim_care": interim_care,
        "status": "awaiting_physician",
    }
