# Glossary — BI Migration & Data Governance Framework

**Version :** 0.1.0\
**Date :** 26/11/2026\
**Statut :** Draft\
**Responsabilité :** Solution Architecture & Technical Leadership

## 1. Objectif du document

Ce document centralise les acronymes, concepts métier et termes techniques utilisés dans le framework.

Il constitue un référentiel terminologique commun permettant de :

- Faciliter la compréhension des documents projet.
- Harmoniser le vocabulaire entre les équipes métier et techniques.
- Éviter les ambiguïtés dans la définition des exigences.
- Garantir la cohérence de la documentation générative.
- Faciliter l'intégration de nouveaux collaborateurs.

## 2. Gestion des exigences et architecture

| Acronyme | Signification | Définition |
|---|---|---|
| BR | Business Requirement | Exigence exprimant un besoin métier. |
| FR | Functional Requirement | Exigence décrivant une fonctionnalité attendue du système. |
| NFR | Non-Functional Requirement | Exigence portant sur la sécurité, la performance, la disponibilité ou une autre caractéristique non fonctionnelle. |
| AC | Acceptance Criterion | Condition vérifiable permettant de déterminer si une exigence est satisfaite. |
| TC | Test Case | Cas de test permettant de vérifier une fonctionnalité ou une exigence. |
| ADR | Architecture Decision Record | Document retraçant une décision d'architecture, sa justification et ses conséquences. |
| RTM | Requirements Traceability Matrix | Matrice reliant les exigences, leur implémentation, les tests et les preuves de validation. |
| MVP | Minimum Viable Product | Première version fonctionnelle couvrant un périmètre minimal de besoins. |
| POC | Proof of Concept | Démonstrateur permettant de vérifier la faisabilité d'une solution. |

## 3. Business Intelligence et Data Governance

| Terme | Définition |
|---|---|
| BI | Business Intelligence — Informatique décisionnelle. |
| KPI | Key Performance Indicator — Indicateur clé de performance. |
| Data Governance | Ensemble des politiques, responsabilités et processus encadrant la gestion des données. |
| Data Quality | Ensemble des méthodes permettant de contrôler la qualité des données. |
| Data Lineage | Traçabilité de l'origine, des transformations et de la destination des données. |
| Data Catalog | Référentiel centralisé des métadonnées. |
| Data Owner | Responsable métier d'un périmètre de données. |
| Data Steward | Acteur chargé de maintenir la qualité et la cohérence des données. |
| Quality Gate | Point de contrôle conditionnant la poursuite d'un traitement ou une publication. |

## 4. Intelligence artificielle et FinOps

| Terme | Définition |
|---|---|
| LLM | Large Language Model — Grand modèle de langage. |
| Token | Unité de traitement utilisée par un modèle de langage. |
| MCP | Model Context Protocol — Protocole de connexion des applications IA à des outils et sources de données. |
| RAG | Retrieval-Augmented Generation — Génération augmentée par la recherche d'informations. |
| Model Routing | Sélection dynamique d'un modèle selon les besoins du traitement. |
| AI FinOps | Pratiques de mesure, de pilotage et d'optimisation des coûts liés à l'IA. |
| Human in the Loop | Intervention humaine dans un processus automatisé de décision ou de validation. |
| Test Harness | Dispositif automatisé permettant d'exécuter, comparer et évaluer des tests reproductibles. |
| Baseline | Référence initiale utilisée pour mesurer les performances et les améliorations. |

## 5. Observabilité et exploitation

| Terme | Définition |
|---|---|
| SLA | Service Level Agreement — Engagement de niveau de service. |
| SLO | Service Level Objective — Objectif mesurable de niveau de service. |
| SLI | Service Level Indicator — Indicateur mesurant le niveau de service. |
| MTTR | Mean Time to Restore — Temps moyen de rétablissement du service, selon la convention retenue dans le projet. |
| MTBF | Mean Time Between Failures — Temps moyen entre deux défaillances. |
| RCA | Root Cause Analysis — Analyse des causes racines. |
| Observability | Capacité à comprendre l'état interne d'un système à partir de ses signaux, notamment les logs, métriques et traces. |
| Idempotence | Propriété permettant de rejouer un traitement sans produire d'effets supplémentaires indésirables. |
| Retry | Nouvelle tentative d'exécution après un échec. |
| Rollback | Retour contrôlé vers un état ou une version antérieure. |

## 6. Industrialisation et déploiement

