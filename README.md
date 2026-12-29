# SakuraFRP Auto Checkin（白虎面板应用适配版）

稳定版 SakuraFRP 自动签到脚本，已适配为**白虎面板 (Baihu Panel)** 声明式应用，可直接通过面板「应用安装」部署。

- 使用 Playwright 自动化登录与签到
- 支持远程 Chromium CDP（容器内不安装浏览器）
- 九宫格 / 滑块验证码处理，验证码通过 OpenAI 兼容接口（默认 Gemini）识别
- 单次执行内多轮重试，失败退出码正确返回
- 通过白虎面板定时任务与日志管理运行

原始项目参考链接：

- https://github.com/RyanStarFox/SakuraFRP_Auto_AI_check

## 1. 项目结构

```text
.
├── app.yaml                 # 白虎应用规范文件 (v1)
├── main.py                  # 主程序
├── ai_service.py            # OpenAI 兼容 AI 能力封装
├── logger.py                # 日志记录器
├── requirements.txt         # Python 依赖
├── env.example              # 环境变量模板（本地运行用）
├── run_checkin.sh           # 本地/服务器外层重试脚本
├── generate_random_time.sh  # 本地随机时刻生成脚本
├── run_scheduled.sh         # 本地定时启动脚本
├── system-packages.txt      # 系统包依赖（Debian/Ubuntu，安装 App 时由面板自动安装）
└── test.py                  # 自检脚本
```

## 2. 白虎面板「应用安装」

在白虎面板中打开「应用安装」，在「远程或本地路径」页签填入当前仓库 `baihu` 分支的 `app.yaml` 地址：

```text
https://gh-proxy.com/https://raw.githubusercontent.com/liheji/SakuraFRP-Daily-Checkin/baihu/app.yaml
```

原始 GitHub 地址（面板容器能直连 GitHub Raw 时可使用）：

```text
https://raw.githubusercontent.com/liheji/SakuraFRP-Daily-Checkin/baihu/app.yaml
```

也可以在「粘贴 YAML 清单」页签中直接粘贴 `app.yaml` 的完整内容进行安装。`sources` 已配置 `proxy: ghproxy`，应用安装时会通过 `https://gh-proxy.com/` 拉取代码源。

应用信息：

- 应用 ID：`sakurafrp-daily-checkin`
- 统一 Tag：`SakuraFRP`
- 应用目录：`apps/liheji-sakurafrp-daily-checkin/`
- 代码目录：`apps/liheji-sakurafrp-daily-checkin/main/`
- 任务名：`SakuraFRP 每日自动签到`
- 默认调度：每天 `08:00`（6 位 Cron：`0 0 8 * * *`）
- 运行命令：`.venv/bin/python main.py --both`

### 2.1 环境准备

- `template.mise_languages` 声明 `python@3.12`（3.12.x 版本前缀，Mise 自动匹配已安装的 3.12.x，例如 3.12.16），应用安装时由面板集成 Mise 自动安装/复用该 Python 运行时，并同步为任务的 `languages` 依赖
- `setup.check` 要求 Python 版本 `>= 3.12`，同时校验 `requirements.txt` 中的依赖可导入
- `setup.install` 会读取 `system-packages.txt`，在 Debian/Ubuntu 容器中自动安装缺失的系统包（当前为 `libatomic1`，避免 Playwright 自带 Node 驱动缺少 `libatomic.so.1` 而启动失败）
- `setup.install` 使用 Mise 的 Python 3.12 重建 `.venv` 并安装 `requirements.txt`
- `setup.install` 默认使用阿里云 PyPI 镜像，失败时自动回退清华镜像（容器内直连 `pypi.org` 可能超时）
- 安装阶段不会执行 `playwright install`
- 运行时通过 `BROWSER_CDP_URL` 连接远程 Chromium，推荐配置为面板容器可访问的地址，例如 `http://192.168.5.60:9222`

### 2.2 必须替换的环境变量

以下变量为占位值，安装后请在白虎面板中替换为真实值：

| 变量 | 说明 |
| --- | --- |
| `AI_API_KEY` | OpenAI 兼容接口 API Key；使用 Gemini 时在 https://aistudio.google.com/apikey 获取 |
| `SAKURA_USERNAME` | SakuraFRP 登录用户名 |
| `SAKURA_PASSWORD` | SakuraFRP 登录密码 |

