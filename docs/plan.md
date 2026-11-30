# DSH iOS（TrollStore 个人版）功能与开发步骤规划 v8

> 2026-11-29 更新。依据：`ref/fp/fish-pocket-main`（MIT + 附加条款）源码实测、Product Review Team 三份专家评审、TrollStore 公开资料、**GitHub Actions 上 31 轮真实编译实测**。
> v8 变更：**小组件 / 实时活动加回来了**（`DshLiveActivity.appex` 进包，59 个 Mach-O 全部自签）。四处 iOS 17 接口降级到 16.4，全放在 CI 期脚本里，仓库源码保持上游原样。见 §1.6。
> v7 变更：**分享扩展加回来了**（`DshShare.appex` 进包，57 个 Mach-O 全部自签）。补的过程中修掉两处真问题：兼容垫片没编进扩展、appex 缺自己的 entitlements。见 §1.5。
> v6 变更：**真机装上了，没闪退**（iPhone 14 / 16.6.1）。用户反馈「只能用 API 密钥，没法填第三方地址」—— 功能本来就有（`高级 → API 地址`、`自定义 API`），但藏得太深等于没有，改成明面入口，见 §1.4。
> v5 变更：**阶段 B 打通，第一个 TrollStore IPA 出包**（190 MB，run `46230304320`）。标识改成 AI Pocket，界面文案跟着改，打包链固化进 CI，见 §1.3。
> v4 变更：**16.4 降级完成，`** BUILD SUCCEEDED **`，零错误**（run `46225883615`）。383 条报错全部消灭，见 §1.2。
> v3 变更：阶段 0.0 / 0.1 已在真实 CI 上跑通（fork `weihao0929/fish-pocket`）。`xcode-27` runner 确认存在且含 Xcode 27.2，接受 16.4；**R5 解除**；拿到 383 条实测报错，**约 95% 是 Observation 一套宏**，真实 API 只需改 10 个文件。
> v2 变更：设备确认为 **iPhone 14 / iOS 16.6.1 / 已装 TrollStore**，两条阻断风险解除；最低系统建议调整为 **16.4**；构建链路定为 **GitHub Actions**（后改为公开仓库）。

---

> **这份是计划与历史记录**（决策过程、每次实测的错误清单和数据）。
> 想知道「现在能干什么、怎么出包、有哪些坑、下一步做什么」，看 **[AIPOCKET.md](AIPOCKET.md)**。

## 0. 一页结论

**路线：原生会话页为交付主体，WebView 只做①打通脚手架 ②长尾兜底。**

设备确认后的状态：

| 原风险 | 状态 |
|---|---|
| R1 目标机不在 TrollStore 区间 | ✅ **解除**：16.6.1 在支持区间（14.0β2–16.6.1、16.7 RC、17.0）内，且已实际装好 |
| R2 A11 机型缺 LSE 引擎不启动 | ✅ **解除**：iPhone 14 = A15，具备 ARMv8.1 原子指令 |
| 最低系统 16.0 | ✅ **已定 16.4**（16.0 要多付 19 个文件条件编译，你的机器用不到） |
| 16.4 编译 | ✅ **已通过**：`** BUILD SUCCEEDED **`，0 error（run `46225883615`，8 分 33 秒） |
| TrollStore IPA | ✅ **已出包**：190 MB，56 个 Mach-O 已 ldid 签名（run `46230304320`，20 分 57 秒） |
| 真机跑通 | ✅ **已装，无闪退**（iPhone 14 / iOS 16.6.1，TrollStore 直装） |
| 小组件 / 实时活动 | ✅ **已进包**（2026-11-29）。16.4 下按钮点不动、Mini Apps 小组件不认选中的，见 §1.6 |
| 构建链路 | ✅ **已实测跑通**：GitHub Actions + 公开仓库 fork，单 job 全程 **6–7 分钟**（§9） |
| R5 编译器不接受 16.4 / 大 body 编不动 | ⚠️ **半解除**：镜像接受 16.0–26.0（§1.1 无超时）；但降级后**真的撞上两次类型检查超时**（`ConversationView`、`RemoteConversationView` 的超长修饰符链），靠拆链解决（§1.2 第 8 步） |

**降级已经做完了，代价和当初判断的不一样。** 计划早期按静态扫描估「152 个文件、62.8% 命中」；实测第一轮是 383 个报错点、96 个文件，其中 364 个（95%）只是 Observation 一套宏 —— 判断对了一半：

> **一次大改造（脚本化）+ 一堆小收尾（逐个改）**，不是「152 个文件逐个攻关」，但也不是「改完 Observation 就收工」。
> Observation 那步一次做完把 383 降到 43；**剩下 38 条花掉了 20 多轮 CI**，而且每清掉一批才露出下一批（编译器每条表达式只报第一个错）。

最后还额外撞上两类东西，当初完全没预计到：**9 条资源/工程配置层面的错误**（`AppShortcuts.xcstrings` 只支持 iOS 17+）和**两次类型检查超时**（超长 SwiftUI 修饰符链）。详见 §1.2。

---

## 1. 静态扫描基线（全树 242 文件，`scripts/compat-scan.ps1`）——估算，§1.1 是实测

| API | 最低系统 | 档位 | 命中 | 文件 |
|---|---|---|---|---|
| `@Observable` / `import Observation` | 17.0 | 重写 | 92 | 54 |
| `@Environment(T.self)` | 17.0 | 重写 | 215 | 82 |
| `@ObservationIgnored` | 17.0 | 重写 | 236 | 35 |
| `onChange(of:)` 双参 | 17.0 | 垫片 | 147 | 46 |
| `.smooth/.snappy/.bouncy` | 17.0 | 垫片 | 45 | 21 |
| `ContentUnavailableView` | 17.0 | 垫片 | 41 | 20 |
| `@Bindable` | 17.0 | 重写 | 7 | 6 |
| `MainActor.assumeIsolated` | 17.0 | 重写 | 26 | 12 |
| `@Entry`（宏，待编译验证） | 17.0 | ? | 13 | 5 |
| `.containerBackground` / `AppIntentConfiguration` | 17.0 | 裁剪 | 12 + 1 | 4 + 1 |
| `.defaultScrollAnchor` | 17.0 | 垫片 | 8 | 5 |
| `symbolEffect` | 17.0 | 裁剪 | 5 | 5 |
| `.onGeometryChange`（疑已 back-deploy 至 16，**待编译确认**） | ? | 视结果 | 31 | 15 |
| `ActivityKit` | **16.1** | 条件 | 17 | 9 |
| `.scrollBounceBehavior` / `.presentation*` | **16.4** | 条件 | 11 / 10 | 10 / 6 |
| `.tabViewStyle(.sidebarAdaptable)` | 18.0 | 条件 | 3 | 1 |
| `AlarmKit` | 26.0 | 裁剪（已 weak link） | 16 | 6 |
| `glassEffect`（已 `#available(26)`） | 26.0 | 零成本 | 6 | 4 |

**扫描器汇总：受影响文件 130 个，需重写/条件编译 169 处，需加垫片 275 处。**

