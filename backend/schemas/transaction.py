from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class TransactionBase(BaseModel):
    from_address: str = Field(..., description="发送地址")
    to_address: str = Field(..., description="接收地址")
    amount: float = Field(..., gt=0, description="交易金额")
    timestamp: datetime = Field(..., description="交易时间戳")

class TransactionCreate(TransactionBase):
    pass

class Transaction(TransactionBase):
    id: int
    
    class Config:
        orm_mode = True

class PathAnalysisRequest(BaseModel):
    start_address: str = Field(..., description="起始地址")
    end_address: str = Field(..., description="目标地址")
    max_depth: int = Field(10, ge=1, le=50, description="最大路径深度")

class PathAnalysisResponse(BaseModel):
    paths: List[List[str]] = Field(..., description="交易路径列表")
    total_paths: int = Field(..., description="路径总数")

class AnomalyDetectionResponse(BaseModel):
    anomalies: List[dict] = Field(..., description="异常交易列表")
    total_anomalies: int = Field(..., description="异常交易总数")
