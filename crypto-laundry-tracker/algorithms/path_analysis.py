import networkx as nx
import pandas as pd
from typing import List, Dict, Any

class PathAnalyzer:
    def __init__(self):
        self.graph = nx.DiGraph()
    def load_transactions(self, transactions: List[Dict[str, Any]]):
        for tx in transactions:
            self.graph.add_edge(
                tx['from_address'],
                tx['to_address'],
                amount=tx['amount'],
                timestamp=tx['timestamp']
            )
    def find_shortest_paths(self, start_address: str, end_address: str, max_depth: int = 10) -> List[List[str]]:
        """找到两个地址之间的最短路径"""
        try:
            paths = list(nx.shortest_simple_paths(self.graph, start_address, end_address, cutoff=max_depth))
            return paths
        except nx.NetworkXNoPath:
            return []
    def find_all_paths(self, start_address: str, end_address: str, max_depth: int = 10) -> List[List[str]]:
        """找到两个地址之间的所有路径"""
        try:
            paths = []
            for path in nx.all_simple_paths(self.graph, start_address, end_address, cutoff=max_depth):
                paths.append(path)
            return paths
        except nx.NetworkXNoPath:
            return []
    def calculate_path_risk(self, path: List[str]) -> float:
        """计算路径的风险分数"""
        risk_score = 0.0
        for i in range(len(path) - 1):
            edge_data = self.graph.get_edge_data(path[i], path[i+1])
            if edge_data:
                amount = edge_data.get('amount', 0)
                # 金额越大，风险越高
                risk_score += amount / 1000
        return risk_score
