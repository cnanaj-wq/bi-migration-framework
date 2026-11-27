# Business Requirements — BI Migration & Data Governance Framework

**Version :** 0.1.0\
**Date :** 26/11/2026\
**Statut :** Draft\
**Responsabilité :** Solution Architecture & Technical Leadership

## 1. Contexte métier

Un groupe industriel international souhaite moderniser, industrialiser et sécuriser son patrimoine décisionnel Qlik Cloud.

Le centre de compétences BI accompagne les différentes directions métier, notamment la direction financière dans la production et l'exploitation de données fiables.

L'intégration de l'IA générative doit permettre d'améliorer la productivité des équipes sans compromettre la qualité des données, la sécurité ou la maîtrise des coûts.

## 2. Problématiques métier

Les problématiques suivantes constituent les hypothèses de travail du démonstrateur :

- Migrations BI complexes et coûteuses.
- Manque de standardisation des développements.
- Visibilité insuffisante sur la santé du patrimoine décisionnel.
- Détection tardive des incidents et anomalies de données.
- Difficulté à garantir la fiabilité des KPI publiés.
- Documentation technique et fonctionnelle absente, incomplète voir obsolète.
- Absence de vision consolidée des coûts liés à l'IA générative.
- Difficulté à mesurer objectivement les gains de productivité.

## 3. Objectifs stratégiques

- Industrialiser les migrations BI.
- Améliorer la confiance dans les données.
- Renforcer la gouvernance du patrimoine décisionnel.
- Réduire les délais de détection et de résolution des incidents.
- Automatiser les contrôles de qualité et de non-régression.
- Intégrer l'IA générative dans les processus BI.
- Maîtriser les coûts de consommation des modèles IA.
- Maintenir une documentation vivante et versionnée.
- Standardiser les pratiques de développement et d'exploitation.

## 4. Parties prenantes

| Acteur | Responsabilité |
|---|---|
| DSI | Pilotage stratégique et maîtrise des risques |
| Centre de compétences BI | Gouvernance de la plateforme |
| Architecte Solution | Architecture et choix techniques |
| Tech Lead BI & Data | Standards et qualité des développements |
| Data Engineers | Industrialisation des flux |
| Data Stewards | Qualité et gouvernance des données |
| Équipe IA | Intégration et évaluation des modèles |
| Équipe exploitation | Supervision et gestion des incidents |
| Direction financière | Validation des KPI métier |
| RSSI | Sécurité et conformité |

## 5. Périmètre fonctionnel

BR-001 — Monitoring Qlik Cloud\
BR-002 — Data Governance\
BR-003 — Data Quality\
BR-004 — Quality Gate\
BR-005 — Migration BI industrialisée\
BR-006 — IA générative et agents\
BR-007 — Observabilité et supervision\
BR-008 — Orchestration de bout en bout\
BR-009 — Test Harness et benchmarking\
BR-010 — AI FinOps\
BR-011 — Documentation générative\
BR-012 — Prompt-to-dashboard\
BR-013 — CI/CD et standardisation\
BR-014 — Sécurité, audit et traçabilité\
BR-015 — Gestion des incidents et reprise\

## 6. Indicateurs de succès

| Indicateur | Cible initiale proposée |
|---|---|
| Couverture du monitoring des applications critiques | 100 % |
| Publication après échec d'un contrôle bloquant | 0 |
| Réconciliation des KPI financiers critiques | 100 % dans les tolérances métier |
| Traçabilité des exécutions | 100 % |
| Traçabilité des appels LLM | 100 % |
| Réduction du coût des traitements IA | 30 % par rapport à la baseline |
| Réduction du temps de migration | 50 % par rapport à la baseline manuelle |
| Documentation des applications critiques | 100 % |
| Réduction du MTTR | 30 % par rapport à la baseline |
| Exposition de secrets dans les logs | 0 |

Ces objectifs sont des cibles expérimentales et non des résultats mesurés.

## 7. Principes directeurs

- Business First
- Security by Design
- Data Quality by Design
- Observability by Design
- FinOps by Design
- Documentation as Code
- Human in the Loop
- API First
- Configuration as Code
- Continuous Improvement

## 8. Contraintes

- Respect des habilitations Qlik Cloud.
- Aucun secret stocké dans le code source.
- Aucun transfert de données sensibles vers les LLM sans autorisation.
- Validation déterministe des résultats générés par l'IA.
- Traçabilité des décisions automatisées.
- Validation humaine des publications critiques.
- Gestion des erreurs et reprise contrôlée.
- Maîtrise des quotas API et des budgets IA.

## 9. Critères d'acceptation

Le framework devra démontrer sa capacité à collecter, contrôler, analyser, documenter et superviser le patrimoine BI.

Chaque workflow devra disposer de contrôles automatisés, de métriques d'exécution, de mécanismes d'alerte et d'une stratégie de reprise.

Les gains de qualité, de productivité et de coûts devront être démontrés par des mesures reproductibles.

## Conventions de nommage des exigences

Chaque exigence dispose d'un identifiant unique afin
d'assurer sa traçabilité, de l'expression du besoin
jusqu'à sa validation.

| Préfixe | Signification | Traduction |
|---------|---------------|------------|
| BR | Business Requirement | Exigence métier |
| FR | Functional Requirement | Exigence fonctionnelle |
| NFR | Non-Functional Requirement | Exigence non fonctionnelle |
| TC | Test Case | Cas de test |
| ADR | Architecture Decision Record | Décision d'architecture |
| RTM | Requirements Traceability Matrix | Matrice de traçabilité des exigences |

Exemple concret dans notre framework :
- BR-003 : Garantir la qualité des données.
- FR-003-01 : Détecter automatiquement les doublons.
- NFR-001 : Exécuter le contrôle en moins de 60 secondes.
- TC-003-01 : Vérifier la détection des doublons sur un jeu de données de référence.
Cela permet de construire une RTM (Requirements Traceability Matrix), ou matrice de traçabilité des exigences.
