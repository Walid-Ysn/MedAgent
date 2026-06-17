"""
Care tools — additional clinical care recommendation tools.
Referenced in the project architecture (tools/care_tools.py).
"""
from langchain_core.tools import tool


URGENCY_LEVELS = {
    "faible": "Surveillance à domicile recommandée. Consulter si aggravation dans 48h.",
    "modéré": "Consultation médicale conseillée dans les 24-48h.",
    "élevé": "Consultation médicale urgente dans les 4 heures.",
    "critique": "⚠️ Appel du SAMU (15) ou rendez-vous aux urgences immédiatement.",
}


@tool
def assess_urgency(symptoms: str, has_red_flags: bool = False) -> str:
    """
    Assesses the urgency level based on symptoms description.
    Returns: 'faible', 'modéré', 'élevé', or 'critique'.
    """
    symptoms_lower = symptoms.lower()
    if has_red_flags or any(kw in symptoms_lower for kw in ["douleur thoracique", "perte connaissance", "paralysie", "convulsion"]):
        return "critique"
    if any(kw in symptoms_lower for kw in ["sang", "difficulté respirer", "dyspnée", "intense"]):
        return "élevé"
    if any(kw in symptoms_lower for kw in ["fièvre", "vomissement", "diarrhée", "douleur"]):
        return "modéré"
    return "faible"


@tool
def generate_care_instructions(urgency_level: str) -> str:
    """
    Generates care instructions based on urgency level.
    Always preliminary — does not replace medical advice.
    """
    instruction = URGENCY_LEVELS.get(urgency_level, URGENCY_LEVELS["modéré"])
    return f"Niveau d'urgence : {urgency_level.upper()}\n{instruction}\n\nCe système ne remplace pas une consultation médicale."