> ⚠️ **这张表只作历史参考**。§1.1 的编译实测推翻了其中相当一部分：`onChange` 实际只有 7 处报错（不是 147）、`.onGeometryChange`/`@Entry`/`ContentUnavailableView`/`.smooth` 等全部零报错。**以 §1.1 为准。**

**最便宜的一块**：`onChange` 双参 147 处里，**真正用到 `old` 值的只有 3 处**（`BotCharacter.swift:380`、`CandidatePanel.swift:360`、`ConversationView.swift:1093`），其余 144 处可直接降为单参。

### 工具链现状（实测）

| 项 | 状态 |
|---|---|
| `scripts/compat-scan.ps1` | ✅ **已修复**（补 UTF-8 BOM + 修 `[version]` 排序崩溃），可产出上表；原文件留 `.bak` |
| `scripts/codemod_observable.py` | ❌ **不可用**：实测会产出 `@Published var body: some View`、吞行尾换行，必须先重写 |
| `config/entitlements/trollstore.entitlements` | ⚠️ 存在但缺 `trollstore-extension.entitlements`；3 个占位符未替换 |
| 打包脚本（ldid / Payload / zip） | ❌ 不存在 |
| `vendor/`（nodejs-mobile / Python / libgit2 / FFmpeg） | ❌ 不存在，首轮须全量下载+编译 |
| `Info.plist` | ⚠️ 缺 iOS 16 键 `NSCalendarsUsageDescription` / `NSRemindersUsageDescription` |

### 1.1 编译实测（这就是真实错误清单，静态扫描的估算作废）

run `46162575091` · runner `xcode-27` · Xcode 27.2 · 部署目标 16.4 · 已裁 widget/share/watch target · 编译 **7 分 13 秒**。

| 项 | 值 |
|---|---|
| 报错点（file:line 去重） | **383** |
| 涉及文件 | **96** |
| 类型检查超时 | **0** |
| 非 iOS 17 的报错 | 2（AppIntents 在 app-extension 里的限制） |

| 类别 | 报错点 | 文件 | 编译器怎么报的 |
|---|---|---|---|
| `@Observable` | 48 | 42 | `'Observable()' is only available in iOS 17.0` |
| `@ObservationIgnored` | 134 | 25 | `'ObservationIgnored()' ...` |
| `@Environment(T.self)` | 175 | 61 | `'init(_:)' ...`（编译器不点名，175 条最容易误判） |
| `@Bindable` | 7 | 4 | `'Bindable'` / `subscript(dynamicMember:)` / `init(wrappedValue:)` |
| `onChange` 双参 | 7 | 5 | `'onChange(of:initial:_:)' ...` |
| **真实 API** | **12** | **7** | 见下表 |

**改完 Observation 后仍须单独处理的 10 个文件（19 个报错点）：**

| 文件 | 条数 | 问题 |
|---|---|---|
| `DshIOS/MiniApps/MiniAppsPage.swift` | 4 | `toolbarTitleDisplayMode`、`onChange`×2、`scrollClipDisabled` |
| `DshIOS/Views/BotCharacter.swift` | 3 | `Path.subtracting(_:eoFill:)`×3 — Bot 形象绘制 |
| `DshIOS/MiniApps/MiniAppScreen.swift` | 2 | `init(forIdentifier:)`、`toolbarTitleDisplayMode` |
| `DshIOS/Views/PluginInstallView.swift` | 2 | `environment`、`onChange` |
| `DshIOS/Views/ModelProvidersView.swift` | 2 | `onChange`×2 |
| `Shared/MiniAppCatalog.swift` | 2 | `IntentCollectionSize`、`AppIntent.perform()` 在扩展里不可用（+1 条 iOS 18 的 `init`） |
| `DshIOS/Views/BrowserView.swift` | 1 | `init(forIdentifier:)` |
| `DshIOS/MiniApps/MiniAppStore.swift` | 1 | `remove(forIdentifier:)` |
| `DshIOS/Views/OfficialPluginPages.swift` | 1 | `onChange` |
| `DshIOS/Views/PhoneControlView.swift` | 1 | `onChange` |

几条从实测里才看出来的事：

1. **静态扫描对 Observation 是低估的**：编译报 `@Observable` 48 处 / `@Environment(T.self)` 175 处，和扫描器的 92 / 215 不在一个口径上（扫描按词命中，编译按报错点）。以编译为准。
2. **`onChange` 从 147 处降到 7 处**：绝大多数双参 `onChange` 在 16.4 上**不报错**——只要不写 `old` 值，编译器会把 `of:initial:_:` 解析成可用的重载。所以「144 处可直接降单参」这个工作量**不需要做**。
3. **`.onGeometryChange`(31)、`@Entry`(13)、`ContentUnavailableView`(41)、`.smooth/.snappy`(45)、`MainActor.assumeIsolated`(26)、`.containerBackground`(12)** 全部**零报错**，即都已 back-deploy 或有可用重载。静态扫描里那一大批「待确认」可以划掉。
4. **`ActivityKit`(17 处/9 文件) 零报错** —— 16.1 引入，16.4 本来就有；`.scrollBounceBehavior` / `.presentation*`（16.4）同样零报错。当初为了这 19 个文件不肯降到 16.0 的判断得到验证。
5. **`DshLiveActivity` 这个 widget 扩展也编译整个 `Shared/`**，而扩展里 `AppIntent.perform()` 在 16.4 下不合法 → 它作为 `DshIOS` 的依赖**先失败并中止整轮**，第一轮只看到 8 条错误。裁掉三个扩展/手表 target 后主 App 的清单才出来。**这也是阶段 A.3 该做的事，不只是为了让 CI 出数。**

> 口径说明：编译器每条表达式只报第一个错，所以 383 是**下界**。Observation 改造完成后再编一次，可能浮出少量新错——预计不超过两位数。

### 1.2 降级实测：16.4 编译通过 ✅

run `46225883615` · `xcode-27` · Xcode 27.2 · 部署目标 **16.4** · 已裁 widget/share/watch · **8 分 33 秒** · **`** BUILD SUCCEEDED **`**，error 0 条。

从 run `46162575091` 的 383 条到 0，共跑了 **30 轮 CI**（每轮 8–9 分钟）。真正消灭错误的顺序，和当初估算差得很远：

