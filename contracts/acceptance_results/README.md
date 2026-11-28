# Contrat d'interface — résultats de recette

Version **1.0.0**. Ce contrat définit le format des résultats de recette d'un LAB et les règles qu'ils doivent respecter avant d'être publiés. Il n'est propre à aucun LAB : tous les LABs de la roadmap (`LAB 00` à `LAB 13`) peuvent publier leurs résultats dans ce format et les faire certifier par la même commande.

Il s'agit d'un contrat d'interface, pas encore d'un produit de données. Il deviendra le produit **DP-002 — Acceptance & Compliance Metrics** une fois ses consommateurs, ses responsables et ses engagements de service formalisés.

## Fichiers

| Fichier | Rôle |
|---|---|
| [`acceptance_results.schema.yaml`](acceptance_results.schema.yaml) | Structure (JSON Schema 2020-12) : champs, types, domaines de valeurs |
| [`quality_rules.yaml`](quality_rules.yaml) | Règles bloquantes DQ-01 à DQ-07, qui portent sur plusieurs champs à la fois |
| [`CHANGELOG.md`](CHANGELOG.md) | Historique des versions |
| [`../../scripts/acceptance_contract.py`](../../scripts/acceptance_contract.py) | Vérificateur : schéma puis règles |

## Ce que porte chaque cas

| Champ | Rôle |
|---|---|
| `case_id` | Identifiant unique du cas de recette |
| `validation_mode` | `AUTOMATED` ou `HUMAN` |
| `acceptance_criteria` | Critères d'acceptation |
| `automated_checks`, `automated_checks_status` | Contrôles objectifs exécutés et leur résultat |
| `human_decision` | Décision écrite par le validateur, recopiée telle quelle |
| `acceptance_status` | Verdict final |
| `validated_by`, `validated_at` | Responsable et date de la validation |
| `evidence`, `validation_comment` | Preuves et justification |
| `source_revision` | Commit Git validé |
| `deliverables`, `deliverables_review` | Livrables couverts et leur état depuis la validation |
| `review_note` | Raison pour laquelle une décision humaine n'est pas appliquée |

Au niveau du fichier : `schema_version`, `lab`, `run` (commit et date de l'exécution) et `summary` (compteurs par statut).

## Règles bloquantes

| Règle | Exigence |
|---|---|
| DQ-01 | Identifiants de cas uniques |
| DQ-02 | Aucun PASS humain sans validateur ni date |
| DQ-03 | Aucun PASS si un contrôle échoue, est bloqué ou n'a pas tourné |
| DQ-04 | Une preuve pour chaque PASS |
| DQ-05 | Aucune modification automatique d'une décision humaine |
| DQ-06 | Nouvelle revue si un livrable validé a changé |
| DQ-07 | Compteurs égaux au recalcul depuis les cas |

## Certifier des résultats

```powershell
uv run python scripts/acceptance_contract.py docs/acceptance/lab00/acceptance_results.json docs/acceptance/lab00/02_test_cases.yaml
```

Code 0 : conforme. Code 1 : constats listés. Code 2 : fichier ou contrat inutilisable. Le second argument (fichier des cas) est facultatif ; avec lui, chaque décision exportée est aussi comparée à celle qui a été écrite.

Pour le LAB 00, `scripts/run_acceptance.py` produit `acceptance_results.json` et refuse d'écrire quoi que ce soit si ce fichier viole le contrat. Le workflow « LAB 00 - Acceptance » relance la certification avant de committer.

## Brancher un nouveau LAB

1. Créer le dossier de recette du LAB, sur le modèle de `docs/acceptance/lab00/`.
2. Produire `acceptance_results.json` dans ce format, avec `lab: LAB 0x`.
3. Ajouter au workflow du LAB l'étape de certification ci-dessus, avec ses propres chemins.

Le contrat et le vérificateur ne changent pas. Aujourd'hui, seul le LAB 00 est branché : `run_acceptance.py` lit encore les chemins du LAB 00 en constantes.

## Gestion des versions

- **Correctif** (1.0.x) : description ou documentation, sans effet sur les fichiers valides.
- **Mineure** (1.x.0) : ajout compatible, par exemple un champ facultatif.
- **Majeure** (x.0.0) : champ retiré ou renommé, valeur retirée d'un domaine, règle plus stricte.

Un export porte la version du contrat qu'il respecte ; une autre version est refusée (`schema_version : const`).

## Limites

- Le contrat atteste la cohérence des résultats publiés, pas la qualité des livrables : celle-ci reste un jugement humain.
- `PENDING` signifie qu'une décision a été saisie après la dernière exécution ; ses livrables seront comparés à Git à l'exécution suivante.
- Consommateurs actuels : le tableau de résultats, le dashboard et le PV de recette du LAB 00. La Control Tower Qlik Cloud (LAB 11) et les agents IA (LAB 09) sont des consommateurs prévus, pas encore branchés.
