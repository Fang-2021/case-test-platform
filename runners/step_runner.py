from datetime import datetime

from assertions.common_assert import assert_common_response
from runners.async_runner import wait_async_task_done


def now_iso():
    """
    返回当前时间字符串。
    """
    return datetime.now().isoformat()


def run_step(client, run_id, case_id, step, thresholds=None, async_config=None):
    """
    执行单个测试步骤。

    一个 step 对应一次接口调用。

    普通接口：
    - 请求接口
    - 执行断言
    - 返回结果

    异步接口：
    - 请求提交接口
    - 执行提交响应断言
    - 提取 task_id
    - 轮询 task_status
    - 记录状态历史
    """

    response = None
    started_at = now_iso()

    try:
        response, duration_ms = client.request(
            service=step.get("service", "python"),
            method=step["method"],
            path=step["path"],
            json_body=step.get("request")
        )

        ended_at = now_iso()

        passed, errors, body = assert_common_response(
            response=response,
            expected=step.get("expected", {})
        )

        task_id = None
        async_result = None
        task_status_history = []
        final_task_status = None

        # 1. 如果提交响应断言通过，并且该 step 是异步任务，则继续轮询
        if passed and step.get("async_task"):
            result = body.get("result", {}) if isinstance(body, dict) else {}
            task_id = result.get("task_id")

            if not task_id:
                passed = False
                errors.append("异步任务未返回 task_id")
            else:
                async_result = wait_async_task_done(
                    client=client,
                    service=step.get("service", "python"),
                    status_path=step["status_path"],
                    task_id=task_id,
                    async_config=async_config or {}
                )

                task_status_history = async_result.get("history", [])
                final_task_status = async_result.get("task_status")

                if not async_result.get("passed"):
                    passed = False
                    errors.append(async_result.get("error_message"))

                # 异步总耗时加到 duration_ms 上，方便报告体现真实任务耗时
                duration_ms = duration_ms + async_result.get("duration_ms", 0)

        status = "success" if passed else "failed"

        performance_warning = False
        threshold_ms = None

        if thresholds:
            # review 异步任务优先使用 review_part_ms
            if step.get("module") == "review":
                threshold_ms = thresholds.get("review_part_ms")
            else:
                threshold_ms = thresholds.get("api_default_ms")

            if threshold_ms and duration_ms > threshold_ms:
                performance_warning = True

        return {
            "run_id": run_id,
            "case_id": case_id,
            "step_name": step.get("step_name"),
            "target": step.get("target"),
            "module": step.get("module"),
            "service": step.get("service"),
            "method": step.get("method"),
            "path": step.get("path"),
            "async_task": step.get("async_task", False),
            "status": status,
            "http_status": response.status_code,
            "duration_ms": duration_ms,
            "performance_warning": performance_warning,
            "threshold_ms": threshold_ms,
            "started_at": started_at,
            "ended_at": ended_at,
            "request_summary": step.get("request"),
            "response_summary": body,
            "assert_errors": errors,
            "error_message": "; ".join([str(e) for e in errors]) if errors else None,
            "task_id": task_id,
            "final_task_status": final_task_status,
            "task_status_history": task_status_history,
            "trace_id": response.headers.get("X-Trace-Id") if response else None
        }

    except Exception as e:
        ended_at = now_iso()

        return {
            "run_id": run_id,
            "case_id": case_id,
            "step_name": step.get("step_name"),
            "target": step.get("target"),
            "module": step.get("module"),
            "service": step.get("service"),
            "method": step.get("method"),
            "path": step.get("path"),
            "async_task": step.get("async_task", False),
            "status": "failed",
            "http_status": getattr(response, "status_code", None) if response else None,
            "duration_ms": None,
            "performance_warning": False,
            "threshold_ms": thresholds.get("api_default_ms") if thresholds else None,
            "started_at": started_at,
            "ended_at": ended_at,
            "request_summary": step.get("request"),
            "response_summary": getattr(response, "text", None) if response else None,
            "assert_errors": [],
            "error_message": str(e),
            "task_id": None,
            "final_task_status": None,
            "task_status_history": [],
            "trace_id": None
        }