| 阶段 | 报错点 | 做了什么 |
|---|---|---|
| 1 | 383 → 240 | `@Observable` → `ObservableObject`：`@Observable` 59 个类型、`@Published` 369 处、`@EnvironmentObject` 214 处、`@Bindable` 7 处，跨 122 文件，全部脚本化（`scripts/codemod_observable_v2.py`） |
| 2 | 240 → 43 | `@Environment(T.self)` → OptionalEnvironment 10 处；`import Observation` 清理 |
| 3 | 43 → 10 | 真实 API 逐个改：`toolbarTitleDisplayMode`、`scrollClipDisabled`、`WKWebsiteDataStore(forIdentifier:)`、`navigationDestination(item:)`、`Path.union`、`ContentUnavailableView`、`onChange(of:initial:)` |
| 4 | 10 → 4 | `BotCharacter` 的 `Path.subtracting` 换成 `holes` + `.destinationOut` 合成（真减法在 Canvas 里做不到） |
| 5 | 4 → 0 | 补三个垫片：`SectorMark`、`searchable(isPresented:)`、`phaseAnimator` |
| 6 | 0（假） | 一度「0 错误但 BUILD FAILED」：SPM 依赖解析失败（exit 74）被 `continue-on-error` 吞掉 → 给工作流加了「判定这次到底编译没有」这一步 |
| 7 | 又冒出 8→4→9→4→2→3→1 | 编译器每条表达式只报第一个错，清掉前一个才露出后一个：`initial: true`（6 处）、双参 `onChange`、`registerForTraitChanges`、`toolbar(removing:)`、`onScrollGeometryChange`（已在 `#available` 里） |
| 8 | 1 → 0 | **类型检查超时**（R5 以另一种形式回来了）：`ConversationView.content` 30 个修饰符一条链、`RemoteConversationView.content` 25 个修饰符，整条交给编译器会超时 → 各拆成 2–3 个 `func part<V: View>(_ view: V, _ model:)` 串起来 |
| 9 | 编译通过 | 最后一个卡点不是代码，是资源：`AppShortcuts.xcstrings` **只支持 iOS 17+** → 裁剪脚本在 16.4 下一并删掉它 |

**留下的已知警告**：`libgit2.a` / `pcre2_*.c.o` 是按 iOS 17.0 编的，链接到 16.4 时有成批 `ld: warning: object file ... built for newer 'iOS' version (17.0)`。只是警告，产物可用；如果 16.4 真机上 git 相关功能出问题，那是这条警告的锅。

**降级的技术代价（写进交付说明）**：

1. 16.4 没有 `ScrollView` 几何 → 时间线只能「到底就跟随 / 手动滚动就松手」的近似策略（`ConversationView` 里 `Metrics` 那条 `#available` 分支在 16.4 走不到）。
2. `@Published` 全量失效重算：`AppModel` 有约 **197** 个环境读者，流式输出每个 token 都会让这些视图重算一遍。iOS 17 的 `@Observable` 是细粒度的，这里没有。**这是本次降级最大的性能风险，必须真机验证（R3 仍然开着）。**
3. `withObservationTracking` 换成 `objectWillChange` 订阅（9 个文件：ShareTargetsWriter / LiveActivityController / VoiceCall / WatchLink / WidgetSnapshotWriter / RemotePresence…）：原来只盯一个字段，现在**任何** `@Published` 变化都会触发，好在它们各自有 debounce。
4. 情感动效退化：`phaseAnimator`（换 Bot 形象弹一下）、`SectorMark`（环形图→条形图）、`contentTransition(.symbolEffect)` 在 16.4 上是「直接出现」，没有过渡。

完整明细见 `.tmp/compat-164-report.md`（由 `scripts/gen-compat-report.py` 从运行日志生成）。

### 1.3 打包链：第一个 TrollStore IPA

run `46230304320` · `xcode-27` · Xcode 27.2 · 16.4 · 已裁扩展 · **20 分 57 秒** · 产物 **190 MB**（解开 543 MB）。

| 项 | 值 |
|---|---|
| bundle id | `com.weihao0929.aipocket` |
| app group | `group.com.weihao0929.aipocket` |
| 显示名 | AI Pocket（`CFBundleDisplayName`，四个 target 全改） |
| URL scheme | `aipocket`（`dsh` 置空：那是官方 DSH 的前缀，注册了会抢链接） |
| 签名 | `ldid -S` 自签，**56 个 Mach-O**，主 binary 带 TrollStore entitlements |
| 未签名文件 | 21607 个（资源、`.js`、字体、本地化） |

**链路**（`.github/workflows/trollstore-ipa.yml`，一次 dispatch 全跑完）：

1. 选 Xcode 27.2 → 改部署目标 16.4 → `trim_targets.py` 裁手表扩展（保留分享/小组件）→ `downgrade-widgets.py` 降级小组件 → 删 `AppShortcuts.xcstrings`；
2. `ci_post_clone.sh`：装工具、下载 nodejs-mobile / Python、编译 libgit2、组装引擎、`xcodegen generate`；
3. `xcodebuild archive` 全程 `CODE_SIGNING_ALLOWED=NO`；
4. `brew install ldid` → `scripts/ci/make-ipa.sh`：
   - 删掉 archive 里残留的 `_CodeSignature` 和 `embedded.mobileprovision`；
   - 先给内嵌的 56 个 Mach-O `ldid -S`（框架、dylib），**最后**签主 binary（带 entitlements），免得被覆盖；
   - 断言签名里没有没展开的 `$(...)`（Xcode 的 `$(DSH_APP_GROUP)` 在 ldid 里不会展开，所以 entitlements 文件是单独写死的一份）；
   - `Payload/` → zip。

**两个当初计划里写错、实测纠正的点**：

- **B.4 说「四个框架全部指向 `@rpath/DshRoot.framework/DshRoot`」，实测不是这样**：只有 `DshRoot` 是（它是重导出了 `libSystem` 的那个 shim），`Python.framework` 指向自己、`FFmpeg.framework` 指向自己。各指各的才是对的 —— 引擎的文件系统视图靠 `DshRoot` 的 `dsh_root_install`，不靠把别人的 install name 改掉。当初那句是把「重链接」和「改 install name」混成了一件事。
- **计划里的 `__BUNDLE_ID__` / `__APP_GROUP__` / `__TEAM_ID__` 占位符替换不需要了**：直接在 `project.yml` 和 entitlements 里写死实际值，比运行期替换少一层可能出错的地方。`__TEAM_ID__` 更是用不上 —— TrollStore 不看 team id。

### 1.4 第三方 API：功能本来就有，只是找不到

真机装好之后用户的第一条反馈不是崩溃，是这个：**「apikey 里为什么只能输入密钥？我要用第三方 api 怎么办？」**

查下来功能是齐的，位置不对：

| 想要的东西 | 原来在哪 | 问题 |
|---|---|---|
| 换 API 地址（DeepSeek 官方模型走中转） | 提供商编辑页 → 「高级」→ API 地址 | 一个二级 NavigationLink，没人会点 |
| 加完全另一个服务商（OpenAI/Anthropic/Gemini 兼容） | 「添加模型提供商」弹窗 → 最下面的「自定义 API」 | 在列表末尾，滚不到就当没有 |

**这不算「没做」，算「做了没交付」** —— 判据是用户找不到，不是代码里有没有。

改法（`app/DshIOS/Views/ModelProvidersView.swift`）：

