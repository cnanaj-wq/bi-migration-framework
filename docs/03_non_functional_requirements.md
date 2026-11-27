# Non-Functional Requirements — BI Migration & Data Governance Framework

**Version :** 0.1.0\
**Date :** 26/11/2026\
**Statut :** Draft\
**Responsabilité :** Solution Architecture & Technical Leadership

## 1. Objectif

Ce document définit les exigences non fonctionnelles du framework.

Il constitue le référentiel des caractéristiques attendues en matière de performance, de sécurité, de disponibilité, de résilience, de scalabilité, d'observabilité, de maintenabilité et de maîtrise des coûts.

Chaque exigence dispose d'un identifiant unique NFR (Non-Functional Requirement), d'une priorité et d'un critère mesurable de validation.

Les seuils présentés constituent des objectifs initiaux à valider expérimentalement.

## 2. Performance

| ID | Exigence | Cible initiale | Priorité |
|---|---|---|---|
| NFR-PER-001 | Collecte de 100 applications Qlik | ≤ 60 secondes | P0 |
| NFR-PER-002 | Exécution des contrôles de métadonnées sur 100 applications | ≤ 30 secondes | P0 |
| NFR-PER-003 | Génération d'une fiche documentaire standard | ≤ 30 secondes | P1 |
| NFR-PER-004 | Latence des appels LLM | Mesure P50, P95 et P99 | P0 |
| NFR-PER-005 | Temps de chargement du dashboard de supervision | ≤ 5 secondes | P1 |
| NFR-PER-006 | Détection des dérives de performance | Alerte à partir de +20 % par rapport à la baseline | P1 |
| NFR-PER-007 | Impact de l'instrumentation sur les traitements | Surcoût ≤ 5 % | P1 |

## 3. Disponibilité et résilience

| ID | Exigence | Cible initiale | Priorité |
|---|---|---|---|
| NFR-RES-001 | Disponibilité du service de supervision | SLO de 99,5 % en environnement cible | P1 |
| NFR-RES-002 | Gestion des erreurs API transitoires | Maximum 3 retries avec backoff exponentiel | P0 |
| NFR-RES-003 | Gestion des timeouts | Timeout configurable par opération | P0 |
| NFR-RES-004 | Idempotence | Aucun doublon après rejeu | P0 |
| NFR-RES-005 | Reprise après interruption | Reprise depuis le dernier checkpoint disponible | P1 |
| NFR-RES-006 | Protection contre les défaillances répétées | Circuit Breaker configurable | P1 |
| NFR-RES-007 | Préservation des résultats intermédiaires | Persistance des étapes critiques validées | P0 |
| NFR-RES-008 | Rétablissement du service | RTO cible ≤ 30 minutes | P1 |
| NFR-RES-009 | Perte de données de supervision acceptable | RPO cible ≤ 15 minutes | P1 |

## 4. Sécurité

| ID | Exigence | Cible initiale | Priorité |
|---|---|---|---|
| NFR-SEC-001 | Protection des secrets | Aucun secret dans Git | P0 |
| NFR-SEC-002 | Chiffrement des communications | HTTPS/TLS | P0 |
| NFR-SEC-003 | Gestion des habilitations | Principe du moindre privilège | P0 |
| NFR-SEC-004 | Protection des données sensibles | Aucun transfert non autorisé vers les LLM | P0 |
| NFR-SEC-005 | Protection des logs | Aucun token API ni secret exposé | P0 |
| NFR-SEC-006 | Analyse des dépendances | Aucun risque critique non traité avant publication | P0 |
| NFR-SEC-007 | Traçabilité des actions sensibles | 100 % des actions couvertes | P0 |
| NFR-SEC-008 | Protection contre les Prompt Injections | Tests systématiques sur les scénarios identifiés | P1 |
| NFR-SEC-009 | Contrôle des agents IA | Liste explicite des actions autorisées | P0 |
| NFR-SEC-010 | Séparation des environnements | Identités et secrets distincts | P1 |
| NFR-SEC-011 | Rotation des secrets | Politique configurable et documentée | P1 |
| NFR-SEC-012 | Actions IA modifiant le patrimoine BI | Validation humaine avant toute action sensible | P0 |

## 5. Scalabilité

| ID | Exigence | Cible initiale | Priorité |
|---|---|---|---|
| NFR-SCA-001 | Capacité d'inventaire | Benchmark de 100, 1 000 et 10 000 applications | P1 |
| NFR-SCA-002 | Traitements parallèles | Niveau de concurrence configurable | P1 |
| NFR-SCA-003 | Pagination des API | Collecte complète sans omission ni doublon | P0 |
| NFR-SCA-004 | Gestion des quotas API | Respect des limites du fournisseur | P0 |
| NFR-SCA-005 | Traitements incrémentaux | Ne retraiter que les éléments impactés lorsque possible | P1 |
| NFR-SCA-006 | Maîtrise de la mémoire | Mesure de la consommation par benchmark | P1 |
| NFR-SCA-007 | Extensibilité | Ajout de nouveaux connecteurs sans refonte du moteur central | P1 |

