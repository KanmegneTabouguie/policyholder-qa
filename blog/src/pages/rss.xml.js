import rss from '@astrojs/rss';

// Single-post feed for the policyholder-qa article. Consumed by the
// portfolio (kanmegne.com/en/blog), which aggregates this feed alongside others
// and renders each <item> as a card linking back to the full post here.
export function GET(context) {
  return rss({
    title: 'Andre Kanmegne — Engineering notes',
    description:
      "Notes d'ingénierie : IA, génie logiciel, sécurité et plateforme, expliquées simplement.",
    site: context.site,
    items: [
      {
        title: "Un assistant qui vérifie la garantie avant de répondre",
        description: "Une boucle ReAct pour chercher la clause et des règles Python pour accepter la réponse ou passer la main.",
        pubDate: new Date('2026-12-11'),
        link: '/policyholder-qa/',
        categories: ['ai', 'evaluation', 'insurance', 'react', 'langgraph'],
        content: `
          <p>Suis-je couvert est une question dont la mauvaise reponse a de vraies consequences. J'ai
          construit un agent IA qui y repond en se basant sur la police de l'assure, en citant la
          clause, et qui prefere escalader vers un humain plutot que d'inventer une couverture.</p>
          <p>Le principe : le verdict couvert ou pas couvert est une recherche deterministe dans le
          dossier de la police, pas une opinion du modele ; le modele choisit quel risque consulter
          et explique le resultat, un garde-fou en code refuse toute affirmation non adossee a cette
          recherche. Et couvert n'est jamais une propriete du risque seul : cela depend du risque, de
          la police en vigueur (active et payee) et du plafond de la garantie. Une prime impayee ou
          un sinistre au-dessus du plafond escalade vers un humain.</p>
          <p>La metrique qui compte est le taux de fausse reponse, avec un seuil de zero verifie a
          chaque build. En conditions reelles (12 scenarios, 3 repetitions) : 0 pour cent de fausse
          reponse, 100 pour cent d'exactitude et de citation. L'evaluation live a meme revele un
          comportement que l'offline ne pouvait pas voir, et la bonne decision a ete de le documenter
          et non de gonfler le chiffre. Tout est public et open source.</p>
        `,
      },
    ],
  });
}
