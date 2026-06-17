from langchain_core.tools import tool
from typing import Optional

# The 5 clinical questions to ask every patient
CLINICAL_QUESTIONS = [
    "Quels sont vos symptômes principaux et depuis combien de temps durent-ils ?",
    "Avez-vous de la fièvre, des frissons ou des sueurs nocturnes ?",
    "Avez-vous des antécédents médicaux importants (maladies chroniques, chirurgies, allergies) ?",
    "Prenez-vous actuellement des médicaments ou des compléments alimentaires ?",
    "Y a-t-il des signaux d'alarme : douleur thoracique, difficulté respiratoire sévère, perte de connaissance, sang dans les expectorations ?"
]

RED_FLAG_KEYWORDS = [
    "douleur thoracique", "chest pain", "difficulté respiratoire", "perte de connaissance",
    "sang", "blood", "syncope", "paralysie", "convulsion", "sevère", "intense", "insupportable"
]


@tool
def ask_patient_question(question_index: int) -> str:
    """
    Returns the clinical question to ask the patient based on the question index (0-4).
    Use this tool to sequentially ask the 5 mandatory clinical questions.
    """
    if 0 <= question_index < len(CLINICAL_QUESTIONS):
        return CLINICAL_QUESTIONS[question_index]
    return "Toutes les questions ont été posées."


@tool
def analyze_red_flags(patient_answers: str) -> dict:
    """
    Analyzes patient answers for red flag symptoms that require urgent care.
    Returns a dict with 'has_red_flags' (bool) and 'flags_found' (list of str).
    """
    answers_lower = patient_answers.lower()
    flags_found = [kw for kw in RED_FLAG_KEYWORDS if kw in answers_lower]
    return {
        "has_red_flags": len(flags_found) > 0,
        "flags_found": flags_found
    }


@tool
def recommend_interim_care(symptoms_summary: str, has_red_flags: bool = False) -> str:
    """
    Generates a prudent interim care recommendation based on symptom summary.
    This does NOT replace medical advice. Returns general preliminary guidance only.
    """
    base_recommendations = [
        "Repos suffisant et hydratation adéquate (1.5 à 2 litres d'eau par jour).",
        "Surveillance de l'évolution des symptômes sur 24 à 48 heures.",
        "Éviter les efforts physiques intenses jusqu'à amélioration.",
        "Maintenir une alimentation légère et équilibrée.",
    ]

    if has_red_flags:
        urgent = [
            "⚠️ SIGNAUX D'ALARME DÉTECTÉS — Consultation médicale urgente recommandée.",
            "En cas d'aggravation soudaine, appeler le 15 (SAMU) ou se rendre aux urgences.",
        ]
        recommendations = urgent + base_recommendations
    else:
        recommendations = base_recommendations + [
            "Consulter un médecin si les symptômes persistent au-delà de 48 heures ou s'aggravent.",
            "Éviter l'automédication sans avis médical préalable.",
        ]

    return (
        "Recommandation intermédiaire préliminaire (ne remplace pas l'avis médical) :\n"
        + "\n".join(f"• {r}" for r in recommendations)
    )
