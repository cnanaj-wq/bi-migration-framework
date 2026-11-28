# Résultats de recette — LAB 00

**Statut :** recette non exécutée sur une baseline unique.
**SHA de recette :** à renseigner.
**Date / exécutant :** à renseigner.

Les cas, leurs critères et leur état historique sont définis dans `02_test_cases.yaml`, qui fait foi. Ce tableau en est le résumé ; la cohérence des identifiants et des états est contrôlée par `tests/unit/test_acceptance_lab00.py`.

| Cas | État historique | Preuve disponible | Résultat de recette |
|---|---|---|---|
| REC-001 | PASS_HISTORIQUE | Commit initial 29a7335 et CI Ubuntu réussie | À exécuter |
| REC-002 | A_VALIDER | D0, C1 et C2 présents ; aucune vue C3 dans le dépôt (AN-008) | À exécuter |
| REC-003 | A_VALIDER | BR, FR, NFR et glossaire rédigés | À exécuter |
| REC-004 | A_VALIDER | ADR-015 seul ADR présent (AN-008) | À exécuter |
| REC-005 | PASS_HISTORIQUE | 62 Issues et 62 items ; 59 créés en 709,54 s ; run Apply 46073637878 sans écriture | À exécuter |
| REC-006 | A_VALIDER | RTM et critères d’acceptation vides, 0 octet (AN-008) | À exécuter |
| REC-007 | PASS_HISTORIQUE | CI 46091637355 sur 1076eef : 279 tests, couverture 100 % | À exécuter |
| REC-008 | PASS_HISTORIQUE | Publication locale PASS, 62/62, zéro avertissement, published=True | À exécuter |
| REC-009 | PARTIEL | Trois runs manuels réussis, commit automatique 778a3df ; aucun run planifié observé | À exécuter |
| REC-010 | A_VALIDER | PAT classic et secret configurés ; risques résiduels AN-004 à AN-007 | À exécuter |

## Preuves de CI
Vérifiées sur GitHub le 28/11/2026.

- [Run de synchronisation 46091637355](https://github.com/cnanaj-wq/bi-migration-framework/actions/runs/46091637355) (n°19) : succès sur le SHA `1076eef`, déclenchement manuel sans autorisation d’écriture. Artefact : 279 tests réussis, couverture lignes et branches 100 %, preflight local et distant PASS, simulation sans changement distant. Une annotation : avertissement de dépréciation Node.js 20 (AN-005).
- [Run de reporting 46090047597](https://github.com/cnanaj-wq/bi-migration-framework/actions/runs/46090047597) (n°3) : succès sur le SHA `b163b34`, déclenchement manuel.
- Capture `20_lab00_final_quality_gate.png` : citée comme preuve visuelle mais absente du dépôt (AN-011).

## Fiche de résultat à dupliquer pour chaque cas
- ID / SHA / date :
- Commande ou action :
- Attendu / observé :
- Code de sortie :
- Preuve :
- Verdict : PASS / FAIL / BLOCKED / NOT_RUN
- Validateur :
