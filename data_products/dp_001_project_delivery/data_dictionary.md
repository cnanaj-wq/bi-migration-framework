# DP-001 — Data Dictionary

Grain : une tâche par snapshot UTC. Les métadonnées de provenance sont communes à toutes les lignes.

## Enregistrements

| Champ | Définition | Source |
|---|---|---|
| `backlog_id` | Identifiant stable du YAML. | YAML / rapprochement |
| `issue_number` | Numéro de l’issue du dépôt autorisé. | GitHub Issues |
| `issue_state` | État GitHub Issue. | GitHub Issues |
| `status` | Statut opérationnel du Project. | GitHub Projects |
| `phase` | Phase opérationnelle. | GitHub Projects |
| `priority` | Priorité opérationnelle. | GitHub Projects |
| `requirement_ids` | Références opérationnelles aux exigences. | GitHub Projects |
| `evidence_present` | Présence d’une référence de preuve, sans certification de sa validité. | GitHub Projects |

## Métriques

| Champ | Définition |
|---|---|
| `expected_count` | Tâches attendues selon YAML. |
| `matched_count` | Tâches appariées. |
| `done_count` | Tâches au statut Done. |
| `evidence_done_count` | Tâches Done avec référence de preuve. |
| `progress_ratio` | Done / attendu; null si dénominateur nul. |
| `evidence_ratio` | Done avec preuve / Done; null si dénominateur nul. |
| `by_status` | Distribution exhaustive, catégories absentes à zéro. |
| `by_phase` | Distribution exhaustive, catégories absentes à zéro. |
| `by_priority` | Distribution exhaustive, catégories absentes à zéro. |

Les ratios sont exprimés entre 0 et 1; null signifie non applicable. Un statut Done ne certifie pas la validité de la preuve. Les valeurs opérationnelles divergentes sont signalées sans correction automatique.
