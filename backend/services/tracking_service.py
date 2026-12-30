from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
from io import StringIO
import networkx as nx
import csv

from algorithms.risk_potential_tracker import (
    ComprehensiveRiskPotential, dynamic_path_mining, calculate_transfer_probability
)
from models.graph_model import MockDataGenerator, TemporalGraph

router = APIRouter(prefix="/api/v1", tags=["tracking"])

# 全局缓存：存储导入的图数据
_imported_data: Dict[str, Any] = {
    "graph": None,
    "transactions": None,
    "blacklist": [],
    "exchanges": [],
    "imported_at": None,
    "tx_count": 0
}

class TrackRequest(BaseModel):
    """追踪请求模型"""
    start_node: str = Field(..., description="起始节点 ID")
    time_window: int = Field(5, ge=1, le=24, description="时间窗口数量")

class PathNode(BaseModel):
    """路径节点模型"""
    node_id: str = Field(..., description="节点 ID")
    risk_potential: float = Field(..., ge=0, le=1, description="风险势能")
    probability_to_next: float = Field(..., ge=0, le=1, description="到下一个节点的转移概率")

class TrackResponse(BaseModel):
    """追踪响应模型"""
    start_node: str = Field(..., description="起始节点")
    path: List[PathNode] = Field(..., description="追踪路径")
    visualization_data: Dict[str, Any] = Field(..., description="可视化数据")

class ImportResponse(BaseModel):
    """导入响应模型"""
    message: str = Field(..., description="导入结果消息")
    tx_count: int = Field(..., description="交易条数")
    node_count: int = Field(..., description="节点数")
    edge_count: int = Field(..., description="边数")
    imported_at: datetime = Field(..., description="导入时间")

def _build_graph_from_transactions(rows: List[Dict[str, str]]) -> tuple:
    """
    从 CSV 行字典列表构建 NetworkX 图和交易字典
    CSV 格式: from_address, to_address, amount, timestamp
    """
    graph = nx.DiGraph()
    transactions: Dict[str, List[Dict[str, Any]]] = {}

    for row in rows:
        source = str(row['from_address']).strip()
        target = str(row['to_address']).strip()
        amount = float(row['amount'])
        ts_raw = str(row['timestamp']).strip()

        try:
            ts = datetime.fromisoformat(ts_raw)
        except ValueError:
            ts = datetime.now()

        if graph.has_edge(source, target):
            graph[source][target]['amount'] += amount
        else:
            graph.add_edge(source, target, amount=amount, timestamp=ts)

        tx_record = {
            "from_address": source,
            "to_address": target,
            "amount": amount,
            "timestamp": ts
        }

        if source not in transactions:
            transactions[source] = []
        transactions[source].append(tx_record)

        if target not in transactions:
            transactions[target] = []
        transactions[target].append(tx_record)

    return graph, transactions

@router.post("/import", response_model=ImportResponse)
async def import_transactions(file: UploadFile = File(...)):
    """
    导入交易数据（CSV 文件）
    CSV 格式: from_address, to_address, amount, timestamp
    导入后会缓存图数据，供 /track 接口使用
    """
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="仅支持 CSV 文件")

    try:
        content = await file.read()
        text = content.decode('utf-8')
        reader = csv.DictReader(StringIO(text))

        required_cols = {'from_address', 'to_address', 'amount', 'timestamp'}
        if not reader.fieldnames or not required_cols.issubset(set(reader.fieldnames)):
            raise HTTPException(
                status_code=400,
                detail=f"CSV 缺少必要列: {required_cols - set(reader.fieldnames or [])}"
            )

        rows = list(reader)
        if not rows:
            raise HTTPException(status_code=400, detail="CSV 文件为空")

        graph, transactions = _build_graph_from_transactions(rows)

        # 使用 MockDataGenerator 提供默认黑名单和交易所列表
        generator = MockDataGenerator()

        # 缓存到全局变量
        _imported_data["graph"] = graph
        _imported_data["transactions"] = transactions
        _imported_data["blacklist"] = generator.blacklist
        _imported_data["exchanges"] = generator.exchanges
        _imported_data["imported_at"] = datetime.now()
        _imported_data["tx_count"] = len(rows)

        return ImportResponse(
            message="导入成功，图数据已缓存",
            tx_count=len(rows),
            node_count=graph.number_of_nodes(),
            edge_count=graph.number_of_edges(),
            imported_at=_imported_data["imported_at"]
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"导入失败: {str(e)}")

@router.get("/import/status")
async def import_status():
    """查看当前缓存状态"""
    if _imported_data["graph"] is None:
        return {"status": "no_data", "message": "尚未导入交易数据，将使用模拟数据"}
    return {
        "status": "ready",
        "tx_count": _imported_data["tx_count"],
        "node_count": _imported_data["graph"].number_of_nodes(),
        "edge_count": _imported_data["graph"].number_of_edges(),
        "imported_at": _imported_data["imported_at"]
    }

