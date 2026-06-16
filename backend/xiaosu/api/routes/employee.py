"""
内部 Mock API - 员工信息查询
供 Agent 工具调用
"""
import json
import os
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/internal", tags=["internal"])

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")


@router.get("/employee/{emp_id}")
async def get_employee(emp_id: str):
    """查询员工信息"""
    try:
        with open(os.path.join(DATA_DIR, "employees.json"), "r", encoding="utf-8") as f:
            employees = json.load(f)

        for emp in employees:
            if emp.get("id") == emp_id:
                return {"success": True, "data": emp, "message": ""}

        return {"success": False, "data": None, "message": f"未找到员工 ID: {emp_id}"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
