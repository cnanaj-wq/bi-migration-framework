# Solution Architecture — BI Migration & Data Governance Framework

**Version :** 0.1.0\
**Date :** 26/11/2026\
**Statut :** Draft\
**Responsabilité :** Solution Architecture & Technical Leadership

## 1. Objectif du document

Ce document décrit l'architecture logique, applicative,
technique et opérationnelle du BI Migration & Data
Governance Framework.

Il formalise les choix d'architecture permettant de répondre
aux exigences métier (BR), fonctionnelles (FR) et
non fonctionnelles (NFR) du projet.

L'architecture doit permettre :

- L'industrialisation des migrations BI.
- La gouvernance du patrimoine décisionnel.
- Le contrôle de la qualité des données.
- L'intégration maîtrisée de l'intelligence artificielle.
- L'orchestration des traitements de bout en bout.
- L'observabilité et la supervision opérationnelle.
- La maîtrise des coûts de consommation IA.
- La génération et la maintenance de la documentation.
- La standardisation des développements et déploiements.

## 2. Documents de référence

| Document | Responsabilité |
|---|---|
| 01_business_requirements.md | Exigences métier |
| 02_functional_requirements.md | Exigences fonctionnelles |
| 03_non_functional_requirements.md | Exigences non fonctionnelles |
| 05_data_governance.md | Politique de gouvernance |
| 06_data_quality.md | Stratégie de qualité des données |
| 07_observability.md | Stratégie d'observabilité |
| 08_ai_finops.md | Stratégie de maîtrise des coûts IA |
| 09_test_strategy.md | Stratégie de tests |
| 10_generative_documentation.md | Documentation générative |
| 12_glossary.md | Référentiel terminologique |
| 13_requirements_traceability.md | Matrice de traçabilité |
| 14_acceptance_criteria.md | Critères d'acceptation |

## 3. Principes d'architecture

| Principe | Application dans le framework |
|---|---|
| Business First | Partir des besoins métier et des utilisateurs. |
| Separation of Concerns | Séparer les responsabilités des composants. |
| API First | Privilégier les interfaces documentées. |
| Loose Coupling | Limiter les dépendances entre composants. |
| Security by Design | Intégrer la sécurité dès la conception. |
| Observability by Design | Instrumenter chaque composant. |
| Data Quality by Design | Contrôler les données avant publication. |
| FinOps by Design | Mesurer et maîtriser les coûts dès le premier appel IA. |
| Human in the Loop | Soumettre les décisions sensibles à validation humaine. |
| Documentation as Code | Versionner et contrôler la documentation. |
| Configuration as Code | Externaliser et versionner les paramètres non sensibles. |
| Provider Agnostic | Limiter la dépendance à un fournisseur LLM. |
| Fail Safe | Empêcher une publication non conforme en cas d'échec critique. |
| Testability by Design | Concevoir des composants testables indépendamment. |

## 4. Modélisation C4

L'architecture sera documentée selon le modèle C4.

| Niveau | Description |
|---|---|
| C1 — Context | Interactions entre utilisateurs, framework et systèmes externes. |
| C2 — Container | Applications, services, bases de données et environnements d'exécution. |
| C3 — Component | Composants logiciels et responsabilités internes. |
| C4 — Code | Organisation détaillée du code lorsque nécessaire. |

Les diagrammes seront versionnés dans architecture/diagrams/.

Le niveau Code sera utilisé uniquement lorsqu'il apporte
une valeur supplémentaire à la compréhension du système.

## 5. C1 — System Context

Le framework constitue une couche d'industrialisation
et de gouvernance entre les utilisateurs, les plateformes
BI, les systèmes sources et les services IA.

### Diagramme de référence

[C1 — System Context Diagram](../architecture/diagrams/c1_system_context.md)

### 5.1. Utilisateurs et parties prenantes

