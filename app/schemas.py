from typing import List, Optional

from pydantic import BaseModel, Field


class TestRunCreateRequest(BaseModel):
    """
    创建测试批次请求体。
    """

    mode: str = Field(
        default="mock",
        description="测试模式：mock 或 real_desensitized"
    )

    targets: List[str] = Field(
        default=["python_eval"],
        description="测试目标，例如 python_eval、python_review、java_quantity"
    )

    tags: Optional[List[str]] = Field(
        default=None,
        description="标签筛选，例如 smoke、regression、negative"
    )

    case_id: Optional[str] = Field(
        default=None,
        description="指定案卷 ID，例如 case_001"
    )

    env: Optional[str] = Field(
        default=None,
        description="运行环境，例如 dev/test/pre"
    )