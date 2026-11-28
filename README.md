
## Project Management as Code

Le pilotage du projet repose sur une approche automatisée
intégrant GitHub Issues, GitHub Projects et GitHub Actions.

Les objectifs sont les suivants :

- Versionnement du backlog au format YAML.
- Création et synchronisation automatique des tâches.
- Pilotage dynamique du Kanban et de la roadmap.
- Mise à jour automatique des indicateurs d'avancement.
- Traçabilité des exigences et des livrables.

### Architecture de l'automatisation

```mermaid
---
config:
  layout: elk
---
flowchart TD
    R("GitHub Repository")
    A("Backlog as Code - YAML") --> B("GitHub Actions")
    B --> C("GitHub Issues")

    R --> P("GitHub Project")
    C --> P
    C --> D("README - Progression<br/>automatique")

    P --> K("Kanban")
    P --> T("Table")
    P --> M("Roadmap")

    classDef automation fill:#163B65,color:#FFFFFF,stroke:#6489BB
    classDef output fill:#DCEFE5,color:#185C37,stroke:#29845A

    class A,B,C,R,P automation
    class D,K,T,M output

    linkStyle default stroke:#94A3B8,stroke-width:1.5px
```

[Documentation détaillée de l'automatisation](architecture/diagrams/d8_project_automation.md)

**Statut :** architecture cible — implémentation en cours.

### Dynamic README & Progress Generator

Le reporting automatisé s'appuie sur le backlog YAML,
GitHub Issues et GitHub Projects pour calculer les
indicateurs de progression du projet.

Une Data Quality Gate contrôle la cohérence des données
avant la publication des indicateurs.

![D9 — Dynamic README Architecture](architecture/diagrams/d9_dynamic_readme_architecture.drawio.svg)

**Statut :** architecture cible — implémentation en cours.

## Data Product Architecture

Le framework adopte une approche Data as a Product
afin de fournir des données fiables, documentées,
gouvernées et réutilisables par différents consommateurs.

Le premier Data Product, DP-001 — Project Delivery
& Governance Metrics, est destiné au pilotage
de l'avancement et de la qualité du projet.

![D10 — Data Product Architecture](architecture/diagrams/d10_data_product_architecture.drawio.svg)

### Documentation de référence

- [Data Product Strategy](docs/16_data_product_strategy.md)
- [ADR-015 — Data Product Architecture](architecture/adr/ADR-015-data-product-architecture.md)

**Statut :** architecture cible — implémentation en cours.

## Project Delivery Dashboard

<!-- BEGIN: GENERATED_PROJECT_PROGRESS -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dp001_dashboard_dark.svg">
  <img src="docs/assets/dp001_dashboard_light.svg" alt="Tableau de bord DP-001 : avancement 1,61 %, 1/62 tickets terminés, Quality Gate PASS, evidence coverage 100 %." width="920">
</picture>

<details>
<summary>Voir les données en tableau</summary>

| Indicateur | Valeur |
| --- | ---: |
| Avancement global | 1,61 % |
| Tickets rapprochés / attendus | 62 / 62 |
| Tickets terminés | 1 |
| Evidence coverage | 100 % (1/1) |

| Statut | Tickets |
| --- | ---: |
| Backlog | 0 |
| Todo | 59 |
| Ready | 0 |
| In Progress | 2 |
| Review | 0 |
| Blocked | 0 |
| Done | 1 |

| Phase | Terminés | Tickets |
| --- | ---: | ---: |
| LAB 00 | 1 | 6 |
| LAB 01 | 0 | 5 |
| LAB 02 | 0 | 4 |
| LAB 03 | 0 | 4 |
| LAB 04 | 0 | 6 |
| LAB 05 | 0 | 4 |
| LAB 06 | 0 | 5 |
| LAB 07 | 0 | 5 |
| LAB 08 | 0 | 4 |
| LAB 09 | 0 | 3 |
| LAB 10 | 0 | 5 |
| LAB 11 | 0 | 3 |
| LAB 12 | 0 | 5 |
| LAB 13 | 0 | 3 |

| Priorité | Tickets |
| --- | ---: |
| P0 | 14 |
| P1 | 48 |
| P2 | 0 |

</details>

Source: DP-001 · Snapshot: 2026-11-28T00:49:40.506245Z · Schema: 1.0.0
<!-- END: GENERATED_PROJECT_PROGRESS -->

## État d'avancement — BI Migration & Data Governance Framework

Le projet est organisé en plusieurs phases couvrant
le cadrage, l'architecture Solution, le développement,
l'industrialisation et la validation du framework.

## Architecture Solution

Le framework adopte le modèle C4 pour documenter
son architecture logique et technique.

- [C1 — System Context](architecture/diagrams/c1_system_context.md)
- [Dossier d'Architecture Solution](docs/04_solution_architecture.md)

### Phase 00 — Cadrage & Solution Architecture

- [x] Initialisation du projet Python et VS Code
- [x] Configuration Ruff, Pytest et pyproject.toml
- [x] Configuration Git et gestion des secrets locaux
- [x] Création de l'arborescence du framework
- [x] Business Requirements (BR)
- [x] Functional Requirements (FR)
- [x] Non-Functional Requirements (NFR)
- [x] Glossaire métier et technique
- [ ] Dossier d'Architecture Solution
- [ ] Diagrammes d'architecture C4
- [ ] Architecture Decision Records (ADR)
- [ ] Politique de Data Governance
- [ ] Stratégie Data Quality
- [ ] Stratégie d'observabilité
- [ ] Stratégie AI FinOps
- [ ] Stratégie de tests et Test Harness
- [ ] Stratégie de documentation générative
- [ ] Matrice de traçabilité des exigences (RTM)
- [ ] Critères d'acceptation
- [ ] Roadmap et validation du périmètre MVP

### Phase 01 — Integration & Connectivity

- [ ] Installation du SDK Mistral Workflows
- [ ] Configuration Mistral AI Studio
- [ ] Authentification Qlik Cloud
- [ ] Connecteur Qlik Cloud REST API
- [ ] Connecteur Qlik Engine API
- [ ] Connecteur Mistral AI
- [ ] LLM Gateway
- [ ] Validation des connexions et habilitations

### Phase 02 — Qlik Cloud Monitoring

- [ ] Inventaire des applications
- [ ] Inventaire des espaces et utilisateurs
- [ ] Historique des rechargements
- [ ] Statistiques d'utilisation
- [ ] Analyse des performances
- [ ] Surveillance des SLA
- [ ] Détection des anomalies
- [ ] Historisation des métriques

### Phase 03 — Workflow Orchestration

- [ ] Premier workflow Mistral Studio
- [ ] Executions
- [ ] Deployments
- [ ] Schedules
- [ ] Triggers
- [ ] Webhooks
- [ ] Gestion des dépendances
- [ ] Gestion des erreurs et retries
- [ ] Idempotence et reprise sur incident

### Phase 04 — Data Governance & Data Quality

- [ ] Data Catalog
- [ ] Data Lineage
- [ ] Data Ownership
- [ ] Audit des habilitations
- [ ] Contrôles de conformité
- [ ] Profilage des données
- [ ] Contrôles de qualité automatisés
- [ ] Réconciliation source / cible
- [ ] Quality Gate bloquante
- [ ] Validation humaine

### Phase 05 — Observability & Supervision

- [ ] Logs structurés
- [ ] Correlation ID
- [ ] Métriques d'exécution
- [ ] Traces distribuées
- [ ] Instrumentation OpenTelemetry
- [ ] Référentiel PostgreSQL
- [ ] Supervision Grafana
- [ ] Alerting
- [ ] Analyse des causes racines
- [ ] Suivi MTTR et MTBF

### Phase 06 — AI FinOps

- [ ] Mesure des Input Tokens
- [ ] Mesure des Output Tokens
- [ ] Référentiel tarifaire des modèles
- [ ] Calcul des coûts par appel LLM
- [ ] Calcul des coûts par workflow
- [ ] Calcul du coût par résultat valide
- [ ] Gestion des budgets
- [ ] Model Routing
- [ ] Context Engineering
- [ ] Prompt Engineering
- [ ] Stratégie de caching
- [ ] Benchmark avant / après optimisation

### Phase 07 — Test Harness & Benchmarking

- [ ] Datasets de référence
- [ ] Tests unitaires
- [ ] Tests d'intégration
- [ ] Tests de non-régression
- [ ] Tests de performance
- [ ] Évaluation des réponses LLM
- [ ] Benchmark Mistral vs Gemini
- [ ] Benchmark IA vs approche déterministe
- [ ] Mesure des gains de productivité
- [ ] Rapport comparatif

### Phase 08 — BI Migration Factory

- [ ] Inventaire Spotfire
- [ ] Extraction des métadonnées
- [ ] Analyse des scripts et expressions
- [ ] Conversion automatisée vers Qlik Sense
- [ ] Génération des objets Qlik
- [ ] Réconciliation des KPI
- [ ] Contrôles de non-régression
- [ ] Rapport de migration
- [ ] Benchmark de la migration automatisée

### Phase 09 — Generative AI & Agents

- [ ] Agent de diagnostic des incidents
- [ ] Agent de Data Governance
- [ ] Agent d'analyse Data Quality
- [ ] Agent d'optimisation des performances
- [ ] Interaction conversationnelle avec les données
- [ ] Prompt-to-dashboard
- [ ] Contrôle des actions des agents
- [ ] Human in the Loop

### Phase 10 — Generative Documentation

- [ ] Extraction des métadonnées documentaires
- [ ] Génération des fiches techniques Qlik
- [ ] Génération du dictionnaire de données
- [ ] Documentation des KPI
- [ ] Documentation des règles de gestion
- [ ] Génération des rapports d'incidents
- [ ] Génération des rapports de migration
- [ ] Détection de l'obsolescence documentaire
- [ ] Documentation générative incrémentale
- [ ] Documentation Quality Gate
- [ ] Portail documentaire MkDocs

### Phase 11 — Qlik Cloud Control Tower

- [ ] Dashboard Platform Monitoring
- [ ] Dashboard Data Governance
- [ ] Dashboard Data Quality
- [ ] Dashboard Workflow Monitoring
- [ ] Dashboard AI FinOps
- [ ] Dashboard Migration Performance
- [ ] Dashboard Documentation Coverage
- [ ] Dashboard Executive Summary

### Phase 12 — DataOps & DevSecOps

- [ ] Conteneurisation Docker
- [ ] Séparation DEV / UAT / PROD
- [ ] GitHub Actions
- [ ] Pipeline CI/CD
- [ ] Analyse de sécurité
- [ ] Déploiement automatisé
- [ ] Quality Gate de déploiement
- [ ] Stratégie de rollback
- [ ] Tests de reprise

### Phase 13 — Validation finale

- [ ] Recette technique
- [ ] Recette fonctionnelle
- [ ] Validation des exigences non fonctionnelles
- [ ] Matrice de traçabilité complète
- [ ] Mesure des gains de productivité
- [ ] Mesure des économies de tokens
- [ ] Rapport final de benchmarking
- [ ] Dossier d'Architecture Solution final
- [ ] Démonstration de bout en bout
- [ ] Publication de la release v1.0.0