| Acteur | Interaction avec le framework |
|---|---|
| Centre de compétences BI | Pilotage du patrimoine décisionnel |
| Tech Lead BI & Data | Standards, architecture et qualité |
| Architecte Solution | Gouvernance des choix techniques |
| Développeur BI | Migration et développement |
| Data Engineer | Intégration et transformation |
| Data Steward | Contrôle de qualité et gouvernance |
| Équipe exploitation | Supervision et gestion des incidents |
| Direction financière | Consultation et validation des KPI |
| Responsable FinOps | Pilotage des coûts IA |
| RSSI | Contrôle de sécurité et conformité |

### 5.2. Systèmes externes

| Système | Responsabilité |
|---|---|
| Qlik Cloud | Plateforme décisionnelle cible |
| Spotfire | Plateforme décisionnelle source |
| Mistral AI | Services d'intelligence artificielle |
| Mistral Studio | Orchestration des workflows |
| Gemini | Fournisseur LLM alternatif |
| GitHub | Versionnement et CI/CD |
| Sources métier | Données de référence et données opérationnelles |

Les interactions avec les systèmes externes doivent
respecter leurs contrats d'interface, leurs habilitations,
leurs quotas et leurs limites techniques.

### 5.3. Diagramme de contexte

Le diagramme présente les interactions entre les
parties prenantes, le framework et les systèmes externes.

![C1 — System Context](../architecture/diagrams/assets/c1_system_context.svg)

[Consulter le document de référence](../architecture/diagrams/c1_system_context.md)


## 6. Architecture logique

L'architecture logique est organisée en couches.

### 6.1. Integration Layer

![D0 — Solution Overview](../architecture/diagrams/d0_solution_overview.drawio.svg)

Responsabilités :

- Authentification auprès des systèmes externes.
- Gestion des connexions API.
- Extraction des métadonnées.
- Gestion de la pagination.
- Contrôle des quotas.
- Gestion des erreurs techniques.
- Normalisation des réponses.

Connecteurs prévus :

- Qlik Cloud REST API.
- Qlik Engine API.
- Spotfire.
- Mistral AI.
- Gemini.

Les connecteurs ne doivent pas porter les règles métier.

### 6.2. Orchestration Layer

Mistral AI Studio constitue l'orchestrateur principal
envisagé pour le démonstrateur.

Responsabilités :

- Déploiement des workflows.
- Exécution manuelle.
- Planification des traitements.
- Déclenchement événementiel.
- Gestion des dépendances.
- Gestion des retries et timeouts.
- Suivi des statuts.
- Reprise après incident.
- Traçabilité des exécutions.

Les capacités exactes de déploiement, de reprise,
de gestion des secrets et d'accès aux services externes
devront être validées lors du LAB 01.

### 6.3. Business Services Layer

| Service | Responsabilité |
|---|---|
| Migration Engine | Analyse et migration du patrimoine BI |
| Governance Engine | Contrôle de conformité du patrimoine |
| Data Quality Engine | Exécution des règles de qualité |
| Monitoring Engine | Collecte et analyse des métriques BI |
| AI Agent Engine | Assistance et interaction avec les données |
| Documentation Engine | Génération documentaire |
| Test Harness | Tests, benchmarks et évaluations |
| Quality Gate Engine | Décisions de validation ou blocage |
| FinOps Engine | Mesure et optimisation des coûts IA |

Chaque service doit pouvoir être testé indépendamment
de l'orchestrateur et des autres services.

### 6.4. LLM Gateway

Le LLM Gateway constitue le point d'accès contrôlé
aux fournisseurs d'intelligence artificielle.

Responsabilités :

- Sélection du fournisseur et du modèle.
- Gestion des prompts versionnés.
- Contrôle du contexte transmis.
- Validation des formats de réponse.
- Protection des données sensibles.
- Collecte des métriques de consommation.
- Contrôle des budgets.
- Gestion du cache.
- Gestion des erreurs et retries.
- Limitation des boucles agentiques.

Aucun service métier ne doit contourner les contrôles
de consommation, de sécurité et de traçabilité.

Les mécanismes natifs d'appel LLM de l'orchestrateur
devront être soumis à des contrôles équivalents.

### 6.5. Persistence Layer

Cette couche assure la conservation des informations
nécessaires à l'exploitation et à la traçabilité.

PostgreSQL constitue le référentiel de persistance envisagé.

Informations à historiser :

