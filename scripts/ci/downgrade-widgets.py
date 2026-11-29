"""阶段 C.2：把小组件/实时活动（DshLiveActivity）降到 iOS 16.4 能编。

这个 target 上游是照 iOS 17 写的，直接编会在四处报错：

| 东西 | 从哪版才有 | 处理 |
|---|---|---|
| `.containerBackground(_:for:)` | 17.0 | 换成 `.widgetBackgroundCompat(...)`，16.4 下铺底色 |
| `Button(intent:)` | 17.0 | 换成 `ButtonCompat(intent:label:)`，16.4 下只画不响应 |
| `AppIntentConfiguration` + `AppIntentTimelineProvider` | 17.0 | 改成 `StaticConfiguration` + `TimelineProvider` |
| `.contentTransition(.symbolEffect(.replace))` | 17.0 | 删掉 |

`ControlWidget`（iOS 18）不用动：上游本来就标了 `@available(iOS 18.0, *)`，
`WidgetBundle` 里也是 `if #available(iOS 18.0, *)` 引的。`AlarmKit`（26.0）同理，weak link 加版本判断。

代价（都在计划里记着）：Mini Apps 小组件不再认用户挑的那几个，只显示最新的；
实时活动里的静音/挂断/允许按钮点了没反应，只能看。

用法: python3 scripts/ci/downgrade-widgets.py <repo>
"""
import os
import sys

LIVE = "app/LiveActivity"

COMPAT = '''import SwiftUI

// iOS 16.4 的两个垫片：这个 target 里有两样东西是 iOS 17 才有的，
// 由 scripts/ci/downgrade-widgets.py 把调用点换成这里的名字。
// 要注意这个文件本身也在 LiveActivity 目录里，脚本会跳过它，别再被替换一次。

/// `.containerBackground(_:for:)` 的参数类型，iOS 17 才有；这里只为了收下 `.widget`。
struct WidgetBackgroundPlacement {
    static var widget: WidgetBackgroundPlacement { WidgetBackgroundPlacement() }
}

extension View {
    /// 16.4 没有容器背景的概念，铺一层底色就够了。
    /// 注意 `containerBackground(_:for:)` 收的是 `ShapeStyle` 不是 `View`（另一条重载才收 View）。
    @ViewBuilder
    func widgetBackgroundCompat<S: ShapeStyle>(_ background: S, for placement: WidgetBackgroundPlacement) -> some View {
        if #available(iOS 17.0, *) {
            self.containerBackground(background, for: .widget)
        } else {
            self.background(background)
        }
    }

    @ViewBuilder
    func widgetBackgroundCompat<V: View>(for placement: WidgetBackgroundPlacement, @ViewBuilder _ content: () -> V) -> some View {
        if #available(iOS 17.0, *) {
            self.containerBackground(for: .widget) { content() }
        } else {
            self.background(content())
        }
    }
}

/// `Button(intent:)` 是 iOS 17 才有的。16.4 下实时活动里的按钮只能看：画出同样的标签，
/// 但不接手势（点了没反应，也不会误触发别的东西）。
struct ButtonCompat<Intent, Label: View>: View {
    private let label: Label

    init(intent: Intent, @ViewBuilder label: () -> Label) {
        self.label = label()
    }

    var body: some View {
        label
    }
}
'''

STATIC_PROVIDER = '''struct MiniAppsProvider: TimelineProvider {
    func placeholder(in context: Context) -> MiniAppsEntry {
        MiniAppsEntry(date: .now, apps: [MiniAppSummary(id: "demo", name: String(localized: "记账本"), icon: "💰", color: "#FF9500")])
    }

    /// 用 completion 那套写法：`TimelineProvider` 的协议要求就是这两个，只写 async 版不会自动满足。
    /// 16.4 的静态配置也没有「用户挑哪几个」这一层，按最新的取。
    func getSnapshot(in context: Context, completion: @escaping (MiniAppsEntry) -> Void) {
        completion(entry(context))
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<MiniAppsEntry>) -> Void) {
        completion(Timeline(entries: [entry(context)], policy: .never))
    }

    private func entry(_ context: Context) -> MiniAppsEntry {
        let all = MiniAppCatalog.read()
        let limit = context.family == .systemSmall ? 1 : 4
        return MiniAppsEntry(date: .now, apps: Array(all.prefix(limit)))
    }
}'''


