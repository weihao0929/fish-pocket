# AI Pocket

在 iPhone 上本机运行 DSH（DeepSeek Harness），用 TrollStore 安装，最低 **iOS 16.4**。

> **这是个人自用的 fork，不是官方版本。**
>
> AI Pocket 基于 [**Fish Pocket**](https://github.com/imsai-sh/fish-pocket)（作者 [imsai-sh](https://github.com/imsai-sh)）修改而来，遵循其 MIT 许可与附加条款。
> 「Fish Pocket」的名称、App 图标和吉祥物「大肥鱼」版权归原作者所有，本仓库**不使用**这些素材，也不以任何方式代表或冒充 Fish Pocket 官方。
> 上游项目的官方版本请去 [github.com/imsai-sh/fish-pocket](https://github.com/imsai-sh/fish-pocket) 或其 [App Store 页面](https://apps.apple.com/app/id6830703602) 获取。

---

## 这是什么

上游 Fish Pocket 要求 iOS 17.0，本 fork 把它降到 **iOS 16.4**，以便在 iPhone 14 / iOS 16.6.1 + TrollStore（巨魔）上个人使用。

开发计划和实测数据都在 `docs/plan.md`：

- 为什么是 16.4 而不是 16.0
- 真实编译错误清单：383 个报错点 / 96 个文件，其中 95% 只是 Observation 一套宏
- 无 Mac 的 Windows 11 开发工作流

## 和上游的差别

| | 上游 Fish Pocket | AI Pocket（本 fork） |
|---|---|---|
| 最低系统 | iOS 17.0 | **iOS 16.4** |
| 分发方式 | App Store / TestFlight | **TrollStore，自签 IPA** |
| 签名 | 开发者证书 | `ldid -S`（不需要开发者账号） |
| 小组件 / 灵动岛 / 锁屏 | 有 | **有**，但受 16.4 限制（见下） |
| 系统分享扩展 | 有 | **有** |
| 手表 App | 有 | **做不了**（watchOS 10 要求 iPhone 侧 iOS 17+） |
| 控制中心「新对话」按钮 | 有（iOS 18） | 没有（16.4 无此接口） |
| App 名称 / 图标 | Fish Pocket | AI Pocket（图标仍是上游那条大肥鱼，待换） |

## 构建

构建全部在 **GitHub Actions** 上完成，本地不需要 Mac：

- `.github/workflows/runner-probe.yml` —— 探测可用的 macOS runner 与 Xcode 版本
- `.github/workflows/compat-164.yml` —— 以 iOS 16.4 部署目标编译一次，输出完整错误清单
- `scripts/ci/trim_targets.py` —— 从 `app/project.yml` 去掉不需要的扩展/手表 target

- `.github/workflows/trollstore-ipa.yml` —— **出包流程**：裁 target → 降级小组件 → 编译归档 → `ldid` 自签 → 发布到 release
- `scripts/ci/downgrade-widgets.py` —— 把小组件/实时活动的 4 处 iOS 17 接口换成 16.4 的写法

`app/ci_scripts/ci_post_clone.sh` 负责下载 nodejs-mobile、Python、libgit2、FFmpeg 并组装引擎（上游原有，未改动）。

**16.4 下小组件的取舍**（不是 bug，是系统没有对应接口）：

- 小组件里的按钮点不动，只能点整块跳进 App（`Button(intent:)` 要 iOS 17）
- 实时活动里的静音 / 挂断 / 允许按钮只显示，点了没反应
- Mini Apps 小组件不认用户挑的那几个，只显示最新的

**开发交接**在 `docs/AIPOCKET.md`（现状、构建命令、已知坑、待办），计划和实测数据在 `docs/plan.md`。

## 许可

本仓库的修改同样遵循上游的 **MIT + Additional Terms**，见 `LICENSE`。附加条款中关于**公开发布修改版**的约定（Term 2）与**署名与名义**的约定（Term 3）均适用。

第三方组件与素材的授权见 `THIRD_PARTY_NOTICES.md`。

## 上游文档

上游项目的完整文档保留在 `README.upstream.md`（中文）与 `README.upstream.en.md`（英文），其中的功能说明、截图和商店链接均指向上游项目，与本 fork 无关。
