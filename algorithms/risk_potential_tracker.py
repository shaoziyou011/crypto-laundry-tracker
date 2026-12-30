import numpy as np
import networkx as nx
from typing import List, Dict, Any, Optional
import math

"""
基于时序图模型的加密资产洗钱路径识别与追踪对策研究
对应论文中的核心算法实现
"""

# 多维异常特征计算函数（对应论文 3.3 节）
def calculate_periodicity_anomaly(transactions: List[Dict[str, Any]]) -> float:
    """
    计算交易周期异常度（变异系数 CV）
    公式：CV = 标准差 / 平均值
    对应论文 3.3 节中的周期异常度计算
    
    参数:
        transactions: 交易列表，每个交易包含 timestamp 字段
    返回:
        float: 周期异常度，值越大表示异常程度越高
    """
    if len(transactions) < 2:
        return 0.0
    
    # 计算时间间隔
    timestamps = sorted([tx['timestamp'].timestamp() for tx in transactions])
    intervals = [timestamps[i] - timestamps[i-1] for i in range(1, len(timestamps))]
    
    if len(intervals) == 0:
        return 0.0
    
    mean_interval = np.mean(intervals)
    std_interval = np.std(intervals)
    
    # 避免除以零
    if mean_interval == 0:
        return 0.0
    
    # 变异系数
    cv = std_interval / mean_interval
    return cv

def calculate_peak_anomaly(transactions: List[Dict[str, Any]]) -> float:
    """
    计算交易峰值异常度（Z-score）
    公式：Z = (x - μ) / σ
    对应论文 3.3 节中的峰值异常度计算
    
    参数:
        transactions: 交易列表，每个交易包含 amount 字段
    返回:
        float: 峰值异常度，值越大表示异常程度越高
    """
    if len(transactions) < 2:
        return 0.0
    
    amounts = [tx['amount'] for tx in transactions]
    mean_amount = np.mean(amounts)
    std_amount = np.std(amounts)
    
    # 避免除以零
    if std_amount == 0:
        return 0.0
    
    # 计算每个交易的 Z-score，取最大值作为异常度
    z_scores = [abs((amount - mean_amount) / std_amount) for amount in amounts]
    return max(z_scores)

def calculate_path_complexity(graph: nx.DiGraph, node: str) -> float:
    """
    计算资金路径曲折度（平均跳数）
    对应论文 3.3 节中的路径复杂度计算
    
    参数:
        graph: 交易图
        node: 目标节点
    返回:
        float: 路径曲折度，值越大表示路径越复杂
    """
    # 计算从该节点到其他所有可达节点的平均跳数
    try:
        lengths = []
        for target in graph.nodes():
            if node != target:
                try:
                    length = nx.shortest_path_length(graph, node, target)
                    lengths.append(length)
                except nx.NetworkXNoPath:
                    pass
        
        if len(lengths) == 0:
            return 0.0
        
        return np.mean(lengths)
    except Exception:
        return 0.0

def calculate_risk_association(node: str, blacklist: List[str], graph: nx.DiGraph) -> float:
    """
    计算高风险关联度（与黑名单交互占比）
    对应论文 3.3 节中的高风险关联度计算
    
    参数:
        node: 目标节点
        blacklist: 黑名单地址列表
        graph: 交易图
    返回:
        float: 高风险关联度，值越大表示与黑名单关联越紧密
    """
    # 计算该节点与黑名单地址的交互次数
    total_transactions = 0
    blacklist_transactions = 0
    
    # 检查出度
    for neighbor in graph.successors(node):
        total_transactions += 1
        if neighbor in blacklist:
            blacklist_transactions += 1
    
    # 检查入度
    for neighbor in graph.predecessors(node):
        total_transactions += 1
        if neighbor in blacklist:
            blacklist_transactions += 1
    
    if total_transactions == 0:
        return 0.0
    
    return blacklist_transactions / total_transactions

def calculate_exchange_activity(node: str, exchanges: List[str], graph: nx.DiGraph) -> float:
    """
    计算跨交易所活跃度
    对应论文 3.3 节中的跨交易所活跃度计算
    
    参数:
        node: 目标节点
        exchanges: 交易所地址列表
        graph: 交易图
    返回:
        float: 跨交易所活跃度，值越大表示跨交易所活动越频繁
    """
    # 计算该节点与不同交易所的交互次数
    exchange_interactions = set()
    
    # 检查出度
    for neighbor in graph.successors(node):
        if neighbor in exchanges:
            exchange_interactions.add(neighbor)
    
    # 检查入度
    for neighbor in graph.predecessors(node):
        if neighbor in exchanges:
            exchange_interactions.add(neighbor)
    
    # 跨交易所活跃度 = 交互的交易所数量
    return len(exchange_interactions)

