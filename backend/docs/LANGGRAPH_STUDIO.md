# LangGraph Studio — guide de test

## Prérequis

```bash
cd demo/backend
pip install -r requirements.txt
pip install "langgraph-cli[inmem]"
cp .env.example .env   # si présent — renseigner OPENAI_API_KEY
```

## Démarrer Studio

```bash
langgraph dev
```

Le graphe `clinical_orientation` est défini dans `langgraph.json` → `app/graph.py:graph`.

**Note :** le graphe exporté pour Studio n’inclut pas de `MemorySaver` (la persistance est gérée par LangGraph API). L’API FastAPI locale utilise `build_graph(checkpointer=MemorySaver())` dans `app/api.py`.

## Nœuds à observer

| Ordre | Nœud | Rôle |
|-------|------|------|
| 1 | `supervisor` | Routage |
| 2 | `patient_intake` | Boucle 5× `ask_patient_question` (interrupt après chaque question) |
| 3 | `diagnostic_agent` | Synthèse + `recommend_interim_care` / `analyze_red_flags` |
| 4 | `physician_review` | HITL médecin (interrupt avant) |
| 5 | `report_agent` | Rapport final + MCP |

## Interruptions à tester

1. **Patient** : après chaque exécution de `patient_intake`, reprendre avec une réponse dans l'état (`patient_answers`).
2. **Médecin** : avant `physician_review`, renseigner `physician_treatment` puis reprendre.

## Scénarios (jeux de test)

Voir `tests/test_workflow_scenarios.py` pour les données exactes.

| Cas | Cas initial | Attendu |
|-----|-------------|---------|
| 1 Respiratoire | Toux sèche 4 jours, fièvre légère | 5 questions, synthèse, interim_care prudent |
| 2 Red flags | Douleur thoracique, dyspnée | Alerte dans interim_care |
| 3 Bénin | Mal de gorge sans fièvre | Urgence faible |

## Tests automatisés (preuve locale)

```bash
cd demo/backend
pytest tests/ -v
```

Sans clé OpenAI réelle : les tests mockent les appels LLM.

## Capture d'écran suggérée (livrable)

1. Vue graphe dans Studio (5 nœuds + arêtes supervisor).
2. État après `patient_intake` (`current_question`, `question_count`).
3. État après `diagnostic_agent` (`diagnostic_summary`, `interim_care`).
4. Interrupt sur `physician_review`.
