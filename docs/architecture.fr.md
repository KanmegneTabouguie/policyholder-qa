# Architecture — Assistant Q&R assuré (#3)

- **Rôle BMAD :** Architect (HLD + décisions clés)
- **Projet :** #3 · mono-agent · Policy Admin · bâti sur #2
- **Date :** 2026-12-10 · **Statut :** brouillon
- **Entrées :** [prd.fr.md](prd.fr.md) · [project-brief.md](project-brief.md) · **Version anglaise :** [architecture.md](architecture.md)

## 1. Contexte

```mermaid
flowchart LR
  U["Assuré<br/>chat Streamlit local"] -->|"question + policy_id"| A(("Agent Q&R<br/>ReAct, LangGraph"))
  A -->|"get_policy / get_coverage / get_product_info"| P["Outils police<br/>sur fixtures de polices"]
  A -->|"chat / échantillons self-consistency"| L["Gateway LiteLLM<br/>tiers Claude, UE"]
  A -->|"contexte de session"| R["Redis<br/>mémoire de session"]
  A -->|"spans, tokens, accord"| T["Langfuse"]
  A -->|"réponse groundée OU escalade"| U
```
Les outils MCP de #1 sont optionnels (seulement si une question nécessite des données de risque).

## 2. Drivers d'architecture (issus du PRD)

