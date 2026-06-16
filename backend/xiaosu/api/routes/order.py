"""
内部 Mock API - 订单查询
供 Agent 工具调用
"""
import json
import os
from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/api/internal", tags=["internal"])

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")


@router.get("/orders")
async def get_orders(
    start_date: str = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: str = Query(None, description="结束日期 YYYY-MM-DD"),
):
    """查询订单数据"""
    try:
        with open(os.path.join(DATA_DIR, "orders.json"), "r", encoding="utf-8") as f:
            orders = json.load(f)

        # 按日期范围过滤
        if start_date:
            orders = [item for item in orders if item.get("date", "") >= start_date]
        if end_date:
            orders = [item for item in orders if item.get("date", "") <= end_date]

        # 计算汇总
        total_amount = sum(item.get("amount", 0) for item in orders)
        completed_count = sum(1 for item in orders if item.get("status") == "已完成")
        refund_count = sum(1 for item in orders if item.get("status") == "已退款")

        return {
            "success": True,
            "data": {
                "total_orders": len(orders),
                "total_amount": total_amount,
                "completed_count": completed_count,
                "refund_count": refund_count,
                "records": orders,
            },
            "message": "",
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
