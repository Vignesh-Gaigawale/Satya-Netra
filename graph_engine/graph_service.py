import re

import networkx as nx
from neo4j import GraphDatabase


class GraphService:
    def __init__(self, config):
        self.config = config

    def build_from_posts(self, posts):
        graph = nx.DiGraph()
        for post in posts:
            user_id = f"user:{post.author_id}"
            post_id = f"post:{post.external_id}"
            graph.add_node(user_id, kind="user", label=post.author_name or post.author_id)
            graph.add_node(post_id, kind="post", label=(post.text or "")[:60], risk=0)
            graph.add_edge(user_id, post_id, kind="authored")
            for mention in re.findall(r"@(\w+)", post.raw.get("text", post.text or "")):
                mentioned = f"user:{mention}"
                graph.add_node(mentioned, kind="user", label=mention)
                graph.add_edge(user_id, mentioned, kind="mentions")
            for tag in post.hashtags or []:
                tag_id = f"tag:{tag}"
                graph.add_node(tag_id, kind="hashtag", label=tag)
                graph.add_edge(post_id, tag_id, kind="uses")
        return graph

    def compute_metrics(self, graph):
        pagerank = nx.pagerank(graph) if graph.number_of_nodes() else {}
        components = list(nx.weakly_connected_components(graph)) if graph.number_of_nodes() else []
        top = sorted(pagerank.items(), key=lambda item: item[1], reverse=True)[:10]
        return {
            "nodes": graph.number_of_nodes(),
            "edges": graph.number_of_edges(),
            "components": len(components),
            "topInfluencers": [{"id": node, "score": round(score, 4)} for node, score in top],
        }

    def communities(self, graph):
        if graph.number_of_nodes() == 0:
            return {"communities": [], "nodes": [], "edges": []}
        undirected = graph.to_undirected()
        communities = list(nx.community.louvain_communities(undirected, seed=42))
        community_index = {}
        for idx, community in enumerate(communities):
            for node in community:
                community_index[node] = idx
        return {
            "communities": [{"id": idx, "size": len(nodes)} for idx, nodes in enumerate(communities)],
            "nodes": [
                {"id": node, "label": data.get("label", node), "kind": data.get("kind"), "community": community_index.get(node, 0)}
                for node, data in graph.nodes(data=True)
            ],
            "edges": [{"source": a, "target": b, "kind": data.get("kind")} for a, b, data in graph.edges(data=True)],
        }

    def sync_to_neo4j(self, posts):
        try:
            driver = GraphDatabase.driver(
                self.config["NEO4J_URI"],
                auth=(self.config["NEO4J_USER"], self.config["NEO4J_PASSWORD"]),
                connection_timeout=3,
            )
            with driver.session() as session:
                for post in posts:
                    session.execute_write(self._merge_post, post)
            driver.close()
            return True
        except Exception:
            return False

    @staticmethod
    def _merge_post(tx, post):
        tx.run(
            """
            MERGE (u:User {id: $author_id})
            SET u.name = $author_name
            MERGE (p:Post {id: $post_id})
            SET p.text = $text, p.platform = $platform
            MERGE (u)-[:AUTHORED]->(p)
            """,
            author_id=post.author_id,
            author_name=post.author_name,
            post_id=post.external_id,
            text=post.text,
            platform=post.platform,
        )
        for tag in post.hashtags or []:
            tx.run(
                """
                MATCH (p:Post {id: $post_id})
                MERGE (h:Hashtag {name: $tag})
                MERGE (p)-[:USES]->(h)
                """,
                post_id=post.external_id,
                tag=tag,
            )
