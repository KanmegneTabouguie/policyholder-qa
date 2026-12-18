export const project = {
  fr: {
    info: [
      [
        'Système',
        'Le modèle sélectionne un risque parmi ceux du contrat. Le registre local simule un système de gestion des contrats. Langfuse peut recevoir les traces si le traçage est configuré.',
        'src/policyholder_qa/app.py',
      ],
      [
        'Ports et adaptateurs',
        'Chaque colonne relie un adaptateur à son interface. Le domaine reste indépendant des services externes.',
        'src/policyholder_qa/application/ports.py',
      ],
      [
        'Parcours',
        'Sélectionnez une étape. Dans le graphe, reason et call_tool peuvent se répéter. La lecture initiale précède le graphe et le contrôle de la réponse proposée intervient dans reason.',
        'src/policyholder_qa/infrastructure/graph.py',
      ],
      [
        'Séquence',
        'Exemple de vol au-dessus du sous-plafond. Les échanges avec le modèle sont omis pour isoler le rôle de la clause et du montant.',
        'src/policyholder_qa/infrastructure/graph.py',
      ],
      [
        'Évaluation',
        'Les tests hors ligne imposent les actions. En ligne, les décisions du modèle varient. Pour un risque absent, le scénario peut accepter une abstention ou un transfert à un humain.',
        'tests/test_eval.py',
      ],
      [
        'Sécurité',
        'Parcours d’une réponse positive. La clause est obligatoire. Si le contrat est inactif ou si le montant dépasse le plafond, une personne doit examiner le cas.',
        'src/policyholder_qa/application/guard.py',
      ],
    ],
    steps: [
      [
        'get_policy',
        'Le numéro identifie le contrat. Sans dossier, la réponse est une abstention avant tout appel au modèle.',
        'src/policyholder_qa/infrastructure/policy_fixtures.py',
      ],
      [
        'reason',
        'Le modèle reçoit les risques du contrat et les observations précédentes. Les étapes et les tokens sont limités.',
        'src/policyholder_qa/infrastructure/graph.py',
      ],
      [
        'call_tool',
        'Le registre rend un statut et, si disponible, une clause. Un risque inconnu entraîne une abstention. Sinon la boucle reprend.',
        'src/policyholder_qa/infrastructure/graph.py',
      ],
      [
        'guard',
        'Le contrôle retrouve un verdict compatible et une clause dans les résultats. Pour une garantie positive, le contrat et le plafond doivent aussi permettre la réponse.',
        'src/policyholder_qa/application/guard.py',
      ],
    ],
    stats: [
      ['12', 'Scénarios en ligne'],
      ['3', 'Répétitions par cas'],
      ['0%', 'Réponses fausses observées'],
      ['50%', 'Abstention ou transfert'],
    ],
    tags: ['Python', 'LangGraph', 'LiteLLM', 'Langfuse'],
    translated: true,
    system: [
      'Streamlit',
      'Policyholder QA',
      'LiteLLM',
      'Contrats JSON',
      'Langfuse',
    ],
    flow: 'Question sur un contrat',
    ports: [
      ['LlmPort', 'LiteLLMReason', 'ScriptedLlm'],
      ['PolicyPort', 'FixturePolicyPort', 'get_coverage'],
      ['TracePort', 'LangfuseTrace', 'NullTrace'],
    ],
    hero: 'LangGraph',
    domain: 'PolicyQuestion · CoverageVerdict · Citation',
    core: 'AnswerQuestion → guard()',
    security: [
      'Risque connu',
      'Clause trouvée',
      'Contrat actif et payé',
      'Plafond respecté',
    ],
    ev: [
      'Hors ligne',
      'Modèle réel',
      'ScriptedLlm',
      'guard()',
      'pytest',
      '12 × 3',
      'evals/scorers.py',
      'RESULTS.md',
    ],
    seq: [
      'Streamlit',
      'Answerer',
      'PolicyPort',
      'PolicyQuestion',
      'get_coverage',
      'Clause + plafond',
      'escalate',
    ],
    brief:
      'Un vol peut être couvert alors que le montant réclamé dépasse le sous-plafond. Dans ce cas, le dossier part en revue. Les 36 essais avec un modèle réel ont utilisé des contrats de démonstration.',
    subtitle:
      'Une boucle ReAct pour chercher la clause et des règles Python pour accepter la réponse ou passer la main.',
    evidence: 'evals/RESULTS.md',
    proof: 'streamlit',
  },
  en: {
    info: [
      [
        'System',
        'The model selects a peril from those in the policy. Local records stand in for a policy administration system. Langfuse can receive traces when configured.',
        'src/policyholder_qa/app.py',
      ],
      [
        'Ports and adapters',
        'Each column connects an adapter with its interface. Domain rules stay independent of external services.',
        'src/policyholder_qa/application/ports.py',
      ],
      [
        'Workflow',
        'Select a stage. The graph can repeat reason and call_tool. The initial lookup precedes the graph. The guard checks a proposed answer inside reason.',
        'src/policyholder_qa/infrastructure/graph.py',
      ],
      [
        'Sequence',
        'A theft claim exceeds its sublimit. Model turns are omitted to isolate the role of the clause and amount.',
        'src/policyholder_qa/infrastructure/graph.py',
      ],
      [
        'Evaluation',
        'Offline tests script the actions. Online, model choices vary. An absent peril can allow either abstention or escalation under the scenario rubric.',
        'tests/test_eval.py',
      ],
      [
        'Security',
        'Path to a positive answer. A clause is required. An inactive policy or a claim above the limit calls for human review.',
        'src/policyholder_qa/application/guard.py',
      ],
    ],
    steps: [
      [
        'get_policy',
        'The ID selects the policy. If no record exists, the workflow abstains before calling the model.',
        'src/policyholder_qa/infrastructure/policy_fixtures.py',
      ],
      [
        'reason',
        'The model receives the policy perils and previous observations. Step and token limits bound the loop.',
        'src/policyholder_qa/infrastructure/graph.py',
      ],
      [
        'call_tool',
        'The registry returns a status and a clause when available. An unknown peril triggers abstention. Otherwise the loop resumes.',
        'src/policyholder_qa/infrastructure/graph.py',
      ],
      [
        'guard',
        'The guard looks for a matching verdict and clause in the results. An affirmative coverage answer also requires policy and limit checks.',
        'src/policyholder_qa/application/guard.py',
      ],
    ],
    stats: [
      ['12', 'Live scenarios'],
      ['3', 'Runs per case'],
      ['0%', 'Observed false answers'],
      ['50%', 'Abstention or handoff'],
    ],
    tags: ['Python', 'LangGraph', 'LiteLLM', 'Langfuse'],
    translated: true,
    system: [
      'Streamlit',
      'Policyholder QA',
      'LiteLLM',
      'JSON policies',
      'Langfuse',
    ],
    flow: 'Coverage question',
    ports: [
      ['LlmPort', 'LiteLLMReason', 'ScriptedLlm'],
      ['PolicyPort', 'FixturePolicyPort', 'get_coverage'],
      ['TracePort', 'LangfuseTrace', 'NullTrace'],
    ],
    hero: 'LangGraph',
    domain: 'PolicyQuestion · CoverageVerdict · Citation',
    core: 'AnswerQuestion → guard()',
    security: [
      'Known peril',
      'Clause found',
      'Active and paid',
      'Within limit',
    ],
    ev: [
      'Offline',
      'Live model',
      'ScriptedLlm',
      'guard()',
      'pytest',
      '12 × 3',
      'evals/scorers.py',
      'RESULTS.md',
    ],
    seq: [
      'Streamlit',
      'Answerer',
      'PolicyPort',
      'PolicyQuestion',
      'get_coverage',
      'Clause + cap',
      'escalate',
    ],
    brief:
      'Theft can be covered while the claim exceeds a sublimit. That case goes to review. All 36 live-model runs used demonstration policies.',
    subtitle:
      'A ReAct loop finds the clause. Python checks the answer and decides when to hand off.',
    evidence: 'evals/RESULTS.md',
    proof: 'streamlit',
  },
}
