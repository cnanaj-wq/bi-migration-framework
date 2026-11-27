# Data Product Strategy — BI Migration & Data Governance Framework

**Version :** 0.1.0  
**Statut :** Draft — conception cible  
**Responsabilité proposée :** Tech Lead BI & Data / Solution Architecture  
**Description :** stratégie de conception, publication, consommation et exploitation des produits de données du framework.

## 1. Objectif et valeur métier

Traiter les données comme des produits maintenus dans la durée, avec des consommateurs identifiés, un propriétaire responsable et des engagements mesurables. Le produit comprend les données, leurs interfaces de consommation, leurs métadonnées et les mécanismes d'exploitation associés. Un dashboard ou une fiche documentaire seul ne suffit pas.

Le premier produit doit permettre de piloter les livraisons du projet à partir d'un référentiel fiable, sans double saisie entre le backlog et GitHub Projects.

## 2. Catalogue cible

| ID | Produit | Description / usage | Statut |
|---|---|---|---|
| DP-001 | Project Delivery & Governance Metrics | Avancement, priorités, écarts et preuves de livraison | MVP à construire |
| DP-002 | Qlik Cloud Platform Monitoring | Inventaire, reloads, usage et santé de la plateforme | Cible |
| DP-003 | Data Quality & Compliance | Résultats de contrôles, anomalies et conformité | Cible |
| DP-004 | BI Migration Performance | Couverture, réconciliation et exceptions de migration | Cible |
| DP-005 | AI FinOps & Token Consumption | Usage, coûts estimés, coûts facturés disponibles et budgets IA | Cible |
| DP-006 | Documentation Coverage | Complétude, fraîcheur et validation des documents | Cible |
| DP-007 | Incident & Service Management | Incidents, reprises et niveaux de service | Cible |
| DP-008 | Data Catalog & Lineage | Métadonnées, ownership et dépendances | Cible |

## 3. Fiche du DP-001

| Attribut | Définition proposée |
|---|---|
| Identifiant / version | DP-001 / 0.1.0 |
| Nom | Project Delivery & Governance Metrics |
| Domaine | Project Delivery / DataOps |
| Consommateurs | Tech Lead, architecte, responsable projet |
| Data Product Owner | Responsable du projet, à confirmer nominativement |
| Data Steward | Référent qualité et métadonnées, à confirmer |
| Product Developer | Mainteneur Python / GitHub Actions |
| Classification | Interne ; publication externe après revue explicite |
| Source de définition | config/project_backlog.yaml |
| Source des états | GitHub Projects (Status, Phase, Priority, Validation Evidence) |
| Source des identités | GitHub Issues du dépôt autorisé |
| Grain | Une tâche identifiée par backlog_id et par snapshot UTC |
| Interfaces | JSON versionné et README généré ; Qlik et Mistral ultérieurement |
| Valeur métier | Pilotage fiable, suppression de la double saisie et détection des écarts |

Baseline observée : 62 Issues et 62 éléments du Project ont été confirmés lors de la synchronisation initiale. Ce nombre n'est pas une constante du contrat : le volume attendu est dérivé du YAML à chaque collecte.

## 4. Architecture et flux

![D10 — Data Product Architecture](../architecture/diagrams/d10_data_product_architecture.drawio.svg)

La collecte est en lecture seule. La normalisation rapproche les identifiants stables, vérifie le dépôt et préserve les valeurs opérationnelles. La Quality Gate bloque la nouvelle publication en cas d'écart critique ; le dernier snapshot validé reste disponible avec son horodatage et un signal de fraîcheur. Les erreurs sont historisées indépendamment de la publication.

## 5. Contrats de données

Le contrat Pydantic existant valide l'entrée YAML. Un contrat de sortie distinct doit être créé et versionné ; il ne faut pas assimiler le contrat d'entrée à celui du produit publié.

| Champ de sortie proposé | Type | Description / règle |
|---|---|---|
| product_id | string | DP-001 |
| schema_version | string | Version du contrat de sortie |
| snapshot_at | datetime UTC | Date effective de collecte |
| run_id | string | Identifiant unique de collecte |
| source_revision | string | Commit du YAML utilisé |
| backlog_id | string | Identifiant métier stable et unique dans le snapshot |
| issue_number | integer | Identifiant de l'Issue dans le dépôt autorisé |
| status | string | Statut opérationnel GitHub Projects |
| phase | string | Phase LAB valide |
| priority | string | P0, P1 ou P2 |
| requirement_ids | array[string] | Références aux exigences |
| evidence_present | boolean | Présence d'une référence de preuve ; ne certifie pas sa validité |

Le JSON doit contenir les enregistrements et les agrégats calculés, ainsi que les informations de provenance. Les versions incompatibles nécessitent une nouvelle version majeure et une communication aux consommateurs. Les données manquantes ne doivent jamais être imputées silencieusement.

## 6. Qualité et critères d'acceptation

