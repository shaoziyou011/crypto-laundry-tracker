from pydantic import BaseModel, Field
from typing import List, Dict, Any
from datetime import datetime, timedelta
import random
import uuid

class NodeEntity(BaseModel):
    """
    交易实体（地址聚类后的实体）
    对应论文 3.2.3 节中的节点实体
    """
    entity_id: str = Field(..., description="实体 ID")
    transaction_history: List[Dict[str, Any]] = Field(default_factory=list, description="交易历史")

class TransactionEdge(BaseModel):
    """
    交易边
    对应论文 3.2.3 节中的边
    """
    source: str = Field(..., description="源节点")
    target: str = Field(..., description="目标节点")
    amount: float = Field(..., gt=0, description="交易金额")
    timestamp: datetime = Field(..., description="交易时间戳")
    is_suspicious: bool = Field(default=False, description="是否可疑")

class TemporalGraphSnapshot(BaseModel):
    """
    时间窗口 t 的图快照
    对应论文 3.2.3 节中的时间窗口图
    """
    nodes: List[NodeEntity] = Field(..., description="节点列表")
    edges: List[TransactionEdge] = Field(..., description="边列表")
    window_time: datetime = Field(..., description="窗口时间")

class TemporalGraph(BaseModel):
    """
    动态时序图 G = {G1, G2, ..., GT}
    对应论文 3.2.3 节中的动态时序图
    """
    snapshots: List[TemporalGraphSnapshot] = Field(default_factory=list, description="时间快照列表")

