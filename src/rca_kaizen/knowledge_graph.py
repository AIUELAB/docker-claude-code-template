"""
RCA-Kaizen Loop: 知識グラフエンジン

失敗パターン、根本原因、対策の関係性をグラフ構造で管理し、
推論・推薦を実現
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    import networkx as nx
    from networkx.algorithms import community

    NETWORKX_AVAILABLE = True
except ImportError:
    NETWORKX_AVAILABLE = False
    nx = None

from .failure_detector import FailureEvent
from .ml_analyzer import RCAInsight

logger = logging.getLogger(__name__)


class KnowledgeGraph:
    """失敗パターンと対策の知識グラフ"""

    def __init__(self, project_root: Path) -> None:
        if not NETWORKX_AVAILABLE:
            raise ImportError(
                "NetworkX is required for KnowledgeGraph. " "Install with: pip install networkx"
            )

        self.project_root = project_root
        self.graph = nx.DiGraph()
        self.graph_file = project_root / ".rca_kaizen" / "knowledge_graph.json"
        self.graph_file.parent.mkdir(parents=True, exist_ok=True)

        # グラフを読み込み
        self._load_graph()

    def add_failure(self, event: FailureEvent, insight: RCAInsight | None = None) -> str:
        """失敗イベントをグラフに追加"""

        failure_id = f"failure_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # 失敗ノードを追加
        self.graph.add_node(
            failure_id,
            node_type="failure",
            title=event.title,
            description=event.description,
            category=event.category.value,
            severity=event.severity.value,
            timestamp=datetime.now().isoformat(),
            affected_modules=event.affected_modules or [],
        )

        # カテゴリーノードを追加（存在しない場合）
        category_id = f"category_{event.category.value}"
        if not self.graph.has_node(category_id):
            self.graph.add_node(category_id, node_type="category", name=event.category.value)

        # カテゴリーへのエッジ
        self.graph.add_edge(failure_id, category_id, relation="belongs_to")

        # 根本原因を追加
        if insight and insight.root_causes:
            for i, cause in enumerate(insight.root_causes):
                cause_id = f"cause_{failure_id}_{i}"
                self.graph.add_node(
                    cause_id,
                    node_type="root_cause",
                    description=cause,
                    confidence=insight.confidence,
                )
                self.graph.add_edge(failure_id, cause_id, relation="has_cause")

        # 対策を追加
        if insight and insight.suggested_actions:
            for i, action in enumerate(insight.suggested_actions):
                action_id = f"action_{failure_id}_{i}"
                self.graph.add_node(
                    action_id,
                    node_type="countermeasure",
                    description=action,
                )
                self.graph.add_edge(
                    cause_id if insight.root_causes else failure_id,
                    action_id,
                    relation="resolved_by",
                )

        # グラフを保存
        self._save_graph()

        logger.info(f"Added failure to knowledge graph: {failure_id}")
        return failure_id

    def find_related_failures(self, failure_id: str, max_depth: int = 3) -> list[dict[str, Any]]:
        """関連する失敗を検索"""

        if not self.graph.has_node(failure_id):
            return []

        related = []

        # 同じカテゴリーの失敗を検索
        for successor in self.graph.successors(failure_id):
            if self.graph.nodes[successor].get("node_type") == "category":
                # このカテゴリーに属する他の失敗を検索
                for node in self.graph.nodes():
                    if (
                        node != failure_id
                        and self.graph.nodes[node].get("node_type") == "failure"
                        and self.graph.has_edge(node, successor)
                    ):
                        related.append(
                            {"id": node, "relation": "same_category", **self.graph.nodes[node]}
                        )

        # 共通の根本原因を持つ失敗を検索
        failure_causes = set()
        for successor in self.graph.successors(failure_id):
            if self.graph.nodes[successor].get("node_type") == "root_cause":
                failure_causes.add(self.graph.nodes[successor].get("description", ""))

        for node in self.graph.nodes():
            if node != failure_id and self.graph.nodes[node].get("node_type") == "failure":
                node_causes = set()
                for successor in self.graph.successors(node):
                    if self.graph.nodes[successor].get("node_type") == "root_cause":
                        node_causes.add(self.graph.nodes[successor].get("description", ""))

                # 共通原因があるか
                common_causes = failure_causes & node_causes
                if common_causes:
                    related.append(
                        {
                            "id": node,
                            "relation": "common_cause",
                            "common_causes": list(common_causes),
                            **self.graph.nodes[node],
                        }
                    )

        return related

    def recommend_countermeasures(
        self, event: FailureEvent, top_k: int = 5
    ) -> list[dict[str, Any]]:
        """対策を推薦"""

        recommendations = []

        # カテゴリーが一致する失敗を検索
        category_id = f"category_{event.category.value}"

        if self.graph.has_node(category_id):
            # このカテゴリーの失敗を取得
            category_failures = [
                node
                for node in self.graph.predecessors(category_id)
                if self.graph.nodes[node].get("node_type") == "failure"
            ]

            # 各失敗の対策を収集
            action_scores: dict[str, float] = {}

            for failure_id in category_failures:
                failure_severity = self.graph.nodes[failure_id].get("severity", "P3_LOW")

                # 対策を検索
                for successor in self.graph.successors(failure_id):
                    if self.graph.nodes[successor].get("node_type") == "root_cause":
                        for action_node in self.graph.successors(successor):
                            if self.graph.nodes[action_node].get("node_type") == "countermeasure":
                                action_desc = self.graph.nodes[action_node].get("description", "")

                                # スコアリング（深刻度で重み付け）
                                severity_weight = {
                                    "P0_CRITICAL": 1.0,
                                    "P1_HIGH": 0.8,
                                    "P2_MEDIUM": 0.6,
                                    "P3_LOW": 0.4,
                                }.get(failure_severity, 0.5)

                                action_scores[action_desc] = (
                                    action_scores.get(action_desc, 0.0) + severity_weight
                                )

            # スコアでソート
            sorted_actions = sorted(action_scores.items(), key=lambda x: x[1], reverse=True)

            # 推薦リストを作成
            for action, score in sorted_actions[:top_k]:
                recommendations.append(
                    {
                        "action": action,
                        "score": score,
                        "confidence": min(score / len(category_failures), 1.0)
                        if category_failures
                        else 0.0,
                    }
                )

        logger.info(f"Generated {len(recommendations)} countermeasure recommendations")
        return recommendations

    def detect_patterns(self) -> list[dict[str, Any]]:
        """失敗パターンを検出"""

        patterns = []

        # コミュニティ検出（密結合した失敗グループを特定）
        if len(self.graph.nodes()) > 5:
            try:
                # Louvain法でコミュニティ検出
                undirected_graph = self.graph.to_undirected()
                communities_generator = community.greedy_modularity_communities(undirected_graph)
                communities_list = list(communities_generator)

                for i, comm in enumerate(communities_list):
                    # 失敗ノードのみ抽出
                    failures = [
                        node
                        for node in comm
                        if self.graph.nodes[node].get("node_type") == "failure"
                    ]

                    if len(failures) >= 2:
                        # 共通の特徴を抽出
                        categories = set()
                        severities = set()

                        for failure in failures:
                            categories.add(self.graph.nodes[failure].get("category"))
                            severities.add(self.graph.nodes[failure].get("severity"))

                        patterns.append(
                            {
                                "pattern_id": f"pattern_{i}",
                                "failures": failures,
                                "size": len(failures),
                                "common_categories": list(categories),
                                "common_severities": list(severities),
                            }
                        )

            except Exception as e:
                logger.warning(f"Community detection failed: {e}")

        # 頻出する根本原因を検出
        cause_frequency: dict[str, int] = {}

        for node in self.graph.nodes():
            if self.graph.nodes[node].get("node_type") == "root_cause":
                cause_desc = self.graph.nodes[node].get("description", "")
                cause_frequency[cause_desc] = cause_frequency.get(cause_desc, 0) + 1

        # 頻度が高い原因（3回以上）をパターンとして追加
        for cause, freq in cause_frequency.items():
            if freq >= 3:
                patterns.append(
                    {
                        "pattern_id": f"frequent_cause_{cause[:20]}",
                        "type": "frequent_root_cause",
                        "description": cause,
                        "frequency": freq,
                    }
                )

        logger.info(f"Detected {len(patterns)} failure patterns")
        return patterns

    def get_graph_stats(self) -> dict[str, Any]:
        """グラフ統計を取得"""

        stats = {
            "total_nodes": self.graph.number_of_nodes(),
            "total_edges": self.graph.number_of_edges(),
            "failures": sum(
                1
                for node in self.graph.nodes()
                if self.graph.nodes[node].get("node_type") == "failure"
            ),
            "root_causes": sum(
                1
                for node in self.graph.nodes()
                if self.graph.nodes[node].get("node_type") == "root_cause"
            ),
            "countermeasures": sum(
                1
                for node in self.graph.nodes()
                if self.graph.nodes[node].get("node_type") == "countermeasure"
            ),
            "categories": sum(
                1
                for node in self.graph.nodes()
                if self.graph.nodes[node].get("node_type") == "category"
            ),
        }

        # 密度（エッジ数 / 可能な最大エッジ数）
        if self.graph.number_of_nodes() > 1:
            stats["density"] = nx.density(self.graph)

        # 平均次数
        if self.graph.number_of_nodes() > 0:
            stats["avg_degree"] = (
                sum(dict(self.graph.degree()).values()) / self.graph.number_of_nodes()
            )

        return stats

    def _save_graph(self) -> None:
        """グラフをJSONファイルに保存"""

        graph_data = {
            "nodes": [{"id": node, **self.graph.nodes[node]} for node in self.graph.nodes()],
            "edges": [
                {"source": u, "target": v, **self.graph.edges[u, v]} for u, v in self.graph.edges()
            ],
            "metadata": {
                "last_updated": datetime.now().isoformat(),
                "version": "2.0.0",
            },
        }

        with open(self.graph_file, "w") as f:
            json.dump(graph_data, f, indent=2, ensure_ascii=False)

    def _load_graph(self) -> None:
        """JSONファイルからグラフを読み込み"""

        if not self.graph_file.exists():
            logger.info("No existing knowledge graph found, creating new one")
            return

        try:
            with open(self.graph_file) as f:
                graph_data = json.load(f)

            # ノードを追加
            for node_data in graph_data.get("nodes", []):
                node_id = node_data.pop("id")
                self.graph.add_node(node_id, **node_data)

            # エッジを追加
            for edge_data in graph_data.get("edges", []):
                source = edge_data.pop("source")
                target = edge_data.pop("target")
                self.graph.add_edge(source, target, **edge_data)

            logger.info(f"Loaded knowledge graph with {self.graph.number_of_nodes()} nodes")

        except Exception as e:
            logger.error(f"Failed to load knowledge graph: {e}")


def create_knowledge_graph(project_root: Path | None = None) -> KnowledgeGraph:
    """KnowledgeGraphのファクトリ関数"""

    if project_root is None:
        project_root = Path.cwd()

    return KnowledgeGraph(project_root)
