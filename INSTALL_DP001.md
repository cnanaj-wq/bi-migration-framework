# DP-001 — moteur de collecte et publication locale

Extraire à la racine du dépôt. Conserver les contrats du pack précédent et `scripts/backlog_contract.py`.

## Installation et validation

```powershell
uv add jsonschema
uv sync --extra dev
uv run python -m pytest tests/unit/ -v
```

Le backlog doit correspondre au commit HEAD (provenance du snapshot). Le CLI GitHub doit être authentifié et capable de lire le dépôt et le Project 2. Aucune commande d'écriture GitHub n'est utilisée.

```powershell
uv run python scripts/dp001_engine.py
```

Cette commande écrit uniquement le rapport local `reports/dp001_quality.json`. Après PASS :

```powershell
uv run python scripts/dp001_engine.py --publish
```

La publication locale écrit atomiquement `reports/project_progress.json` après validation. Un échec de collecte/validation ne remplace pas le dernier snapshot valide. Les écarts non bloquants sont signalés sans modifier GitHub. Les contenus libres (titres, descriptions, preuves) ne sont pas publiés. Le snapshot reste interne; ajouter `reports/` au `.gitignore` avant tout commit. La validation du schéma et la liste blanche ne constituent pas une analyse DLP complète.

## Limites

Tests sur fixtures et pagination simulée, pas de test réel du dépôt depuis cet environnement. Les lectures GitHub ne sont pas transactionnelles; le contrôle de pagination et de rapprochement ne garantit pas une vue atomique si des utilisateurs modifient le Project pendant la collecte. SLO, historique, génération README et automatisation CI à implémenter dans les étapes suivantes. La règle DQ-09 couvre la projection stricte des champs, pas la détection exhaustive des secrets. Les références aux exigences sont contrôlées syntaxiquement, pas encore rapprochées des documents FR/NFR.