1. 提供商编辑页直接在「API 密钥」下面放 **服务地址** 一栏，footer 写明：留空走官方；填中转站时需兼容 Anthropic Messages 协议；OpenAI 兼容的走「添加第三方 API」。
2. 「高级」里去掉重复的地址栏（同一个字段两个绑定只会让人以为改了两个地方），只留显示名称、API 协议、重试策略。
3. 「添加模型提供商」弹窗把 **自定义 API** 提到最上面，标题改成「第三方接口」，说清接什么协议。
4. 模型页直接加 **「添加第三方 API」** 按钮，一步进自定义表单，不用先弹列表再点一次。

**两条路线要分清楚**（这也是回答用户的重点）：

- **路线 A**：还是 DeepSeek 的模型，但走第三方中转 —— 用提供商编辑页的服务地址。**要求中转兼容 Anthropic Messages 协议**（DeepSeek 的适配器走的是这个）；国内多数中转是 OpenAI 兼容的，那就走 B。
- **路线 B**：完全别的服务商 —— 用「添加第三方 API」，选 OpenAI / Anthropic / Gemini 协议，填地址和密钥，下一步拉模型列表（拉不到可以手动加）。

**教训（写下来免得下次重犯）**：涉及「用户要改某个值」的功能，验收标准要写成「在一个屏幕上几步能到」，不能只写成「代码里有这个字段」。

### 1.5 分享扩展：加回来，以及两个只有真编才暴露的问题

首版为了拿到干净的错误清单，把三个扩展 target 一起裁了。用户要求补回分享扩展（别的 App 分享文字/链接/图片/文件进 AI Pocket）。补的过程比预想的少，但踩了两个坑：

**坑一：兼容垫片只编在主 App 里，扩展用不到。**

`ShareView.swift` 用了 `ContentUnavailableCompat`（iOS 17 的 `ContentUnavailableView` 的替身），它原来放在 `app/DshIOS/Core/`。`DshShare` 的 sources 只列了 `Shared/` 下的三个文件，编不到它，于是：

```
app/ShareExtension/ShareView.swift:32:13: error: cannot find 'ContentUnavailableCompat' in scope
```

**改法**：把这个文件挪进 `app/Shared/`（`DshIOS` 的 sources 本来就整目录引 `Shared`，所以主 App 不受影响），再在 `DshShare` 的 sources 里单独加一行。

**这是一类问题，不是一次性的**：主 App 和扩展共用 `Shared/`，任何挪进 `app/DshIOS/` 的「通用」东西，扩展都看不见。以后再有扩展要用某个垫片，先看它在哪。

**坑二：`ldid -S` 只签名不给 entitlements，扩展读不到 App Group。**

`make-ipa.sh` 原来那轮循环给每个 Mach-O 都做 `ldid -S`（不带 entitlements），主 binary 另外单独签一次带 entitlements 的。`.appex` 那时被当普通 Mach-O 处理，结果签名里没有 `com.apple.security.application-groups` —— 扩展能启动，但写不进共享容器的收件箱，收到的内容交不出去。

**改法**：新增 `scripts/ci/trollstore-appex.entitlements`（只含 app group，值写死，因为 ldid 不展开 `$(DSH_APP_GROUP)`），`make-ipa.sh` 在通用那轮之后、主 binary 之前，单独给 `PlugIns/*.appex` 签一次，并断言签名里没有残留的 `$( )`。

**为什么不和主 App 共用一份**：主 App 那份带 `platform-application`（TrollStore 免签装机、脱离沙盒读写的前提）。扩展只需要 app group，不该带这个。

**实测结果**（run `46256837967`）：

| 项 | 值 |
|---|---|
| 签名 | `内嵌签名: 57 个 Mach-O`，`appex 已签名: DshShare.appex / DshShare` |
| 扩展 bundle id | `com.weihao0929.aipocket.share` |
| 扩展 minos | 16.4 |
| 扩展签名里 | 含 app group ✅ 不含 platform-application ✅ CodeDirectory 在 ✅ |
| 扩展点 | `com.apple.share-services`，`DshShare.ShareViewController` |
| 激活规则 | 文字、1 个网址、20 张图、5 个视频、20 个文件、20 个附件 |
| 包 | 190 MB，sha256 `07af4061…5feb` |

**还没验证的**：真机上分享面板里到底出不出「AI Pocket」、选了之后内容能不能进输入框。这个只能在设备上看，脚本验不到。

**手表仍然不做**：watchOS 10 要求配对的 iPhone 是 iOS 17+，16.6.1 配不上，是硬约束不是排期问题。

### 1.6 小组件 + 实时活动：补回来了，降级四处

第 5 个决定是「三个扩展都不要」，1.5 补了分享扩展，这一节补 `DshLiveActivity`（1386 行，WidgetKit + ActivityKit）。用户问「是不是除了小组件其他都有了」，那就把它也做掉。

**包里现在有的**：

| 类别 | 具体 | iOS 16.4 |
|---|---|---|
| 主屏幕/锁屏小组件 ×4 | 会话列表、Mini Apps、网页版、新对话 | ✅ |
| 实时活动 ×3 | 会话运行中、语音通话、闹钟 | ✅ 显示，按钮点不动 |
| 控制中心「新对话」按钮 | `NewConversationControl` | ❌ iOS 18 才有（上游本来就标了 `@available`，`WidgetBundle` 里也 `if #available` 引的，所以不用改） |

**四处降级**，都放在 `scripts/ci/downgrade-widgets.py`（CI 里跑，仓库源码保持上游原样，以后上 17+ 直接不跑这个脚本就行）：

| 上游写法 | 哪版 | 16.4 怎么办 | 代价 |
|---|---|---|---|
| `.containerBackground(_:for:)`（12 处） | 17.0 | 换成 `.widgetBackgroundCompat(_:for:)`，16.4 下就是铺一层底色 | 无 |
| `Button(intent:)`（4 处） | 17.0 | 换成 `ButtonCompat(intent:label:)`，只画标签不接手势 | 静音/挂断/允许点了没反应 |
| `AppIntentConfiguration` + `AppIntentTimelineProvider` | 17.0 | 换 `StaticConfiguration` + `TimelineProvider` | Mini Apps 小组件不认用户挑的那几个，按最新的取 |
| `.contentTransition(.symbolEffect(.replace))` | 17.0 | 删掉 | 图标切换没过渡 |

**三个只有真编才暴露的错**（第三个最值得记）：

1. **`tail -40` 吞了退出码**。原来的归档步骤是 `xcodebuild … archive 2>&1 | tee log | tail -40`，没开 `pipefail`，xcodebuild 失败了管道还是 0，工作流继续往下跑，最后报「archive 不存在」——错误清单也被 `tail` 裁掉了，只看得到 `** ARCHIVE FAILED **` 和一堆编译进度。改成 `set -o pipefail` + `if ! xcodebuild … > log`，失败就 `grep error:` 打出来。**这类「报错位置错、真错被吞」的问题，先修诊断再修代码。**

2. **`TimelineProvider` 的协议要求是 completion 版**。我按 `AppIntentTimelineProvider` 的 async 写法写 `func getSnapshot(in:) async -> Entry`，编译报 `does not conform`。WidgetKit 只给 `IntentTimelineProvider`/`AppIntentTimelineProvider` 提供 async 变体，`TimelineProvider` 要写 `completion:` 那两个。