- Inventaires Qlik Cloud.
- Métadonnées des applications.
- Historiques de rechargement.
- Exécutions des workflows.
- Résultats des contrôles.
- Anomalies de données.
- Incidents techniques.
- Appels LLM.
- Consommation de tokens.
- Coûts estimés.
- Validations humaines.
- Références des artefacts documentaires.

Les documents et artefacts volumineux pourront être
conservés dans un stockage dédié, selon les besoins.

### 6.6. Presentation Layer

| Composant | Responsabilité |
|---|---|
| Qlik Cloud Control Tower | Pilotage du patrimoine BI et Data Governance |
| Grafana | Supervision technique et opérationnelle |
| MkDocs | Portail de documentation |
| Mistral Studio | Consultation des workflows et exécutions |

Les interfaces de supervision doivent distinguer
les données réelles, estimées, simulées et indisponibles.

## 7. C2 — Container Architecture

Les conteneurs au sens du modèle C4 représentent des
unités applicatives exécutables ou des systèmes de stockage.

Ils ne correspondent pas nécessairement à des conteneurs Docker.

| ID | Container | Technologie | Responsabilité |
|---|---|---|---|
| CT-001 | Orchestrator | Mistral Studio | Exécution des workflows |
| CT-002 | Framework Runtime | Python | Exécution des services métier |
| CT-003 | Monitoring Repository | PostgreSQL | Persistance des données de pilotage |
| CT-004 | BI Control Tower | Qlik Cloud | Reporting décisionnel |
| CT-005 | Operational Monitoring | Grafana | Supervision opérationnelle |
| CT-006 | Documentation Portal | MkDocs | Documentation versionnée |
| CT-007 | CI/CD Platform | GitHub Actions | Tests et déploiements |
| CT-008 | Telemetry Backend | À définir | Collecte et stockage de télémétrie |

Le lieu d'exécution du Framework Runtime devra être
confirmé après validation des capacités du SDK
Mistral Workflows et de son environnement d'exécution.

Le déploiement physique sera défini après validation
des contraintes réseau, d'authentification et de sécurité.

### 7.1. Diagramme Container

### 7.1. Diagramme Container

![C2 — Container Architecture](../architecture/diagrams/c2_container_architecture.drawio.svg)

[Consulter le document de référence](../architecture/diagrams/c2_container_architecture.md)

## 8. C3 — Component Architecture

Les composants Python seront organisés par responsabilité.

| Composant | Package envisagé |
|---|---|
| Connecteurs externes | connectors |
| Migration | migration |
| Monitoring | monitoring |
| Gouvernance | governance |
| Qualité des données | data_quality |
| Validation | quality_gate |
| Observabilité | observability |
| Agents IA | ai_agents |
| Accès LLM | llm_gateway |
| FinOps IA | finops |
| Documentation | documentation |
| Persistance | persistence |
| Orchestration | workflows |
| Gestion de configuration | configuration |
| Sécurité | security |

Les composants métier ne doivent pas dépendre directement
des interfaces de visualisation ou de l'infrastructure.

Les interfaces techniques doivent permettre l'utilisation
de mocks et de fixtures pour les tests automatisés.

## 9. Architecture des workflows

Chaque workflow doit disposer de :

- Un identifiant unique.
- Une version.
- Un déclencheur identifié.
- Des paramètres d'entrée validés.
- Des étapes documentées.
- Une politique de gestion des erreurs.
- Une politique de reprise.
- Des métriques d'exécution.
- Un budget IA lorsque nécessaire.
- Des critères d'acceptation.
- Un statut final.
- Une preuve de validation.

### 9.1. Catalogue initial des workflows

| ID | Workflow | Déclenchement envisagé |
|---|---|---|
| WF-001 | Inventaire du patrimoine Qlik Cloud | Manuel / Schedule |
| WF-002 | Monitoring des rechargements | Schedule |
| WF-003 | Contrôle de conformité | Schedule |
| WF-004 | Contrôles Data Quality | Événement / Schedule |
| WF-005 | Réconciliation des KPI | Événement |
| WF-006 | Migration Spotfire vers Qlik Sense | Manuel / Webhook |
| WF-007 | Diagnostic des incidents | Événement |
| WF-008 | Documentation générative | Modification / Schedule |
| WF-009 | AI FinOps | Schedule |
| WF-010 | Prompt-to-dashboard | Demande utilisateur |
| WF-011 | Benchmark des modèles IA | Manuel / Schedule |
| WF-012 | Audit des habilitations | Schedule |

