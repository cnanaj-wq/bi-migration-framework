# Functional Requirements — BI Migration & Data Governance Framework

**Version :** 0.1.0\
**Date :** 26/11/2026\
**Statut :** Draft\
**Responsabilité :** Solution Architecture & Technical Leadership

## 1. Objectif

Définir les fonctionnalités nécessaires à la mise en œuvre du framework d'industrialisation, de gouvernance et de supervision du patrimoine décisionnel.

## 2. Convention de priorisation

| Priorité | Signification |
|---|---|
| P0 | Indispensable au fonctionnement du socle |
| P1 | Fonctionnalité majeure du framework |
| P2 | Extension et optimisation avancée |

## 3. Exigences fonctionnelles

### 3.1 — Monitoring Qlik Cloud (BR-001)

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| FR-001-01 | Collecter l'inventaire des applications | P0 |
| FR-001-02 | Collecter les historiques de rechargement | P0 |
| FR-001-03 | Identifier les applications en échec | P0 |
| FR-001-04 | Mesurer les statistiques d'utilisation | P1 |
| FR-001-05 | Mesurer les performances applicatives | P1 |
| FR-001-06 | Détecter les dérives de performance | P2 |

### 3.2 — Data Governance (BR-002)

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| FR-002-01 | Cartographier les espaces et applications | P0 |
| FR-002-02 | Identifier les propriétaires des applications | P0 |
| FR-002-03 | Contrôler les conventions de nommage | P0 |
| FR-002-04 | Cartographier les rôles et habilitations | P1 |
| FR-002-05 | Construire le catalogue de données | P1 |
| FR-002-06 | Cartographier le Data Lineage | P1 |
| FR-002-07 | Identifier les applications orphelines | P1 |

### 3.3 — Data Quality (BR-003)

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| FR-003-01 | Détecter les doublons | P0 |
| FR-003-02 | Contrôler les valeurs nulles | P0 |
| FR-003-03 | Contrôler la volumétrie | P0 |
| FR-003-04 | Vérifier la fraîcheur des données | P0 |
| FR-003-05 | Contrôler l'intégrité référentielle | P1 |
| FR-003-06 | Réconcilier les KPI source et cible | P0 |
| FR-003-07 | Détecter les anomalies statistiques | P2 |

### 3.4 — Quality Gate (BR-004)

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| FR-004-01 | Exécuter des règles de qualité versionnées | P0 |
| FR-004-02 | Bloquer la publication en cas d'échec critique | P0 |
| FR-004-03 | Isoler les données non conformes | P1 |
| FR-004-04 | Générer un rapport de contrôle | P0 |
| FR-004-05 | Permettre une reprise contrôlée | P0 |
| FR-004-06 | Soumettre les exceptions à validation humaine | P1 |

### 3.5 — Migration BI industrialisée (BR-005)

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| FR-005-01 | Extraire les métadonnées Spotfire | P1 |
| FR-005-02 | Inventorier les expressions et dépendances | P1 |
| FR-005-03 | Convertir les expressions vers Qlik Sense | P1 |
| FR-005-04 | Générer les objets Qlik via API | P1 |
| FR-005-05 | Comparer les résultats source et cible | P1 |
| FR-005-06 | Mesurer le taux de migration automatisée | P1 |
| FR-005-07 | Identifier les conversions nécessitant une intervention humaine | P1 |

### 3.6 — IA générative et agents (BR-006)

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| FR-006-01 | Intégrer Mistral AI | P0 |
| FR-006-02 | Permettre l'intégration de Gemini | P1 |
| FR-006-03 | Interroger les données en langage naturel | P1 |
| FR-006-04 | Générer des recommandations techniques | P1 |
| FR-006-05 | Assister le diagnostic des incidents | P1 |
| FR-006-06 | Valider les réponses IA à partir de sources fiables | P0 |

### 3.7 — Observabilité et supervision (BR-007)

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| FR-007-01 | Collecter des logs structurés | P0 |
| FR-007-02 | Collecter les métriques d'exécution | P0 |
| FR-007-03 | Tracer les traitements de bout en bout | P0 |
| FR-007-04 | Superviser les SLA | P1 |
| FR-007-05 | Déclencher des alertes | P0 |
| FR-007-06 | Historiser les métriques | P0 |
| FR-007-07 | Alimenter la Qlik Cloud Control Tower | P1 |
| FR-007-08 | Alimenter Grafana | P1 |

### 3.8 — Orchestration (BR-008)

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| FR-008-01 | Déployer les workflows dans Mistral Studio | P0 |
| FR-008-02 | Déclencher une exécution manuelle | P0 |
| FR-008-03 | Planifier les exécutions | P1 |
| FR-008-04 | Déclencher les workflows par webhook | P1 |
| FR-008-05 | Gérer les dépendances entre traitements | P0 |
| FR-008-06 | Gérer les retries et timeouts | P0 |
| FR-008-07 | Garantir l'idempotence des traitements | P0 |
| FR-008-08 | Suivre les statuts des exécutions | P0 |

