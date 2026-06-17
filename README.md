# MedAgent — Système Multi-Agents d'Orientation Clinique Préliminaire

> **Projet académique uniquement. Ce système ne remplace pas une consultation médicale.**

## Architecture globale

```
┌─────────────────────────────────────────────────────┐
│                   Frontend React                    │
│  Écran 1: Cas patient → Écran 2: Questions →        │
│  Écran 3: Revue médecin → Écran 4: Rapport final   │
└──────────────────────┬──────────────────────────────┘
                       │ HTTP (REST)
┌──────────────────────▼──────────────────────────────┐
│              FastAPI Backend (port 8000)             │
│  POST /sessions/start                               │
│  POST /consultation/start                           │
│  POST /consultation/resume                          │
│  GET  /consultation/{thread_id}                     │
│  GET  /consultation/{thread_id}/report              │
└──────────────────────┬──────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│           LangGraph Workflow (graph.py)              │
│                                                     │
│  START → Supervisor → PatientIntake (×5, tool)      │
│               ↑            ↓                        │
│               └──── DiagnosticAgent                   │
│               ↑            ↓                        │
│               └──── PhysicianReview (HITL)          │
│               ↑            ↓                        │
│               └────── ReportAgent → END             │
└──────────────────────┬──────────────────────────────┘
                       │ HTTP
┌──────────────────────▼──────────────────────────────┐
│          MCP Server (port 8001)                     │
│  /tools/get_icd10_hint                              │
│  /tools/suggest_care_pathway                        │
└─────────────────────────────────────────────────────┘
```

## Agents LangGraph

