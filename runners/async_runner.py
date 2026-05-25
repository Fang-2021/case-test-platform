import time
from datetime import datetime


def now_iso():
    """
    返回当前时间字符串，用于记录状态流转时间。
    """
    return datetime.now().isoformat()


def wait_async_task_done(
    client,
    service,
    status_path,
    task_id,
    async_config
):
    """
    轮询异步任务状态。

    参数：
    - client: HttpClient
    - service: python 或 java
    - status_path: 状态查询接口，例如 /api/review/task_status
    - task_id: 提交任务后返回的任务 ID
    - async_config: env.yaml 中 async_task 配置

    返回：
    - passed: 是否成功
    - task_status: 最终任务状态
    - history: 状态流转记录
    - error_message: 错误信息
    - duration_ms: 轮询总耗时
    """

    max_wait_seconds = async_config.get("max_wait_seconds", 300)
    interval_seconds = async_config.get("interval_seconds", 5)

    success_status = set(
        async_config.get("success_status", ["SUCCESS", "CALLBACK_SUCCESS"])
    )

    failed_status = set(
        async_config.get("failed_status", ["FAILED", "CALLBACK_FAILED"])
    )

    history = []

    start_time = time.time()
    end_time = start_time + max_wait_seconds

    while time.time() < end_time:
        try:
            response, duration_ms = client.request(
                service=service,
                method="GET",
                path=status_path,
                params={"task_id": task_id}
            )

            try:
                body = response.json()
            except Exception:
                body = {
                    "raw_text": response.text
                }

            result = body.get("result", {}) if isinstance(body, dict) else {}

            task_status = result.get("status")

            history.append({
                "checked_at": now_iso(),
                "http_status": response.status_code,
                "duration_ms": duration_ms,
                "task_status": task_status,
                "response": body
            })

            if task_status in success_status:
                total_duration_ms = int((time.time() - start_time) * 1000)

                return {
                    "passed": True,
                    "task_status": task_status,
                    "history": history,
                    "error_message": None,
                    "duration_ms": total_duration_ms
                }

            if task_status in failed_status:
                total_duration_ms = int((time.time() - start_time) * 1000)

                return {
                    "passed": False,
                    "task_status": task_status,
                    "history": history,
                    "error_message": f"异步任务失败，状态={task_status}",
                    "duration_ms": total_duration_ms
                }

        except Exception as e:
            history.append({
                "checked_at": now_iso(),
                "http_status": None,
                "duration_ms": None,
                "task_status": None,
                "response": None,
                "error": str(e)
            })

        time.sleep(interval_seconds)

    total_duration_ms = int((time.time() - start_time) * 1000)

    return {
        "passed": False,
        "task_status": "TIMEOUT",
        "history": history,
        "error_message": f"异步任务轮询超时，task_id={task_id}",
        "duration_ms": total_duration_ms
    }