3. **`containerBackground(_:for:)` 收的是 `ShapeStyle`，不是 `View`**。垫片第一版写成 `func widgetBackgroundCompat<V: View>(_ background: V, …)`，编译报：
   ```
   error: instance method 'containerBackground(_:for:)' requires that 'V' conform to 'ShapeStyle'
   ```
   改成 `<S: ShapeStyle>`，兜底那支用 `.background(S)`（`background` 也收 ShapeStyle）。另一个重载 `containerBackground(for:) { … }` 才是收 View 的。

**实测结果**（run `46264223605`）：

| 项 | 值 |
|---|---|
| 签名 | 56 个框架 + 2 个 appex + 主 binary = **59 个 Mach-O** |
| 小组件扩展 bundle id | `com.weihao0929.aipocket.liveactivity` |
| 扩展点 | `com.apple.widgetkit-extension` |
| 扩展 minos | 16.4 |
| 扩展签名 | 含 app group ✅ 不含 platform-application ✅ |
| 主 App | `NSSupportsLiveActivities: true` ✅ |
| 包 | 191.2 MB，sha256 `5c9d3d5e…98d8` |

**还没验证的**（都得在设备上）：小组件能不能加进主屏、会话跑起来灵动岛冒不冒、通话/闹钟的实时活动出不出来、点小组件跳不跳得对。

**一处遗留**：`设置 → 小组件` 那个开关、`探索 → Apple Watch` 那两个入口还在界面上，点进去是死路。手表那条要藏（永远不可用），小组件那条现在有意义了，可以留着。

---

## 2. 范围：P0 / P1 / P2

### P0 —— 不做就不像 DSH（首版必须有）

| # | 能力 | 验收口径 |
|---|---|---|
| P0-1 | 引擎启动 + 本机 HTTP/WS + 令牌鉴权 + 重连 | 冷启后会话列表可读；断网重连不丢会话 |
| P0-2 | 凭据与模型配置（API Key、模型选择、无 Key 引导） | 首启可存 Key 并发出消息；Key 错有可读错误 |
| P0-3 | 会话新建 / 列表 / 重命名 / 归档 | 四个动作各成功一次 |
| P0-4 | 消息流（气泡、流式 Markdown、推理折叠、错误/重试/截断续写） | 一条真实回合流式无阻塞，错误码可读 |
| P0-5 | 工具卡核心集（bash / read / write / edit / grep / glob / 搜索 / todo / 提问 / 通用卡） | bash 回合显示退出码并可展开输出；未知工具不崩 |
| P0-6 | 输入框 + 发送 / 停止 + 排队与插话 | 运行中可排队/插话；失败草稿回填 |
| P0-7 | **审批与提问应答（P0-lite）** | 越权写入弹审批可选允许/拒绝；作答后回合继续 |
| P0-8 | 工作区选择（默认工作区 + 目录浏览新建） | 能建默认工作区并开新会话 |
| P0-9 | 草稿持久化 + 回前台恢复 | 杀进程后草稿仍在；回前台续跑 |

**P0-7 是硬约束**：协议要求必须答复 waterfall，否则审批与提问永久挂起、智能体卡死。做法是只接 approval + user-question 两类，其余回 `next`。

### P1 —— 对齐必须，但不进首版

工作步骤分组/整轮折叠与轮次导航 · Fork 与用量胶囊 · `/` 命令与 `@` 引用 · 子智能体与后台任务面板 · 工作台（文件预览/终端/内置浏览器）· 自动化定时任务 · 设置与插件管理/插件市场 · 分享扩展 · 小组件 · iPad 分栏

### P2 / 建议不做

| 项 | 结论 | 理由 |
|---|---|---|
| Watch target | **砍** | 需求未提；watchOS 10 对应 iOS 17 配对，你的 16.6.1 配 watchOS 9 |
| Bot 模式 / 群聊（ds-bot） | P2 | Fish Pocket 自有后端扩展，不属于 DSH 桌面能力集本身 |
| Mini Apps | 不做 | Fish Pocket 自有，体量等同半个产品 |
| 远程控制（Codex / Claude Code） | 不做 | 依赖外部服务，与「本机 DSH」目标不同 |
| 本机能力（日历/健康/相册/通讯录） | **首版整体不做** | 依赖 iOS 17+ EventKit（16 上 unrecognized selector）、健康/家庭授权在伪签名下未验证 |
| 语音通话 / 语音消息 / 朗读 | 不做 | `AVAudioApplication` 是 iOS 17 API，16 上整块不可用 |
| 生图 / Cordis / Trajectory | P2 / 不做 | 插件生态与桌面专属 |
| 官方运营项（反馈/统计/日志上传） | 不做 | 个人自用无必要，参考实现已默认关闭 |

### iOS 适配最提体验的 4 项优化（按 ROI）

1. **输入区与键盘**：composer 走 `safeAreaInset(bottom)` 随键盘上移；回车换行、发送靠按钮；长按发送弹「排队 / 插话」。
2. **后台保活 + 回前台重连**：`scenePhase` 驱动指数退避重连——「手机上最像坏了」的来源。
3. **流式性能兜底**：live chunk 合帧、长列表虚拟化。**若 JIT 实际不生效，这项从加分项升为 P0。**
4. **触屏化替代表层交互**：整轮折叠、回到底部浮动按钮、长按 contextMenu 取代 hover。

---

## 3. WebView 外壳 vs 原生会话页（决策）

参考项目作者把「不是把网页塞进 WebView」写进 README 当卖点，`docs/webui/parity.md:153-174` 还专门列了「桌面专属、手机不适用」的完整清单。

| 维度 | WebView 外壳 | 原生会话页 |
|---|---|---|
| **键盘** | keyboard 撑页面，`visualViewport` 反复跳；无原生发送键；光标易被遮 | `safeAreaInset(bottom)` 平滑跟随，`InputDocks.swift` 整层键盘跟踪 |
| **流式滚动** | 每 token 改 DOM，长会话掉帧；无法接管惯性滚动 | SwiftUI diff + 合帧，`ConversationView` 有回到底部逻辑 |
| **长按 / 选择** | Safari callout 菜单（拷贝/查询/分享）抢手势 | 自绘 contextMenu，长按回复、选文本都可做 |
| **粘贴** | iOS 16 同样弹「允许粘贴」横幅，WebKit 无法用 entitlement 压掉 | 走 `read-protected`，静默粘贴图片/文件 |
| **桌面交互原语** | 悬停卡片、拖拽分栏、双击改名、tooltip、右键菜单全部失效 | 已换成长按菜单、抽屉、浮动按钮 |
| **系统集成** | 分享扩展/小组件/快捷指令/深链/触感 全无 | 全部可用 |
| **降级工作量** | 几乎为零（外壳 10~15 文件，17+ 依赖 0 处） | 大，但可按屏逐步做、每屏可回退 |

### 决策

