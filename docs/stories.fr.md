# Stories — Assistant Q&R assuré (#3)

- **Rôle BMAD :** Scrum Master (backlog shardé)
- **Projet :** #3 · mono-agent · Policy Admin
- **Date :** 2026-12-10 · **Statut :** brouillon
- **Entrées :** [prd.fr.md](prd.fr.md) · [architecture.fr.md](architecture.fr.md) · **Version anglaise :** [stories.md](stories.md)

Groupées par épique (E0-E9). Chaque story a des critères d'acceptation (CA) et un lien **Trace** vers
une exigence PRD ou décision d'architecture. `★` = **MVP** (PRD §4 : question de couverture mono-tour
→ réponse citée déterministe, ou abstention + escalade).

## Vue d'ensemble
| Épique | Thème |
|------|-------|
| E0 | Fondations & CI |
| E1 | Outils police + fixtures |
| E2 | Boucle ReAct (raison/action/observation) |
| E3 | Couverture déterministe + explication + citations |
| E4 | Validation péril + abstention |
| E5 | Interprétatif + self-consistency + escalade |
| E6 | Mémoire de session |
| E7 | Tracing + budget |
| E8 | Évaluation (barrière offline + online) |
| E9 | Chat Streamlit |

**MVP :** S0.1, S0.2, S1.1, S1.2, S2.1, S2.2, S2.3, S3.1, S3.2, S4.1, S4.2, S7.2, S8.1, S8.2, S9.1.

