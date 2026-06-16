"""
内部 Mock API - 考勤查询
供 Agent 工具调用
"""
import json
import os
from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/api/internal", tags=["internal"])

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")


@router.get("/attendance")
async def get_attendance(
    emp_id: str = Query(..., description="员工 ID"),
    start_date: str = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: str = Query(None, description="结束日期 YYYY-MM-DD"),
):
    """查询员工考勤记录"""
    try:
        with open(os.path.join(DATA_DIR, "attendance.json"), "r", encoding="utf-8") as f:
            attendance = json.load(f)

        # 按员工 ID 过滤
        result = [item for item in attendance if item.get("emp_id") == emp_id]

        # 按日期范围过滤
        if start_date:
            result = [item for item in result if item.get("date", "") >= start_date]
        if end_date:
            result = [item for item in result if item.get("date", "") <= end_date]

        return {
            "success": True,
            "data": {
                "emp_id": emp_id,
                "total_days": len(result),
                "records": result,
            },
            "message": "",
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