Les déclencheurs seront validés selon les capacités
réelles de Mistral Studio et des systèmes sources.

### 9.2. États d'exécution internes

| Statut | Signification |
|---|---|
| PENDING | Traitement enregistré |
| RUNNING | Traitement en cours |
| RETRYING | Nouvelle tentative |
| SUCCESS | Traitement terminé avec succès |
| WARNING | Traitement terminé avec réserves |
| FAILED | Échec technique |
| BLOCKED | Traitement bloqué par une règle |
| WAITING_APPROVAL | En attente de validation humaine |
| CANCELLED | Traitement annulé |
| SKIPPED | Traitement volontairement ignoré |

Ces statuts constituent un référentiel interne normalisé.

Ils seront associés aux statuts effectivement disponibles
dans les plateformes externes.

## 10. Quality Gate Architecture

Le moteur Quality Gate centralise les décisions de
validation avant publication.

Les contrôles peuvent porter sur :

- La complétude des données.
- La volumétrie.
- Les doublons.
- Les valeurs nulles.
- L'intégrité référentielle.
- La fraîcheur des données.
- La réconciliation des KPI.
- La conformité des objets BI.
- La validité des réponses IA.
- La conformité documentaire.
- Le respect des budgets.
- Les résultats des tests automatisés.

### 10.1. Décisions

| Décision | Comportement |
|---|---|
| PASS | Poursuite vers l'étape suivante |
| WARNING | Poursuite conditionnelle avec traçabilité |
| FAIL | Blocage de la publication |
| REVIEW | Validation humaine obligatoire |

### 10.2. Principes

Les règles doivent être versionnées et reproductibles.

Les seuils doivent être configurables.

Un contrôle bloquant non exécuté ou dont le résultat
est indisponible ne doit pas être considéré comme réussi.

Une réponse LLM ne constitue pas à elle seule
une preuve de conformité.

Les décisions critiques doivent reposer sur des contrôles
indépendants ou une validation humaine.

## 11. Observability Architecture

L'observabilité repose sur trois catégories de signaux.

| Signal | Responsabilité |
|---|---|
| Logs | Description des événements |
| Metrics | Mesure quantitative du comportement |
| Traces | Corrélation des opérations de bout en bout |

Chaque workflow sera associé à un identifiant
de corrélation unique.

Les informations suivantes seront collectées :

- Workflow ID.
- Execution ID.
- Correlation ID.
- Component ID.
- Environment.
- Start Timestamp.
- End Timestamp.
- Duration.
- Execution Status.
- Error Code.
- Retry Count.
- Input Records.
- Output Records.
- Rule Version.
- Model ID.
- Prompt Version.
- Input Tokens.
- Output Tokens.
- Estimated Cost.

Les champs non applicables ou indisponibles seront
identifiés explicitement.

OpenTelemetry constitue le standard d'instrumentation cible.

Le stockage et la consultation des signaux nécessiteront
un backend de télémétrie compatible.

Grafana sera utilisé comme couche de visualisation,
et non comme système de stockage des signaux.

## 12. AI FinOps Architecture

Les appels IA seront instrumentés dès leur conception.

### 12.1. Mesure des coûts

Le moteur FinOps devra distinguer :

- Coût des tokens en entrée.
- Coût des tokens en sortie.
- Coût des tokens mis en cache, lorsque applicable.
- Coût des appels répétés.
- Coût des traitements échoués.
- Coût d'orchestration.
- Coût d'infrastructure.

Les tarifs seront versionnés par fournisseur,
modèle, devise et période de validité.

Les estimations devront être distinguées des coûts
réellement facturés.

### 12.2. Stratégies d'optimisation

