# ADR-015 — Data Product Architecture

**Projet :** BI Migration & Data Governance Framework  
**Statut :** Proposé — validation requise  
**Version :** 0.1.0  
**Responsable proposé :** Solution Architecture / Tech Lead BI & Data  
**Description :** séparer la production de données gouvernées de leurs interfaces de consommation, en commençant par DP-001.

## 1. Contexte

Le backlog YAML et GitHub Projects constituent deux sources complémentaires : définition des tâches et état opérationnel. La synchronisation initiale de 62 tickets est validée, mais un README statique peut diverger des données réelles. Nous souhaitons fournir des indicateurs réutilisables, documentés et contrôlés.

## 2. Options étudiées

| Option | Avantages | Limites |
|---|---|---|
| A — Génération directe du README | Simple, rapide | Couplage collecte / restitution ; réutilisation et contrats faibles |
| B — Data Product JSON versionné et interfaces découplées | Qualité, traçabilité, réutilisation par plusieurs consommateurs | Contrat de sortie et tests supplémentaires |
| C — Plateforme Data Mesh complète | Autonomie des domaines à grande échelle | Complexité excessive pour le lab actuel |

## 3. Décision proposée

Retenir B : un module Python produit un snapshot JSON validé de DP-001 — Project Delivery & Governance Metrics. Le README est une interface de consommation, non le référentiel maître. Le YAML définit le périmètre attendu ; GitHub Issues porte l'identité et GitHub Projects l'état opérationnel.

La Quality Gate vérifie notamment l'unicité, la complétude, la cohérence des identifiants et les agrégats avant publication. Un échec bloque le nouveau snapshot et conserve le dernier résultat valide avec son horodatage. L'alerte et le rapport d'écarts sont indépendants du succès de publication.

Le produit reste indépendant des LLM. Les futures intégrations Qlik et Mistral consommeront uniquement les données autorisées et validées. Aucun microservice dédié ni base PostgreSQL n'est imposé pour ce MVP.

## 4. Conséquences

- Contrats d'entrée et de sortie versionnés séparément.
- Ownership, classification, SLO, lineage et dictionnaire documentés.
- Tests unitaires et d'intégration simulée, puis validation sur GitHub.
- Collecte en lecture seule et publication avec identité distincte ; pas de token de mutation Issues pour le reporting si évitable.
- Coût de maintenance supplémentaire : gestion des schémas, de la fraîcheur et des écarts.
- Persistance initiale en fichiers JSON et artifacts à rétention définie ; stockage durable à décider selon le besoin historique.

## 5. Risques et mesures

| Risque | Mesure |
|---|---|
| Dérive du backlog | Réconciliation par identifiant stable, rapport d'écarts |
| Snapshot incomplet | Pagination, contrôles bloquants, dernier résultat valide |
| Fraîcheur insuffisante | Horodatage réel, planification et alerte |
| Droits excessifs | Identités séparées, permissions minimales, expiration |
| Boucles CI | Déclencheurs filtrés, absence de commit si contenu inchangé |
| Documentation IA inexacte | Sources autorisées, validation indépendante et humaine |

## 6. Critères de validation de la décision

- Un snapshot valide correspond exactement aux tâches attendues du YAML.
- Un doublon ou une tâche absente bloque la nouvelle publication.
- Un changement de statut se reflète dans les agrégats à la prochaine collecte réussie.
- Le README et le JSON reposent sur le même snapshot et les mêmes règles de calcul.
- La réexécution ne crée pas d'Issues ni de modifications inutiles ; aucun secret dans les sorties.
- Les consommateurs valident les définitions et les objectifs de fraîcheur.

## 7. Conditions de révision

Réexaminer cet ADR en cas de volumétrie élevée, besoins de requêtes concurrentes, nouveaux consommateurs, contraintes réglementaires, changement de modèle d'accès GitHub ou nécessité de stockage historique durable.

La décision ne sera marquée Accepted qu'après validation du responsable et preuve de faisabilité. Aucun déploiement n'est revendiqué à ce stade.

## 8. Références

- [Data Product Strategy](../../docs/16_data_product_strategy.md)
- [D10 — Data Product Architecture](../diagrams/d10_data_product_architecture.drawio.svg)
