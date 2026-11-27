# D0 — Solution Overview

**Projet :** BI Migration & Data Governance Framework
**Version :** 0.1.0
**Statut :** Draft
**Responsabilité :** Solution Architecture & Technical Leadership

## 1. Objectif

Ce diagramme présente la vision globale de l'architecture
cible du framework, les responsabilités des composants,
leurs interactions et les principaux points de contrôle.

Il constitue un support de discussion et de validation
des choix d'architecture.

## 2. Diagramme d'architecture cible

![D0 — Solution Overview](d0_solution_overview.drawio.svg)

Schéma modifiable avec l'extension Draw.io de VS Code :
[d0_solution_overview.drawio.svg](d0_solution_overview.drawio.svg)

## 3. Légende

| Couleur | Responsabilité |
|---|---|
| Bleu | Intégration et orchestration |
| Violet | Intelligence artificielle et FinOps |
| Orange | Contrôles et validation humaine |
| Vert | Publication et restitution |
| Rouge | Incidents et anomalies |
| Gris foncé | Couches transverses : observabilité et sécurité |
| Flèche | Enchaînement des couches, des sources vers la restitution |

## 4. Points de discussion architecturale

| Sujet | Décision ou validation attendue |
|---|---|
| Orchestration | Capacités du runtime Mistral Workflows |
| Persistance | Choix et hébergement de PostgreSQL |
| Observabilité | Sélection du backend de télémétrie |
| AI FinOps | Budgets, cache et stratégie de sélection des modèles |
| Sécurité | Identités techniques et habilitations |
| Quality Gate | Règles bloquantes et conditions de publication |
| Documentation | Génération incrémentale et validation |
| Déploiement | Isolation DEV, UAT et PROD |

## 5. Documents associés

- [Solution Architecture](../../docs/04_solution_architecture.md)
- [C1 — System Context](c1_system_context.md)
- [Functional Requirements](../../docs/02_functional_requirements.md)
- [Non-Functional Requirements](../../docs/03_non_functional_requirements.md)

## 6. Statut de validation

Ce diagramme représente une architecture cible proposée.

Les composants, interfaces et capacités techniques devront être validés progressivement lors des différents labs avant toute mise en production.

### 6.1. Vue d'ensemble de l'architecture cible

Le diagramme suivant présente les principales briques
du framework, leurs responsabilités, leurs interactions
et les points de contrôle.

```mermaid
flowchart TD

    SRC["01 — SOURCES ET PLATEFORMES<br/>Spotfire | Qlik Cloud | Sources métier"]

    INT["02 — INTEGRATION LAYER<br/>Python | REST API | Engine API | SDK"]

    ORC["03 — MISTRAL STUDIO<br/>Workflow Orchestration<br/>Executions | Deployments | Schedules | Triggers | Webhooks"]

    SVC["04 — BUSINESS AND TECHNICAL SERVICES<br/>BI Migration | Data Governance | Data Quality<br/>Monitoring | AI Agents | Generative Documentation"]

    AI["05 — LLM GATEWAY & AI FINOPS<br/>Mistral AI | Gemini<br/>Tokens | Budgets | Cache | Model Routing"]

    QG["06 — TEST HARNESS & QUALITY GATE<br/>Contrôles déterministes | Non-régression | Validation humaine"]

    PASS["PASS<br/>Publication autorisée"]
    FAIL["FAIL<br/>Blocage et alerte"]

    DB[("07 — PERSISTENCE LAYER<br/>PostgreSQL<br/>Métadonnées | Audit | Historique | Coûts")]

    VIS["08 — PRESENTATION LAYER<br/>Qlik Control Tower | Grafana | MkDocs"]

    OBS["OBSERVABILITY & ALERTING<br/>OpenTelemetry | Logs | Metrics | Traces"]

    SEC["SECURITY & DEVSECOPS<br/>GitHub Actions | Docker | CI/CD | Secrets | Audit"]

    SRC --> INT
    INT --> ORC
    ORC --> SVC
    SVC --> QG
    SVC <-->|Si nécessaire| AI

    QG --> PASS
    QG --> FAIL

    PASS --> DB
    FAIL --> DB

    DB --> VIS

    ORC -.-> OBS
    AI -.-> OBS
    OBS -.-> VIS

    SEC -.-> ORC

    classDef source fill:#E3ECFA,color:#163B65,stroke:#6489BB
    classDef core fill:#163B65,color:#FFFFFF,stroke:#163B65
    classDef ai fill:#E8DFF5,color:#553580,stroke:#9478BF
    classDef quality fill:#FFF0D4,color:#805500,stroke:#CB9227
    classDef success fill:#DCEFE5,color:#185C37,stroke:#29845A
    classDef failure fill:#FBE5E5,color:#A12828,stroke:#CB5555
    classDef transverse fill:#334155,color:#FFFFFF,stroke:#64748B

    class SRC,INT source
    class ORC,SVC core
    class AI ai
    class QG,DB quality
    class PASS,VIS success
    class FAIL failure
    class OBS,SEC transverse

    linkStyle default stroke:#94A3B8,stroke-width:1.5px
```


[Consulter le document de référence](../architecture/diagrams/d0_solution_overview.md)
