# AI Pocket — 交接

> **读的顺序**：`CLAUDE.md` 是上游的编码约定（提交粒度、翻译规则、升级回归流程），仍然全部有效；
> 这份只讲**本 fork 与上游的差异、当前状态、构建链路和踩过的坑**。两份都要读。
>
> 这是 `imsai-sh/fish-pocket`（Fish Pocket）的个人 fork，把最低系统从 iOS 17.0 降到 **iOS 16.4**，
> 用 **TrollStore 直装**（`ldid -S` 自签，不需要 Apple 开发者账号）。
> 目标机：**iPhone 14 / iOS 16.6.1 / 已装 TrollStore**。
>
> 许可义务（上游 MIT + 附加条款）已经履行：改了 bundle id、改了 App 显示名、README 里写明了来源、
> **没有**换上游图标冒充官方。别把它改回去。

---

## 0. 现在到哪一步了

**能装、能跑、日常可用。** 真机装过、无闪退、能发消息收流式回复、能用第三方 API。
当前包：`1.2.2 (12)`，191.2 MB，59 个 Mach-O，`sha256 5c9d3d5e…98d8`。

| 能力 | 在包里 | 真机验过 |
|---|---|---|
| 原生会话页（流式、工具调用、审批） | ✅ | ✅ 装过能用 |
| Bot 群聊、Mini Apps、插件、连接器、计划任务 | ✅ | 部分 |
| 语音通话、生图、模型服务商（含第三方 API） | ✅ | 部分 |
| 系统分享扩展（别的 App 分享进来） | ✅ | ❌ 没验 |
| 主屏幕/锁屏小组件 ×4 | ✅ | ❌ 没验 |
| 灵动岛/锁屏实时活动 ×3 | ✅ | ❌ 没验 |
| 控制中心「新对话」按钮 | ❌ iOS 18 才有 | — |
| Apple Watch App | ❌ 做不了 | — |

**手表不是排期问题**：watchOS 10 要求配对的 iPhone 是 iOS 17+，16.6.1 配不上。永远不做。

细节与实测数据在 `docs/plan.md`（§0 一页结论、§1.2 降级实测、§1.3 打包链、§1.4 第三方 API、
§1.5 分享扩展、§1.6 小组件/实时活动）。给最终用户的安装说明在 `docs/install-ai-pocket.md`。

---

## 1. 三份文件，哪份是权威

| 位置 | 是什么 | 谁是权威 |
|---|---|---|
| **本仓库** `main` | 代码 + CI 脚本 + 本文档 | ✅ **唯一权威** |
| `docs/plan.md`、`docs/install-ai-pocket.md` | 计划与实测记录、安装说明 | 仓库这份是发布版；本地编辑区在工作区 `D:\Dev\IOS APP\docs\`，**同步方向永远 工作区 → 仓库** |
| `D:\Dev\IOS APP\{.tmp,ref,dist,scripts}` | 本地临时：CI 日志、上游源码快照、下载好的 IPA、一次性脚本 | ❌ 不进仓库，别当代码看 |

仓库里 `app/` 的源码是**已经降级过的**（`ObservableObject` 体系），不是上游原样。
但 **`app/LiveActivity/` 保持上游原样**，16.4 的降级是 CI 里跑 `scripts/ci/downgrade-widgets.py` 临时改的
（这样以后上 iOS 17+ 直接不跑这个脚本就行）。**这条区别很重要**，见 §3。

---

## 2. 构建：只有一条路（不用 Mac）

Windows 11 上没有 Xcode。所有编译都在 GitHub Actions 跑。

```powershell
# gh 不在 PATH 里，每个新 shell 先补：
$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ";" + [Environment]::GetEnvironmentVariable('Path','User')

