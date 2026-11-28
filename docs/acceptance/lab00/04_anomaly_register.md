# Registre des anomalies et risques — LAB 00

Les statuts historiques ci-dessous ne remplacent pas la vérification sur la version de recette. Les identifiants sont proposés pour le suivi, pas des Issues GitHub déjà créées.

États utilisés : **Corrigé historiquement** (corrigé avant la recette, à revérifier sur le SHA retenu), **Confirmé** (constat vérifié dans le dépôt ou sur GitHub à la date indiquée, non traité), **À confirmer** (non vérifié), **Ouvert** (connu, sans décision).

| ID | Constat | Priorité proposée | État | Condition de traitement |
|---|---|---|---|---|
| AN-001 | Description YAML manquante (KeyError) | P0 | Corrigé historiquement | Contrat Pydantic et tests négatifs |
| AN-002 | Association GitHub non visible immédiatement | P0 | Corrigé historiquement | Retry borné et reprise sans doublon |
| AN-003 | Contrat DP-001 absent, huit erreurs de fixture | P0 | Corrigé historiquement | Preflight PF-01, arrêt consolidé |
| AN-004 | PAT classic à portée `repo` large ; lecture et écriture partagent le secret `PROJECT_AUTOMATION_TOKEN`, utilisé par les deux workflows | P0 | Ouvert | Restreindre/segmenter les identités ou décision de risque explicite |
| AN-005 | Actions référencées par étiquette (`@v4`, `@v5`, `@v6`) et non par SHA ; avertissement Node.js 20 sur `actions/checkout@v4`, `actions/setup-python@v5`, `actions/upload-artifact@v4` | P1 | Confirmé le 28/11/2026 (run 46091637355) | Relever les versions et épingler par SHA |
| AN-006 | `sync_project.yml` installe ses dépendances avec `pip` sans verrou (seul Ruff est fixé) ; `update_progress.yml` utilise `uv sync --locked`. Les deux CI ne testent donc pas forcément les mêmes versions | P1 | Confirmé le 28/11/2026 | Installer depuis `uv.lock` dans les deux workflows |
| AN-007 | Protection de `main` indisponible : GitHub la refuse pour un dépôt privé sans offre Pro (HTTP 403). Le workflow de reporting pousse directement sur `main` | P0 | Confirmé le 28/11/2026 | Contrôles compensatoires ou décision de risque |
| AN-008 | RTM (`docs/13`) et critères d’acceptation (`docs/14`) vides ; un seul ADR (ADR-015) ; aucune vue C3 | P1 | Confirmé le 28/11/2026 | Revue REC-002/004/006 ; bloque les critères de LAB00-004 et LAB00-006 |
| AN-009 | Actualisation planifiée jamais observée (trois runs, tous manuels) ; rendu distant du README non vérifié | P1 | À confirmer | REC-009, preuve d’un run `schedule` et du rendu sur GitHub |
| AN-010 | Concurrence entre exécutions locales et Actions (un push local a été refusé après un commit automatique le 28/11/2026) | P1 | Ouvert | `git pull --rebase` avant tout push ; procédure interdisant les exécutions simultanées |
| AN-011 | Capture `20_lab00_final_quality_gate.png` citée comme preuve mais absente du dépôt | P1 | Confirmé le 28/11/2026 | Ajouter la capture (sans secret ni chemin local) ou retirer la référence |
| AN-012 | `architecture/diagrams/d8_project_automation.md` vide alors que le README y renvoie ; sept documents `docs/05` à `docs/11` vides | P2 | Confirmé le 28/11/2026 | Rédiger, ou retirer le lien et marquer les documents hors périmètre LAB 00 |
| AN-013 | REC-007 à REC-010 (qualité, DP-001, README dynamique, sécurité) n’ont pas de ticket LAB00 dédié et sont rattachés par défaut à LAB00-004/005 | P1 | Ouvert | Créer les tickets manquants ou valider le rattachement |

## Décision de traitement
Pour chaque anomalie ouverte ou confirmée : responsable, ticket associé, échéance, impact, mesure compensatoire et décision du validateur à renseigner. Aucun risque n’est réputé accepté par ce document.
