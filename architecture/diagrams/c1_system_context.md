

# C1 — System Context

**Projet :** BI Migration & Data Governance Framework\
**Version :** 0.1.0\
**Statut :** Draft\
**Niveau C4 :** System Context

## 1. Objectif

Ce diagramme présente le framework dans son environnement
fonctionnel et technique.

Il identifie les parties prenantes, les systèmes externes
et les principales interactions nécessaires à la migration,
à la gouvernance, à la supervision et à l'intégration
de l'intelligence artificielle.

## 2. Diagramme de contexte

```mermaid
flowchart TD
    A["Centre de compétences BI"]
    B["Tech Lead / Architecte"]
    C["Data Stewards"]
    D["Équipe exploitation"]
    E["Direction financière"]

    F["BI Migration & Data Governance Framework"]

    A --> F
    B --> F
    C --> F
    D --> F
    E --> F

    F <-->|Métadonnées et API| G["Qlik Cloud"]
    H["Spotfire"] -->|Inventaire source| F
    F <-->|Workflows et IA| I["Mistral Studio / AI"]
    F <-->|LLM alternatif| J["Gemini"]
    F <-->|Versionnement et CI/CD| K["GitHub"]
    L["Sources métier"] --> F

    classDef framework fill:#163B65,color:#FFFFFF,stroke:#163B65
    classDef external fill:#E3ECFA,color:#163B65,stroke:#6489BB

    class F framework
    class G,H,I,J,K,L external
```

## 3. Périmètre du diagramme

Ce diagramme représente l'architecture cible du framework.

Il ne décrit pas les composants logiciels internes,
les infrastructures de déploiement ni les mécanismes
d'authentification.

Ces éléments seront détaillés dans les diagrammes
Container, Component, Security et Deployment.

## 4. Documents associés

- [Solution Architecture](../../docs/04_solution_architecture.md)
- [Business Requirements](../../docs/01_business_requirements.md)
- [Functional Requirements](../../docs/02_functional_requirements.md)
