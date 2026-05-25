from runners.step_runner import run_step


def run_case(client, run_id, manifest, targets=None, thresholds=None, async_config=None):
    """
    执行单个案卷。

    一个案卷包含多个 step。
    """

    case_id = manifest["case_id"]
    steps = manifest.get("steps", [])

    if targets:
        target_set = set(targets)

        steps = [
            step for step in steps
            if step.get("target") in target_set
        ]

    step_results = []

    for step in steps:
        result = run_step(
            client=client,
            run_id=run_id,
            case_id=case_id,
            step=step,
            thresholds=thresholds,
            async_config=async_config
        )

        step_results.append(result)

    failed_steps = [
        item for item in step_results
        if item["status"] == "failed"
    ]

    return {
        "case_id": case_id,
        "case_name": manifest.get("name"),
        "data_type": manifest.get("data_type"),
        "priority": manifest.get("priority"),
        "tags": manifest.get("tags", []),
        "targets": manifest.get("targets", []),
        "status": "success" if not failed_steps else "failed",
        "total_steps": len(step_results),
        "passed_steps": len(step_results) - len(failed_steps),
        "failed_steps": len(failed_steps),
        "steps": step_results
    }