## 6. Data Quality et intégrité

| ID | Exigence | Cible initiale | Priorité |
|---|---|---|---|
| NFR-DQ-001 | Réconciliation des KPI critiques | 100 % dans les tolérances métier | P0 |
| NFR-DQ-002 | Publication après échec critique | 0 publication | P0 |
| NFR-DQ-003 | Reproductibilité des contrôles déterministes | Résultats identiques à données et règles identiques | P0 |
| NFR-DQ-004 | Versionnement des règles | 100 % des règles actives | P0 |
| NFR-DQ-005 | Traçabilité des anomalies | 100 % des anomalies détectées | P0 |
| NFR-DQ-006 | Indépendance de la validation IA | Contrôles Python, SQL ou Engine API indépendants du LLM | P0 |
| NFR-DQ-007 | Gestion des exceptions | Justification, approbation et durée de validité documentées | P1 |

## 7. Observabilité et supervision

| ID | Exigence | Cible initiale | Priorité |
|---|---|---|---|
| NFR-OBS-001 | Format des logs | JSON structuré | P0 |
| NFR-OBS-002 | Corrélation des traitements | Correlation ID unique par exécution | P0 |
| NFR-OBS-003 | Traçabilité des workflows | 100 % des exécutions | P0 |
| NFR-OBS-004 | Instrumentation des appels LLM | 100 % des appels initiés | P0 |
| NFR-OBS-005 | Notification des incidents critiques | ≤ 60 secondes après détection | P1 |
| NFR-OBS-006 | Conservation des logs | 90 jours, configurable | P1 |
| NFR-OBS-007 | Conservation des métriques agrégées | 12 mois, configurable | P1 |
| NFR-OBS-008 | Synchronisation des horodatages | UTC, format ISO 8601 | P0 |
| NFR-OBS-009 | Traçabilité distribuée | Compatibilité OpenTelemetry | P1 |
| NFR-OBS-010 | Détection des workflows bloqués | Seuil configurable par workflow | P0 |
| NFR-OBS-011 | Défaillance de la collecte de télémétrie | Détection et signalement explicites | P0 |

## 8. AI FinOps et optimisation des coûts

| ID | Exigence | Cible initiale | Priorité |
|---|---|---|---|
| NFR-FIN-001 | Traçabilité de la consommation de tokens | 100 % des appels, avec statut explicite si métrique indisponible | P0 |
| NFR-FIN-002 | Traçabilité du modèle utilisé | Modèle, fournisseur et version lorsque disponible | P0 |
| NFR-FIN-003 | Référentiel tarifaire | Tarifs versionnés par fournisseur, modèle et date | P0 |
| NFR-FIN-004 | Budget par workflow | Plafond configurable | P0 |
| NFR-FIN-005 | Alertes budgétaires | Seuils de 80 % et 100 % | P1 |
| NFR-FIN-006 | Limitation des générations | Nombre maximal de tokens configurable | P0 |
| NFR-FIN-007 | Optimisation du coût IA | Réduction cible de 30 % par rapport à la baseline | P1 |
| NFR-FIN-008 | Préservation de la qualité | Aucune régression sur les critères critiques après optimisation | P0 |
| NFR-FIN-009 | Réconciliation financière | Comparaison des coûts estimés avec la facturation disponible | P1 |
| NFR-FIN-010 | Limitation des boucles agentiques | Nombre maximal d'itérations configurable | P0 |
| NFR-FIN-011 | Optimisation du cache | Mesure du taux de Cache Hit et des économies associées | P1 |
| NFR-FIN-012 | Coût unitaire | Mesure du coût par résultat valide | P0 |

La mesure des coûts devra inclure, lorsque les informations sont accessibles :

- Input Tokens.
- Output Tokens.
- Cached Tokens.
- Nombre d'appels.
- Nombre de retries.
- Coûts des appels échoués ou rejetés.
- Coûts d'orchestration.
- Coûts d'infrastructure.
- Coût total du workflow.
- Coût par résultat effectivement validé.

Les coûts inconnus ou non accessibles ne devront pas être assimilés à des coûts nuls.

## 9. Maintenabilité et qualité logicielle

