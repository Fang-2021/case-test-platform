import time
import requests


class HttpClient:
    """
    统一 HTTP 客户端。

    作用：
    1. 根据 service 自动选择 Python 或 Java base_url
    2. 支持 GET / POST 等请求
    3. 记录接口耗时 duration_ms
    """

    def __init__(self, python_base_url, java_base_url, headers=None, timeout=60):
        self.python_base_url = python_base_url.rstrip("/")
        self.java_base_url = java_base_url.rstrip("/")
        self.headers = headers or {}
        self.timeout = timeout

    def request(self, service, method, path, json_body=None, params=None):
        """
        发送 HTTP 请求。

        参数：
        - service: python 或 java
        - method: GET / POST / DELETE / PUT
        - path: 接口路径，例如 /api/eval/person_info
        - json_body: JSON 请求体
        - params: GET 查询参数
        """

        if service == "python":
            base_url = self.python_base_url
        else:
            base_url = self.java_base_url

        url = base_url + path

        start = time.time()

        response = requests.request(
            method=method,
            url=url,
            headers=self.headers,
            json=json_body,
            params=params,
            timeout=self.timeout
        )

        end = time.time()

        duration_ms = int((end - start) * 1000)

        return response, duration_ms