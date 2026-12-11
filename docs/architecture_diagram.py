"""Generate the system-design diagram (docs/architecture.png) with icons.

Reproduce: uv run --with diagrams python docs/architecture_diagram.py
Needs the graphviz 'dot' binary (brew install graphviz).
"""

from diagrams import Cluster, Diagram, Edge
from diagrams.generic.storage import Storage
from diagrams.onprem.client import Users
from diagrams.onprem.inmemory import Redis
from diagrams.onprem.monitoring import Grafana
from diagrams.onprem.network import Nginx
from diagrams.programming.language import Python

graph_attr = {
    "bgcolor": "white",
    "fontname": "Helvetica",
    "fontsize": "11",
    "pad": "0.5",
    "nodesep": "0.7",
    "ranksep": "1.0",
}
node_attr = {"fontname": "Helvetica", "fontsize": "11", "fontcolor": "#202124"}
edge_attr = {"fontname": "Helvetica", "fontsize": "10", "color": "#5f6368", "fontcolor": "#5f6368"}

with Diagram(
    "policyholder-qa: system design",
    filename="docs/architecture",
    outformat="png",
    show=False,
    direction="LR",
    graph_attr=graph_attr,
    node_attr=node_attr,
    edge_attr=edge_attr,
):
    host = Users("Policyholder\nStreamlit chat")
    gateway = Nginx("LiteLLM gateway\nClaude tiers (EU)")
    memory = Redis("Session memory")
    trace = Grafana("Langfuse\ntracing")

    with Cluster("policyholder-qa (ReAct agent, LangGraph)"):
        agent = Python("Reason + guard\n(deterministic rails)")
        tools = Storage("Policy tools\nfixtures (PAS stand-in)")
        agent >> Edge(label="get_policy / get_coverage") >> tools

    host >> Edge(label="question + policy_id") >> agent
    agent >> Edge(label="reason, forced tool-call (temp 0)") >> gateway
    agent >> Edge(style="dashed", label="session context") >> memory
    agent >> Edge(style="dashed", label="spans / tokens") >> trace
    agent >> Edge(label="grounded cited answer OR escalate") >> host