cd D:\Dev\IOS APP\work\fish-pocket
git push origin main
gh workflow run trollstore-ipa.yml -f deployment_target=16.4 -R weihao0929/fish-pocket
gh run list -R weihao0929/fish-pocket --workflow=trollstore-ipa.yml --limit 1
gh run view <id> -R weihao0929/fish-pocket --json jobs   # 看 steps
```

- runner：`xcode-27`（Xcode 27.2），跑一次 **10–20 分钟**（不是文档早期写的 6–7 分钟，加扩展后变慢了）
- 产物：`ipa-latest` release 里的 `AiPocket.ipa`，**每次构建覆盖同一个 tag**
- 下载：直连 GitHub 约 31–40 KB/s，**必须走 `https://gh-proxy.com/` 前缀**（约 100–127 KB/s，191 MB 约 34 分钟）。
  其它镜像（ghproxy.net、ghfast.top、ghproxy.cc、gh.llkk.cc、hub.gitmirror.com、jsdelivr）全部实测不通。
  `curl.exe` 还要加 `--ssl-no-revoke`，否则报 `CRYPTO_REVOCATION_OFFLINE`。

工作流步骤（`.github/workflows/trollstore-ipa.yml`）：

```
选 Xcode 27.2 → 改部署目标 → 裁 target → 降级小组件 → ci_post_clone.sh（装工具链/引擎/生成工程）
→ xcodebuild archive（不签名）→ 装 ldid → make-ipa.sh（删 _CodeSignature + 逐个 ldid 自签）
→ 核对 → 上传 artifact → 发布到 release
```

**归档那步必须用 `set -o pipefail` + `if ! xcodebuild … > log`**。以前写成
`xcodebuild … | tee log | tail -40`，xcodebuild 失败了管道还是 0，工作流继续往下跑，
最后报「archive 不存在」——错误清单也被 `tail` 裁没了。这个坑在 §5 里再提一次，因为它骗了人两轮。

---

## 3. 改代码：先想清楚改在哪一层

这是本 fork 最容易搞错的地方。三种位置，别混：

| 位置 | 什么时候用 | 例子 |
|---|---|---|
| **仓库源码**（改了就提交） | 要让 16.4 长期成立的改动 | `AppModel` 从 `@Observable` 改成 `ObservableObject`+`@EnvironmentObject`（61/221 处）、`Core/CompatShims.swift`（170 行）、`Shared/ContentUnavailableCompat.swift`（53 行）、68 处 `#available(iOS 17/18/26)` 分支的 legacy 路径 |
| **CI 期脚本**（仓库源码保持上游原样，构建时改） | 只为了 16.4 出包、以后要回滚的改动 | `scripts/ci/trim_targets.py`（裁 `DshWatch`）、`scripts/ci/downgrade-widgets.py`（把小组件 4 处 iOS 17 接口换垫片） |
| **工作区一次性脚本**（`D:\Dev\IOS APP\scripts\`，历史归档） | 已经做完、只作记录的批量改造 | `codemod_observable*.py`、`ios164-shims*.py`、`rename-identity.py`、`brand-rename.py` |

判断标准：**这个改动在 iOS 17 上还是正确的吗？** 是 → 仓库源码；只是为了在 16.4 上编过 → CI 期脚本。

---

## 4. 目录地图（仓库）

```
app/
  DshIOS/            主 App（217 个 Swift 文件 / 78.7k 行，原生会话页）
    Views/           ConversationView.swift(2165 行) ComposerView.swift(1083) 等
    Core/            AppModel、NodeEngine、CompatShims.swift
    LiveActivityController.swift  WidgetSnapshotWriter.swift  ← 给小组件供数据，还在
  Shared/            主 App 和扩展共用（11 文件）★ 扩展看得见的只有这里
  LiveActivity/      小组件 + 实时活动（9 文件 1386 行）★ CI 期降级
  ShareExtension/    分享扩展
  project.yml        XcodeGen 的唯一工程定义（仓库里没有 .xcodeproj）
  ci_scripts/ci_post_clone.sh   装工具链、nodejs-mobile、Python、libgit2、ffmpeg、引擎、xcodegen