- Model Routing.
- Réduction du contexte.
- Prompts structurés et versionnés.
- Cache avec invalidation contrôlée.
- Déduplication des demandes.
- Génération documentaire incrémentale.
- Limitation des retries.
- Limitation des tokens de sortie.
- Limitation des itérations agentiques.
- Remplacement des traitements IA inutiles par du code déterministe.

### 12.3. Contrôle budgétaire

Chaque workflow utilisant un LLM devra disposer
d'un budget configurable.

Une estimation préalable sera réalisée lorsque possible.

La consommation cumulée sera contrôlée avant chaque
nouvel appel.

Le framework devra limiter les appels concurrents
susceptibles de provoquer un dépassement budgétaire.

Tout dépassement constaté devra être tracé et signalé.

## 13. Generative Documentation Architecture

La documentation générative sera intégrée aux workflows
de migration, gouvernance, qualité et exploitation.

### 13.1. Sources documentaires

- Métadonnées Qlik.
- Modèles de données.
- Scripts et expressions.
- Référentiel des exigences.
- Glossaire projet.
- Règles de gestion.
- Résultats des contrôles.
- Rapports d'exécution.
- Logs autorisés.
- Décisions d'architecture.
- Historique Git.

### 13.2. Processus de génération

1. Extraire les sources autorisées.
2. Détecter les modifications.
3. Sélectionner le contexte pertinent.
4. Générer le document ou les sections impactées.
5. Contrôler le format et les références.
6. Vérifier les affirmations techniques.
7. Soumettre à validation humaine si nécessaire.
8. Versionner le document.
9. Publier vers le portail autorisé.

La documentation générée devra distinguer les informations
observées, les interprétations et les hypothèses.

Les informations confidentielles ne devront pas être
publiées sur un portail public.

## 14. Data Architecture

Les données collectées seront organisées selon
trois niveaux logiques.

| Niveau | Responsabilité |
|---|---|
| Bronze | Données collectées et métadonnées sources autorisées |
| Silver | Données normalisées, contrôlées et dédupliquées |
| Gold | Indicateurs agrégés destinés au pilotage |

Les niveaux représentent une organisation logique.

Leur implémentation physique sera adaptée au volume
et aux contraintes du démonstrateur.

Chaque donnée devra pouvoir être associée à :

- Sa source.
- Sa date de collecte.
- Son identifiant d'exécution.
- Son niveau de qualité.
- Sa version lorsque applicable.
- Sa politique de conservation.

## 15. Security Architecture

### 15.1. Zones de confiance

| Zone | Responsabilité |
|---|---|
| Z1 — External Systems | Plateformes Qlik, Spotfire et fournisseurs IA |
| Z2 — Execution Zone | Runtime Python et workflows |
| Z3 — Persistence Zone | Métadonnées et résultats de contrôle |
| Z4 — Presentation Zone | Dashboards et documentation |
| Z5 — Administration Zone | CI/CD, secrets et administration |

Les échanges entre zones devront être authentifiés,
autorisés et chiffrés.

### 15.2. Gestion des identités

- Principe du moindre privilège.
- Identités techniques dédiées lorsque disponibles.
- Séparation des identités par environnement.
- Rotation des secrets.
- Traçabilité des actions.
- Révocation des accès.

### 15.3. Protection des agents IA

Les agents ne disposent pas d'un accès illimité
aux plateformes BI.

Le framework doit contrôler :

- Les outils accessibles.
- Les opérations autorisées.
- Les paramètres transmis.
- Les droits effectifs de l'utilisateur.
- Les données envoyées aux fournisseurs IA.
- Les actions nécessitant une validation humaine.

Les accès en lecture seule seront privilégiés
pour les premiers workflows.

## 16. Architecture des environnements

| Environnement | Usage |
|---|---|
| DEV | Développement et tests locaux |
| UAT | Intégration, recette et validation |
| PROD | Exploitation cible |

Les environnements devront disposer de configurations
et de secrets distincts.

Dans le démonstrateur, la séparation pourra être
logique si les licences ou les ressources disponibles
ne permettent pas une isolation physique complète.

Les limitations de cette séparation seront documentées.

## 17. CI/CD Architecture

Le pipeline CI/CD doit intégrer les étapes suivantes :