# 综合风险势能 (CRP) 计算类
class ComprehensiveRiskPotential:
    """
    综合风险势能计算类
    公式：P(v,t) = Σ(wk * fk(v,t))，其中 k 为上述 5 个特征
    对应论文 3.4 节中的综合风险势能计算
    """
    def __init__(self, weights: Optional[Dict[str, float]] = None):
        """
        初始化综合风险势能计算器
        
        参数:
            weights: 各特征的权重字典，默认为均等权重
        """
        # 默认权重
        self.default_weights = {
            'periodicity_anomaly': 0.2,
            'peak_anomaly': 0.2,
            'path_complexity': 0.2,
            'risk_association': 0.2,
            'exchange_activity': 0.2
        }
        
        self.weights = weights if weights else self.default_weights
    
    def calculate(self, node: str, transactions: List[Dict[str, Any]], 
                  graph: nx.DiGraph, blacklist: List[str], exchanges: List[str]) -> float:
        """
        计算节点的综合风险势能
        
        参数:
            node: 目标节点
            transactions: 该节点的交易列表
            graph: 交易图
            blacklist: 黑名单地址列表
            exchanges: 交易所地址列表
        返回:
            float: 综合风险势能值
        """
        # 计算各特征值
        periodicity_anomaly = calculate_periodicity_anomaly(transactions)
        peak_anomaly = calculate_peak_anomaly(transactions)
        path_complexity = calculate_path_complexity(graph, node)
        risk_association = calculate_risk_association(node, blacklist, graph)
        exchange_activity = calculate_exchange_activity(node, exchanges, graph)
        
        # 计算加权和
        crp = (
            self.weights['periodicity_anomaly'] * periodicity_anomaly +
            self.weights['peak_anomaly'] * peak_anomaly +
            self.weights['path_complexity'] * path_complexity +
            self.weights['risk_association'] * risk_association +
            self.weights['exchange_activity'] * exchange_activity
        )
        
        return crp
    
    def update_weights(self, new_weights: Dict[str, float]):
        """
        更新权重
        
        参数:
            new_weights: 新的权重字典
        """
        self.weights.update(new_weights)

# 资金转移概率与路径挖掘算法（对应论文 3.5 节）
def calculate_transfer_probability(v: str, u: str, graph: nx.DiGraph, 
                                 crp_calculator: ComprehensiveRiskPotential, 
                                 transactions: Dict[str, List[Dict[str, Any]]],
                                 blacklist: List[str], exchanges: List[str],
                                 beta: float = 0.5, gamma: float = 0.5) -> float:
    """
    计算资金转移概率
    公式：ϕ(v→u,t) = Sigmoid(β*(P(v)-P(u)) + γ*log(amount))
    对应论文 3.5 节中的资金转移概率计算
    
    参数:
        v: 源节点
        u: 目标节点
        graph: 交易图
        crp_calculator: 综合风险势能计算器
        transactions: 各节点的交易字典
        blacklist: 黑名单地址列表
        exchanges: 交易所地址列表
        beta: 风险势能权重参数
        gamma: 交易金额权重参数
    返回:
        float: 资金转移概率
    """
    # 计算风险势能差
    p_v = crp_calculator.calculate(v, transactions.get(v, []), graph, blacklist, exchanges)
    p_u = crp_calculator.calculate(u, transactions.get(u, []), graph, blacklist, exchanges)
    
    # 获取交易金额
    edge_data = graph.get_edge_data(v, u)
    amount = edge_data.get('amount', 1) if edge_data else 1
    
    # 计算转移概率
    log_amount = math.log(max(amount, 1))  # 避免 log(0)
    value = beta * (p_v - p_u) + gamma * log_amount
    
    # Sigmoid 函数
    sigmoid = 1 / (1 + math.exp(-value))
    return sigmoid

def dynamic_path_mining(start_node: str, graph: nx.DiGraph, 
                       crp_calculator: ComprehensiveRiskPotential, 
                       transactions: Dict[str, List[Dict[str, Any]]],
                       blacklist: List[str], exchanges: List[str],
                       max_depth: int = 10) -> List[str]:
    """
    动态路径挖掘算法
    使用贪心策略寻找概率乘积最大的路径 (argmax ∏ ϕ)
    对应论文 3.5 节中的路径挖掘算法
    
    说明：
        由于每步转移概率 ϕ ∈ (0,1)，概率乘积 ∏ ϕ 会随路径增长而单调递减。
        因此"概率乘积最大的路径"应理解为一条贪心游走路径：每一步在当前节点的
        所有出边中，选择转移概率 ϕ 最大的邻居继续前进，直到到达汇点（无出边）
        或达到最大深度。这样得到的路径即为 argmax 贪心路径。
    
    参数:
        start_node: 起始节点
        graph: 交易图
        crp_calculator: 综合风险势能计算器
        transactions: 各节点的交易字典
        blacklist: 黑名单地址列表
        exchanges: 交易所地址列表
        max_depth: 最大路径深度
    返回:
        List[str]: 贪心策略下概率乘积最大的路径
    """
    if start_node not in graph:
        return [start_node]
    
    path = [start_node]
    current_node = start_node
    visited = {start_node}
    
    for _ in range(max_depth - 1):
        # 找出当前节点所有未访问的出边邻居
        unvisited_neighbors = [
            neighbor for neighbor in graph.successors(current_node)
            if neighbor not in visited
        ]
        
        # 没有可继续的邻居，到达汇点，停止
        if not unvisited_neighbors:
            break
        
        # 在所有出边中选择转移概率 ϕ 最大的邻居（贪心）
        best_neighbor = None
        best_transfer_prob = -1.0
        
        for neighbor in unvisited_neighbors:
            transfer_prob = calculate_transfer_probability(
                current_node, neighbor, graph, crp_calculator,
                transactions, blacklist, exchanges
            )
            if transfer_prob > best_transfer_prob:
                best_transfer_prob = transfer_prob
                best_neighbor = neighbor
        
        # 沿最优边前进
        path.append(best_neighbor)
        visited.add(best_neighbor)
        current_node = best_neighbor
    
    return path
