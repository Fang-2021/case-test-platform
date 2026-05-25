from datetime import datetime
from threading import Thread

from fastapi import FastAPI, HTTPException, Query

from app.schemas import TestRunCreateRequest
from app.services.test_run_service import (
    run_test,
    get_report,
    list_test_cases
)
from app.services.run_store import (
    init_run,
    get_run,
    list_runs,
    cancel_run,
    read_logs
)

app = FastAPI(
    title="自动化测试平台 API",
    description="用于发起自动化测试、查询测试报告和查看测试案卷",
    version="0.2.0"
)


@app.get("/")
def root():
    return {
        "status": "success",
        "message": "case-test-platform is running"
    }


@app.get("/api/test-cases")
def api_list_test_cases(mode: str = Query(default="mock")):
    cases = list_test_cases(mode=mode)

    return {
        "status": "success",
        "message": "查询成功",
        "data": cases
    }


@app.post("/api/test-runs")
def api_create_test_run(request: TestRunCreateRequest):
    """
    创建测试批次。

    现在改成后台执行：
    - 接口立即返回 run_id
    - 实际测试在线程中执行
    """

    run_id = "run_" + datetime.now().strftime("%Y%m%d_%H%M%S")

    payload = request.model_dump()

    init_run(run_id, payload)

    thread = Thread(
        target=run_test,
        kwargs={
            "mode": request.mode,
            "targets": request.targets,
            "tags": request.tags,
            "case_id": request.case_id,
            "env": request.env,
            "run_id": run_id
        },
        daemon=True
    )

    thread.start()

    return {
        "status": "success",
        "message": "测试批次已创建，后台执行中",
        "data": {
            "run_id": run_id,
            "run_status": "queued",
            "query_url": f"/api/test-runs/{run_id}",
            "logs_url": f"/api/test-runs/{run_id}/logs"
        }
    }


@app.get("/api/test-runs")
def api_list_test_runs():
    """
    查询当前服务内存中的测试批次状态列表。
    """
    runs = list_runs()

    return {
        "status": "success",
        "message": "查询成功",
        "data": runs
    }


@app.get("/api/test-runs/{run_id}")
def api_get_test_run(run_id: str):
    """
    查询测试批次状态和报告详情。

    如果测试还没结束，可能只有状态，没有完整 report。
    """
    run_state = get_run(run_id)

    if run_state is None:
        raise HTTPException(
            status_code=404,
            detail=f"测试批次不存在: {run_id}"
        )

    report = get_report(run_id)

    return {
        "status": "success",
        "message": "查询成功",
        "data": {
            "run_state": run_state,
            "report": report
        }
    }


@app.get("/api/test-runs/{run_id}/logs")
def api_get_test_run_logs(run_id: str):
    """
    查询测试批次日志。
    """
    run_state = get_run(run_id)

    if run_state is None:
        raise HTTPException(
            status_code=404,
            detail=f"测试批次不存在: {run_id}"
        )

    logs = read_logs(run_id)

    return {
        "status": "success",
        "message": "查询成功",
        "data": logs
    }


@app.post("/api/test-runs/{run_id}/cancel")
def api_cancel_test_run(run_id: str):
    """
    取消测试批次。

    第一版是软取消：
    - 设置 cancel flag
    - 执行器在下一个 case/step 检查到后停止
    """
    success = cancel_run(run_id)

    if not success:
        raise HTTPException(
            status_code=404,
            detail=f"测试批次不存在: {run_id}"
        )

    return {
        "status": "success",
        "message": "取消请求已提交",
        "data": {
            "run_id": run_id,
            "run_status": "canceled"
        }
    }


@app.post("/api/test-runs/{run_id}/rerun-failed")
def api_rerun_failed(run_id: str):
    """
    重跑失败案卷。

    第一版实现方式：
    - 读取历史报告
    - 找出 status=failed 的 case_id
    - 针对每个失败 case 单独创建一个新的后台 run
    """
    old_report = get_report(run_id)

    if old_report is None:
        raise HTTPException(
            status_code=404,
            detail=f"测试报告不存在: {run_id}"
        )

    failed_cases = [
        case.get("case_id")
        for case in old_report.get("cases", [])
        if case.get("status") == "failed"
    ]

    if not failed_cases:
        return {
            "status": "success",
            "message": "没有失败案卷需要重跑",
            "data": {
                "old_run_id": run_id,
                "new_run_ids": []
            }
        }

    new_run_ids = []

    for failed_case_id in failed_cases:
        new_run_id = "run_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")

        payload = {
            "mode": old_report.get("mode"),
            "targets": old_report.get("targets"),
            "tags": old_report.get("tags"),
            "case_id": failed_case_id,
            "env": old_report.get("environment")
        }

        init_run(new_run_id, payload)

        thread = Thread(
            target=run_test,
            kwargs={
                "mode": old_report.get("mode"),
                "targets": old_report.get("targets"),
                "tags": old_report.get("tags"),
                "case_id": failed_case_id,
                "env": old_report.get("environment"),
                "run_id": new_run_id
            },
            daemon=True
        )

        thread.start()

        new_run_ids.append(new_run_id)

    return {
        "status": "success",
        "message": "失败案卷已提交重跑",
        "data": {
            "old_run_id": run_id,
            "failed_cases": failed_cases,
            "new_run_ids": new_run_ids
        }
    }