## E0 — Fondations & CI
- ★ **S0.1** Scaffold (uv, hexagonal `domain/application/infrastructure`, ruff + mypy --strict + pytest verts). *Trace :* NFR9.
- ★ **S0.2** Barrière CI (ruff + mypy + pytest, + sécurité comme #1/#2). *Trace :* NFR9.
- **S0.3** Settings env (LiteLLM, Langfuse, Redis, plafond tokens, tier `tier-premium`) ; aucun secret ; `.env.example`. *Trace :* AD10.

## E1 — Outils police + fixtures
- ★ **S1.1** **KB = fixtures structurées, stand-in du Policy Admin System de l'assureur** (dans la vraie vie la couverture est lue depuis des données police structurées via API, **pas** parsée depuis des PDF — le RAG documentaire = #10). `policies/*.json` : par `policy_id` → produit, **périls en ensemble fermé**, par péril `{verdict: couvert|pas-couvert|conditional, clause_ref, exclusion?}`, `franchise`, `date_renouvellement`. 3-5 polices, couverture/exclusions variées, **synthétiques (aucune PII réelle)**. *Trace :* §5, AD2.
- ★ **S1.2** `PolicyPort` + adaptateur : `get_policy`, **`get_coverage` (verdict déterministe + clause, missing_fact optionnel)** ; testé unitairement sur fixtures. *Trace :* AD2, FR4.
- **S1.3** `get_product_info` (explication IPID générique) — **post-MVP** (inutile pour les réponses de couverture spécifiques à la police). *Trace :* §5.

## E2 — Boucle ReAct
- ★ **S2.1** Contrats domaine : `PolicyQuestion`, `Answer`, `CoverageVerdict`, `Citation` + règles grounding/abstention (pas de verdict sans citation). Pur, testé. *Trace :* §5, AD2.
- ★ **S2.2** **Boucle ReAct** LangGraph (Reason → Act → Observe → Guard, bornée). Un run `LlmPort` scripté se termine par chaque sortie (réponse / abstention / escalade). *Trace :* FR2, AD1.
- ★ **S2.3** Nœud Reason (le modèle choisit l'action ; biais **escalade-dans-le-doute**) ; le texte d'outil n'entre jamais dans les instructions (test). *Trace :* FR2, FR9, AD8.

## E3 — Couverture déterministe + explication + citations
- ★ **S3.1** **Garde-fou** : accepter une réponse `couvert/pas-couvert` **seulement si** un résultat `get_coverage` pour un péril validé est dans la trajectoire (avec clause) ; **tout non-adossé (dont l'interprétatif) → escalade** — c'est *la* détection interprétatif (sans brouillon au MVP). *Trace :* FR7, AD2, AD3.
- ★ **S3.2** Nœud Explain (temp 0) : formuler le verdict + **citer la clause** ; aucun fait absent du verdict. *Trace :* FR4, AD5.

## E4 — Validation péril + abstention
- ★ **S4.1** Valider le péril extrait contre l'**ensemble fermé** → inconnu/ambigu → **abstention**, jamais deviner. *Trace :* FR4, AD4.
- ★ **S4.2** Abstention/escalade : émettre `QuestionEscalatedToHuman` avec un `reason` ; rien d'affirmé. *Trace :* FR6.

## E5 — Interprétatif + self-consistency + escalade
- **S5.1** **Agrégateur** self-consistency (pur : N verdicts échantillonnés → accord métadonnée). *Trace :* AD7.
- **S5.2** Chemin interprétatif : **ajoute le brouillon advisory** aux escalades — N échantillons (temp > 0) → brouillon + accord ; toujours **escalade** (jamais affirmer). (Le MVP escalade déjà l'interprétatif via S3.1 sans brouillon.) *Trace :* FR5, AD3, AD5.

## E6 — Mémoire de session
- **S6.1** `MemoryPort` + adaptateur Redis (contexte de session) ; no-op si Redis absent. *Trace :* FR8.
- **S6.2** Résolution de suivi + **re-grounding** : résoudre le `policy_id` depuis la mémoire ; **re-grounder la couverture via `get_coverage` à chaque tour, jamais depuis la mémoire** ; si la police est **ambiguë/non résolue → re-confirmer avec l'utilisateur ou s'abstenir** (ne pas deviner). *Trace :* FR8, AD6.

## E7 — Tracing + budget
- ★ **S7.1** `TracePort` + Langfuse : une trace/requête (étapes, appels d'outils, échantillons, accord, tokens) ; no-op si absent. *Trace :* FR10, NFR8.
- ★ **S7.2** **BudgetGuard** (plafond tokens) + max-étapes : dépassement → stop + escalade. *Trace :* NFR4.

## E8 — Évaluation
- ★ **S8.1** Golden dataset (~12-15, PRD §9) : factuel couvert/pas, `conditional`→escalade, clause-manquante/péril-inconnu/hors-police/id-invalide → abstention, interprétatif → escalade, injection, suivi. *Trace :* §9.
- ★ **S8.2** **Barrière offline** (déterministe : routage-vers-lookup, validation péril, abstention, conditional→escalade, citation, mémoire-non-source) avec **taux de fausse réponse = 0** en hard gate sur les chemins déterministes. *Trace :* NFR1, §9.
- **S8.3** **Éval online** (vrai modèle : brouillon interprétatif + accord self-consistency + taux de fausse réponse sur les chemins modèle) ; opt-in ; écrit `evals/RESULTS.md`. *Trace :* §9.

## E9 — Chat Streamlit
- ★ **S9.1** Chat local minimal : question + `policy_id` → réponse citée groundée **ou** avis d'escalade ; étiquette **expliqué par IA / sourcé police**. *Trace :* FR11.
- **S9.2** UX d'escalade + transparence : afficher « escaladé vers un humain » + le brouillon advisory ; chat multi-tour. *Trace :* FR11, §8.

## Séquence suggérée
1. **Fondations :** S0.1 → S0.2 → S0.3.
2. **Outils + cœur :** S1.1 → S1.2 → S2.1 → S2.2 → S2.3.
3. **Réponse sûre (MVP) :** S3.1 → S3.2 → S4.1 → S4.2 → S7.2 → S8.1 → S8.2 → S7.1 → S9.1. **MVP fait.**
4. **Interprétatif + mémoire :** S5.1 → S5.2 → S6.1 → S6.2.
5. **Éval online + finition :** S8.3 → S9.2.

## Réutilisation de #2
La frontière contenu-non-fiable (AD8), l'adaptateur LiteLLM (AD10) et le budget guard sont
**copiés/adaptés dans #3 maintenant** (pas encore une lib partagée) ; une lib « agent-spine »
partagée sera extraite plus tard, au **troisième** consommateur (règle de trois) — évite une
abstraction prématurée sur deux projets.

## Suite (BMAD)
Dev + QA par story dans un dépôt dédié `policyholder-qa`, derrière la barrière CI (S0.2) ; les ADR
(AD1-AD10) écrits en fichiers `docs/adr/` au fil de l'implémentation, comme #1/#2.