### 3.9 — Test Harness et benchmarking (BR-009)

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| FR-009-01 | Maintenir des datasets de référence | P0 |
| FR-009-02 | Exécuter les tests de non-régression | P0 |
| FR-009-03 | Comparer plusieurs modèles LLM | P1 |
| FR-009-04 | Mesurer l'exactitude des résultats | P0 |
| FR-009-05 | Mesurer la latence et les coûts | P0 |
| FR-009-06 | Générer des rapports de benchmarking | P1 |

### 3.10 — AI FinOps (BR-010)

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| FR-010-01 | Mesurer les tokens en entrée | P0 |
| FR-010-02 | Mesurer les tokens en sortie | P0 |
| FR-010-03 | Calculer le coût estimé de chaque appel LLM | P0 |
| FR-010-04 | Consolider les coûts par workflow | P0 |
| FR-010-05 | Définir des budgets de consommation | P1 |
| FR-010-06 | Bloquer les appels dépassant le budget autorisé | P1 |
| FR-010-07 | Implémenter le Model Routing | P2 |
| FR-010-08 | Mettre en cache les résultats réutilisables | P1 |
| FR-010-09 | Mesurer les économies par rapport à une baseline | P1 |
| FR-010-10 | Mesurer le coût par résultat valide | P1 |

### 3.11 — Documentation générative (BR-011)

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| FR-011-01 | Générer les fiches techniques des applications | P0 |
| FR-011-02 | Générer le dictionnaire de données | P1 |
| FR-011-03 | Documenter les KPI et règles métier | P1 |
| FR-011-04 | Générer les rapports d'incidents | P1 |
| FR-011-05 | Générer les rapports de migration | P1 |
| FR-011-06 | Détecter les changements documentaires | P1 |
| FR-011-07 | Mettre à jour uniquement les sections impactées | P1 |
| FR-011-08 | Vérifier l'exactitude et la complétude documentaire | P0 |
| FR-011-09 | Versionner la documentation dans Git | P0 |
| FR-011-10 | Publier la documentation validée dans un portail MkDocs | P1 |

### 3.12 — Prompt-to-dashboard (BR-012)

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| FR-012-01 | Interpréter une demande utilisateur | P1 |
| FR-012-02 | Identifier les dimensions et mesures disponibles | P1 |
| FR-012-03 | Générer une spécification de dashboard | P1 |
| FR-012-04 | Créer les objets Qlik via API | P1 |
| FR-012-05 | Vérifier les résultats générés | P1 |
| FR-012-06 | Soumettre le dashboard à validation humaine | P1 |

### 3.13 — CI/CD et standardisation (BR-013)

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| FR-013-01 | Versionner les composants dans Git | P0 |
| FR-013-02 | Exécuter automatiquement Ruff et Pytest | P0 |
| FR-013-03 | Contrôler la qualité avant fusion | P0 |
| FR-013-04 | Séparer les environnements DEV, UAT et PROD | P1 |
| FR-013-05 | Automatiser les déploiements | P1 |
| FR-013-06 | Permettre le rollback | P1 |
| FR-013-07 | Versionner les prompts et configurations IA | P0 |

### 3.14 — Sécurité, audit et traçabilité (BR-014)

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| FR-014-01 | Externaliser les secrets | P0 |
| FR-014-02 | Appliquer le principe du moindre privilège | P0 |
| FR-014-03 | Auditer les actions automatisées | P0 |
| FR-014-04 | Protéger les données sensibles transmises aux LLM | P0 |
| FR-014-05 | Contrôler les actions autorisées aux agents IA | P0 |
| FR-014-06 | Tracer les validations humaines | P1 |

### 3.15 — Gestion des incidents et reprise (BR-015)

| ID | Exigence fonctionnelle | Priorité |
|---|---|---|
| FR-015-01 | Détecter les incidents techniques | P0 |
| FR-015-02 | Classifier les incidents par criticité | P0 |
| FR-015-03 | Notifier les responsables | P0 |
| FR-015-04 | Identifier les causes racines probables | P1 |
| FR-015-05 | Proposer des actions correctives | P1 |
| FR-015-06 | Permettre la relance contrôlée | P0 |
| FR-015-07 | Mesurer le MTTR et le MTBF | P1 |

## 4. Traçabilité

Chaque exigence fonctionnelle doit être associée à :

- Une exigence métier parente.
- Un composant technique responsable.
- Un ou plusieurs critères d'acceptation.
- Un ou plusieurs cas de test.
- Une preuve de validation.
- Un statut d'implémentation.

La traçabilité est centralisée dans `13_requirements_traceability.md`.

## 5. Gestion des changements

Toute modification d'une exigence doit être versionnée, documentée et soumise à une analyse d'impact.

La modification d'une exigence peut entraîner la mise à jour des composants techniques, des tests, de la documentation et des critères d'acceptation associés.

## 6. Limites et dépendances

Les fonctionnalités dépendantes de Qlik Cloud et de Mistral Studio devront être validées selon les API disponibles, les licences, les quotas et les habilitations.

Les fonctionnalités non accessibles dans l'environnement du lab seront identifiées comme non validées et ne seront pas présentées comme opérationnelles.