| Règle | Description | Sévérité |
|---|---|---|
| DP001-DQ-01 | Contrat d'entrée et de sortie conformes | Bloquante |
| DP001-DQ-02 | Identifiants backlog uniques | Bloquante |
| DP001-DQ-03 | Chaque tâche attendue correspond à une seule Issue et à un seul élément Project du dépôt autorisé | Bloquante |
| DP001-DQ-04 | Pagination complète ; erreur API non assimilée à un résultat vide | Bloquante |
| DP001-DQ-05 | Statut, phase et priorité connus et renseignés | Bloquante |
| DP001-DQ-06 | Écarts YAML / GitHub sur métadonnées détectés et explicités | Alerte ; bloquante si l'identité est ambiguë |
| DP001-DQ-07 | Cohérence état ouvert/fermé et statut opérationnel | Alerte à instruire |
| DP001-DQ-08 | Somme des statuts et des phases égale au total publié | Bloquante |
| DP001-DQ-09 | Aucune donnée sensible ou secret dans les sorties | Bloquante |

Les Issues hors périmètre sont signalées et exclues des agrégats ; elles ne sont pas supprimées. Les preuves de validation ne sont jamais inventées. Les rapports d'écarts restent accessibles aux mainteneurs.

## 7. KPI et engagements de service

| KPI / SLI | Calcul / définition | Cible initiale proposée |
|---|---|---|
| Couverture du backlog | Tâches appariées / tâches attendues | 100 % |
| Progression | Tâches Done / tâches attendues | Mesure, sans cible arbitraire |
| Couverture des preuves | Tâches Done avec référence de preuve / tâches Done | 100 % à terme ; N/A si dénominateur nul |
| Fraîcheur | Temps depuis le dernier snapshot validé | 24 h maximum |
| Latence de publication | Temps entre collecte et publication réussie | À mesurer avant engagement |
| Disponibilité du produit | Snapshots valides disponibles selon cadence convenue | À définir après baseline |

Les SLO sont des objectifs internes expérimentaux, pas des SLA contractuels. Une collecte planifiée quotidienne est proposée, en complément des déclenchements événementiels disponibles et manuels. Les changements de champs Projects ne déclenchent pas nécessairement un événement Actions de dépôt : prévoir une planification de rattrapage. Une collecte échouée ne renouvelle pas la date de fraîcheur.

## 8. Sécurité, souveraineté et IA

- Séparer l'identité de collecte et l'identité de publication du README ; ne pas réutiliser le PAT d'écriture du Kanban par défaut.
- Limiter les permissions et la durée de vie des tokens ; vérifier la faisabilité d'un accès lecture seule au Project personnel. Documenter tout écart au moindre privilège.
- Ne pas publier de secrets, données personnelles ou contenus privés dans un README public, des artifacts publics ou un modèle IA non autorisé.
- Les agrégations et contrôles sont déterministes. Mistral peut expliquer les résultats ou générer de la documentation à partir de métadonnées autorisées, après validation ; il ne décide pas des KPI.
- Définir la rétention des snapshots et des logs, les destinataires autorisés et la politique de suppression avant exposition externe.

## 9. Cycle de vie et responsabilité

| Étape | Responsable proposé | Livrable |
|---|---|---|
| Cadrage | Product Owner | Fiche produit, consommateurs et objectifs |
| Conception | Architecte / Steward | Contrat, règles, lineage et classification |
| Développement | Tech Lead / Developer | Collecteur et générateur testés |
| Validation | Steward et consommateurs | Preuves de recette et approbation |
| Publication | Exploitation / CI | Snapshot validé, README, rapports |
| MCO | Mainteneur | Alertes, incidents, reprises et évolution |
| Retrait | Product Owner | Notification, archivage et remplacement |

## 10. Roadmap MVP

1. Créer product.yaml, data_contract.yaml, data_quality_rules.yaml, service_level_objectives.yaml et le dictionnaire.
2. Implémenter le rapprochement et le contrat de sortie de DP-001 ; tester les cas valides et négatifs avec fixtures.
3. Générer le JSON et le bloc README uniquement après validation, sans écraser les sections manuelles.
4. Automatiser la collecte et publication, avec permissions distinctes, concurrence contrôlée et absence de boucle de commits.
5. Tester un écart, une reprise, une publication sans changement et la fraîcheur ; mesurer les résultats.
6. Étendre ensuite vers Qlik Cloud et Mistral, sans bloquer le MVP sur ces intégrations.

## 11. Traçabilité et limites

Rattachements proposés : BR-002, BR-003, BR-004, BR-007, BR-011, BR-013 et BR-014 ; FR-002-05, FR-004-02, FR-007-06, FR-011-08 et FR-014-02. Les références et les critères de recette devront être vérifiés dans la RTM. Ajouter des exigences dédiées au produit si nécessaire, sans renuméroter les identifiants existants.

Le catalogue et le diagramme sont des cibles de conception ; DP-001 n'est pas encore implémenté. Les responsabilités, SLO, accès API et modalités d'hébergement restent à valider.

## 12. Références internes

- [Architecture Solution](04_solution_architecture.md)
- [Data Governance](05_data_governance.md)
- [Data Quality](06_data_quality.md)
- [ADR-015 — Data Product Architecture](../architecture/adr/ADR-015-data-product-architecture.md)
- [D9 — Dynamic README](../architecture/diagrams/d9_dynamic_readme_architecture.drawio.svg)
