from fastapi import FastAPI, HTTPException

app = FastAPI()


@app.post("/api/v1/quantity/process")
def quantity_process(data: dict):
    """
    模拟 Java 侧同步定性量纪接口。

    真实接口作用：
    - 输入案情
    - 返回定性量纪结果
    """

    scenario = data.get("scenario")

    if not scenario:
        raise HTTPException(status_code=400, detail="scenario 参数缺失")

    return {
        "status": "success",
        "message": "响应完成",
        "data": {
            "personName": "张三",
            "caseSummary": scenario,
            "behaviors": [
                {
                    "behaviorName": "收受可能影响公正执行公务的财物",
                    "disciplineType": "廉洁纪律"
                }
            ],
            "penaltySuggestion": "党内严重警告"
        }
    }


@app.get("/api/v1/eval/result/{case_id}")
def eval_result(case_id: int):
    """
    模拟 Java 侧质量评查总体结果查询接口。
    """

    return {
        "status": "success",
        "message": "响应完成",
        "data": {
            "caseId": case_id,
            "totalScore": 95,
            "deductItems": [
                {
                    "ruleId": "1.1.1",
                    "message": "证据材料缺失",
                    "score": -5
                }
            ]
        }
    }


@app.post("/api/v1/review/people")
def review_people(data: dict):
    """
    模拟 Java 侧查询阅卷笔录第一部分结果接口。
    """

    case_id = data.get("caseId")

    if not case_id:
        raise HTTPException(status_code=400, detail="caseId 参数缺失")

    return {
        "status": "success",
        "message": "响应完成",
        "data": {
            "caseId": case_id,
            "people_info": "张三，男，某局副局长。",
            "correct_extracted": "张三，男，中共党员，某局副局长。"
        }
    }