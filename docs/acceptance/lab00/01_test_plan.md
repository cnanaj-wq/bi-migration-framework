# Plan de recette — LAB 00

**Projet :** BI Migration & Data Governance Framework  
**Version :** 0.1.0 — projet de recette  
**Date :** 28/11/2026  
**Responsable :** responsable du projet (validation humaine)  
**Statut :** à exécuter

## 1. Objectif et périmètre
Valider le socle Foundation, l’architecture, le pilotage GitHub, la qualité logicielle et le premier Data Product DP-001 jusqu’à son consommateur README. Qlik Cloud, Mistral Studio et les migrations métier sont hors périmètre de cette recette.

## 2. Entrée et sortie
Entrée : version Git identifiée, CI réussie sur cette version, environnement disponible, accès GitHub autorisés. Le run 46091637355 (n°19) est vert sur le SHA `1076eef` : 279 tests, couverture lignes et branches 100 %. Il ne vaut preuve que si la recette porte sur ce SHA ; sinon la CI est à relancer sur la version retenue.

Sortie : tous les contrôles critiques validés sur la version retenue, critères des six tickets satisfaits, preuves disponibles, écarts résiduels acceptés par le responsable et PV signé. Une réserve bloquante empêche la clôture. Les statuts historiques ne valent pas une nouvelle exécution.

## 3. Méthode
Exécuter les cas dans l’ordre REC-001 à REC-010. Conserver SHA, date, commande, code de sortie, résultat attendu/observé et référence de preuve. Pour un test négatif, utiliser un environnement isolé ou des fixtures, jamais supprimer un contrat de production. Ne pas modifier les statuts des Issues avant validation humaine.

Les tickets et exigences cités par chaque cas ont été rapprochés de `config/project_backlog.yaml` le 28/11/2026 : tous existent, appartiennent au LAB 00 et portent les exigences indiquées. Ce rapprochement est rejoué à chaque exécution des tests (`tests/unit/test_acceptance_lab00.py`). Il ne constitue pas une RTM exhaustive : `docs/13_requirements_traceability.md` est vide (AN-008).

## 4. Références
- `02_test_cases.yaml` : cas et critères (source de vérité des cas).
- `03_test_results.md` : preuves historiques et résultats à compléter.
- `04_anomaly_register.md` : risques, anomalies et décisions.
- `05_acceptance_report.md` : décision de recette.

## 5. Exécution de référence
```powershell
git status --short
git rev-parse HEAD
uv sync --locked --extra dev
uv run python --version
uv run ruff check scripts/ tests/
uv run ruff format --check scripts/ tests/
uv run python -m pytest tests/ --cov=scripts --cov-branch --cov-report=term-missing --cov-fail-under=100
uv run python scripts/preflight.py --profile all
```
L’option `--extra dev` est obligatoire : Ruff et Pytest ne font pas partie des dépendances d’exécution et ne sont pas installés sans elle. `git status --short` doit ne rien afficher : une recette ne s’exécute pas sur un répertoire de travail modifié.

Les cas automatisés (REC-001, 005, 007, 008) s’exécutent d’une seule commande, qui alimente ensuite les résultats, le registre des anomalies et le PV :
```powershell
uv run python scripts/run_acceptance.py
```
Le même traitement se lance depuis GitHub Actions avec le workflow « LAB 00 - Acceptance », sur un répertoire de travail propre. Les cas à validation humaine (REC-002, 003, 004, 006, 009, 010) tiennent deux dimensions séparées, pour ne pas confondre un contrôle technique réussi avec un livrable accepté :

- **Contrôles automatiques** (`scripts/acceptance_checks.py`) : ils vérifient la partie objective du critère (document présent et non vide, liens valides, statut approuvé, exigences tracées, run planifié observé, aucun motif de secret connu). Un scanner de secrets montre qu’aucun motif connu n’a été détecté ; il ne garantit pas l’absence de tout secret.
- **Acceptation** : seule la décision du validateur, saisie dans `02_test_cases.yaml` (`result`, `evidence`, `validated_by`, `validated_at`, `source_revision`, `validation_comment`), accepte le cas.

Règles appliquées : un contrôle en échec bloque le cas et refuse un PASS humain ; des contrôles réussis sans décision donnent READY FOR REVIEW ; un livrable modifié après la révision validée redemande une revue ; le script ne réécrit jamais `02_test_cases.yaml`, donc une exécution ne remplace pas une décision. Après saisie, `uv run python scripts/run_acceptance.py --render-only` régénère les documents.

Arrêter en cas d’échec. Ne pas exécuter de synchronisation concurrente (AN-010). La collecte réelle et la publication font l’objet de REC-008/009, après contrôle des droits et des prérequis.

## 6. Preuves
Conserver les logs et artefacts GitHub Actions (conservés 14 jours : les télécharger avant expiration si la recette dure). Pas de capture systématique. Une capture finale après clôture effective, sans secrets, sans barre de navigateur ni chemin local. Les données de couverture et le nombre de tests ne sont pas figés dans les critères : ils sont mesurés sur le SHA retenu.
