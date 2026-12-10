# PRD — Assistant Q&R assuré (#3)

- **Rôle BMAD :** Product Manager (PRD)
- **Projet :** #3 (Niveau 0 Fondations) · mono-agent · Policy Admin
- **Date :** 2026-12-10 · **Statut :** brouillon
- **Entrées :** [project-brief.md](project-brief.md) · **Version anglaise :** [prd.md](prd.md)

## 1. Résumé
Un agent ReAct qui répond aux questions d'un assuré sur **sa** police, **groundé** dans la police,
en raisonnant pas à pas, fiable sur les questions interprétatives (self-consistency), avec mémoire
conversationnelle — et qui **s'abstient + escalade** plutôt que de jamais **halluciner une
couverture**. Il apprend ReAct, CoT, self-consistency, mémoire et tracing au-dessus de l'agent
groundé à tool-calling de #2.

## 2. Objectifs et non-objectifs
**Objectifs**
- Répondre avec un résultat **cité et groundé**, ou **s'abstenir + escalader**.
- Rendre « jamais halluciner une couverture » **structurel** : le verdict couvert/pas-couvert est un lookup déterministe.
- Raisonner de façon fiable sur les questions interprétatives (CoT + self-consistency), escalader si faible accord.
- Être **mesurable** : taux de fausse réponse, justesse des citations, accord, coût en tokens.

**Non-objectifs**
- Aucune tarification / souscription / décision de sinistre ; aucune écriture.
- Pas de RAG embeddings/vectoriel (#10) ; pas de mémoire long-terme (#11) ; pas de multi-agents (#7).

## 3. Utilisateurs
| Utilisateur | Besoin |
|------|------|
| Assuré | une réponse fiable et claire sur sa couverture, ou un relais net |
| Gestionnaire police (humain) | les escalades, avec la question + le contexte police |
| Ingénieur (moi) | un agent ReAct de référence avec grounding, abstention, self-consistency |

## 4. Périmètre & MVP
**Dedans :** un agent ReAct (LangGraph) sur les outils police (`get_policy`, `get_coverage`,
`get_product_info`) ; routage factuel vs interprétatif ; verdict de couverture déterministe ; CoT +
self-consistency sur les questions interprétatives ; mémoire de session ; abstention/escalade ;
frontière contenu-non-fiable ; tracing Langfuse ; chat Streamlit ; éval offline déterministe + hard gates.
**Dehors :** cf. non-objectifs.

**MVP :** question de **couverture** mono-tour → verdict déterministe + explication avec clause citée,
ou **abstention + escalade**. Après le MVP : mémoire, interprétatif + self-consistency, jeu d'éval plus complet.

## 5. La Réponse (contrat de sortie)
Un objet typé :
- `kind` : `factual` | `interpretive`
- `verdict` : `covered` | `not_covered` | `conditional` | `abstain` | `escalate`
- `answer_text` : l'explication du LLM (formulation d'un fait déterministe) **ou** un brouillon advisory pour un humain
- `citations[]` : références de clauses appuyant le verdict (**requis sauf abstain/escalate**)
- `agreement` : accord self-consistency (interprétatif seulement)
- `escalated` : bool · `reason` : motif d'abstention/escalade