| ID | Exigence | Cible initiale | Priorité |
|---|---|---|---|
| NFR-MNT-001 | Qualité statique du code | Ruff sans erreur bloquante | P0 |
| NFR-MNT-002 | Tests automatisés | 100 % des tests obligatoires réussis | P0 |
| NFR-MNT-003 | Couverture des tests | ≥ 80 % sur le code métier | P1 |
| NFR-MNT-004 | Typage Python | Annotations sur les interfaces publiques | P1 |
| NFR-MNT-005 | Configuration externalisée | Aucun paramètre d'environnement critique codé en dur | P0 |
| NFR-MNT-006 | Reproductibilité des dépendances | Fichier uv.lock versionné | P0 |
| NFR-MNT-007 | Modularité | Séparation des responsabilités techniques et métier | P0 |
| NFR-MNT-008 | Documentation des interfaces | 100 % des interfaces publiques critiques | P1 |
| NFR-MNT-009 | Décisions structurantes | Documentation dans les ADR | P0 |

## 10. Documentation générative

| ID | Exigence | Cible initiale | Priorité |
|---|---|---|---|
| NFR-DOC-001 | Versionnement documentaire | 100 % des documents publiés | P0 |
| NFR-DOC-002 | Traçabilité des sources | Chaque affirmation technique générée doit être vérifiable | P0 |
| NFR-DOC-003 | Validation humaine | 100 % des documents critiques avant publication | P0 |
| NFR-DOC-004 | Détection de l'obsolescence | Comparaison des versions et empreintes des sources | P1 |
| NFR-DOC-005 | Génération incrémentale | Mise à jour ciblée des sections impactées | P1 |
| NFR-DOC-006 | Cohérence terminologique | Respect du glossaire projet | P0 |
| NFR-DOC-007 | Qualité de la publication | Aucun lien interne cassé | P1 |
| NFR-DOC-008 | Traçabilité de la génération IA | Modèle, prompt, sources et date versionnés ou référencés | P0 |
| NFR-DOC-009 | Protection des informations confidentielles | Aucun contenu sensible publié sans autorisation | P0 |

## 11. Déploiement et CI/CD

| ID | Exigence | Cible initiale | Priorité |
|---|---|---|---|
| NFR-CICD-001 | Durée du pipeline CI | ≤ 10 minutes sur le périmètre MVP | P1 |
| NFR-CICD-002 | Déploiement après validation | ≤ 15 minutes sur le périmètre MVP | P1 |
| NFR-CICD-003 | Déploiement après échec d'un contrôle bloquant | 0 déploiement | P0 |
| NFR-CICD-004 | Traçabilité des versions déployées | 100 % | P0 |
| NFR-CICD-005 | Rollback applicatif | ≤ 10 minutes lorsque compatible avec les migrations de données | P1 |
| NFR-CICD-006 | Reproductibilité des environnements | Configuration et dépendances versionnées | P0 |
| NFR-CICD-007 | Validation avant mise en production | Approbation explicite | P0 |

## 12. Audit et conformité

| ID | Exigence | Cible initiale | Priorité |
|---|---|---|---|
| NFR-AUD-001 | Traçabilité des décisions automatisées | 100 % des décisions critiques | P0 |
| NFR-AUD-002 | Traçabilité des validations humaines | Identité, date, décision et justification | P0 |
| NFR-AUD-003 | Intégrité des preuves de validation | Empreinte de contrôle et accès restreint | P1 |
| NFR-AUD-004 | Politique de conservation | Durées configurables selon les catégories de données | P1 |
| NFR-AUD-005 | Protection des données personnelles | Minimisation et contrôle des accès | P0 |
| NFR-AUD-006 | Inventaire des composants IA | Fournisseurs, modèles, usages, versions et risques | P1 |

## 13. Méthode de validation

Chaque exigence non fonctionnelle devra être associée à :

- Une méthode de mesure.
- Un périmètre de validation.
- Un environnement d'exécution.
- Un dataset de référence lorsque nécessaire.
- Un critère d'acceptation.
- Un cas de test.
- Une preuve de validation.
- Un responsable.
- Un statut.

Les résultats seront centralisés dans la Requirements Traceability Matrix (RTM).

## 14. Limites et hypothèses

Les seuils de performance, de disponibilité, de résilience et de coûts constituent des hypothèses initiales de conception.

Ils devront être confirmés ou ajustés à partir de benchmarks reproductibles.

Les engagements de disponibilité des services externes Qlik Cloud, Mistral AI et Gemini dépendent notamment des contrats, licences, quotas et infrastructures des fournisseurs.

Les benchmarks synthétiques devront être distingués des mesures réalisées sur les plateformes réelles.

Aucune exigence ne sera déclarée satisfaite sans preuve de validation.

## 15. Révision des exigences

Les exigences non fonctionnelles seront révisées après chaque évolution majeure du framework.

Toute modification d'un seuil devra être justifiée, versionnée et accompagnée d'une analyse d'impact.
