from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv

from services.transaction_analyzer import TransactionAnalyzer
from services.tracking_service import router as tracking_router
from schemas.transaction import (
    TransactionCreate, Transaction, PathAnalysisRequest, 
    PathAnalysisResponse, AnomalyDetectionResponse
)

load_dotenv()

analyzer = TransactionAnalyzer()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup code
    print("Starting CryptoLaundryTracker API...")
    # Load sample data or initialize connections
    yield
    # Shutdown code
    print("Shutting down CryptoLaundryTracker API...")

app = FastAPI(
    title="CryptoLaundryTracker API",
    description="加密货币洗钱路径追踪系统 API",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(tracking_router)

@app.post("/api/transactions", response_model=Transaction)
async def create_transaction(transaction: TransactionCreate):
    """创建新的交易记录"""
    analyzer.add_transaction(
        transaction.from_address,
        transaction.to_address,
        transaction.amount,
        transaction.timestamp
    )
    # In a real application, you would save to database and return with ID
    return Transaction(
        id=1,  # Placeholder
        **transaction.model_dump()
    )

@app.post("/api/analyze/path", response_model=PathAnalysisResponse)
async def analyze_path(request: PathAnalysisRequest):
    """分析两个地址之间的交易路径"""
    paths = analyzer.analyze_path(
        request.start_address,
        request.end_address,
        request.max_depth
    )
    return PathAnalysisResponse(
        paths=paths,
        total_paths=len(paths)
    )

@app.get("/api/analyze/anomalies", response_model=AnomalyDetectionResponse)
async def detect_anomalies(threshold: float = 10000):
    """检测异常交易"""
    anomalies = analyzer.detect_anomalies(threshold)
    anomaly_list = [
        {
            "from_address": u,
            "to_address": v,
            "amount": data.get("amount"),
            "timestamp": data.get("timestamp")
        }
        for u, v, data in anomalies
    ]
    return AnomalyDetectionResponse(
        anomalies=anomaly_list,
        total_anomalies=len(anomaly_list)
    )

@app.get("/")
async def root():
    """返回前端页面"""
    frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "preview.html")
    return FileResponse(frontend_path)

@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}

frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", "8000")),
        reload=os.getenv("API_DEBUG", "True").lower() == "true"
    )
