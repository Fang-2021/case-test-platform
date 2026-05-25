import os
import yaml


def load_yaml(path):
    """读取 YAML 文件。"""
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_cases(testdata_dir, mode="mock", targets=None, tags=None, case_id=None):
    """
    加载符合条件的测试案卷。

    参数：
    - testdata_dir: 测试数据根目录，例如 testdata
    - mode: mock 或 real_desensitized
    - targets: 目标模块，例如 ["python_eval"]
    - tags: 标签，例如 ["smoke"]
    - case_id: 指定案卷，例如 case_001

    返回：
    - manifest 列表
    """
    cases = []

    target_set = set(targets or [])
    tag_set = set(tags or [])

    mode_dir = os.path.join(testdata_dir, mode)

    print("当前扫描目录:", mode_dir)
    print("目录是否存在:", os.path.exists(mode_dir))

    if not os.path.exists(mode_dir):
        raise FileNotFoundError(f"测试数据目录不存在: {mode_dir}")

    for case_name in os.listdir(mode_dir):
        case_dir = os.path.join(mode_dir, case_name)

        # 跳过非目录文件
        if not os.path.isdir(case_dir):
            continue

        manifest_path = os.path.join(case_dir, "manifest.yaml")

        print("发现案卷目录:", case_dir)
        print("manifest路径:", manifest_path)
        print("manifest是否存在:", os.path.exists(manifest_path))

        if not os.path.exists(manifest_path):
            continue

        manifest = load_yaml(manifest_path)

        # 1. 跳过未启用案卷
        if not manifest.get("enabled", True):
            print(f"跳过 {case_name}: enabled=false")
            continue

        manifest_case_id = manifest.get("case_id")
        manifest_targets = set(manifest.get("targets", []))
        manifest_tags = set(manifest.get("tags", []))

        # 2. 如果指定 --case，则只运行指定案卷
        if case_id and manifest_case_id != case_id:
            print(f"跳过 {case_name}: case_id 不匹配")
            continue

        # 3. 如果指定 --targets，则案卷 targets 必须有交集
        if target_set and not manifest_targets.intersection(target_set):
            print(f"跳过 {case_name}: targets 不匹配")
            continue

        # 4. 如果指定 --tags，则案卷 tags 必须有交集
        if tag_set and not manifest_tags.intersection(tag_set):
            print(f"跳过 {case_name}: tags 不匹配")
            continue

        manifest["_case_dir"] = case_dir
        manifest["_manifest_path"] = manifest_path

        cases.append(manifest)

    print("最终加载案卷数量:", len(cases))

    return cases