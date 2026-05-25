def get_by_path(data, field_path):
    """
    根据点路径读取嵌套字段。

    例如：
    data = {"data": {"personName": "张三"}}
    field_path = "data.personName"
    返回 "张三"
    """
    current = data

    for key in field_path.split("."):
        if not isinstance(current, dict):
            return None

        if key not in current:
            return None

        current = current[key]

    return current


def check_type(value, expected_type_name):
    """
    检查字段类型。

    支持：
    str / int / float / bool / list / dict
    """
    type_map = {
        "str": str,
        "int": int,
        "float": float,
        "bool": bool,
        "list": list,
        "dict": dict
    }

    expected_type = type_map.get(expected_type_name)

    if expected_type is None:
        return False

    return isinstance(value, expected_type)


def assert_common_response(response, expected):
    """
    通用断言函数。

    支持：
    1. HTTP 状态码断言
    2. Python wrapper: status/msg/result
    3. Java wrapper: status/message/data 或 code/msg/data
    4. 字段存在断言
    5. 字段类型断言
    6. 字段内容包含断言
    7. 数组响应断言
    """

    errors = []

    # 1. HTTP 状态码断言
    expected_http_status = expected.get("http_status")

    if expected_http_status is not None and response.status_code != expected_http_status:
        errors.append(
            f"HTTP状态码不一致，期望={expected_http_status}，实际={response.status_code}"
        )

    # 2. JSON 解析
    try:
        body = response.json()
    except Exception:
        errors.append("响应不是合法 JSON")
        return False, errors, None

    # 3. 数组响应断言
    if expected.get("response_type") == "array":
        if not isinstance(body, list):
            errors.append(f"响应类型不一致，期望=array，实际={type(body).__name__}")

        return len(errors) == 0, errors, body

    wrapper = expected.get("wrapper")

    # 4. Python 响应包装断言
    if wrapper == "python":
        if not isinstance(body, dict):
            errors.append("Python响应不是对象结构")
            return False, errors, body

        for key in ["status", "msg", "result"]:
            if key not in body:
                errors.append(f"Python响应缺少包装字段: {key}")

    # 5. Java 响应包装断言
    if wrapper == "java":
        if not isinstance(body, dict):
            errors.append("Java响应不是对象结构")
            return False, errors, body

        # 兼容两类 Java 包装：
        # A: status/message/data
        # B: code/msg/data
        has_status_wrapper = all(key in body for key in ["status", "message", "data"])
        has_code_wrapper = all(key in body for key in ["code", "msg", "data"])

        if not has_status_wrapper and not has_code_wrapper:
            errors.append("Java响应缺少包装字段，期望 status/message/data 或 code/msg/data")

    # 6. 业务 status 断言
    expected_status = expected.get("status")

    if expected_status is not None:
        if "status" in body:
            actual_status = body.get("status")
            if actual_status != expected_status:
                errors.append(
                    f"业务status不一致，期望={expected_status}，实际={actual_status}"
                )

        elif "code" in body:
            # 如果 Java 是 code/msg/data 格式，可以把 success 映射为 code=200
            actual_code = body.get("code")
            if expected_status == "success" and actual_code != 200:
                errors.append(
                    f"业务code不一致，期望=200，实际={actual_code}"
                )

        else:
            errors.append("无法进行业务状态断言，响应中没有 status 或 code")

    # 7. 字段存在断言
    required_fields = expected.get("required_fields", [])

    for field_path in required_fields:
        value = get_by_path(body, field_path)

        if value is None:
            errors.append(f"缺少字段: {field_path}")

    # 8. 字段类型断言
    field_types = expected.get("field_types", {})

    for field_path, expected_type_name in field_types.items():
        value = get_by_path(body, field_path)

        if value is None:
            errors.append(f"字段不存在，无法检查类型: {field_path}")
            continue

        if not check_type(value, expected_type_name):
            errors.append(
                f"字段类型不一致: {field_path}，期望={expected_type_name}，实际={type(value).__name__}"
            )

    # 9. 字段包含断言
    contains = expected.get("contains", {})

    for field_path, expected_text in contains.items():
        value = get_by_path(body, field_path)

        if value is None:
            errors.append(f"字段不存在，无法检查包含关系: {field_path}")
            continue

        if expected_text not in str(value):
            errors.append(
                f"字段内容不包含预期值: {field_path}，期望包含={expected_text}，实际={value}"
            )

    return len(errors) == 0, errors, body