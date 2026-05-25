# 自动化测试范围

## 1. Python 侧 eval

纳入测试：

- POST /api/eval/extract
- POST /api/eval/quality_check
- POST /api/eval/special_rule_test
- POST /api/eval/case_type
- POST /api/eval/person_info

target: python_eval
service: python
module: eval

## 2. Python 侧 review

纳入测试：

- POST /api/review/output_people_result
- POST /api/review/output_case_result
- POST /api/review/output_fact_result
- POST /api/review/review_belongings
- POST /api/review/review_belongings/by_keys
- POST /api/review/summary_pipeline
- GET /api/review/task_status?task_id=xxx
- POST /api/review/task_status

target: python_review
service: python
module: review

## 3. Java 侧 quantity

纳入测试：

- POST /api/v1/quantity/process
- POST /api/v1/quantity/confirmScenario
- POST /api/v1/quantity/stream/process/{sessionId}
- POST /api/v1/quantity/stream/chat/{sessionId}
- GET /api/v1/quantity/sse/{sessionId}

第一版优先测试：
- POST /api/v1/quantity/process

target: java_quantity
service: java
module: quantity

## 4. Java 侧 eval

纳入测试：

- GET /api/v1/eval/result/{caseId}
- GET /api/v1/eval/details
- GET /api/v1/eval/rules
- GET /api/v1/eval/score/list
- GET /api/v1/eval/score/evaluations
- GET /api/v1/eval/score/total
- POST /api/v1/eval/feedback/add
- POST /api/v1/eval/score/add
- POST /api/v1/eval/score/edit
- DELETE /api/v1/eval/score/delete

target: java_eval
service: java
module: eval

## 5. Java 侧 review

纳入测试：

- POST /api/v1/review/people
- POST /api/v1/review/case
- POST /api/v1/review/fact
- POST /api/v1/review/belongings
- POST /api/v1/review/summary
- POST /api/v1/review/run/people
- POST /api/v1/review/run/case
- POST /api/v1/review/run/fact
- POST /api/v1/review/run/belongings
- POST /api/v1/review/run/summary
- POST /api/v1/review/trial_report/download

target: java_review
service: java
module: review