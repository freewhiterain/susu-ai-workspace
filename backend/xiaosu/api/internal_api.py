"""
内部 Mock API 路由
Agent 工具调用这些 HTTP 接口
"""
import json
import os
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/internal", tags=["内部 Mock API"])

# 数据文件路径
DATA_DIR = Path(__file__).parent.parent.parent / "data"


def load_json(filename: str):
    """加载 JSON 数据文件"""
    file_path = DATA_DIR / filename
    if not file_path.exists():
        return []
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


# ------------------------------
# 员工信息接口
# ------------------------------

@router.get("/employee/{emp_id}")
async def get_employee(emp_id: str):
    """查询员工信息"""
    employees = load_json("employees.json")

    for emp in employees:
        if emp["id"] == emp_id:
            return {
                "success": True,
                "data": emp,
                "message": "查询成功"
            }

    raise HTTPException(status_code=404, detail={
        "success": False,
        "message": f"未找到员工 ID: {emp_id}"
    })


@router.get("/employee")
async def list_employees():
    """获取所有员工列表"""
    employees = load_json("employees.json")
    return {
        "success": True,
        "data": employees,
        "message": "查询成功"
    }


# ------------------------------
# 考勤查询接口
# ------------------------------

@router.get("/attendance")
async def get_attendance(
    emp_id: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    """查询考勤记录"""
    attendance = load_json("attendance.json")

    # 过滤
    if emp_id:
        attendance = [record for record in attendance if record["emp_id"] == emp_id]
    if start_date:
        attendance = [record for record in attendance if record["date"] >= start_date]
    if end_date:
        attendance = [record for record in attendance if record["date"] <= end_date]

    return {
        "success": True,
        "data": attendance,
        "message": f"找到 {len(attendance)} 条记录"
    }


# ------------------------------
# 订单查询接口
# ------------------------------

@router.get("/orders")
async def get_orders(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    """查询订单数据"""
    orders = load_json("orders.json")

    # 过滤
    if start_date:
        orders = [order for order in orders if order["date"] >= start_date]
    if end_date:
        orders = [order for order in orders if order["date"] <= end_date]

    # 计算总金额
    total_amount = sum(order["amount"] for order in orders)

    return {
        "success": True,
        "data": {
            "orders": orders,
            "total_count": len(orders),
            "total_amount": total_amount,
        },
        "message": "查询成功"
    }