scripts/ci/
  trim_targets.py           裁 target（--keep DshShare --keep DshLiveActivity）
  downgrade-widgets.py      小组件/实时活动降到 16.4（4 处替换）
  make-ipa.sh               签名 + 打包
  trollstore.entitlements   主 App：platform-application + app group + …
  trollstore-appex.entitlements  扩展：只有 app group
native/                     DshRoot.framework 等原生桥
engine/                     引擎（Node 侧）
docs/
  AIPOCKET.md                本文
  plan.md                    计划 + 全部实测数据（46 KB）
  install-ai-pocket.md       给用户的安装说明
  native-services.md         上游文档
  remote-control.md          上游文档
```

**`Shared/` 是硬边界**：主 App 和扩展共用一个 target 源集合，任何挪进 `app/DshIOS/` 的「通用」东西，
扩展立刻看不见（踩过一次：`ContentUnavailableCompat` 原来在 `DshIOS/Core/`，分享扩展编不过）。
要把垫片给扩展用，就放 `app/Shared/`。

---

## 5. 已知坑（照症状查）

| 症状 | 原因 | 解法 |
|---|---|---|
| 工作流报「archive 不存在」，但日志里只有 `** ARCHIVE FAILED **` 和一堆编译进度 | `\| tee \| tail -40` 吞了退出码，错误清单被 tail 裁掉 | 归档步骤用 `set -o pipefail` + `if ! xcodebuild … > log`，失败时 `grep error:` |
| `error: AppShortcuts.xcstrings is only supported for iOS 17.0 and above` | 资源目录也有版本门槛 | `trim_targets.py` 在 major<17 时删掉它 |
| `error: instance method 'containerBackground(_:for:)' requires that 'V' conform to 'ShapeStyle'` | 那个重载收 `ShapeStyle` 不是 `View` | 垫片签名写 `<S: ShapeStyle>`，兜底用 `.background(S)` |
| `Type 'X' does not conform to protocol 'TimelineProvider'` | 只写了 async 版 | `TimelineProvider` 要 completion 版；async 变体只给 `IntentTimelineProvider`/`AppIntentTimelineProvider` |
| 扩展里 `cannot find 'XXX' in scope` | 那个类型在 `app/DshIOS/` 下 | 挪进 `app/Shared/`，并在扩展 target 的 sources 里加 |
| `.appex` 能启动但读不到共享容器 | `ldid -S` 不带 entitlements，通用签名循环把 appex 当普通 Mach-O 了 | `make-ipa.sh` 在通用循环之后单独给 `PlugIns/*.appex` 签 `trollstore-appex.entitlements`（只有 app group，**不含** platform-application） |
| compile 报「SwiftCompile … failed」但看不到具体 error | 并行编译，error 行在很上面 | 别用 `tail`，直接 `grep -E 'error:'` 全量日志 |
| 幂等脚本重跑把文件改坏 | 脚本没做「已改过就跳过」 | 所有 `scripts/ci/*.py` 都要可重复执行；改前 `assert` 锚点在不在 |
| Python 脚本写出乱码 / `UnicodeDecodeError` | Windows 默认 GBK | 读写都走 `raw.decode("utf-8-sig")`，保留 BOM 和 CRLF；`$env:PYTHONIOENCODING="utf-8"` |
| PowerShell `"$var:"` 报「不能接受':'后面的文本」 | 解析器问题 | 用 `${var}`，或者干脆把逻辑写进 Python |
| `gh` 说 `could not find any workflows named …` | 没带 `-R`，或 gh 不在 PATH | 每次调用带 `-R weihao0929/fish-pocket`；PATH 见 §2 |

---

## 6. 待办（按优先级）

### P0 —— 真机验收（只有 iPhone 能做，CI 验不到）

1. **小组件**：长按主屏空白 → `+` → 搜 AI Pocket → 应出现 4 个（会话列表 / Mini Apps / 网页版 / 新对话）
2. **实时活动**：发一条消息，回主屏看灵动岛有没有冒会话状态；语音通话时看通话卡片；闹钟触发时看锁屏
3. **分享扩展**：在 Safari/照片里分享 → 应出现「AI Pocket」→ 选了之后内容进输入框、**不自动发送**
   - 如果分享面板里始终找不到：退路是给 appex 的 entitlements 加 `platform-application` 再重建
4. **性能三条**：流式回复时滚动跟不跟手（R3 风险：`AppModel` 是 `ObservableObject`，约 197 个
   `@EnvironmentObject` 读者，16.4 没有细粒度追踪，每个 token 都全量重算）、
   `.ios/engine.log` 第一行的 `jitless=`（`false` 最好）、复制粘贴有没有「已粘贴」横幅

### P1 —— 两个还活着的死入口

- **探索 → Apple Watch**（`DshIOS/Views/WatchSetupPage.swift`，`ExploreTabView.swift:58` 引的）：
  永远装不上，点进去是一条走不通的教程。藏掉。
- **设置 → 小组件**（`DshIOS/Core/HomeScreenShortcut.swift:69,96,97`）：小组件现在真有了，
  这个开关可以留，但要确认文案和实际行为一致。

### P2 —— 完成度

- **App 图标**还是上游那条大肥鱼。`scripts/make-appicon.py` 在工作区，需要一套新图。
- **阶段 C（逐屏原生化）没开始**：引擎能力和原生页面之间的对齐。
  `WKWebView` 只剩 8 个文件用（Mini Apps、BotHTMLBlock、BrowserView、FilesView、MathKaTeX、
  PluginsView、SchedulesView、NodeEngine）。
- 上游 `ios-build.yml` 还在每次 push 到 `main` 时触发一次模拟器构建（无用且耗时）。
  可以加 `paths-ignore` 或改成 `workflow_dispatch`。

---

## 7. 不许碰的东西

1. **上游署名**：`README.upstream.md`、`README.upstream.en.md`、`THIRD_PARTY_NOTICES.md`、
   `LICENSE` 里的「Fish Pocket」**不要**批量改名。
2. **bundle id / app group / URL scheme**：`com.weihao0929.aipocket`、`group.com.weihao0929.aipocket`、
   `aipocket`。改了就是另一个 App，装不上、读不到旧数据。
3. **`MinimumOSVersion`**：16.4 是硬底线。往下到 16.0 要多付 19 个文件的条件编译，这台机器用不到。
4. **`.gitignore` 里的东西**（`app/build/`、`vendor/`、`engine/node_modules/`、`__pycache__/`）：
   曾经把 `.pyc` 提交进去过，别重犯。
5. **`app/project.yml` 是唯一工程定义**：不要提交 `.xcodeproj`，它由 `xcodegen` 生成。

---

## 8. 三个平台事实（省得重新查）

1. **TrollStore 的签名**：`ldid -S` + entitlements。主 App 需要 `platform-application`（脱离沙盒读写），
   扩展**不能**带（带了会被拒载）。entitlements 里的值**必须写死**，`ldid` 不展开 `$( )`。
2. **iOS 16.4 没有 Observation**：`@Observable` / `@Environment(T.self)` / `@Bindable` /
   `withObservationTracking` 全不可用，已整体换成 `ObservableObject` + `@Published` + `@EnvironmentObject`。
   `AppShortcuts.xcstrings`、`ControlWidget`(18)、`Button(intent:)`(17)、`containerBackground`(17)、
   `AppIntentConfiguration`(17) 这些也要各自处理。
3. **runner 的 Xcode 27.2 接受 16.0–26.0 的部署目标**，编译器本身不拦 16.4；拦你的是**API 可用性**和
   **类型检查超时**（`ConversationView`、`RemoteConversationView` 的超长修饰符链各撞过一次，靠拆链解决）。