- **WebView 只用于两件事**：
  1. **阶段 A 的脚手架**——先让「能不能装、引擎起不起得来、打包链路通不通」有答案，而不是压在 125 文件重构之后。**不是交付物。**
  2. **长尾页面兜底**——插件页、插件市场、设置深页。参考项目自己就是这么做的（`PluginsView.swift:131`、`SchedulesView.swift:814` 都留了 `EngineWebView`）。
- **交付主体 = 原生会话页**。你要的是「DSH 的 iOS 版本 + iOS 适配优化」，WebView 恰恰是没做适配的那版。

---

## 4. 首版「可用最小闭环」验收线（v1 门槛）

> 装 IPA → 填 Key → 建/选工作区 → 新建会话 → 发一句话 → 看到流式回答 + ≥1 个工具卡 → 能停止或排队 → 完成 ≥1 次审批/提问应答 → 切后台 30 秒回来能续上并跑完这一轮。

在 **iPhone 14 / iOS 16.6.1** 上用 TrollStore 装出的 IPA，配真实 Key 跑通上述一条回合，草稿与历史重启后仍在 —— 达成即 v1 可交付。

| 指标 | 阈值 |
|---|---|
| 冷启到可输入 | ≤ 8s |
| 首条消息 → 首 token | ≤ 10s |
| 键盘升起后输入框与发送键可见可点 | 3/3 场景 |
| 短会话（2 条）内可点元素首次点击即生效 | 0 次拖动 |
| 后台 5 分钟长回合 | 不中断，结束 ≤5s 内有反馈 |
| 连续 10 次「发送→完成一轮」 | ≥ 9/10 |

---

## 5. 最低系统：建议 16.4（而非 16.0）

| floor | 额外条件编译成本 |
|---|---|
| **16.0** | ActivityKit 9 文件（3 个类型条件化）+ `.scrollBounceBehavior` 11处/10文件 + `.presentation*` 10处/6文件 ≈ **19 文件** |
| **16.4（推荐）** | **0**——上述全部原生编译通过 |
| 16.6 | 0 |

TrollStore 可装的 16.x 区间（14.0β2–16.6.1、16.7 RC）里，**16.4 已覆盖绝大多数设备**，且你自己的机器 16.6.1 完全在内。

> 若坚持 16.0：仍可行，只是多这 19 个文件的分支，你的机器永远走不到。

---

## 6. 分阶段开发步骤

### 阶段 0：验证（不做完不要写降级代码）

