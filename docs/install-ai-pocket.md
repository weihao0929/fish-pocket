# 把 AI Pocket 装到 iPhone 上

面向：iPhone 14 / iOS 16.6.1 / 已装 TrollStore。

## 一、拿到 IPA

**公开发布直链**（不用登录）：

```
https://github.com/weihao0929/fish-pocket/releases/download/ipa-latest/AiPocket.ipa
```

国内直连 GitHub 只有约 35 KB/s。**在这个链接前面加上 `https://gh-proxy.com/` 走镜像**，实测约 127 KB/s：

```powershell
curl.exe -L --ssl-no-revoke -C - -o AiPocket.ipa `
  "https://gh-proxy.com/https://github.com/weihao0929/fish-pocket/releases/download/ipa-latest/AiPocket.ipa"
```

**已经下好的**：`D:\Dev\IOS APP\dist\AiPocket.ipa`（已验证 sha256，见下）。

工作流产物（`Actions → TrollStore IPA → Artifacts`）也能下，但需要登录、更慢，用上面的直链就好。

**核对**：

```powershell
Get-FileHash AiPocket.ipa -Algorithm SHA256
```

| 项 | 值 |
|---|---|
| 大小 | 191.2 MB（解开 546 MB） |
| sha256 | `5c9d3d5e9bcf507119f081385f104348f0389bf33a0dd17fb80e4326cf1c98d8` |
| 版本 | 1.2.2 (12) |
| 最低系统 | 16.4（二进制 `minos 16.4`） |
| bundle id | `com.weihao0929.aipocket` |
| 签名 | 56 个框架 + 分享扩展 + 小组件扩展 + 主 binary 全部 ldid 自签（共 59 个 Mach-O） |

每次构建都会覆盖同一个 `ipa-latest` 标签，所以上面那个下载链接永远指向最新一版，sha256 会变。
## 二、传到 iPhone

不用数据线：

1. 在 IPA 所在目录开一个临时 HTTP 服务
   ```powershell
   python -m http.server 8080
   ```
2. 查本机局域网 IP：`ipconfig`，找 `IPv4 地址`（形如 `192.168.x.x`）
   - 第一次运行 Windows 会弹防火墙提示，选 **允许**（专用网络）
3. iPhone 用 **Safari** 打开 `http://192.168.x.x:8080`
4. 点 `AiPocket.ipa` 下载

iPhone 和电脑要在同一个 Wi-Fi 下。公司网络或访客网络常把设备互相隔离，这时换成手机热点，让电脑连手机。

## 三、安装

下载完后：

1. 打开 **文件** App → **下载** → 点 `AiPocket.ipa`
2. 分享按钮 → **TrollStore** → **Install**
3. 回到主屏幕，图标名字是 **AI Pocket**

## 四、第一次打开要看什么

按优先级，前两条决定这条路通不通：

| # | 检查 | 怎么看 | 期望 |
|---|---|---|---|
| 1 | **引擎起没起来** | App 里发一条消息 | 有流式回复 = 引擎正常 |
| 2 | **JIT 有没有生效** | 数据目录 `.../Application Support/.ios/engine.log` 第一行的 `jitless=` | `jitless=false` 最好；`true` 说明没 JIT，长回复会慢 |
| 3 | 滚动是否掉帧（R3） | 发一条长回复，边流边滚 | 能接受就行；卡得厉害是 §1.2 里说的 `@Published` 全量重算 |
| 4 | 剪贴板横幅 | 复制一段文字粘进输入框 | 装了 TrollStore 权限的包应该不弹「已粘贴」横幅 |
| 5 | 侧载 App 的常见毛病 | 打开设置、插件页、模型页 | 页面出得来，不闪退 |

第 1 条不过，就不用看后面 —— 那要先解决引擎在 16.6.1 上能不能跑，而不是界面问题。

## 五、已知限制（v1 就是这个状态）

- **只有 iPhone 竖屏**（上游的设计，横屏会闪退，所以锁了）。
- **只有一个扩展没做**：手表 App 做不了（watchOS 10 要求配对的 iPhone 是 iOS 17 以上，16.6.1 配不上）。分享扩展、小组件、灵动岛实时活动都已经在包里了，见下面一节。
- **界面里还有「Fish Pocket」字样**：指上游那个账号/积分服务的地方故意没改（改了就把话说错了）。主界面、设置、分享这些指 App 自己的地方已经是 AI Pocket。
- **图标还是上游那条大肥鱼**：要换得另做一套 `AppIcon`。
- **引擎和原生页面之间的功能对齐还没做**：这是阶段 C，逐屏原生化。

### 小组件和实时活动

装上以后这几个都在包里：

| 东西 | 在哪 | 怎么加 |
|---|---|---|
| 会话列表小组件 | 主屏幕 / 锁屏 | 长按主屏空白 → 左上角 **+** → 搜 **AI Pocket** |
| Mini Apps 小组件 | 主屏幕 | 同上 |
| 网页版小组件 | 主屏幕 | 同上 |
| 新对话小组件 | 主屏幕 / 锁屏 | 同上 |
| 会话运行中实时活动 | 灵动岛 / 锁屏 | 自动出现（发消息后跑着的时候） |
| 通话实时活动 | 灵动岛 / 锁屏 | 语音通话时自动出现 |
| 闹钟实时活动 | 灵动岛 / 锁屏 | 计划任务里的闹钟触发时 |
| 控制中心「新对话」按钮 | 控制中心 | **只有 iOS 18 才有**，16.6.1 上没有 |

**16.4 相比 iOS 17+ 少了几样**（不是 bug，是这个系统版本没有对应的接口）：

- 小组件里**不能点按钮**，只有点整块跳到 App（iOS 17 才允许小组件接交互）。
- 实时活动里那排按钮（静音 / 挂断 / 允许 / 拒绝）**只显示，点了没反应**，要到 App 里操作。
- Mini Apps 小组件**不认你挑的那几个**，只显示最新的几个（挑选用的是 iOS 17 的接口）。

要试的话：先发一条消息，回到主屏看灵动岛有没有冒出会话；再长按主屏加一个「会话列表」小组件。

## 六、出问题时

| 现象 | 多半是 |
|---|---|
| TrollStore 说 IPA 损坏 / 装不上 | 下载不完整，核对 sha256 重下 |
| 装上但点开就退 | 签名或 entitlements 的问题，把 `Payload/DshIOS.app` 里主 binary 的 entitlements 打出来看（构建日志里有） |
| 点开卡在启动页 | 引擎没起来，看 `engine.log` 尾部 |
| 白屏 + 能滚动 | WebView 加载本机页面失败，看 `engine.log` 里 web 服务的端口 |
