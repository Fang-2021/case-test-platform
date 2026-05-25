import json
import os
from datetime import datetime
from threading import Lock


# 运行状态内存表
# 第一版先用内存存储，后面可以换 SQLite
RUN_STORE = {}

# 取消标记表
CANCEL_FLAGS = {}

# 线程锁，避免多个请求同时修改 RUN_STORE 出问题
STORE_LOCK = Lock()


def now_iso():
    """返回当前时间字符串。"""
    return datetime.now().isoformat()


def init_run(run_id, payload):
    """
    初始化测试批次状态。

    状态包括：
    - queued：已创建，等待执行
    - running：执行中
    - success：全部成功
    - failed：存在失败
    - canceled：已取消
    - timeout：超时，后续可扩展
    """
    with STORE_LOCK:
        RUN_STORE[run_id] = {
            "run_id": run_id,
            "status": "queued",
            "payload": payload,
            "created_at": now_iso(),
            "started_at": None,
            "ended_at": None,
            "progress": {
                "total_cases": 0,
                "finished_cases": 0,
                "passed_cases": 0,
                "failed_cases": 0
            },
            "report_path": None,
            "error_message": None
        }

        CANCEL_FLAGS[run_id] = False


def update_run(run_id, **kwargs):
    """
    更新测试批次状态。
    """
    with STORE_LOCK:
        if run_id not in RUN_STORE:
            return

        RUN_STORE[run_id].update(kwargs)


def update_progress(run_id, **kwargs):
    """
    更新测试进度。
    """
    with STORE_LOCK:
        if run_id not in RUN_STORE:
            return

        RUN_STORE[run_id]["progress"].update(kwargs)


def get_run(run_id):
    """
    获取某个测试批次状态。
    """
    with STORE_LOCK:
        return RUN_STORE.get(run_id)


def list_runs():
    """
    获取所有测试批次状态。
    """
    with STORE_LOCK:
        return list(RUN_STORE.values())


def cancel_run(run_id):
    """
    标记某个测试批次为取消。

    注意：
    这里不是强制杀线程，而是设置标记。
    执行器会在每个 case/step 前检查这个标记。
    """
    with STORE_LOCK:
        if run_id not in RUN_STORE:
            return False

        CANCEL_FLAGS[run_id] = True

        RUN_STORE[run_id]["status"] = "canceled"
        RUN_STORE[run_id]["ended_at"] = now_iso()

        return True


def is_canceled(run_id):
    """
    判断某个测试批次是否被取消。
    """
    with STORE_LOCK:
        return CANCEL_FLAGS.get(run_id, False)


def get_log_path(run_id):
    """
    获取某个 run 的日志文件路径。
    """
    run_dir = os.path.join("reports", run_id)
    os.makedirs(run_dir, exist_ok=True)

    return os.path.join(run_dir, "logs.jsonl")


def get_report_path(run_id):
    """
    获取某个 run 的报告文件路径。
    """
    run_dir = os.path.join("reports", run_id)
    os.makedirs(run_dir, exist_ok=True)

    return os.path.join(run_dir, "report.json")


def append_log(run_id, level, message, extra=None):
    """
    写入运行日志。

    使用 jsonl 格式：
    每一行都是一个 JSON，方便后续逐行读取。
    """
    log_path = get_log_path(run_id)

    record = {
        "time": now_iso(),
        "run_id": run_id,
        "level": level,
        "message": message,
        "extra": extra or {}
    }

    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_logs(run_id):
    """
    读取某个 run 的日志。
    """
    log_path = get_log_path(run_id)

    if not os.path.exists(log_path):
        return []

    logs = []

    with open(log_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()

            if not line:
                continue

            try:
                logs.append(json.loads(line))
            except Exception:
                logs.append({
                    "raw": line
                })

    return logs