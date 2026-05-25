import json
import os
import time
from datetime import datetime
from typing import List, Optional

import yaml

from clients.http_client import HttpClient
from runners.case_loader import load_cases
from runners.case_runner import run_case

from app.services.run_store import (
    update_run,
    update_progress,
    append_log,
    is_canceled,
    get_report_path
)


def load_yaml(path: str):
    """读取 YAML 配置文件。"""
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def normalize_list(value):
    """将 None / 字符串 / 列表统一转成列表。"""
    if value is None:
        return []

    if isinstance(value, list):
        return value

    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]

    return []


def run_test(
    mode: str = "mock",
    targets: Optional[List[str]] = None,
    tags: Optional[List[str]] = None,
    case_id: Optional[str] = None,
    env: Optional[str] = None,
    run_id: Optional[str] = None
):
    """
    自动化测试执行核心。

    现在这个函数既可以被命令行调用，也可以被 FastAPI 后台线程调用。
    """

    config = load_yaml("config/env.yaml")

    env_name = env or config.get("default_env", "test")
    env_config = config["envs"][env_name]

    targets = normalize_list(targets)
    tags = normalize_list(tags)

    # 如果外部没有传 run_id，就自己生成，兼容命令行调用
    if not run_id:
        run_id = "run_" + datetime.now().strftime("%Y%m%d_%H%M%S")

    update_run(
        run_id,
        status="running",
        started_at=datetime.now().isoformat()
    )

    append_log(run_id, "INFO", "测试批次开始执行", {
        "mode": mode,
        "targets": targets,
        "tags": tags,
        "case_id": case_id,
        "env": env_name
    })

    started = time.time()

    try:
        client = HttpClient(
            python_base_url=env_config["python_base_url"],
            java_base_url=env_config["java_base_url"],
            headers=env_config.get("headers"),
            timeout=env_config.get("timeout", 60)
        )

        cases = load_cases(
            testdata_dir="testdata",
            mode=mode,
            targets=targets,
            tags=tags,
            case_id=case_id
        )

        if not cases:
            raise RuntimeError(
                f"没有加载到任何测试案卷，请检查 mode={mode}, "
                f"targets={targets}, tags={tags}, case_id={case_id}"
            )

        update_progress(
            run_id,
            total_cases=len(cases),
            finished_cases=0,
            passed_cases=0,
            failed_cases=0
        )

        case_results = []
        passed_cases = 0
        failed_cases = 0

        for index, manifest in enumerate(cases, start=1):
            # 每个 case 开始前检查是否被取消
            if is_canceled(run_id):
                append_log(run_id, "WARN", "测试批次已被取消，停止继续执行", {
                    "finished_cases": index - 1,
                    "total_cases": len(cases)
                })
                break

            current_case_id = manifest.get("case_id")

            append_log(run_id, "INFO", "开始执行案卷", {
                "case_id": current_case_id,
                "case_name": manifest.get("name")
            })

            case_result = run_case(
                client=client,
                run_id=run_id,
                manifest=manifest,
                targets=targets,
                thresholds=config.get("thresholds"),
                async_config=config.get("async_task")
            )

            case_results.append(case_result)

            if case_result["status"] == "success":
                passed_cases += 1
            else:
                failed_cases += 1

            update_progress(
                run_id,
                total_cases=len(cases),
                finished_cases=len(case_results),
                passed_cases=passed_cases,
                failed_cases=failed_cases
            )

            append_log(run_id, "INFO", "案卷执行完成", {
                "case_id": current_case_id,
                "status": case_result["status"],
                "passed_steps": case_result.get("passed_steps"),
                "failed_steps": case_result.get("failed_steps")
            })

        ended = time.time()

        # 如果中途被取消，状态保持 canceled
        if is_canceled(run_id):
            final_status = "canceled"
        else:
            final_status = "success" if failed_cases == 0 else "failed"

        report = {
            "run_id": run_id,
            "environment": env_name,
            "mode": mode,
            "targets": targets,
            "tags": tags,
            "case": case_id,
            "status": final_status,
            "started_at": datetime.fromtimestamp(started).isoformat(),
            "ended_at": datetime.fromtimestamp(ended).isoformat(),
            "duration_ms": int((ended - started) * 1000),
            "total_cases": len(case_results),
            "passed_cases": passed_cases,
            "failed_cases": failed_cases,
            "cases": case_results
        }

        report_path = get_report_path(run_id)

        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        update_run(
            run_id,
            status=final_status,
            ended_at=datetime.now().isoformat(),
            report_path=report_path,
            error_message=None
        )

        append_log(run_id, "INFO", "测试批次执行结束", {
            "status": final_status,
            "report_path": report_path
        })

        report["report_path"] = report_path

        return report

    except Exception as e:
        ended = time.time()

        error_report = {
            "run_id": run_id,
            "environment": env_name,
            "mode": mode,
            "targets": targets,
            "tags": tags,
            "case": case_id,
            "status": "failed",
            "started_at": datetime.fromtimestamp(started).isoformat(),
            "ended_at": datetime.fromtimestamp(ended).isoformat(),
            "duration_ms": int((ended - started) * 1000),
            "total_cases": 0,
            "passed_cases": 0,
            "failed_cases": 0,
            "cases": [],
            "error_message": str(e)
        }

        report_path = get_report_path(run_id)

        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(error_report, f, ensure_ascii=False, indent=2)

        update_run(
            run_id,
            status="failed",
            ended_at=datetime.now().isoformat(),
            report_path=report_path,
            error_message=str(e)
        )

        append_log(run_id, "ERROR", "测试批次执行异常", {
            "error": str(e)
        })

        return error_report


def get_report(run_id: str):
    """
    根据 run_id 查询报告详情。
    """
    report_path = get_report_path(run_id)

    if not os.path.exists(report_path):
        return None

    with open(report_path, "r", encoding="utf-8") as f:
        return json.load(f)


def list_test_cases(mode: str = "mock"):
    """
    查询 testdata 下的案卷列表。
    """
    mode_dir = os.path.join("testdata", mode)

    if not os.path.exists(mode_dir):
        return []

    result = []

    for case_name in os.listdir(mode_dir):
        case_dir = os.path.join(mode_dir, case_name)

        if not os.path.isdir(case_dir):
            continue

        manifest_path = os.path.join(case_dir, "manifest.yaml")

        if not os.path.exists(manifest_path):
            continue

        try:
            manifest = load_yaml(manifest_path)

            steps = manifest.get("steps", [])

            result.append({
                "case_id": manifest.get("case_id"),
                "name": manifest.get("name"),
                "data_type": manifest.get("data_type"),
                "enabled": manifest.get("enabled", True),
                "priority": manifest.get("priority"),
                "tags": manifest.get("tags", []),
                "targets": manifest.get("targets", []),
                "step_count": len(steps),
                "manifest_path": manifest_path,
                "case_dir": case_dir,
                "expected_file": manifest.get("expected_file", "expected.json")
            })

        except Exception as e:
            result.append({
                "case_dir": case_dir,
                "manifest_path": manifest_path,
                "error": str(e)
            })

    return result