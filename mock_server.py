from fastapi import FastAPI, HTTPException
import uuid
app = FastAPI()


@app.post("/api/eval/person_info")
def person_info(data: dict):
    """模拟人物信息抽取接口。"""
    if "case_id" not in data:
        raise HTTPException(status_code=400, detail="参数缺失：case_id")

    if "person_form" not in data:
        raise HTTPException(status_code=400, detail="参数缺失：person_form")

    text = data.get("person_form", "")

    if "李四" in text:
        name = "李四"
        retire_status = "未退休"
    else:
        name = "张三"
        retire_status = "已退休"

    return {
        "msg": "响应完成",
        "status": "success",
        "result": {
            "姓名": name,
            "退休状态": retire_status
        }
    }


@app.post("/api/eval/case_type")
def case_type(data: dict):
    """模拟案件类型判定接口。"""
    return {
        "msg": "响应完成",
        "status": "success",
        "result": {
            "case_id": data.get("case_id"),
            "case_type": "违纪违法案件",
            "reason": "根据审查调查报告和审理报告判定为违纪违法案件"
        }
    }


@app.post("/api/eval/extract")
def extract(data: dict):
    """模拟属性抽取接口。"""
    items = data.get("items")

    if not isinstance(items, list) or len(items) == 0:
        raise HTTPException(status_code=400, detail="缺少 items 参数或类型不正确")

    return {
        "msg": "响应完成",
        "status": "success",
        "result": {
            "file_map": {
                "审查调查报告": {
                    "has_docs": "1",
                    "results": [
                        {
                            "title": "基本情况",
                            "file_id": "file-a",
                            "page": [1, 2],
                            "original_content": "张三，男，曾任某单位主任。\n2024年退休。",
                            "attributes_map": {
                                "姓名": "张三",
                                "职务": "某单位主任",
                                "退休状态": "已退休"
                            }
                        }
                    ]
                }
            }
        }
    }


@app.post("/api/eval/quality_check")
def quality_check(data: dict):
    """模拟质量评查接口。"""
    dossier_results = data.get("dossier_results")

    if not isinstance(dossier_results, dict):
        raise HTTPException(status_code=400, detail="dossier_results 参数缺失或类型不正确")

    return {
        "msg": "响应完成",
        "status": "success",
        "result": {
            "checks": [
                {
                    "rule_id": 1,
                    "passed": True,
                    "message": "检查结果正常"
                }
            ],
            "scores": []
        }
    }


@app.post("/api/eval/special_rule_test")
def special_rule_test(data: dict):
    """模拟单条规则测试接口。该接口直接返回数组。"""
    if "case_id" not in data:
        raise HTTPException(status_code=400, detail="case_id 参数缺失")

    if "number_all" not in data:
        raise HTTPException(status_code=400, detail="number_all 参数缺失")

    return [
        {
            "number_all": "1.1.1",
            "results": [
                {
                    "case_id": 1001,
                    "output2": {
                        "审查调查报告": {
                            "has_docs": "1",
                            "results": []
                        }
                    },
                    "checks": [
                        {
                            "rule_id": 1,
                            "passed": True,
                            "message": "检查结果正常"
                        }
                    ]
                }
            ]
        }
    ]

# 简单内存任务表，用来模拟异步任务状态
TASK_STORE = {}


def create_review_task(case_id, part):
    """
    创建模拟异步任务。

    真实系统里 task_id 可能是 sha256。
    mock 里用 uuid 即可。
    """

    task_id = str(uuid.uuid4())

    TASK_STORE[task_id] = {
        "task_id": task_id,
        "case_id": str(case_id),
        "part": part,
        "status": "PENDING",
        "query_count": 0
    }

    return TASK_STORE[task_id]


def submit_review_task(data, part):
    """
    统一模拟阅卷笔录五部分任务提交接口。
    """

    case_id = data.get("case_id")

    if not case_id:
        raise HTTPException(status_code=400, detail="case_id 参数缺失")

    task = create_review_task(case_id, part)

    return {
        "status": "success",
        "msg": "任务已接收",
        "result": {
            "accepted": True,
            "task_id": task["task_id"],
            "case_id": task["case_id"],
            "part": task["part"],
            "status": "PENDING"
        }
    }

@app.post("/api/review/output_people_result", status_code=202)
def output_people_result(data: dict):
    return submit_review_task(data, "IDENTITY")


@app.post("/api/review/output_case_result", status_code=202)
def output_case_result(data: dict):
    return submit_review_task(data, "CASE")


@app.post("/api/review/output_fact_result", status_code=202)
def output_fact_result(data: dict):
    return submit_review_task(data, "FACT")


@app.post("/api/review/review_belongings", status_code=202)
def review_belongings(data: dict):
    return submit_review_task(data, "BELONGINGS")


@app.post("/api/review/summary_pipeline", status_code=202)
def summary_pipeline(data: dict):
    return submit_review_task(data, "SUMMARY")

@app.get("/api/review/task_status")
def get_task_status(task_id: str):
    """
    模拟任务状态查询。

    第一次查询：RUNNING
    第二次查询：CALLBACK_SUCCESS
    """

    task = TASK_STORE.get(task_id)

    if not task:
        raise HTTPException(status_code=404, detail="task_id 不存在")

    task["query_count"] += 1

    if task["query_count"] == 1:
        task["status"] = "RUNNING"
    else:
        task["status"] = "CALLBACK_SUCCESS"

    return {
        "status": "success",
        "msg": "响应完成",
        "result": {
            "task_id": task["task_id"],
            "case_id": task["case_id"],
            "part": task["part"],
            "status": task["status"],
            "callback_job_id": "mock-callback-job"
        }
    }


@app.post("/api/review/task_status")
def post_task_status(data: dict):
    """
    POST 方式查询任务状态。
    """

    task_id = data.get("task_id")

    if not task_id:
        raise HTTPException(status_code=400, detail="task_id 参数缺失")

    return get_task_status(task_id)