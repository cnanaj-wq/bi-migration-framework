# Changelog — DP-001

## Non publié

- Attestation automatique de conformité au contrat (`scripts/dp001_contract_check.py`) : le snapshot publié est relu et chaque exigence est vérifiée à nouveau (structure, types, paramètres fixes, domaines, unicité, réconciliation avec le backlog, agrégats, dictionnaire de données). Les objectifs de service sont mesurés ; ils restent informatifs tant que `service_level_objectives.yaml` est en statut `proposed`.
- Contrôle exécuté par `update_progress.yml` après chaque publication et par le cas de recette REC-008.

## 0.1.0 — Draft

- Création de la fiche produit, du contrat de sortie 1.0.0, des règles de qualité et des SLO proposés.
- Lineage logique de conception.
- Collecte, publication et validation opérationnelle à implémenter.
