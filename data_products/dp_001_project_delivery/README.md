# DP-001 — Project Delivery & Governance Metrics

**Version :** 0.1.0 — conception, non publié

Produit de données interne pour le pilotage des livraisons du BI Migration & Data Governance Framework. Le YAML définit le périmètre, GitHub Issues l’identité et GitHub Projects les états opérationnels. Le README est un consommateur, pas la source de vérité.

![Lineage DP-001](lineage.drawio.svg)

## Livrables

| Fichier | Responsabilité |
|---|---|
| [product.yaml](product.yaml) | Identité, valeur métier, ownership, consommateurs |
| [data_contract.yaml](data_contract.yaml) | JSON Schema de sortie |
| [data_quality_rules.yaml](data_quality_rules.yaml) | Contrôles et politique de blocage |
| [service_level_objectives.yaml](service_level_objectives.yaml) | Engagements proposés |
| [data_dictionary.md](data_dictionary.md) | Définitions et calculs |
| [changelog.md](changelog.md) | Historique |

## Publication et exploitation

Collecte en lecture seule, rapprochement par identifiant stable, contrôles indépendants des LLM. Publier JSON et README depuis le même snapshot validé. Un échec conserve le dernier résultat valide et produit un rapport d'écarts. Aucun secret, titre ou description d'Issue dans le snapshot de sortie initial. Les identités et engagements sont à confirmer. Les 62 tâches observées constituent une baseline, pas une constante.

## Recette à venir

Vérifier les cas valides, doublons, tâches absentes, pagination interrompue, champs vides, dérives et agrégats incohérents. Tester la publication et la reprise avant activation de la planification. Aucun collecteur ni workflow n'est fourni dans ce lot.
