"""Build a local Clash Meta for Android profile from the original subscription."""
from __future__ import annotations

import argparse
import copy
from pathlib import Path

from generate import FILES, ROOT, Invalid, load, require, yaml


def merge(base, fragment):
    require(isinstance(base, dict), "原始订阅必须是 YAML 对象")
    for key in ("proxies", "proxy-groups", "rules"):
        require(isinstance(base.get(key, []), list), f"原始订阅的 {key} 必须是列表")
    for key in ("proxy-providers", "rule-providers", "dns"):
        require(isinstance(base.get(key, {}), dict), f"原始订阅的 {key} 必须是对象")
    require(base.get("proxies") or base.get("proxy-providers"), "原始订阅缺少节点或代理集合")
    result = copy.deepcopy(base)
    groups = fragment.get("proxy-groups", [])
    rules = fragment["rules"]
    names = {"DIRECT", "REJECT"}
    names.update(item["name"] for item in [*base.get("proxies", []), *base.get("proxy-groups", []), *groups]
                 if isinstance(item, dict) and isinstance(item.get("name"), str))
    targets = {rule.split(",")[2] for rule in rules}
    targets.update(name for group in groups for name in group["proxies"])
    missing = targets - names
    require(not missing, "基础订阅缺少策略组或节点：" + "、".join(sorted(missing)))

    result["rule-providers"] = {**result.get("rule-providers", {}), **fragment["rule-providers"]}
    if groups:
        group_names = {group["name"] for group in groups}
        result["proxy-groups"] = [*groups, *(group for group in result.get("proxy-groups", [])
                                            if group["name"] not in group_names)]
    rule_set = set(rules)
    result["rules"] = [*rules, *(rule for rule in result.get("rules", []) if rule not in rule_set)]
    if "dns" in fragment:
        result["dns"] = {**result.get("dns", {}), **fragment["dns"]}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="原始订阅的本地 YAML")
    parser.add_argument("output", type=Path, help="要新建的完整配置 YAML")
    parser.add_argument("--fragment", type=Path, default=ROOT / "Overwrite" / FILES["clashmeta"])
    args = parser.parse_args()
    try:
        base = yaml.safe_load(args.base.read_text(encoding="utf-8"))
        fragment = load(args.fragment.read_text(encoding="utf-8"))
        merged = merge(base, fragment)
        content = yaml.safe_dump(merged, allow_unicode=True, sort_keys=False)
        with args.output.open("x", encoding="utf-8") as f:
            f.write(content)
    except (OSError, Invalid, yaml.YAMLError, KeyError, IndexError, TypeError) as exc:
        if isinstance(exc, Invalid):
            parser.exit(1, f"合并失败：{exc}\n")
        parser.exit(1, "合并失败。请检查输入文件、YAML 格式和输出路径，输出文件必须尚未存在。\n")
    print("完整配置已生成，可导入 Clash Meta for Android。")


if __name__ == "__main__":
    main()
