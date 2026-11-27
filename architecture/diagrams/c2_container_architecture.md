# C2 — Container Architecture

**Projet :** BI Migration & Data Governance Framework  
**Version :** 0.1.0  
**Statut :** Draft — architecture cible  
**Responsabilité :** Solution Architecture & Technical Leadership

## 1. Objectif

Présenter les unités applicatives, les responsabilités techniques, les zones de confiance et les interfaces du framework. Un container au sens du modèle C4 ne correspond pas nécessairement à un conteneur Docker.

## 2. Diagramme Container

![C2 — Container Architecture](c2_container_architecture.drawio.svg)

[Ouvrir le diagramme éditable Draw.io](c2_container_architecture.drawio.svg)

## 3. Zones architecturales

| Zone | Responsabilité | Composants |
|---|---|---|
| A — Services externes | Accès aux plateformes et modèles autorisés | Qlik Cloud, Spotfire / sources, Mistral Studio, Mistral AI, Gemini |
| B — Exécution | Orchestration des activités métier, contrôle des appels IA et gouvernance | Runtime Python, LLM Gateway intégré, AI FinOps, politique Sovereign AI & AI Governance |
| C — Persistance et télémétrie | Historisation et collecte des signaux | PostgreSQL, OpenTelemetry Collector, Prometheus, Loki, Tempo (proposés) |
| D — Restitution | Pilotage et publication contrôlée | Qlik Control Tower, Grafana, MkDocs / Git |

Le socle transverse couvre GitHub Actions, CI/CD, secrets, DevSecOps et audit. Les zones sont des regroupements logiques : leur isolation réseau et physique reste à définir.

## 4. Catalogue des unités applicatives

| ID | Unité | Technologie | Responsabilité |
|---|---|---|---|
| CT-001 | Orchestrator | Mistral Studio / Workflows | Déploiement et orchestration |
| CT-002 | Framework Runtime | Python | Connecteurs, migration, gouvernance, Data Quality, monitoring, Test Harness, Quality Gate et documentation |
| CT-003 | Monitoring Repository | PostgreSQL | Inventaires, contrôles, coûts et audit |
| CT-004 | BI Control Tower | Qlik Cloud | Pilotage métier et gouvernance |
| CT-005 | Operational Monitoring | Grafana | Supervision technique |
| CT-006 | Documentation Portal | MkDocs / Git | Documentation validée et versionnée |
| CT-007 | CI/CD Platform | GitHub Actions | Tests et déploiement |
| CT-008 | Telemetry Backend | Prometheus, Loki, Tempo (proposés) | Métriques, logs et traces |
| CT-009 | Telemetry Collector | OpenTelemetry | Collecte et export des signaux |
| CT-010 | LLM Gateway | Module Python intégré à CT-002 | Accès contrôlé aux modèles, routage, budgets et mesure des coûts |

Le LLM Gateway et la politique de gouvernance IA sont des composants logiques du runtime, non des services indépendants imposés.

## 5. Interfaces principales

| ID | Source / initiateur | Destination | Interface envisagée |
|---|---|---|---|
| IF-001 | Runtime Python | Qlik Cloud | REST API / HTTPS |
| IF-002 | Runtime Python | Qlik Engine | WebSocket sécurisé / JSON-RPC |
| IF-003 | Runtime Python | Spotfire / sources | Exports et métadonnées autorisés |
| IF-004 | Mistral Workflows | Runtime Python | Activities et mécanismes d'exécution à valider |
| IF-005 | LLM Gateway | Mistral AI | SDK / HTTPS ou endpoint autorisé |
| IF-006 | LLM Gateway | Gemini | SDK / HTTPS si autorisé |
| IF-007 | Runtime Python | PostgreSQL | SQL / TLS |
| IF-008 | Runtime instrumenté | OpenTelemetry Collector | OTLP |
| IF-009 | Collector | Backend de télémétrie | Export compatible |
| IF-010 | Qlik Control Tower | PostgreSQL | Connecteur ou flux d'intégration à valider |
| IF-011 | Grafana | Backend de télémétrie | Sources de données compatibles |
| IF-012 | Runtime / chaîne de publication | Git / MkDocs | Artefacts validés, revue et publication |
| IF-013 | GitHub Actions | Mistral Studio | CLI / API à valider |

Les flèches du diagramme illustrent les flux logiques et ne définissent pas à elles seules le sens d'établissement des connexions réseau.

## 6. Sécurité et souveraineté

- Classifier et minimiser les données avant tout appel LLM.
- Autoriser explicitement les modèles, endpoints et destinations selon la sensibilité des données.
- Appliquer le moindre privilège et externaliser les secrets.
- Tracer les appels, les coûts, les décisions et les validations humaines sans exposer de secrets.
- Bloquer les publications non conformes ; conserver les résultats de contrôle, y compris en cas d'échec.
- Vérifier les conditions d'hébergement, de traitement et de transfert des données. La nationalité du fournisseur ne garantit pas à elle seule la souveraineté.

## 7. Décisions et validations attendues

| Sujet | Position initiale | Validation attendue |
|---|---|---|
| Runtime | Monolithe modulaire Python | Hébergement et exécution des activités Mistral |
| LLM Gateway | Module intégré | Contrôles de sécurité, routage, budgets et métriques |
| Persistance | PostgreSQL | Connectivité, sauvegardes et accès |
| Télémétrie | OpenTelemetry + backends proposés | Export effectif des signaux et compatibilité |
| Qlik Control Tower | Application Qlik Cloud | Mode d'alimentation et habilitations |
| Documentation | MkDocs / Git | Validation humaine et publication autorisée |
| CI/CD | GitHub Actions | Déploiement, tests et rollback |
| Souveraineté | Politique de destinations autorisées | Conditions contractuelles et techniques des fournisseurs |

## 8. Documents associés

- [Solution Architecture](../../docs/04_solution_architecture.md)
- [D0 — Solution Overview](d0_solution_overview.md)
- [C1 — System Context](c1_system_context.md)
- [Non-Functional Requirements](../../docs/03_non_functional_requirements.md)

## 9. Statut de validation

Ce diagramme représente une architecture cible et non une infrastructure déployée. Les technologies, interfaces et modalités d'hébergement doivent être validées expérimentalement. Aucune capacité n'est déclarée opérationnelle sans preuve de validation.
