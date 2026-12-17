# muse2api fork 自定义说明（Lidociane）

本 fork 基于 [czg86389-hub/muse2api](https://github.com/czg86389-hub/muse2api)（MIT），
主要做**低暴露面 / 拟人化 / 用量自控**改造，用于个人少账号、低频使用场景。

## 1. 自控并发 / 用量

| 环境变量 | 默认（本 fork） | 说明 |
|---|---|---|
| `MUSE2API_CONCURRENCY` | **1**（上游默认 8） | 最大并发生成任务数；单号/双号保守用 1 |
| `MUSE2API_VIDEO_HEDGE` | **0**（上游默认 1） | 视频双账号并行对冲；关掉后单任务只消耗一个账号额度 |
| `MUSE2API_MIN_INTERVAL` | 0 | 两次生成开始之间的最小间隔（秒），0=不限；建议 3~10 |
| `MUSE2API_ACCOUNT_DAILY_LIMIT` | 0 | 单账号最近 24h 最多任务数，0=不限；建议 10~20 |
| `MUSE2API_DAILY_LIMIT` | 0 | 全局最近 24h 最多任务数，0=不限 |
| `MUSE2API_FIRST_TOKEN_TIMEOUT` | 90 | 对话首字等待上限（秒）；配置值最少 5，实际等待按 `CHAT_TIMEOUT`/请求 timeout 夹取（总超时更短时可低于 5 秒）；非法或非有限值回落 90 |

实现：
- `app.py` `ConcurrencyLock`：阻塞式获取生成槽位时执行 `MUSE2API_MIN_INTERVAL` 节流；
- `AccountPoolManager.acquire`：全局每日上限检查，超出抛 `MuseQuotaExhaustedError`；
- `store.py` `pick_account`：按账号 `use_log`（最近 24h）过滤达到单账号上限的账号；
- 账号的 `use_log` 记录写在 `data/accounts.json`，随账号持久化。

## 2. 拟人化指纹 / 节奏

| 环境变量 | 默认 | 说明 |
|---|---|---|
| `MUSE2API_STEALTH` | 1 | 注入隐藏 headless/自动化特征的脚本并覆写 UA/时区/语言/WebGL |
| `MUSE2API_TIMEZONE` | Asia/Shanghai | 浏览器时区覆写 |
| `MUSE2API_LOCALE` | zh-CN | 浏览器 locale |
| `MUSE2API_LANGUAGES` | zh-CN,zh,en | Accept-Language / navigator.languages |
| `MUSE2API_USER_AGENT` | 自动（本机 Chrome 主版本） | 普通 Windows Chrome UA，避免 `HeadlessChrome` |
| `MUSE2API_PACING_MIN` / `MUSE2API_PACING_MAX` | 0.8 / 2.4 | 关键 UI 动作之间的随机等待（秒） |

实现：`engine.py`
- 启动参数加 `--disable-blink-features=AutomationControlled`、`--lang`、普通窗口尺寸；
- `_open_page` 创建每账号隔离上下文后调用 `_apply_stealth`：`Emulation.setUserAgentOverride`、`setTimezoneOverride`、`setLocaleOverride`、随机视口、`Page.addScriptToEvaluateOnNewDocument` 注入 webdriver/languages/plugins/chrome/permissions/WebGL 伪装；
- `_send` 与页面就绪后加入随机停顿 `_human_pause`。

> 说明：这些是降低指纹明显度的常规手段，不能保证不被风控；账号来源与行为规模仍是最主要因素。

## 3. 每账号独立代理（上游已有，本 fork 保留）

上游已原生支持**每个账号独立代理**（浏览器上下文、会话检测、保活全走同一代理，失败不回退直连）：

- 管理面板 → 账号池 → 某账号「代理」→ 设置 `http://` 或 `socks5://`（支持用户名密码）；
- 对应 API：`PATCH /admin/accounts/{aid}`，body 含 `proxy`；
- 存储：`data/accounts.json` 的每个账号对象内 `proxy` 字段；
- 数据路径：`engine.py` `_open_page` 使用 `Target.createBrowserContext(proxyServer=...)`；HTTP 侧用 `ProxyRelay`。

在 j6 上可把不同账号指到不同本地/远程代理端口（例如 127.0.0.1:7890 / 127.0.0.1:7891 或独立上游节点）。

## 4. 其他

- `app.py` 默认自更新仓库改为 `Lidociane/muse2api`（可用 `MUSE2API_REPOSITORY` 覆盖），避免管理员一键升级把本 fork 的改动覆盖回上游。
- 上游 MIT License 保留，本 fork 同为 MIT。