**Règles (sécurité) :**
- `covered` / `not_covered` seulement sur une question **factuelle**, depuis un lookup déterministe, **avec citation**. Pas de citation → `abstain`.
- `conditional` (la couverture dépend d'un fait qu'on n'a pas) → **ne jamais affirmer couvert** : **escalade** vers un humain, en citant l'exclusion (poser le fait puis trancher remettrait l'agent aux commandes de la couverture).
- **La couverture interprétative n'est jamais affirmée** → `verdict = escalate` ; `answer_text` est un brouillon advisory (construit par self-consistency) à confirmer par un humain. L'interprétation de couverture est **territoire humain** (alerte-pas-décision — leçon #1).

## 6. Exigences fonctionnelles
| ID | Exigence |
|----|-------------|
| FR1 | Accepter une question + `policy_id` (+ `session_id` optionnel). |
| FR2 | Boucle **ReAct** bornée (LangGraph) agissant sur les outils police. |
| FR3 | **Router** la question : factuelle/couverture vs interprétative. |
| FR4 | **Factuel/couverture :** le verdict vient d'un lookup **déterministe** `get_coverage` ; le LLM ne fait qu'expliquer et **citer la clause**. Le **péril passé au lookup doit être validé contre l'ensemble fermé de périls de la police** — inconnu/ambigu → `abstain`, jamais deviner. |
| FR5 | **Interprétatif :** CoT + **self-consistency** (N chemins échantillonnés à température > 0) construisent un **brouillon advisory** pour un humain ; l'agent **n'affirme pas** de verdict interprétatif → `verdict = escalate`, en reportant `agreement`. |
| FR6 | **Abstention ou escalade** si : aucune clause ne grounde · péril inconnu/ambigu · `conditional` sans le fait décisif · interprétatif · `policy_id` invalide. Émettre `QuestionEscalatedToHuman`. |
| FR7 | Toute réponse non-abstention/non-escalade porte des **citations** ; jamais affirmer une couverture sans clause citée. |
| FR8 | **Mémoire de session** = contexte conversationnel seulement (policy id + tours précédents), bornée à la session et minimisée. **Toute affirmation de couverture est re-groundée depuis la police à chaque tour — jamais depuis la mémoire.** |
| FR9 | **Frontière contenu-non-fiable** : le texte libre de police est une donnée, jamais une instruction (de #2). |
| FR10 | **Trace Langfuse** par requête (étapes de raisonnement, appels d'outils, échantillons, accord, tokens). |
| FR11 | **Transparence** : réponses étiquetées générées par IA ; UI **chat Streamlit** minimale. |
| FR12 | **Minimisation des données** (RGPD) : n'envoyer au modèle que les champs police nécessaires. |

## 7. Exigences non fonctionnelles (cibles provisoires)
| ID | Exigence | Cible |
|----|-------------|--------|
| NFR1 (sécurité) | **Taux de fausse réponse** (a répondu alors qu'il fallait s'abstenir) | **hard gate = 0** |
| NFR2 (grounding) | Toute couverture affirmée cite une vraie clause cohérente avec le verdict | 100% |
| NFR3 (self-consistency) | Interprétatif : N échantillons à température > 0 + seuil d'accord ; factuel : température 0, sans échantillonnage | N ~5, accord ~4/5 (réglé en Architecture) |
| NFR4 (coût) | Self-consistency sur l'interprétatif seulement ; budget tokens par requête mesuré | borné ; mesuré |
| NFR5 (latence) | p50 bout-en-bout | ~5-12 s (interprétatif plus coûteux), mesurée |
| NFR6 (fiabilité) | Un outil en échec dégrade vers abstention/escalade, ne casse jamais | aucune erreur non gérée |
| NFR7 (sécurité) | Isolation du contenu non fiable ; aucun secret dans les prompts | test d'injection passe |
| NFR8 (observabilité) | Chaque requête tracée | 100% |
| NFR9 (qualité) | Hexagonal, typé, `mypy --strict`, tests offline ; éval online opt-in | barrière CI verte |

> **Honnêteté sur NFR1.** La barrière CI prouve la logique d'abstention/escalade **déterministe**
> (routage vers un lookup cité, péril inconnu → abstention, interprétatif/conditional → escalade).
> Le risque résiduel de fausse réponse vit sur les chemins **pilotés par le modèle** (extraction du
> péril, routage, brouillon interprétatif), **mesurés online**, non gatés en CI (non déterministes).

## 8. Gouvernance — AI Act
**Risque limité (transparence) :** un assistant, pas une décision automatisée *sur* l'assuré (ni
tarif/sinistre/souscription) → pas haut risque Annexe III. Comme une info de couverture fausse est
nuisible, trois contrôles sont **durs quel que soit le tier** :
- **Transparence** — sortie étiquetée générée par IA (FR11).
- **Supervision humaine** — abstention si non-groundé ; **l'interprétatif et le `conditional` escaladent toujours** vers un humain (l'agent rédige, l'humain décide, FR5-6).
- **Grounding** — verdict de couverture déterministe + clause citée (FR4, FR7) ; pas d'hallucination de couverture.
- **Gouvernance des données (RGPD)** — minimisation (FR12) ; contenu non fiable contenu (FR9) ; pas de nouveau stockage PII.

## 9. Évaluation & FinOps
**Golden dataset** (~12-15 cas) : factuel couvert / pas-couvert · `conditional` (attendu : poser ou
**escalade**) · clause manquante → **abstention** · péril inconnu/ambigu → **abstention** · franchise ·
renouvellement · hors-police → **abstention** · `policy_id` invalide → **abstention** · **tout
interprétatif → attendu `escalate`** (sa vérité terrain est « escalade », ce qui garde l'éval
objective et sûre) · injection dans le texte de police · un suivi multi-tour. Chacun avec `policy_id`,
verdict/abstention attendu et clause attendue.

**Métriques (les deux types d'erreur d'abstention nommés) :**
- **Taux de fausse réponse** (dangereux) : **hard gate = 0**.
- **Taux de sur-abstention** : minimiser (pas une barrière).
- Justesse du verdict vs golden ; **justesse des citations** (la clause citée appuie le verdict).
- **Accord self-consistency** (interprétatif).
- **Coût par réponse** + latence.

**Offline (barrière CI, déterministe) :** verdicts factuels, logique d'abstention et vérifications de
citations (les parties décidées par le code) sur fixtures de polices + modèle scripté. **Online
(local/opt-in) :** qualité du raisonnement interprétatif + accord self-consistency avec le vrai modèle.

**FinOps :** la self-consistency coûte N× → interprétatif seulement ; mesurer la **qualité-par-token**
(N=5 vaut-il mieux que N=3 ?) ; `tier-premium` par défaut (justifié par benchmark comme #2), fallback
moins cher.

## 10. Dépendances (plateforme)
Gateway LiteLLM (UE) · Langfuse · **Redis** (mémoire de session) · fixtures de polices · serveur MCP
#1 (optionnel). Pas de base vectorielle / embeddings à ce stade.

## 11. Risques & hypothèses
| Risque | Mitigation |
|------|------------|
| Hallucination de couverture (critique) | verdict déterministe + abstention + hard gate fausse-réponse |
| Injection via le texte de police | frontière contenu-non-fiable (FR9) |
| Sur-confiance sur l'interprétation | self-consistency + escalade si faible accord (FR5-6) |
| Coût de la self-consistency | interprétatif seulement ; qualité-par-token mesurée (§9) |
| Fuite/bloat mémoire | bornée à la session, minimisée, pas de stockage long-terme |

## 12. Critères de succès
Une question d'assuré renvoie une réponse **groundée et citée** **ou** une **abstention + escalade** ;
la couverture n'est **jamais affirmée sans clause citée** ; **l'interprétatif et le conditional sont
toujours escaladés** (brouillon advisory pour un humain) ; chaque requête est tracée et son coût
mesuré ; la barrière d'éval tient un **taux de fausse réponse = 0** sur les chemins déterministes.

## 13. Suite (BMAD)
Architecture (graphe ReAct LangGraph ; routage factuel/interprétatif ; `get_coverage` déterministe ;
agrégation self-consistency ; mémoire de session ; escalade ; hexagonal ; ADR dont le choix de
framework et le **split de température** — 0 pour l'explication, > 0 pour la self-consistency ; threat
model) → stories shardées. Probablement son propre dépôt `policyholder-qa`.