| Terme | Définition |
|---|---|
| CI | Continuous Integration — Intégration continue. |
| CD | Continuous Delivery ou Continuous Deployment — Livraison ou déploiement continu. |
| DataOps | Pratiques d'industrialisation, de qualité et d'exploitation des traitements de données. |
| DevSecOps | Intégration de la sécurité dans le cycle de développement et d'exploitation. |
| DEV | Environnement de développement. |
| UAT | User Acceptance Testing — Environnement ou phase de recette utilisateur. |
| PROD | Environnement de production. |
| Documentation as Code | Gestion de la documentation selon les pratiques de versionnement, de validation et de publication du code. |

## 7. Performance, résilience et sécurité

Cette section définit les concepts utilisés dans les
exigences non fonctionnelles (NFR) du framework,
notamment pour la mesure des performances, la continuité
de service, la sécurité et l'observabilité.

| Acronyme ou terme | Signification |
|---|---|
| RTO | Recovery Time Objective — Durée maximale cible de rétablissement du service. |
| RPO | Recovery Point Objective — Perte maximale de données acceptable, exprimée en durée. |
| P50 | 50e percentile — Médiane des mesures observées. |
| P95 | 95e percentile des mesures observées. |
| P99 | 99e percentile des mesures observées. |
| Circuit Breaker | Mécanisme interrompant temporairement les appels vers un service défaillant. |
| Backoff exponentiel | Augmentation progressive du délai entre deux tentatives. |
| Checkpoint | Point de sauvegarde permettant une reprise contrôlée. |
| Correlation ID | Identifiant permettant de relier les événements d'un même traitement. |
| Cache Hit | Réutilisation réussie d'un résultat mis en cache. |
| Prompt Injection | Tentative de détournement des instructions d'un système IA. |
| OpenTelemetry | Standard ouvert d'instrumentation des logs, métriques et traces. |

## 8. Architecture Solution

Cette section définit les concepts utilisés dans
la conception et la documentation de l'architecture
du framework.

| Terme | Définition |
|---|---|
| C4 Model | Modèle de représentation d'une architecture selon quatre niveaux : Context, Container, Component et Code. |
| Separation of Concerns | Séparation des responsabilités entre composants logiciels. |
| Loose Coupling | Faible couplage entre composants afin de limiter leurs dépendances. |
| API First | Approche privilégiant la conception d'interfaces API documentées. |
| Provider Agnostic | Architecture limitant la dépendance à un fournisseur particulier. |
| LLM Gateway | Couche d'accès contrôlé aux fournisseurs de modèles IA. |
| Trust Zone | Zone regroupant des composants soumis à des règles de confiance et de sécurité communes. |
| Smoke Test | Test rapide vérifiant les fonctions essentielles après un déploiement. |
| Technical Spike | Expérimentation limitée destinée à lever une incertitude technique. |
| Fail Safe | Principe consistant à privilégier un état sûr en cas de défaillance. |
| Control Tower | Interface centralisée de pilotage et de supervision. |
| Telemetry | Collecte des signaux permettant d'observer le comportement d'un système. |
| Runtime | Environnement dans lequel un composant logiciel est exécuté. |
| Mock | Substitut contrôlé d'une dépendance utilisé pendant les tests. |
| Fixture | Données ou ressources préparées pour l'exécution de tests reproductibles. |
| Artifact | Élément produit par un traitement, une compilation, un test ou un déploiement. |

## 9. Maintenance du glossaire

Le glossaire constitue le référentiel terminologique
officiel du BI Migration & Data Governance Framework.

Tout nouveau concept métier, acronyme ou terme technique
introduit dans le framework doit être documenté dans
ce référentiel.

### 9.1. Gestion des évolutions

- Ajouter les nouveaux termes dans la section appropriée.
- Vérifier l'absence de doublons et d'ambiguïtés.
- Harmoniser les définitions avec la documentation existante.
- Versionner les modifications dans Git.
- Soumettre les modifications à validation.

### 9.2. Intégration à la documentation générative

Le moteur de documentation générative devra utiliser
ce glossaire comme source terminologique de référence
afin de garantir la cohérence des documents produits.

Les définitions pertinentes seront sélectionnées
dynamiquement selon le contexte de génération.

Cette approche permettra de :

- Garantir la cohérence terminologique.
- Limiter les ambiguïtés et les hallucinations.
- Réduire le volume de contexte transmis aux LLM.
- Optimiser la consommation de tokens.
- Maîtriser les coûts de génération documentaire.

### 9.3. Responsabilités

Le Tech Lead BI & Data est responsable de la cohérence technique du glossaire.\
Les référents métier et Data Stewards contribuent à la validation des définitions métier.\
Toute modification doit rester traçable et consultable dans l'historique Git.