def _get_or_build_graph() -> tuple:
    """
    获取图数据：优先使用已导入的缓存，否则回退到模拟数据
    返回: (graph, transactions, blacklist, exchanges)
    """
    if _imported_data["graph"] is not None:
        return (
            _imported_data["graph"],
            _imported_data["transactions"],
            _imported_data["blacklist"],
            _imported_data["exchanges"]
        )

    # 回退到模拟数据
    generator = MockDataGenerator()
    start_time = datetime.now()
    temporal_graph = generator.generate_complex_money_laundering_path(start_time)

    graph = nx.DiGraph()
    transactions = {}

    for snapshot in temporal_graph.snapshots:
        for edge in snapshot.edges:
            graph.add_edge(
                edge.source,
                edge.target,
                amount=edge.amount,
                timestamp=edge.timestamp
            )

            if edge.source not in transactions:
                transactions[edge.source] = []
            transactions[edge.source].append({
                "from_address": edge.source,
                "to_address": edge.target,
                "amount": edge.amount,
                "timestamp": edge.timestamp
            })

            if edge.target not in transactions:
                transactions[edge.target] = []
            transactions[edge.target].append({
                "from_address": edge.source,
                "to_address": edge.target,
                "amount": edge.amount,
                "timestamp": edge.timestamp
            })

    return graph, transactions, generator.blacklist, generator.exchanges

@router.post("/track", response_model=TrackResponse)
async def track_funds(request: TrackRequest):
    """
    资金追踪接口
    根据起始节点和时间窗口，追踪资金流动路径
    优先使用已导入的交易数据，否则使用模拟数据
    """
    try:
        graph, transactions, blacklist, exchanges = _get_or_build_graph()

        if request.start_node not in graph:
            raise HTTPException(
                status_code=404,
                detail=f"起始节点 '{request.start_node}' 不在图中。可用节点: {list(graph.nodes())[:10]}"
            )

        crp_calculator = ComprehensiveRiskPotential()

        path = dynamic_path_mining(
            request.start_node,
            graph,
            crp_calculator,
            transactions,
            blacklist,
            exchanges,
            max_depth=10
        )

        if not path:
            raise HTTPException(status_code=404, detail="未找到追踪路径")

        path_nodes = []
        for i, node in enumerate(path):
            node_transactions = transactions.get(node, [])
            risk_potential = crp_calculator.calculate(
                node, node_transactions, graph, blacklist, exchanges
            )

            probability_to_next = 0.0
            if i < len(path) - 1:
                next_node = path[i + 1]
                probability_to_next = calculate_transfer_probability(
                    node, next_node, graph, crp_calculator,
                    transactions, blacklist, exchanges
                )

            path_nodes.append(PathNode(
                node_id=node,
                risk_potential=min(risk_potential, 1.0),
                probability_to_next=probability_to_next
            ))

        visualization_data = {"nodes": [], "edges": []}

        for node in path:
            node_transactions = transactions.get(node, [])
            risk_potential = crp_calculator.calculate(
                node, node_transactions, graph, blacklist, exchanges
            )
            visualization_data["nodes"].append({
                "id": node,
                "name": node,
                "crp": min(risk_potential, 1.0),
                "is_in_path": True
            })

        for i in range(len(path) - 1):
            source = path[i]
            target = path[i + 1]
            edge_data = graph.get_edge_data(source, target)
            amount = edge_data.get('amount', 0) if edge_data else 0
            probability = calculate_transfer_probability(
                source, target, graph, crp_calculator,
                transactions, blacklist, exchanges
            )
            visualization_data["edges"].append({
                "source": source,
                "target": target,
                "amount": amount,
                "probability": probability,
                "is_in_path": True
            })

        for node in graph.nodes():
            if node not in path:
                node_transactions = transactions.get(node, [])
                risk_potential = crp_calculator.calculate(
                    node, node_transactions, graph, blacklist, exchanges
                )
                visualization_data["nodes"].append({
                    "id": node,
                    "name": node,
                    "crp": min(risk_potential, 1.0),
                    "is_in_path": False
                })

        for source, target, data in graph.edges(data=True):
            if source not in path or target not in path:
                visualization_data["edges"].append({
                    "source": source,
                    "target": target,
                    "amount": data.get('amount', 0),
                    "probability": 0.5,
                    "is_in_path": False
                })

        return TrackResponse(
            start_node=request.start_node,
            path=path_nodes,
            visualization_data=visualization_data
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"追踪失败: {str(e)}")