| # | 动作 | 完成判据 |
|---|---|---|
| 0.0 | 跑 `docs/ci/runner-probe.yml` | ✅ **已完成**：`xcode-27` 可用，含 Xcode 27.0/27.1/**27.2**；`macos-15`=16.4、`macos-26`=26.6；三者全部接受 ios16.0–26.0 |
| 0.1 | 跑 `docs/ci/compat-164.yml` | ✅ **已完成**：383 条报错 / 96 文件，95% 是 Observation，真实 API 只剩 10 文件；超时 0 次（§1.1） |
| 0.2 | 重写 `codemod_observable.py`：只对 `@Observable class` 内第一层 `var` 加 `@Published`，保留行尾；**再补四条**：`@Observable`→`ObservableObject`、`@ObservationIgnored`→`@Published` 或删除、`@Environment(T.self)`→`@EnvironmentObject`、`@Bindable`→`@ObservedObject`/`$` 绑定 | ✅ **已完成**：`scripts/codemod_observable_v2.py` + `-tail.py`，122 文件、`@Observable` 59 / `@Published` 369 / `@EnvironmentObject` 214 / `@Bindable` 7，0 残留（§1.2） |
| 0.3 | 搭好 TrollStore IPA 打包流水线（ldid + Payload + zip，见 §7） | ⬜ **未做**，下一步 |

### 阶段 A：外壳 + 引擎跑通（脚手架）

| # | 动作 | 完成判据 |
|---|---|---|
| A.1 | `vendor/` 全量下载：nodejs-mobile 24.20.0-0、CPython 3.15.2、libgit2 1.9.7、FFmpeg 9.0.2 | 四个目录就位 |
| A.2 | 跑通 `scripts/build-engine.sh` | 引擎树产出、单测绿 |
| A.3 | 裁 target：删 `DshWatch` / `WatchShared` / `AlarmKit` | ✅ **完成**：`trim_targets.py` 只裁 `DshWatch`（`--keep` 保留另两个），`downgrade-widgets.py` 再把小组件的 4 处 iOS 17 接口降级（§1.6） |
| A.4 | `Info.plist` 补 `NSCalendarsUsageDescription` / `NSRemindersUsageDescription` | 键存在（即使本机能力不做） |
| A.5 | 出第一个能装的 IPA（WKWebView 加载本机 Web UI） | 真机装上、点开、发消息拿到流式回复 |
| A.6 | 从 `engine.log` 首行读 `jitless=` | 确定 JIT 是否生效，据此决定性能兜底是否升 P0 |

### 阶段 B：打包链路固化

| # | 动作 | 完成判据 |
|---|---|---|
| B.1 | 写打包脚本：`CODE_SIGNING_ALLOWED=NO` archive → `ldid -S` 逐 Mach-O → `Payload/` → zip | ✅ **已完成**：`scripts/ci/make-ipa.sh` + `.github/workflows/trollstore-ipa.yml`，一次 dispatch 出包 |
| B.2 | 补 `trollstore-extension.entitlements` | ✅ **已完成**：`scripts/ci/trollstore.entitlements`（首版不做扩展，这个文件给主 App 用） |
| B.3 | 占位符替换（`__BUNDLE_ID__` / `__APP_GROUP__` / `__TEAM_ID__`） | ✅ **已完成**：改成直接写死 `com.weihao0929.aipocket` / `group.com.weihao0929.aipocket`，脚本里还加了「签完名里不许有没展开的 `$( )`」的检查 |
| B.4 | `otool -L` 复核四个框架 | ✅ **已完成**：`DshRoot` 指向 `@rpath/DshRoot.framework/DshRoot`；`python`→`Python.framework`、`ffmpeg`→`FFmpeg.framework`（本来就该各指各的，§1.3 说明） |

**最易翻车处**：NodeMobile / Python / FFmpeg 的 load command 都被改成了 `@rpath/DshRoot.framework/DshRoot`，重新打包时任何 Mach-O 被重链接都会破坏引擎的文件系统视图（引擎起来但路径全错）。CPython 每个扩展模块是独立 `.framework`，须用自己的 bundle id 分别签名。

### 阶段 C：逐屏原生化（交付主体）

| # | 动作 | 完成判据 |
|---|---|---|
| C.1 | 建 iOS 16 垫片层（`onChangeCompat`、`ContentUnavailableView` 同名 View、Animation 扩展） | ✅ **已完成**：`CompatShims.swift` + `ContentUnavailableCompat.swift` + `OptionalEnvironment.swift`，11 个垫片（§1.2） |
| C.2 | 会话时间线屏 | 流式 + 工具卡 + 滚动跟随，真机不掉帧 |
| C.3 | 输入框屏（键盘/粘贴/排队/插话） | 键盘三场景 3/3 |
| C.4 | 审批与提问接管（P0-7） | 越权写入弹审批，允许后回合继续 |
| C.5 | 设置与模型/凭据 | 首启存 Key 并发消息成功 |
| C.6 | 长尾页面挂 WebView 兜底 | 插件页/市场可打开 |
| C.7 | 走一遍 §4 验收 | **达成 = v1 可交付** |

**关键策略（v4 已作废）**：原计划 C 阶段先不动 `Models/` 的 Observation 迁移。但 16.4 下 `@Observable` 是硬错误，**Models 已经全部迁移成 `ObservableObject`**（`@Published` 全量失效重算），所以重渲染风险不再「关在单屏内」，而是全 App 的既成事实 —— 这正是 R3 必须真机验证的原因。

---

## 7. 构建链路：GitHub Actions（公开仓库，已跑通）

### 流水线要补的东西

参考项目的 `.github/workflows/ios-build.yml` **只编模拟器、不签名**（`ios-build.yml:115-122`），要出 TrollStore IPA 必须加：

1. `xcodebuild archive -sdk iphoneos CODE_SIGNING_ALLOWED=NO CODE_SIGN_IDENTITY="" CODE_SIGNING_REQUIRED=NO`
2. 解出 `.app`，逐 Mach-O 跑 `ldid -S config/entitlements/trollstore.entitlements`
3. 扩展二进制用 `trollstore-extension.entitlements`
4. 替换占位符 → 组 `Payload/` → `zip -r`
5. 上传 artifact

`ldid` 不需要 Apple 证书，所以整条链路**不依赖开发者账号**——这正好适配 TrollStore。

### 必须注意的许可点

Fish Pocket 附加条款只约束「**公开发布**修改版」（明列 app store / TestFlight / 可下载的 build）。

- **仓库设 private** → 个人自用，无任何额外义务
- **仓库设 public**（当前选择）→ 严格讲**须先去上游提 issue**、改名换图标、注明基于 Fish Pocket

**已做的判断**：不提 issue。理由——Term 2 举的例子全是二进制分发渠道，只公开源码大概率不触发；边界模糊，属可争议。**Term 3 仍然适用并会履行**（改名 / 换图标 / README 注明来源 / 不冒充官方）。分析全文见 `docs/ci/upstream-issue.md`。

### 成本

~~按私有仓库 200 分钟/月算账~~ → **已不需要**。公开仓库标准 runner 免费且不限量，一轮实测 6–7 分钟，详见 §9.2。

---

## 8. 风险清单（设备确认后更新）

| # | 风险 | 状态 / 触发条件 | 后果 |
|---|---|---|---|
| R1 | 目标机不在 TrollStore 区间 | ✅ 解除（16.6.1 已装好） | — |
| R2 | A11 机型缺 LSE | ✅ 解除（iPhone 14 = A15） | — |
| R3 | Observation 语义降级致重渲染回归 | 做全量降级时 | 流式输出整页重算、键盘弹跳 |
| R4 | 重打包破坏引擎文件系统视图 | 重链接了 Node/Python/FFmpeg | 引擎起来但路径全错，报错不指真因 |
| R5 | ~~Xcode 27 是否接受 16.4 部署目标~~ | ✅ **解除**：`xcode-27` 镜像接受 ios16.0–26.0，且「类型检查超时」0 次 | — |
| R6 | JIT 实际不生效 | 阶段 A.6 实读日志 | 流式卡顿，性能兜底升 P0 |
| R7 | `codemod_observable.py` 破坏性 | 直接跑 | 产出无法编译的代码（已实测复现） |
| R8 | FFmpeg 降级后失去预编译包 | 改 `build-ffmpeg.sh` 指纹 | 每次干净构建多一次源码编译 |
| R9 | 巨魔 entitlement 是否真压掉 iOS 16 剪贴板横幅 | 未验证 | 若不生效，每次粘贴被打断 |

---

## 9. 无 Mac 开发工作流（Windows 11 唯一环境）

**结论：不需要 Mac。** GitHub Actions 的 macOS runner 就是构建机，Windows 只负责写代码和推送。已确认：**最低系统 16.4、接受 WebView 外壳作阶段 A 中间验收**。

### 9.1 `xcode-27` runner：已实测可用 ✅

参考项目的 workflow 用的是 `runs-on: xcode-27`（`.github/workflows/ios-build.yml:30`），注释称是「GitHub 的 macOS 27 镜像，目前是预览」。跑过 `docs/ci/runner-probe.yml` 之后，**这个标签真实存在**：

| runner | 默认 Xcode | 镜像上装了哪些 Xcode | 接受 ios16.0–26.0 |
|---|---|---|---|
| `xcode-27` | **27.1** | 27.0 / 27.0.0 / 27.1 / 27.1.0 / **27.2** / 27.2.0 | ✅ 全部 OK |
| `macos-26` | 26.6 | 26.0 – 26.6 | ✅ 全部 OK |
| `macos-15` | 16.4 | 16.0 – 16.4、26.x | ✅ 全部 OK |

**`Xcode_27.2.app` 确实在 `xcode-27` 镜像上** —— 正是 `app/ci_scripts/ci_post_clone.sh` 里 `sudo xcode-select -s` 指定的那个版本。所以「和上游同代编译器」这条能照原样满足，`compat-164.yml` 里已经这么选了。

> 顺带记录一个探测上的坑：`SDKSettings.plist` 里**没有** `MinimumDeploymentTarget` 这个键（新 SDK 改了结构），读出来是空的。判断只能靠真正 `swiftc -target` 试编，不能读 plist。

三条路里走的是第一条，**不需要自托管、不需要租云 Mac**。

### 9.2 构建额度：已经不需要算账了（实测 6–7 分钟 + 公开仓库免费）

**你选的是公开仓库 fork**（`weihao0929/fish-pocket`），标准 runner 不限量、不收费，含 macOS。加上实测数据，原来那一整套「省额度」的设计**可以全部不做**：

> **实测：一轮完整 vendor 组装 + Swift 编译 = 6 分 13 秒 / 7 分 13 秒**（两次）。
> 远低于计划里估的 30–45 分钟，原因是 **FFmpeg 走的是上游 Release 里的预编译包**（`fetch-ffmpeg.sh` 校验 sha256），不从源码编；nodejs-mobile 和 Python 也是下载 xcframework，只有 libgit2 是本地编译。

所以：

| 原计划里的优化 | 现在是否要做 |
|---|---|
| 引擎组装挪到 Linux job（拆两段） | ❌ **不必**。单 job 6–7 分钟，拆开省下的算力没有价值，反而多一次 artifact 上传下载 |
| `actions/cache` 缓存 DerivedData | 🟡 **可选**。能再压 2–4 分钟，但首轮之后再加，先不要引入复杂度 |
| 只在 `workflow_dispatch` 触发 | ✅ **仍然要做**，但理由变了：不是省额度，是**避免无关提交也触发一次 7 分钟构建** |

**公开 vs 私有的差别**（保留给需要时参考）：

| | 公开仓库（当前） | 私有仓库 |
|---|---|---|
| 构建额度 | **标准 runner 不限量、不收费**（含 macOS） | 约 200 macOS 分钟/月 |
| 代码可见性 | 公开 | 私有 |
| 许可义务 | **须先提 issue + 改名换图标 + 注明来源** | 无（附加条款只约束「公开发布」与「商业使用」） |
| 非时长限制 | 并发 20、单 job ≤6h、缓存 10GB/仓库、构件保留 90 天 | 同左 |

> **许可现状**：已决定**不提 issue**，依据是附加条款 Term 2 举的例子全是二进制分发渠道（App Store / TestFlight / 可下载的构建），只公开源码大概率不触发；边界确实模糊，属可争议。**Term 3 仍然适用并且会履行**：改名、换图标、README 注明来源、不冒充官方。详见 `docs/ci/upstream-issue.md`。

若将来仓库转私有：macOS 按 10 倍计费，GitHub Free 约 200 macOS 分钟/月（≈28 轮）；GitHub Pro 约 300 分钟；按量约 $0.08/分钟。

### 9.3 没有 Mac 会失去什么，怎么补

| 失去的 | 补偿办法 |
|---|---|
| iOS 模拟器 | 只能真机。每次验证 = 一次 CI（**实测 6–7 分钟**）+ 一次装机 |
| 调试器 / 断点 | 无。**日志是唯一眼睛** |
| `devicectl` 控制台流 | 无。必须走 App 内日志导出 |
| Xcode 的即时错误定位 | CI 日志 + `xcresult` 打包上传 |

**现成的好消息**：参考项目已经有日志导出通道——`DshIOSApp.swift:274` 的 `ShareLink(item: logFile) { Text("分享日志") }`，`engine.log` 可直接经系统分享面板发到「文件」/iCloud/邮件。

**但还不够，建议在阶段 A 就加三处改造（专为无 Mac 优化）**：

1. **补 `UIFileSharingEnabled` + `LSSupportsOpeningDocumentsInPlace`**（实测两者现在都 **MISSING**）→ 之后能在「文件」App 里直接浏览 App 的 Documents，拿日志和会话数据，不用绕分享面板。
2. **加一个「诊断」页**：把 `engine.log` + 关键状态（phase、jitless、data 路径、版本）打成 zip 一并分享。
3. **提高日志详细度**：既然日志是唯一的调试依据，启动阶段（引擎拉起、路径安装、WebView 加载、每个 RPC）都要留痕。

### 9.4 Windows → iPhone 的 IPA 传输

不需要数据线（也没有 `devicectl`）：

1. Windows 上 `python -m http.server 8080`（或 LocalSend）
2. iPhone Safari 打开 `http://<你的局域网IP>:8080`，下载 IPA
3. 在「文件」App 点开 IPA → 分享 → TrollStore 安装

### 9.5 需要新增的 CI 工作流

参考 workflow **只编模拟器、不签名**（`ios-build.yml:115-122`）。要出 TrollStore IPA 需另写一条，核心步骤：

```yaml
runs-on: xcode-27            # ✅ 已实测可用，镜像含 Xcode 27.2
steps:
  sudo xcode-select -s /Applications/Xcode_27.2.app   # 和上游同代
  # 1) vendor 缓存 + build-engine.sh（复用参考 workflow）——实测约 5 分钟
  # 2) 裁 target：只裁 DshWatch；DshShare / DshLiveActivity 保留并降级（§1.5、§1.6）
  # 3) xcodegen generate（ci_post_clone.sh 会做）
  # 4) archive，跳过所有签名：
  #    xcodebuild archive -destination 'generic/platform=iOS' \
  #      CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO \
  #      CODE_SIGN_IDENTITY="" DEVELOPMENT_TEAM=""
  # 5) brew install ldid
  #    逐 Mach-O：ldid -S config/entitlements/trollstore.entitlements
  #    扩展用 trollstore-extension.entitlements
  # 6) 替换 __BUNDLE_ID__ / __APP_GROUP__ / __TEAM_ID__
  # 7) Payload/ 组包 → zip -r DSHiOS.ipa
  # 8) actions/upload-artifact 上传
```

**关键**：`ldid` 不需要 Apple 证书，整条链路**不依赖开发者账号**——正是 TrollStore 场景要的。

**最易翻车处**（B.4 已述）：NodeMobile / Python / FFmpeg 的 load command 指向 `@rpath/DshRoot.framework/DshRoot`，任何重新链接都会破坏引擎文件系统视图。CPython 每个扩展模块是独立 `.framework`，须各自签名。打包后务必 `otool -L` 逐个复核。

### 9.6 已在仓库里的东西（可复用）

fork：`https://github.com/weihao0929/fish-pocket`，本地克隆在 `work/fish-pocket`。

| 文件 | 作用 |
|---|---|
| `.github/workflows/runner-probe.yml` | 探测 runner 标签、Xcode 版本、最低可编版本（已跑完，可留着定期复核） |
| `.github/workflows/compat-164.yml` | 改部署目标 + 裁 target + 编译 + 汇总错误清单 + 上传完整日志 artifact |
| `scripts/ci/trim_targets.py` | 从 `app/project.yml` 去掉 `DshWatch` 及其依赖行（`--keep` 可保留 `DshShare` / `DshLiveActivity`），幂等、自校验 |
| `scripts/ci/downgrade-widgets.py` | 把小组件/实时活动降到 iOS 16.4：4 处 iOS 17 接口换垫片（§1.6） |

**注意**：fork 里 `ios-build.yml` 会在每次 push 到 `main` 时自动触发一次模拟器构建（无用且耗时），已改为按需手动取消；后续可以给它的 `on:` 加 `paths-ignore` 或干脆改成 `workflow_dispatch`。

---

## 10. 待确认

1. ~~最低系统~~ → **已定 16.4**
2. ~~WebView 外壳作阶段 A 中间验收~~ → **已接受**
3. ~~`xcode-27` runner 是否可用~~ → ✅ **已实测可用**，镜像含 Xcode 27.2，接受 ios16.0–26.0（§9.1）
4. ~~真实错误清单位于何处~~ → ✅ **已拿到**：383 条 / 96 文件，95% 是 Observation（§1.1）
5. ~~`DshLiveActivity`/`DshShare`/`DshWatch` 首版要不要~~ → **两个已补回，手表不做**（§1.5、§1.6）
   - 直接带来：`Shared/MiniAppCatalog.swift` 的 AppIntents 问题整块消失，`Shared/` 不用拆
   - 代价：没有小组件/灵动岛/锁屏、没有系统分享入口、没有手表
   - **后续补的顺序**：先 `DshShare`（分享入口体验价值最高）→ 再 `DshLiveActivity`；手表大概率永远不做（要求 iOS 17 配对）
6. ~~App 名字~~ → **`AI Pocket`**（2026-11-29 决定）。Term 3 义务照做：改名 + 换图标 + README 注明基于 Fish Pocket + 不冒充官方。