#!/usr/bin/env python3
"""从 app/project.yml 里去掉不需要的 target（阶段 A 用）。

去掉 DshLiveActivity / DshShare / DshWatch，以及 DshIOS 对它们的依赖。
理由：
  - DshWatch 是 watchOS 10，本身就是 iOS 17 配对要求，16.4 用不上；
  - DshLiveActivity / DshShare 是 app-extension，扩展里 AppIntent.perform()
    在 iOS 16.4 下不合法，会先于主 App 失败并中止整轮编译，
    导致拿不到主 App 的完整错误清单。

用法: python3 scripts/ci/trim_targets.py app/project.yml
"""
import re
import sys

DROP = ("DshLiveActivity", "DshShare", "DshWatch")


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


def main(path):
    with open(path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines(keepends=True)

    lines, removed_targets = drop_target_blocks(lines, set(DROP))
    lines, removed_deps = drop_dependency_lines(lines, set(DROP))

    with open(path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    print(f"removed targets: {removed_targets}")
    print(f"removed dependency lines: {removed_deps}")

    text = "".join(lines)
    leftover = [n for n in DROP if re.search(rf"^\s+-\s+target:\s*{n}\s*$", text, re.M)]
    if leftover:
        print(f"ERROR: still referenced as dependency: {leftover}", file=sys.stderr)
        return 1
    for n in DROP:
        if re.search(rf"^  {n}:\s*$", text, re.M):
            print(f"ERROR: target block still present: {n}", file=sys.stderr)
            return 1
    print("OK: targets and dependencies removed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "app/project.yml"))