`SAKURA_USERNAME` / `SAKURA_PASSWORD` 同时配置时优先于 `account.txt`；两项都未配置时回退读取脚本同目录的 `account.txt`。

## 3. 环境变量

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `AI_API_KEY` | 无（必填） | OpenAI 兼容接口 API Key |
| `AI_BASE_URL` | `https://generativelanguage.googleapis.com/v1beta/openai/` | OpenAI 兼容接口地址；容器无法直连 Gemini 时改为可访问的中转地址 |
| `AI_MODEL_VISION` | `gemini-3.8-flash` | 视觉识别模型 |
| `AI_MODEL_VISION_FALLBACK` | `gemini-3.5-flash-lite` | 视觉备用模型，主模型返回 429 / 503 / 模型繁忙时自动切换 |
| `AI_MODEL_TEXT` | `gemini-3.8-flash` | 文本模型，用于验证码逐格结果语义裁决 |
| `AI_TIMEOUT_SECONDS` | `60` | 单次 AI 请求超时秒数 |
| `AI_CALL_MAX_RETRIES` | `2` | AI 调用失败重试次数 |
| `AI_CELL_WORKERS` | `3` | 九宫格逐格识别并发数（建议 2-4） |
| `BROWSER_CDP_URL` | 无（必填） | 远程 Chromium CDP 地址；配置后不再本地启动 Chromium，且 CDP 模式下 `HTTP_PROXY` 不生效 |
| `USE_STATE_CACHE` | `false` | 是否复用 `state.json` 登录态，建议关闭 |
| `CAPTCHA_EXTRA_ROUND_ENABLED` | `true` | 验证码基础尝试失败后是否追加额外重试轮 |
| `CAPTCHA_EXTRA_ROUND_ATTEMPTS` | `2` | 额外轮追加的尝试次数（建议 1-3） |

> 如果账号未开通默认 Gemini 模型，按实际可用模型名修改 `AI_MODEL_*` 即可。

## 4. 本地运行

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp env.example .env
```

本地启动 Chromium 时额外执行：

```bash
playwright install chromium
```

配置 `.env`（或直接配置环境变量）后执行：

```bash
python main.py --both
```

- `--both`：同时保存日志与截图
- `HTTP_PROXY`：仅在本地启动 Chromium 时作为浏览器代理生效；使用 `BROWSER_CDP_URL` 时需在远程浏览器侧配置代理

## 5. 验证码识别策略

九宫格识别按以下顺序推进，任一步命中即提交：

1. 等待格子图片加载完成（`img.complete` + 容器不透明度稳定）后再截图
2. 整图直选：把完整九宫格交给视觉模型，一次返回命中编号
3. 回退逐格识别：切成 9 张单格图并发识别，再交文本模型做语义裁决
4. 兜底名称匹配：目标与格子描述互为子串即命中
5. 提交后校验，出现「验证失败」文案立即刷新换题，不浪费重试轮次

## 6. 故障排查

### 6.1 AI 接口不可达或超时

- 先确认面板容器到 `AI_BASE_URL` 的网络连通性
- 容器无法直连 `generativelanguage.googleapis.com` 时，将 `AI_BASE_URL` 改为可访问的中转/代理地址，并保留末尾 `/v1` 或 `/v1beta/openai/` 格式
- 返回 401/403 时检查 `AI_API_KEY`
- 模型名不可用时修改 `AI_MODEL_VISION` / `AI_MODEL_TEXT`

### 6.2 远程浏览器连接失败

- 确认 `BROWSER_CDP_URL` 指向的 Chromium 已开启远程调试且容器可访问
- 不要使用会被 Chromium Host 校验拒绝的主机名（如 `host.docker.internal`），改用实际 IP 或域名
- CDP 连接不读取 `HTTP_PROXY`

### 6.3 验证码连续失败

- 适当提高 `CAPTCHA_EXTRA_ROUND_ATTEMPTS`
- 检查 AI 接口配额与模型可用性
- 查看面板任务日志中的 `[AI]` 输出定位原因

## 7. 安全建议

- 不要把 `.env`、`account.txt`、`state.json` 提交到 Git
- 不要在 Issue / 日志中粘贴明文密钥或账号
- 建议定期轮换 API Key 与登录密码

## 8. 免责声明

本项目仅用于个人学习与自动化实践。请遵守目标网站服务条款与当地法律法规。
