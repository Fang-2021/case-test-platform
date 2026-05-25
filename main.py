import argparse
import json

from app.services.test_run_service import run_test


def split_arg(value):
    """
    将逗号分隔字符串转成列表。
    """
    if not value:
        return []

    return [item.strip() for item in value.split(",") if item.strip()]


def parse_args():
    """
    命令行参数。
    """
    parser = argparse.ArgumentParser(description="自动化测试平台命令行执行器")

    parser.add_argument(
        "--mode",
        default="mock",
        choices=["mock", "real_desensitized"],
        help="测试数据模式"
    )

    parser.add_argument(
        "--targets",
        default="python_eval",
        help="测试目标，多个用逗号分隔"
    )

    parser.add_argument(
        "--tags",
        default=None,
        help="标签筛选，多个用逗号分隔"
    )

    parser.add_argument(
        "--case",
        default=None,
        help="指定 case_id"
    )

    parser.add_argument(
        "--env",
        default=None,
        help="运行环境"
    )

    return parser.parse_args()


def main():
    args = parse_args()

    report = run_test(
        mode=args.mode,
        targets=split_arg(args.targets),
        tags=split_arg(args.tags),
        case_id=args.case,
        env=args.env
    )

    print(f"测试完成，报告已生成: {report.get('report_path')}")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()