class MockDataGenerator:
    """
    模拟数据生成器，用于生成测试用的“洗钱路径”数据
    包含周期性转账、跨交易所流动等特征
    """
    def __init__(self):
        self.entities = []
        self.exchanges = []
        self.blacklist = []
        self._initialize_entities()
    
    def _initialize_entities(self):
        """初始化实体、交易所和黑名单"""
        # 创建普通用户实体
        for i in range(5):
            self.entities.append(f"user_{i}")
        
        # 创建交易所实体
        exchanges = ["exchange_binance", "exchange_coinbase", "exchange_huobi"]
        self.exchanges.extend(exchanges)
        self.entities.extend(exchanges)
        
        # 创建黑名单实体
        for i in range(3):
            blacklist_entity = f"blacklist_{i}"
            self.blacklist.append(blacklist_entity)
            self.entities.append(blacklist_entity)
    
    def generate_money_laundering_path(self, start_time: datetime, num_windows: int = 5, window_size: int = 3600):
        """
        生成洗钱路径数据
        
        参数:
            start_time: 开始时间
            num_windows: 时间窗口数量
            window_size: 窗口大小（秒）
        返回:
            TemporalGraph: 动态时序图
        """
        snapshots = []
        
        for i in range(num_windows):
            window_time = start_time + timedelta(seconds=i * window_size)
            nodes = []
            edges = []
            
            # 生成节点
            for entity in self.entities:
                node = NodeEntity(
                    entity_id=entity,
                    transaction_history=[]
                )
                nodes.append(node)
            
            # 生成边
            # 1. 生成周期性转账（每2个窗口一次）
            if i % 2 == 0:
                source = self.entities[0]  # 普通用户
                target = self.entities[1]  # 另一个普通用户
                edge = TransactionEdge(
                    source=source,
                    target=target,
                    amount=random.uniform(100, 1000),
                    timestamp=window_time + timedelta(seconds=random.randint(0, window_size)),
                    is_suspicious=True
                )
                edges.append(edge)
            
            # 2. 生成跨交易所流动
            if i % 3 == 0:
                # 从一个交易所转到另一个交易所
                exchange1 = random.choice(self.exchanges)
                exchange2 = random.choice([e for e in self.exchanges if e != exchange1])
                edge = TransactionEdge(
                    source=exchange1,
                    target=exchange2,
                    amount=random.uniform(1000, 10000),
                    timestamp=window_time + timedelta(seconds=random.randint(0, window_size)),
                    is_suspicious=True
                )
                edges.append(edge)
            
            # 3. 生成与黑名单的交互
            if i % 4 == 0:
                # 从普通用户转到黑名单
                source = random.choice([e for e in self.entities if e not in self.blacklist and e not in self.exchanges])
                target = random.choice(self.blacklist)
                edge = TransactionEdge(
                    source=source,
                    target=target,
                    amount=random.uniform(500, 5000),
                    timestamp=window_time + timedelta(seconds=random.randint(0, window_size)),
                    is_suspicious=True
                )
                edges.append(edge)
            
            # 4. 生成正常交易
            for _ in range(random.randint(2, 5)):
                source = random.choice(self.entities)
                target = random.choice([e for e in self.entities if e != source])
                edge = TransactionEdge(
                    source=source,
                    target=target,
                    amount=random.uniform(10, 500),
                    timestamp=window_time + timedelta(seconds=random.randint(0, window_size)),
                    is_suspicious=False
                )
                edges.append(edge)
            
            # 创建时间快照
            snapshot = TemporalGraphSnapshot(
                nodes=nodes,
                edges=edges,
                window_time=window_time
            )
            snapshots.append(snapshot)
        
        return TemporalGraph(snapshots=snapshots)
    
    def generate_complex_money_laundering_path(self, start_time: datetime):
        """
        生成复杂的洗钱路径，包含多层中转
        
        参数:
            start_time: 开始时间
        返回:
            TemporalGraph: 动态时序图
        """
        snapshots = []
        
        # 创建一个包含5个时间窗口的洗钱路径
        for i in range(5):
            window_time = start_time + timedelta(hours=i)
            nodes = []
            edges = []
            
            # 生成节点
            for entity in self.entities:
                node = NodeEntity(
                    entity_id=entity,
                    transaction_history=[]
                )
                nodes.append(node)
            
            # 生成洗钱路径
            # 路径：普通用户 -> 交易所1 -> 中转账户 -> 交易所2 -> 黑名单
            if i == 0:
                # 第一步：普通用户 -> 交易所1
                edge = TransactionEdge(
                    source=self.entities[0],
                    target=self.exchanges[0],
                    amount=5000.0,
                    timestamp=window_time + timedelta(minutes=30),
                    is_suspicious=False
                )
                edges.append(edge)
            elif i == 1:
                # 第二步：交易所1 -> 中转账户
                edge = TransactionEdge(
                    source=self.exchanges[0],
                    target=self.entities[2],  # 中转账户
                    amount=4950.0,  # 扣除手续费
                    timestamp=window_time + timedelta(minutes=30),
                    is_suspicious=True
                )
                edges.append(edge)
            elif i == 2:
                # 第三步：中转账户 -> 交易所2
                edge = TransactionEdge(
                    source=self.entities[2],
                    target=self.exchanges[1],
                    amount=4900.0,  # 扣除手续费
                    timestamp=window_time + timedelta(minutes=30),
                    is_suspicious=True
                )
                edges.append(edge)
            elif i == 3:
                # 第四步：交易所2 -> 黑名单
                edge = TransactionEdge(
                    source=self.exchanges[1],
                    target=self.blacklist[0],
                    amount=4850.0,  # 扣除手续费
                    timestamp=window_time + timedelta(minutes=30),
                    is_suspicious=True
                )
                edges.append(edge)
            
            # 添加一些干扰交易
            for _ in range(3):
                source = random.choice(self.entities)
                target = random.choice([e for e in self.entities if e != source])
                edge = TransactionEdge(
                    source=source,
                    target=target,
                    amount=random.uniform(10, 100),
                    timestamp=window_time + timedelta(minutes=random.randint(0, 60)),
                    is_suspicious=False
                )
                edges.append(edge)
            
            # 创建时间快照
            snapshot = TemporalGraphSnapshot(
                nodes=nodes,
                edges=edges,
                window_time=window_time
            )
            snapshots.append(snapshot)
        
        return TemporalGraph(snapshots=snapshots)