def read(path):
    with open(path, "rb") as f:
        raw = f.read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    crlf = "\r\n" in text
    return text.replace("\r\n", "\n"), bom, crlf


def write(path, flat, bom, crlf):
    out = flat.replace("\n", "\r\n") if crlf else flat
    data = out.encode("utf-8")
    if bom:
        data = b"\xef\xbb\xbf" + data
    with open(path, "wb") as f:
        f.write(data)


def replace_struct(text, header, body):
    """把 `header {...}` 整块换成 body，按花括号配平找结尾（跳过字符串和注释）。"""
    start = text.find(header)
    if start < 0:
        return None
    i = text.find("{", start)
    if i < 0:
        return None
    depth, n, instr, line_comment = 0, len(text), False, False
    while i < n:
        c = text[i]
        if line_comment:
            if c == "\n":
                line_comment = False
            i += 1
            continue
        if instr:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                instr = False
            i += 1
            continue
        if text.startswith("//", i):
            line_comment = True
            i += 2
            continue
        if c == '"':
            instr = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[:start] + body + text[i + 1:]
        i += 1
    return None


def patch(root):
    live = os.path.join(root, LIVE)
    changes = []

    # 垫片文件先落地，下面替换时跳过它
    compat_path = os.path.join(live, "WidgetCompat.swift")
    write(compat_path, COMPAT, False, False)
    changes.append("+ WidgetCompat.swift")

    for name in sorted(os.listdir(live)):
        if not name.endswith(".swift") or name == "WidgetCompat.swift":
            continue
        path = os.path.join(live, name)
        flat, bom, crlf = read(path)
        before = flat

        # 1. containerBackground → 垫片
        flat = flat.replace(".containerBackground(", ".widgetBackgroundCompat(")
        # 2. Button(intent:) → 垫片
        flat = flat.replace("Button(intent:", "ButtonCompat(intent:")
        # 3. symbolEffect 那行整行删掉（只用在 contentTransition 上）
        lines = [l for l in flat.split("\n") if "symbolEffect" not in l]
        flat = "\n".join(lines)
        # 4. Mini Apps 小组件改成静态配置
        if "AppIntentConfiguration(kind: MiniAppCatalog.widgetKind" in flat:
            flat = flat.replace(
                "AppIntentConfiguration(kind: MiniAppCatalog.widgetKind, intent: MiniAppsWidgetIntent.self, provider: MiniAppsProvider())",
                "StaticConfiguration(kind: MiniAppCatalog.widgetKind, provider: MiniAppsProvider())",
            )
            replaced = replace_struct(flat, "struct MiniAppsProvider: AppIntentTimelineProvider {", STATIC_PROVIDER)
            if replaced is None:
                raise SystemExit("MiniAppsProvider 没换成功")
            flat = replaced

        if flat != before:
            write(path, flat, bom, crlf)
            changes.append(name)

    # 复核：剩下的调用点应该一个不剩
    leftover = []
    for name in sorted(os.listdir(live)):
        if not name.endswith(".swift") or name == "WidgetCompat.swift":
            continue
        text = open(os.path.join(live, name), encoding="utf-8").read()
        for token in (".containerBackground(", "Button(intent:", ".symbolEffect(",
                      "AppIntentTimelineProvider", "AppIntentConfiguration("):
            if token in text:
                leftover.append(f"{name}: {token}")
    if leftover:
        raise SystemExit("还有没换掉的: " + ", ".join(leftover))

    return changes


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    for c in patch(root):
        print("  " + c)
    print("widget/活件降级完成（iOS 16.4）")