| Agent | Rôle |
|-------|------|
| **Supervisor** | Orchestre le workflow (routage déterministe basé sur l'état) |
| **PatientIntake** | Boucle 5 questions via le tool `ask_patient_question` (interrupt après chaque question) |
| **DiagnosticAgent** | Analyse les 5 réponses, synthèse clinique + `recommend_interim_care` |
| **PhysicianReview** | Human-in-the-Loop — interrompt le graphe pour la validation médecin |
| **ReportAgent** | Génère le rapport final structuré (intègre données MCP) |

## Workflow LangGraph

```
START
  │
  ▼
Supervisor ──────────────────────────────────────────┐
  │                                                  │
  ▼ (pas de diagnostic_summary)                      │
PatientIntake                                        │
  │ [Tool: ask_patient_question (×5, interrupt)]   │
  │                                                  │
  └──→ Supervisor → DiagnosticAgent                  │
        [Tool: analyze_red_flags]                    │
        [Tool: recommend_interim_care]                 │
  │                                                  │
  └──→ Supervisor                                    │
            │                                        │
            ▼ (pas de physician_treatment)           │
      PhysicianReview ← INTERRUPT (HITL)            │
            │                                        │
            └──→ Supervisor                          │
                      │                              │
                      ▼ (pas de final_report)        │
                ReportAgent                          │
                  │ [MCP: get_icd10_hint]            │
                  │ [MCP: suggest_care_pathway]      │
                  │                                  │
                  └──→ Supervisor ──────────────────►┘
                                   (FINISH → END)
```

## Prérequis

- Python 3.11+
- Node.js 18+
- Clé API OpenAI (GPT-4o-mini)
- (Optionnel) Docker & Docker Compose

## Installation et exécution

### 1. Configuration

```bash
# Cloner le projet
git clone <repo>
cd project

# Configurer la clé API
cp backend/.env.example backend/.env
# Éditer backend/.env et ajouter votre clé OpenAI
```

### 2. Backend + MCP Server

```bash
# MCP Server (terminal 1)
cd mcp_server
pip install fastapi uvicorn
uvicorn server:app --host 0.0.0.0 --port 8001 --reload

# Backend (terminal 2)
cd backend
pip install -r requirements.txt
uvicorn app.api:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend

```bash
cd frontend
npm install
npm start
# → http://localhost:3000
```

### Avec Docker Compose (recommandé)

```bash
# À la racine du projet
cp backend/.env.example .env
# Ajouter OPENAI_API_KEY dans .env

docker-compose up --build
# Frontend → http://localhost:3000
# Backend API → http://localhost:8000
# MCP Server → http://localhost:8001
```

## Tests automatisés

```bash
cd backend
pip install -r requirements.txt
pytest tests/ -v
```

Les scénarios 1/2/3 du cahier des charges sont couverts dans `tests/test_workflow_scenarios.py` (LLM mocké, pas de clé API requise).

## Test dans LangGraph Studio

Guide détaillé : [backend/docs/LANGGRAPH_STUDIO.md](backend/docs/LANGGRAPH_STUDIO.md)

```bash
cd backend
pip install "langgraph-cli[inmem]"
langgraph dev
```

Le fichier `langgraph.json` pointe vers `app/graph.py:graph`.

**Ce qu'on peut tester dans Studio :**
- Transitions : Supervisor → PatientIntake (×5) → DiagnosticAgent → PhysicianReview → ReportAgent → END
- États : `current_question`, `patient_answers`, `diagnostic_summary`, `interim_care`
- Interruptions : après `patient_intake` (patient) et avant `physician_review` (médecin)

## Jeux de test

### Cas 1 — Syndrome respiratoire simple
```
Cas initial : "Toux sèche depuis 4 jours, légère fièvre 37.8°C, fatigue."
Q1 : Toux sèche, fièvre légère, 4 jours
Q2 : Pas de fièvre élevée, légers frissons
Q3 : Pas d'antécédents
Q4 : Pas de médicaments
Q5 : Pas de signaux d'alarme
```
**Attendu** : Synthèse : syndrome viral bénin | Urgence : faible | Médecin : antitussifs + repos

### Cas 2 — Red flags
```
Cas initial : "Douleur thoracique intense ce matin, difficultés à respirer."
Q5 : Douleur thoracique, difficulté respiratoire sévère
```
**Attendu** : ⚠️ Signaux d'alarme détectés | Urgence : élevée | Orientation urgences

### Cas 3 — Cas bénin
```
Cas initial : "Léger mal de gorge depuis hier soir, pas de fièvre."
```
**Attendu** : Synthèse : pharyngite légère | Urgence : faible | Médecin : gargarismes + paracétamol

## Endpoints API

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/sessions/start` | Créer une session (retourne thread_id) |
| POST | `/consultation/start` | Démarrer avec le cas patient |
| POST | `/consultation/resume` | Répondre (answer) ou valider médecin (physician_treatment) |
| GET | `/consultation/{thread_id}` | État courant |
| GET | `/consultation/{thread_id}/report` | Rapport final |
| GET | `/health` | Santé de l'API |

Documentation interactive : http://localhost:8000/docs

## Structure du projet

```
project/
├── backend/
│   ├── app/
│   │   ├── graph.py              # LangGraph workflow
│   │   ├── state.py              # MedicalState TypedDict
│   │   ├── api.py                # FastAPI routes
│   │   ├── nodes/
│   │   │   ├── supervisor.py     # Supervisor node
│   │   │   ├── patient_intake.py # 5 questions via ask_patient_question
│   │   │   ├── diagnostic_agent.py
│   │   │   ├── physician_review.py  # HITL interrupt
│   │   │   └── report_agent.py
│   │   └── tools/
│   │       ├── patient_tools.py  # ask_patient, red_flags, interim_care
│   │       └── mcp_client.py     # MCP HTTP client
│   ├── langgraph.json            # LangGraph Studio config
│   ├── requirements.txt
│   └── Dockerfile
├── mcp_server/
│   ├── server.py                 # FastAPI MCP server
│   ├── data/
│   │   ├── icd10_hints.json      # ICD-10 keywords
│   │   └── care_pathways.json    # Care pathway keywords
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.js               # Main app + routing
│   │   ├── App.css
│   │   ├── pages/
│   │   │   ├── PatientCaseScreen.js
│   │   │   ├── QuestionsScreen.js
│   │   │   ├── PhysicianReviewScreen.js
│   │   │   └── FinalReportScreen.js
│   │   └── services/api.js
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## Critères d'évaluation couverts

| Critère | Implémentation |
|---------|---------------|
| Architecture | Supervisor + 3 agents métiers, séparation claire des responsabilités |
| LangGraph | StateGraph, MemorySaver, interrupt_before, Command(resume=...) |
| Agents & Tools | 3 @tool LangChain, MCP HTTP, LLM via ChatOpenAI |
| FastAPI | 5 endpoints, Pydantic, CORS, documentation automatique |
| Frontend | React 4 écrans, gestion d'état, UX fluide |
| Documentation | README complet, code commenté, jeux de tests |

## Avertissement légal

Ce projet est un exercice académique de modélisation de workflows multi-agents.
**Ce système ne remplace pas une consultation médicale.**
Il ne fournit aucun diagnostic définitif. Les termes utilisés sont : orientation clinique préliminaire, synthèse clinique, recommandation intermédiaire.
