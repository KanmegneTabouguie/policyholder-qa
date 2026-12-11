import rss from '@astrojs/rss';

// English feed for the policyholder-qa article. Consumed by the portfolio
// (kanmegne.com/en/blog) for its English locale; links back to the English post.
// The French feed lives at /rss.xml.
export function GET(context) {
  return rss({
    title: 'Andre Kanmegne — Engineering notes',
    description:
      'Engineering notes: AI, software engineering, security and platform, explained simply.',
    site: context.site,
    items: [
      {
        title: 'I built an insurance agent that refuses to guess',
        description:
          "An AI agent that answers a policyholder's questions about their policy, cites the clause, and would rather escalate than assert coverage. The verdict is a deterministic lookup, not the model's opinion. False-answer rate: zero. And what evaluating it live revealed.",
        pubDate: new Date('2026-12-11'),
        link: '/policyholder-qa/en/',
        categories: ['ai', 'evaluation', 'insurance', 'react', 'langgraph'],
        content: `
          <p>Am I covered is a question whose wrong answer has real consequences. I built an AI agent
          that answers it from the policyholder's own policy, citing the clause, and that would
          rather escalate to a human than invent coverage.</p>
          <p>The principle: the covered or not-covered verdict is a deterministic lookup in the policy
          record, not the model's opinion; the model only picks which peril to look up and explains
          the result, and a code guard rejects any assertion not backed by that lookup. And covered
          is never a property of the peril alone: it depends on the peril, the policy being in force
          (active and paid) and the guarantee's cap. An unpaid premium or a claim above the cap
          escalates to a human.</p>
          <p>The metric that matters is the false-answer rate, with a threshold of zero checked on
          every build. Live (12 scenarios, 3 repetitions): 0 percent false answers, 100 percent
          verdict and citation accuracy. The live evaluation even revealed a behaviour the offline
          tests could not see, and the right call was to document it rather than inflate the number.
          It is all public and open source.</p>
        `,
      },
    ],
  });
}
