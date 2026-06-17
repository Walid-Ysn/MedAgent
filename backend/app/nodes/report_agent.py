import httpx
from datetime import datetime
#from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from ..state import MedicalState
from ..config import MCP_SERVER_URL

#llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.2)
llm = ChatGroq(model="llama-3.3-70b-versatile") 

REPORT_SYSTEM_PROMPT = """Tu es un agent de génération de rapports cliniques préliminaires.
Tu génères des rapports structurés, clairs et professionnels.
Le rapport doit TOUJOURS mentionner : "Ce système ne remplace pas une consultation médicale."
Tu n'énonques PAS de diagnostic définitif. Tu présentes une orientation clinique préliminaire.
"""


def call_mcp_sync(tool_name: str, params: dict) -> dict:
    """Calls MCP server synchronously. Falls back gracefully if unavailable."""
    try:
        with httpx.Client(timeout=5.0) as client:
            r = client.post(f"{MCP_SERVER_URL}/tools/{tool_name}", json=params)
            r.raise_for_status()
            return r.json()
    except Exception:
        return {"fallback": True}


def report_agent_node(state: MedicalState) -> MedicalState:
    """
    Report agent: generates the final structured clinical orientation report.
    Integrates MCP data (ICD-10 hints, care pathways) where available.
    """
    initial_case = state.get("patient_initial_case", "Non spécifié")
    diagnostic_summary = state.get("diagnostic_summary", "")
    interim_care = state.get("interim_care", "")
    physician_treatment = state.get("physician_treatment", "")
    patient_answers = state.get("patient_answers", [])
    session_id = state.get("session_id", "N/A")

    # MCP calls (sync, fallback-safe)
    icd_result = call_mcp_sync("get_icd10_hint", {"symptom": initial_case})
    icd10_hint = icd_result.get("icd10_code", "Non disponible") if not icd_result.get("fallback") else "Non disponible (MCP server non démarré)"

    pathway_result = call_mcp_sync("suggest_care_pathway", {"summary": diagnostic_summary[:200]})
    care_pathway = pathway_result.get("pathway", "Non disponible") if not pathway_result.get("fallback") else "Non disponible (MCP server non démarré)"

    date_str = datetime.now().strftime("%d/%m/%Y à %H:%M")

    messages = [
        SystemMessage(content=REPORT_SYSTEM_PROMPT),
        HumanMessage(content=f"""Génère un rapport final d'orientation clinique préliminaire avec les données suivantes :

**Référence session** : {session_id}
**Date** : {date_str}
**Cas initial** : {initial_case}

**Synthèse clinique préliminaire** :
{diagnostic_summary}

**Recommandation intermédiaire de soins** :
{interim_care}

**Traitement / Conduite à tenir proposé par le médecin traitant** :
{physician_treatment}

**Données MCP** :
- Code ICD-10 indicatif : {icd10_hint}
- Parcours de soin suggéré : {care_pathway}

Le rapport doit être structuré avec les sections :
1. En-tête (référence, date)
2. Motif de consultation
3. Synthèse clinique préliminaire
4. Signaux d'alarme identifiés
5. Recommandations intermédiaires
6. Traitement / Conduite à tenir (médecin traitant)
7. Parcours de soin suggéré (MCP)
8. Avertissement légal obligatoire

Termine OBLIGATOIREMENT par : "⚠️ Ce système ne remplace pas une consultation médicale."
""")
    ]

    response = llm.invoke(messages)
    final_report = response.content

    updated_messages = state.get("messages", []) + [
        AIMessage(content="Rapport final généré avec succès.")
    ]

    return {
        **state,
        "messages": updated_messages,
        "final_report": final_report,
        "status": "done",
    }
