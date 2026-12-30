import pandas as pd
import numpy as np
from typing import List, Dict, Any

class AnomalyDetector:
    def __init__(self, threshold: float = 10000):
        self.threshold = threshold
        self.transaction_history = []
    def add_transaction(self, transaction: Dict[str, Any]):
        self.transaction_history.append(transaction)
    def detect_anomalies(self) -> List[Dict[str, Any]]:
        """检测异常交易"""
        anomalies = []
        for tx in self.transaction_history:
            if tx.get('amount', 0) > self.threshold:
                anomalies.append(tx)
        return anomalies
    def detect_pattern_anomalies(self) -> List[Dict[str, Any]]:
        """检测模式异常"""
        if len(self.transaction_history) < 3:
            return []
        
        df = pd.DataFrame(self.transaction_history)
        amount_mean = df['amount'].mean()
        amount_std = df['amount'].std()
        
        anomalies = []
        for _, tx in df.iterrows():
            z_score = abs((tx['amount'] - amount_mean) / amount_std)
            if z_score > 2.0:  # 超过2个标准差视为异常
                anomalies.append(tx.to_dict())
        
        return anomalies
    def detect_frequent_transactions(self, min_count: int = 5, time_window: int = 3600) -> List[Dict[str, Any]]:
        """检测频繁交易"""
        if len(self.transaction_history) < min_count:
            return []
        
        # 简单实现：统计每个地址对的交易次数
        address_pairs = {}
        for tx in self.transaction_history:
            pair = (tx['from_address'], tx['to_address'])
            if pair not in address_pairs:
                address_pairs[pair] = 0
            address_pairs[pair] += 1
        
        anomalies = []
        for pair, count in address_pairs.items():
            if count >= min_count:
                # 找到该地址对的所有交易
                pair_transactions = [tx for tx in self.transaction_history 
                                   if (tx['from_address'], tx['to_address']) == pair]
                anomalies.extend(pair_transactions)
        
        return anomalies
