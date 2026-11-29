#!/usr/bin/env python3
"""从 app/project.yml 里去掉不需要的 target（阶段 A 用）。

去掉 DshLiveActivity / DshShare / DshWatch，以及 DshIOS 对它们的依赖。
用 `--keep DshShare` 可以把某个 target 留下（分享扩展现在就是留着的）。
另外去掉部署目标用不上的资源：
  - AppShortcuts.xcstrings 只有 iOS 17 起支持（16.4 下是硬错误，
    "AppShortcuts.xcstrings is only supported for iOS 17.0 and above"）。

理由：
  - DshWatch 是 watchOS 10，本身就是 iOS 17 配对要求，16.4 用不上；
  - DshLiveActivity / DshShare 是 app-extension，扩展里 AppIntent.perform()
    在 iOS 16.4 下不合法，会先于主 App 失败并中止整轮编译，
    导致拿不到主 App 的完整错误清单。

用法: python3 scripts/ci/trim_targets.py app/project.yml
"""
import os
import re
import sys

DROP = ("DshLiveActivity", "DshShare", "DshWatch")

# 想留着哪个 target 就不裁：--keep DshShare（可重复）。分享扩展不依赖 iOS 17
# 的 API，加回来后「系统分享 → AI Pocket」这条路才通。
KEEP = set()


def dropped():
    """实际要裁的那几个 = DROP 去掉 --keep 指定的。"""
    return set(DROP) - KEEP


def drop_target_blocks(lines, names):
    """删掉缩进为 2 的 `  Name:` 开头的整块，直到下一个同级 key 或文件结束。"""
    out, i, removed = [], 0, []
    while i < len(lines):
        m = re.match(r"^  ([A-Za-z_][\w]*):\s*$", lines[i])
        if m and m.group(1) in names:
            removed.append(m.group(1))
            i += 1
            # 吃掉属于这个 target 的所有行（缩进 > 2，或空行），直到下一个同级 key
            while i < len(lines):
                nxt = re.match(r"^  ([A-Za-z_][\w]*):", lines[i])
                if nxt and nxt.group(1) not in names:
                    break
                if nxt and nxt.group(1) in names:
                    break
                i += 1
            continue
        out.append(lines[i])
        i += 1
    return out, removed


def drop_dependency_lines(lines, names):
    """删掉 DshIOS.dependencies 里 `- target: DshXxx` 那几行，连同紧邻的上方注释。"""
    out, i, removed = [], 0, []
    while i < len(lines):
        m = re.match(r"^\s+-\s+target:\s*(\w+)\s*$", lines[i])
        if m and m.group(1) in names:
            removed.append(m.group(1))
            # 回退删掉紧贴着的注释行
            while out and out[-1].lstrip().startswith("#"):
                out.pop()
            i += 1
            continue
        out.append(lines[i])
        i += 1
    return out, removed


def deployment_target(project_path):
    """从 project.yml 里读 `deploymentTarget:` 下的 `iOS:`。"""
    with open(project_path, "r", encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"deploymentTarget:\s*\n(?:\s+[A-Za-z]+:\s*\"[^\"]*\"\s*\n)*?\s+iOS:\s*\"([0-9.]+)\"", text)
    return m.group(1) if m else None


def drop_unsupported_resources(project_path, target):
    """去掉比部署目标要求更高的资源（目前只有 iOS 17 起的字符串目录）。"""
    if not target:
        return []
    try:
        major = int(str(target).split(".")[0])
    except ValueError:
        return []
    if major >= 17:
        return []
    root = os.path.dirname(os.path.abspath(project_path))
    dropped = []
    for rel in ("DshIOS/AppShortcuts.xcstrings",):
        full = os.path.join(root, rel)
        if os.path.exists(full):
            os.remove(full)
            dropped.append(rel)
    return dropped


def main(path):
    with open(path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines(keepends=True)

    target = deployment_target(path)
    removed_resources = drop_unsupported_resources(path, target)

    names = dropped()
    lines, removed_targets = drop_target_blocks(lines, names)
    lines, removed_deps = drop_dependency_lines(lines, names)

    with open(path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    print(f"removed targets: {removed_targets}")
    print(f"removed dependency lines: {removed_deps}")
    print(f"deployment target: {target}")
    print(f"removed resources: {removed_resources}")

    text = "".join(lines)
    leftover = [n for n in names if re.search(rf"^\s+-\s*target:\s*{n}\s*$", text, re.M)]
    if leftover:
        print(f"ERROR: still referenced as dependency: {leftover}", file=sys.stderr)
        return 1
    for n in names:
        if re.search(rf"^  {n}:\s*$", text, re.M):
            print(f"ERROR: target block still present: {n}", file=sys.stderr)
            return 1
    print("OK: targets and dependencies removed")
    return 0


def parse_args(argv):
    """位置参数是 project.yml，`--keep Xxx` 可以写多次。"""
    path = "app/project.yml"
    i = 0
    while i < len(argv):
        if argv[i] == "--keep":
            KEEP.add(argv[i + 1])
            i += 2
            continue
        path = argv[i]
        i += 1
    return path


if __name__ == "__main__":
    sys.exit(main(parse_args(sys.argv[1:])))