| Driver | Conséquence |
|--------|-------------|
| Pas d'hallucination de couverture (sécurité) | le **verdict couvert/pas-couvert est un lookup déterministe** ; le LLM explique + cite seulement |
| Le péril qui alimente le lookup est dérivé du modèle | **le valider contre l'ensemble fermé de la police** ; inconnu/ambigu → abstention |
| L'interprétation de couverture est territoire humain | **interprétatif → toujours escalade** (brouillon advisory), jamais affirmé |
| Le conditional dépend d'un fait manquant | **ne jamais affirmer couvert** → poser le fait ou escalader, en citant l'exclusion |
| Fiabilité du raisonnement interprétatif | **self-consistency** (N échantillons) — interprétatif seulement (coût) |
| La mémoire ne doit pas devenir source de vérité | mémoire = contexte conversationnel ; **re-grounder chaque affirmation de couverture** |
| Texte de police non fiable | frontière observations (de #2) : le texte de police est une donnée, jamais une instruction |
| Observable + évaluable | trace Langfuse/requête ; barrière d'éval offline déterministe + online |

## 3. Style : hexagonal (ports & adaptateurs)
Le cœur (domaine + application) ignore LangGraph/LiteLLM/Redis/Streamlit.
- **domain/** — `PolicyQuestion`, `Answer` (verdict/citations/escalated), `CoverageVerdict`, objets
  de valeur police, et les **règles de grounding + abstention** (pas de verdict sans citation ;
  péril inconnu → abstention ; interprétatif/conditional → escalade). Pur.
- **application/** — ports (`LlmPort`, `PolicyPort`, `MemoryPort`, `TracePort`, `ClockPort`) + le
  use-case `AnswerQuestion` (routage + chemin factuel + chemin interprétatif + escalade) + un
  agrégateur self-consistency (pur : à partir de N verdicts échantillonnés, calcule l'accord).
- **infrastructure/** — graphe LangGraph, adaptateur LiteLLM (explication temp 0 / self-consistency
  temp > 0), adaptateur fixtures police, mémoire Redis, tracer Langfuse.

## 4. La boucle ReAct

Une seule boucle **raison → action → observation** pilote l'agent ; les outils police (dont
`get_coverage`) sont des outils que le **modèle choisit**, pas un pipeline câblé. La sécurité vient
de **garde-fous code autour de la boucle**, pas du retrait de la liberté de l'agent — donc c'est du
vrai ReAct **et** c'est sûr.

```mermaid
stateDiagram-v2
  [*] --> ReadMemory
  ReadMemory --> Reason
  Reason --> Act: appeler un outil police
  Act --> Observe
  Observe --> Reason: continuer (ReAct)
  Reason --> Guard: proposer une réponse
  Reason --> Abstain: péril inconnu / pas de clause
  Guard --> Answer: verdict adossé à un get_coverage validé (+ clause)
  Guard --> Escalate: interprétatif / conditional / non adossé
  Answer --> [*]: réponse groundée et citée
  Escalate --> [*]: brouillon advisory (self-consistency) pour un humain
  Abstain --> [*]: escalade vers un humain
```

| Nœud | Responsabilité | Port |
|------|----------------|------|
| **Reason** | le modèle choisit la prochaine action (appeler un outil · proposer une réponse · escalader) ; **biaisé vers l'escalade dans le doute** | `LlmPort` |
| **Act** | appeler l'outil choisi ; avant `get_coverage`, le péril est **validé contre l'ensemble fermé** (code) → inconnu → abstention | `PolicyPort` + domaine |
| **Observe** | ajouter le résultat à la trajectoire comme **donnée non fiable**, jamais une instruction | domaine |
| **Guard** (garde-fou code) | accepter une réponse `couvert`/`pas-couvert` **seulement si** un résultat `get_coverage` pour un péril validé est dans la trajectoire, **avec sa clause** ; `conditional` et interprétatif → toujours Escalate. Deux gates déterministes de plus sur une réponse *affirmative* : la police doit être **en vigueur** (active + payée), et un montant réclamé ne doit pas dépasser le **plafond contraignant** (`sub_limit` sinon `limit`) → sinon Escalate | domaine |
| **Escalate** | construire un **brouillon advisory** via self-consistency (N échantillons, temp > 0) + **accord en métadonnée** (pas un gate) ; émettre `QuestionEscalatedToHuman` | `LlmPort` + agrégateur |

**Garde-fous (code, pas le modèle) :** un verdict doit être **adossé à un résultat `get_coverage`** —
le modèle ne peut pas affirmer une couverture qu'il n'a pas consultée ; péril validé ou abstention ;
`conditional`/interprétatif → escalade ; un **BudgetGuard** (plafond tokens, comme #2) + max-étapes
bornent la boucle. La **mémoire** est lue à l'entrée (résoudre le `policy_id` d'un suivi) et écrite à
la sortie — contexte conversationnel seulement ; **toute affirmation de couverture est re-groundée
via `get_coverage`, jamais depuis la mémoire**.

## 5. Contrats de données
- **PolicyQuestion** : `text`, `policy_id`, `session_id?`, `claim_amount?` (montant structuré
  optionnel réclamé — comparé au plafond contraignant par le guard).
- **Policy** (fixtures = stand-in PAS) : `status` (active/lapsed/cancelled), `payment_status`
  (paid/overdue), `deductible`, `renewal_date`, `product`, et `perils` (ensemble fermé) — chaque
  péril portant verdict + clause + exclusion + structure de paiement (`limit`, `sub_limit`,
  `deductible` par péril). `in_force` = active **et** payée.
- **CoverageVerdict** (de `get_coverage`) : `covered | not_covered | conditional`, `clause`,
  `missing_fact` optionnel, plus `limit / sub_limit / deductible` et un `binding_cap` = `sub_limit`
  sinon `limit`. *Note de périmètre : stand-in à réalisme moyen — statut/paiement + plafonds par
  péril sont modélisés (ils déclenchent de vraies escalades), mais avenants, versioning, grand
  livre de primes et gros volume sont hors périmètre (intégration PAS réelle / RAG documentaire =
  Projet #10).*
- **Answer** : cf. §5 du PRD (verdict dont `abstain`/`escalate`, citations, accord, escalated, motif).

## 6. Décisions clés (résumé ADR)

| # | Décision | Pourquoi |
|---|----------|-----|
| AD1 | Orchestration **LangGraph** | justifiée par une **vraie boucle ReAct cyclique** + état/mémoire conversationnel + fan-out self-consistency — un vrai besoin (contrairement à la boucle simple de #2) |
| AD2 | **Verdict de couverture déterministe ; le LLM explique** | rend « pas d'hallucination de couverture » structurel (leçon #2) |
| AD3 | **Couverture interprétative → toujours escalade** | l'interprétation est territoire humain (alerte-pas-décision, leçon #1) |
| AD4 | **Valider le péril extrait contre l'ensemble fermé** | le déterminisme ne vaut que son entrée ; inconnu → abstention |
| AD5 | **Split de température : 0 pour l'explication, > 0 pour self-consistency** | la self-consistency a besoin de diversité ; le fait reste déterministe (scope l'AD-0010 de #2) |
| AD6 | **La mémoire n'est pas une source de grounding** | re-grounder chaque affirmation ; évite l'empoisonnement de mémoire |
| AD7 | **Self-consistency seulement sur l'interprétatif** | FinOps : ne pas payer N× sur un lookup déterministe |
| AD8 | **Frontière contenu-non-fiable** (de #2) | le texte libre de police est une donnée, jamais une instruction |
| AD9 | **Éval offline déterministe + online** | gater l'abstention/escalade déterministe ; mesurer les chemins modèle online |
| AD10 | **Gateway LiteLLM** (de #2) | routing, budget, UE, aucune clé dans le dépôt |

Chacune devient un court fichier ADR à l'implémentation (comme `docs/adr/` de #1/#2).

## 7. Sécurité / threat model (STRIDE-lite)
| Menace | Mitigation |
|--------|------------|
| **Injection de prompt** via texte de police | frontière observations (AD8) ; le texte n'entre jamais dans les instructions |
| **Fausse réponse** (mauvais péril → verdict faussement sûr) | valider le péril contre l'ensemble fermé → abstention (AD4) |
| **Hallucination sur conditional** | jamais affirmer couvert sur `conditional` ; poser ou escalader |
| **Empoisonnement de mémoire** | mémoire non source de vérité ; re-grounding à chaque tour (AD6) |
| **Déni de portefeuille** | budget guard + cap N self-consistency (AD7) |

## 8. AI Act & supervision
Risque limité (transparence). Preuves : étiquette de transparence (UI) · supervision humaine
(interprétatif + conditional escaladent toujours) · grounding (verdict déterministe + citation) ·
minimisation des données + frontière contenu-non-fiable. Note formelle dans le threat model.

## 9. Testabilité & évaluation
- **Offline (déterministe, barrière CI) :** routage-vers-lookup, validation du péril, abstention,
  conditional → escalade, vérifs de citations, mémoire-non-source — via fixtures + `LlmPort` scripté.
- **Online (local/opt-in) :** qualité du brouillon interprétatif + accord self-consistency avec le
  vrai modèle ; taux de fausse réponse mesuré sur les chemins modèle.
- Unités pures : règles grounding/abstention, agrégateur self-consistency.

## 10. Suite (BMAD)
Stories shardées par épique : E0 scaffold/CI · E1 outils police + fixtures · E2 graphe ReAct +
routage · E3 couverture déterministe + explication + citations · E4 validation péril + abstention ·
E5 interprétatif + self-consistency + escalade · E6 mémoire de session · E7 Langfuse + budget ·
E8 éval (barrière offline + online) · E9 chat Streamlit. Probablement son propre dépôt `policyholder-qa`.
