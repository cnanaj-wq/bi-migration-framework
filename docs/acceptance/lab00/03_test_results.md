# Résultats de recette — LAB 00

Le tableau de bord et le tableau ci-dessous sont générés : ne pas les modifier à la main, tout ce qui se trouve entre les deux marqueurs est réécrit à chaque exécution.

- Lancer la recette (contrôles automatisés, puis régénération) : `uv run python scripts/run_acceptance.py`
- Régénérer après avoir saisi une décision humaine dans `02_test_cases.yaml` : `uv run python scripts/run_acceptance.py --render-only`

Deux colonnes distinctes : « Contrôles automatiques » rapporte ce que la machine a constaté, « Acceptation » dit si le cas est accepté. Un cas automatisé est accepté par ses contrôles. Un cas à validation humaine n’est accepté que par la décision signée du validateur : des contrôles réussis donnent READY FOR REVIEW, un contrôle en échec refuse un PASS humain, et un livrable modifié après la révision validée redemande une revue.

<!-- BEGIN:LAB00_ACCEPTANCE -->
![LAB 00 — Acceptance Dashboard](acceptance_dashboard.svg "Recette LAB 00 : 4 PASS, 6 FAIL, 0 BLOCKED, 0 READY FOR REVIEW, 0 NOT RUN.")

**Baseline :** SHA `e026f0e28edc` · 2026-11-28T11:13:19Z · répertoire de travail propre

| Cas | Titre | Acceptance criteria | Validation | Contrôles automatiques | Acceptation | Validé par | Validé le | Révision | Preuves et justification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REC-001 | Python &amp; Git Foundation | Installation reproductible depuis un checkout propre; commit et configuration identifiés. | Automatisée | PASS (lock: PASS, preflight_local: PASS) | PASS | — | — | — | — |
| REC-002 | Solution Architecture | Trois vues intégrées, cohérentes et décisions structurantes documentées. | Humaine | FAIL (architecture_views: FAIL) | FAIL | — | — | — | constat : Vue C3 : aucun document architecture/diagrams/c3_*.md non vide |
| REC-003 | Requirements Engineering | Exigences identifiées, non ambiguës, vérifiables; versions approuvées identifiées. | Humaine | FAIL (requirements_baseline: FAIL) | FAIL | — | — | — | constat : docs/01_business_requirements.md : statut « Draft », version approuvée attendue (+3) |
| REC-004 | Architecture Decisions | ADR individuels et diagrammes référencés disponibles; décisions ouvertes explicitement suivies. | Humaine | FAIL (decision_records: FAIL) | FAIL | — | — | — | constat : architecture/adr : 13 ADR cité(s) sur 14 absent(s) (ADR-001, ADR-002, ADR-003, ADR-004, ADR-005…) (+1) |
| REC-005 | Project Management as Code | Même ensemble d’identifiants, aucun doublon, statuts préservés, aucune écriture en simulation. | Automatisée | PASS (preflight_remote: PASS, sync_dry_run: PASS) | PASS | — | — | — | — |
| REC-006 | Requirements Traceability &amp; MVP | Toutes les exigences MVP ont un test et un critère; hors périmètre et écarts documentés. | Humaine | FAIL (traceability_matrix: FAIL) | FAIL | — | — | — | constat : docs/13_requirements_traceability.md : absent ou vide (+1) |
| REC-007 | Quality Engineering | Lint/format conformes, tous tests verts, couverture lignes et branches à 100 % selon seuil actuel. | Automatisée | PASS (ruff_lint: PASS, ruff_format: PASS, pytest: PASS) | PASS | — | — | — | — |
| REC-008 | Data Product DP-001 | Snapshot conforme, 62/62 pour baseline, aucun doublon, blocage sur erreur critique, traçabilité et confidentialité. | Automatisée | PASS (dp001: PASS, dp001_contract: PASS) | PASS | — | — | — | — |
| REC-009 | Dynamic README | Changement de statut répercuté, source horodatée, SVG publié, actualisation planifiée confirmée ou réserve acceptée. | Humaine | FAIL (scheduled_refresh: FAIL) | FAIL | — | — | — | constat : update_progress.yml : aucun run planifié réussi observé |
| REC-010 | Security &amp; Governance | Aucun secret exposé; risques critiques traités ou décision explicite de non-clôture; risques résiduels acceptés et suivis. | Humaine | FAIL (security_baseline: FAIL) | FAIL | — | — | — | constat : AN-004 : risque P0 sans correction ni acceptation (Ouvert) (+1) |
<!-- END:LAB00_ACCEPTANCE -->

## État avant recette
Constats relevés le 28/11/2026, avant toute exécution ; ils ne valent pas verdict.

| Cas | État historique | Preuve disponible |
|---|---|---|
| REC-001 | PASS_HISTORIQUE | Commit initial 29a7335 et CI Ubuntu réussie |
| REC-002 | A_VALIDER | D0, C1 et C2 présents ; aucune vue C3 dans le dépôt (AN-008) |
| REC-003 | A_VALIDER | BR, FR, NFR et glossaire rédigés |
| REC-004 | A_VALIDER | ADR-015 seul ADR présent (AN-008) |
| REC-005 | PASS_HISTORIQUE | 62 Issues et 62 items ; 59 créés en 709,54 s ; run Apply 46073637878 sans écriture |
| REC-006 | A_VALIDER | RTM et critères d’acceptation vides, 0 octet (AN-008) |
| REC-007 | PASS_HISTORIQUE | CI 46091637355 sur 1076eef : 279 tests, couverture 100 % |
| REC-008 | PASS_HISTORIQUE | Publication locale PASS, 62/62, zéro avertissement, published=True |
| REC-009 | PARTIEL | Trois runs manuels réussis, commit automatique 778a3df ; aucun run planifié observé |
| REC-010 | A_VALIDER | PAT classic et secret configurés ; risques résiduels AN-004 à AN-007 |

## Preuves de CI
Vérifiées sur GitHub le 28/11/2026.

- [Run de synchronisation 46091637355](https://github.com/cnanaj-wq/bi-migration-framework/actions/runs/46091637355) (n°19) : succès sur le SHA `1076eef`, déclenchement manuel sans autorisation d’écriture. Artefact : 279 tests réussis, couverture lignes et branches 100 %, preflight local et distant PASS, simulation sans changement distant. Une annotation : avertissement de dépréciation Node.js 20 (AN-005).
- [Run de reporting 46090047597](https://github.com/cnanaj-wq/bi-migration-framework/actions/runs/46090047597) (n°3) : succès sur le SHA `b163b34`, déclenchement manuel.
- Capture `20_lab00_final_quality_gate.png` : citée comme preuve visuelle mais absente du dépôt (AN-011).

## Fiche de résultat à dupliquer pour chaque cas manuel
- ID / SHA / date :
- Commande ou action :
- Attendu / observé :
- Code de sortie :
- Preuve :
- Verdict : PASS / FAIL / BLOCKED / NOT_RUN
- Validateur :
