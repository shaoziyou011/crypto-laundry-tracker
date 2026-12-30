import networkx as nx
import pandas as pd

class TransactionAnalyzer:
    def __init__(self):
        self.graph = nx.DiGraph()
    def add_transaction(self, from_address, to_address, amount, timestamp):
        self.graph.add_edge(from_address, to_address, amount=amount, timestamp=timestamp)
    def analyze_path(self, start_address, end_address, max_depth=10):
        try:
            paths = list(nx.shortest_simple_paths(self.graph, start_address, end_address, cutoff=max_depth))
            return paths
        except nx.NetworkXNoPath:
            return []
    def detect_anomalies(self, threshold=10000):
        anomalies = []
        for u, v, data in self.graph.edges(data=True):
            if data.get('amount', 0) > threshold:
                anomalies.append((u, v, data))
        return anomalies