1. Commit et Pull Request.
2. Analyse statique Ruff.
3. Tests unitaires Pytest.
4. Tests d'intégration.
5. Tests de non-régression.
6. Analyse des dépendances et secrets.
7. Construction des artefacts.
8. Déploiement UAT.
9. Smoke Tests.
10. Validation humaine.
11. Déploiement PROD.
12. Vérification post-déploiement.

Tout échec bloquant doit empêcher la promotion
vers l'environnement suivant.

La stratégie de rollback devra être testée et documentée.

## 18. Architecture Decision Records

Les décisions structurantes seront documentées dans
des Architecture Decision Records (ADR).

| ID | Décision proposée | Statut |
|---|---|---|
| ADR-001 | Python comme langage principal | À valider |
| ADR-002 | Mistral Studio comme orchestrateur principal | À expérimenter |
| ADR-003 | Architecture modulaire | À valider |
| ADR-004 | PostgreSQL comme référentiel de supervision | Proposé |
| ADR-005 | OpenTelemetry comme standard d'instrumentation | Proposé |
| ADR-006 | Grafana pour la supervision opérationnelle | Proposé |
| ADR-007 | Qlik Cloud comme Control Tower décisionnelle | Proposé |
| ADR-008 | LLM Gateway indépendant du fournisseur | Proposé |
| ADR-009 | MkDocs pour le portail documentaire | Proposé |
| ADR-010 | GitHub Actions pour la CI/CD | Proposé |
| ADR-011 | Docker pour la reproductibilité des environnements | Proposé |
| ADR-012 | Contrôles déterministes pour la validation critique | À valider |
| ADR-013 | Isolation logique ou physique des environnements | À étudier |

Chaque ADR doit documenter :

- Le contexte.
- Le problème à résoudre.
- Les options étudiées.
- La décision retenue.
- Les justifications.
- Les avantages.
- Les limitations.
- Les conséquences.
- Les conditions de révision.

## 19. Risques architecturaux

| ID | Risque | Mesure de maîtrise |
|---|---|---|
| RISK-001 | Dépendance excessive à un fournisseur IA | LLM Gateway et contrats d'interface |
| RISK-002 | Explosion des coûts IA | Budgets, cache et Model Routing |
| RISK-003 | Hallucinations des modèles | Contrôles indépendants et validation |
| RISK-004 | Restrictions des API Qlik | Tests de faisabilité et adaptateurs |
| RISK-005 | Fuite de données sensibles | Minimisation et contrôle des accès |
| RISK-006 | Surcomplexité architecturale | Développement incrémental |
| RISK-007 | Documentation obsolète | Détection des changements |
| RISK-008 | Défaillance de l'orchestrateur | Reprise et persistance des états |
| RISK-009 | Publication de données incorrectes | Quality Gate bloquante |
| RISK-010 | Dégradation des performances BI | Benchmarks et limitation des appels |
| RISK-011 | Instructions malveillantes dans les sources | Protection contre les Prompt Injections |
| RISK-012 | Télémétrie incomplète | Contrôles de couverture et alertes |
| RISK-013 | Indisponibilité de Qlik Forge | Protocole de benchmark indépendant |
| RISK-014 | Contraintes du runtime Mistral | Spike technique et solution alternative |

## 20. Stratégie d'évolution

L'architecture sera implémentée progressivement.

Chaque nouveau composant devra répondre à un besoin
identifié et disposer d'une justification architecturale.

Les composants non indispensables au MVP ne seront
pas déployés prématurément.

Les décisions seront réévaluées à partir des résultats
des tests, benchmarks et contraintes opérationnelles.

## 21. Critères de validation de l'architecture

L'architecture devra démontrer :

- Sa capacité à répondre aux exigences métier.
- La séparation des responsabilités.
- La testabilité des composants.
- La maîtrise des dépendances.
- La traçabilité des traitements.
- La sécurité des accès.
- La maîtrise des coûts IA.
- La capacité de reprise.
- L'extensibilité du framework.
- La maintenabilité de la documentation.

Aucune capacité architecturale ne sera déclarée
opérationnelle sans preuve de validation.
