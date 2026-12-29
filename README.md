# SakuraFRP Auto Checkin（白虎面板应用适配版）

稳定版 SakuraFRP 自动签到脚本，已适配为**白虎面板 (Baihu Panel)** 声明式应用，可直接通过面板「应用安装」部署。

- 使用 Playwright 通过远程 Chromium CDP 登录与签到
- 默认每天 08:00、18:00 运行，登录后检测到「今日已签到」会直接跳过签到和验证码流程
- 验证码使用 OpenAI 兼容接口（默认 `gemini-flash-lite-latest`）识别，图片识别与文本语义裁决统一使用同一个模型
- 九宫格整图识别、逐格兜底与多轮重试
- 单次执行内多轮重试，失败退出码正确返回
- 通过白虎面板定时任务与日志管理运行

原始项目参考链接：

- https://github.com/RyanStarFox/SakuraFRP_Auto_AI_check

## 1. 项目结构

```text
.
├── app.yaml                       # 白虎应用规范文件 (v1)
├── main.py                        # 主程序
├── ai_service.py                  # OpenAI 兼容 AI 能力封装
├── logger.py                      # 日志记录器
├── requirements.txt               # Python 依赖
├── env.example                    # 环境变量模板（本地运行用）
├── scripts/
│   └── install_system_deps.py     # 跨 Linux 发行版补装运行时系统库（libatomic）
├── run_checkin.sh                 # 本地/服务器外层重试脚本
├── generate_random_time.sh        # 本地随机时刻生成脚本
├── run_scheduled.sh               # 本地定时启动脚本
└── test.py                        # 自检脚本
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
- 默认调度：每天 `08:00`、`18:00`（6 位 Cron：`0 0 8,18 * * *`）
- 已签到处理：登录后检测到「今日已签到」/「今天已经签到过啦」时跳过本次签到和验证码
- 运行命令：`.venv/bin/python main.py --both`

### 2.1 环境准备

- `template.mise_languages` 声明 `python@3.12`（3.12.x 版本前缀，Mise 自动匹配已安装的 3.12.x，例如 3.12.16），应用安装时由面板集成 Mise 自动安装/复用该 Python 运行时，并同步为任务的 `languages` 依赖
- `setup.check` 要求 Python 版本 `>= 3.12`，校验 `requirements.txt` 中的依赖可导入，并检查 `libatomic.so.1` 可加载
- `setup.install` 使用 Mise 的 Python 3.12 重建 `.venv` 并安装 `requirements.txt`；默认使用阿里云 PyPI 镜像，失败时自动回退清华镜像（容器内直连 `pypi.org` 可能超时）
- `setup.install` 会执行 Playwright 官方命令 `playwright install-deps chromium` 安装运行时系统依赖，但不会下载 Chromium 浏览器本体
- 如果 `playwright install-deps` 在部分发行版上失败，`scripts/install_system_deps.py` 会按系统自动选择 `apt-get` / `dnf` / `yum` / `microdnf` / `apk` / `zypper` / `pacman` 补装 Playwright 自带 Node 驱动需要的 `libatomic.so.1`
- 运行时通过 `BROWSER_CDP_URL` 连接远程 Chromium，推荐使用下面提供的 `jlesage/chromium` 部署方式

### 2.2 环境变量

以下变量通过 BH 面板配置；`AI_BASE_URL` 和 `AI_MODEL_VISION` 如果在面板中已经设置，会保留面板中的值：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `SAKURA_USERNAME` | 无（必填） | SakuraFRP 登录用户名；与 `SAKURA_PASSWORD` 同时配置时优先于 `account.txt` |
| `SAKURA_PASSWORD` | 无（必填） | SakuraFRP 登录密码；两项账号变量都未配置时回退读取脚本同目录的 `account.txt` |
| `AI_API_KEY` | 无（必填） | OpenAI 兼容接口 API Key；使用 Gemini 时在 https://aistudio.google.com/apikey 获取 |
| `AI_BASE_URL` | `https://generativelanguage.googleapis.com/v1beta/openai/` | OpenAI 兼容接口地址；容器无法直连 Gemini 时改为可访问的中转地址 |
| `AI_MODEL_VISION` | `gemini-flash-lite-latest` | 统一模型，同时用于验证码图片识别和文本语义裁决 |
| `BROWSER_CDP_URL` | 无（必填） | 远程 Chromium CDP 地址，例如 `http://192.168.5.60:9222`；CDP 模式下忽略 `HTTP_PROXY` |

### 2.3 可选高级环境变量（不会由 BH 自动创建）

以下变量**不写入 BH 面板的 `env_schema`**，安装 App 时不会自动出现在环境变量列表中；不配置时使用代码默认值。只有确实需要覆盖默认行为时，才手动在 `.env` 或运行环境中设置：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `AI_TIMEOUT_SECONDS` | `60` | 单次 AI 请求超时秒数 |
| `AI_CALL_MAX_RETRIES` | `2` | AI 调用失败重试次数 |
| `AI_CELL_WORKERS` | `3` | 九宫格逐格识别并发数 |
| `USE_STATE_CACHE` | `false` | 是否复用 `state.json` 登录态；默认不复用，每次使用全新浏览器上下文 |
| `CAPTCHA_EXTRA_ROUND_ENABLED` | `true` | 验证码基础尝试失败后是否追加额外重试轮 |
| `CAPTCHA_EXTRA_ROUND_ATTEMPTS` | `2` | 额外重试轮追加的尝试次数 |

### 2.4 推荐远程浏览器：jlesage/chromium

推荐使用 [jlesage/chromium](https://github.com/jlesage/docker-chromium) 作为远程浏览器。它自带 Web 界面和 VNC，可通过环境变量开启 Chromium CDP 远程调试端口，适配本项目的 `BROWSER_CDP_URL` 模式；不需要在白虎容器中安装 Chromium。

新建 `docker-compose.yml`：

```yaml
services:
  chromium:
    image: jlesage/chromium:latest
    container_name: sakurafrp-chromium
    restart: unless-stopped
    environment:
      - TZ=Asia/Shanghai
      - ENABLE_CJK_FONT=1
      - CHROMIUM_REMOTE_DEBUGGING=1
      - CHROMIUM_REMOTE_DEBUGGING_PORT=9222
      - CHROMIUM_CUSTOM_ARGS=--remote-allow-origins=*
    ports:
      - "5800:5800"   # 浏览器 Web 界面（首次建议打开确认浏览器能正常启动）
      - "9222:9222"   # Chromium CDP 远程调试端口（仅内网使用，不要暴露到公网）
    volumes:
      - ./chromium:/config
    shm_size: "2gb"
```

启动并验证：

```bash
docker compose up -d
curl http://<宿主机IP>:9222/json/version
```

- 浏览器界面：`http://<宿主机IP>:5800`
- 在 BH 面板中把 `BROWSER_CDP_URL` 设置为 `http://<宿主机IP>:9222`，例如 `http://192.168.5.60:9222`
- 如果白虎面板运行在 Docker 中，请使用宿主机局域网 IP，不要使用会被 Chromium Host 校验拒绝的 `host.docker.internal`
- `9222` 是未带认证的远程调试端口，请只绑定内网/本机，或用防火墙限制来源；不要直接发布到公网
- 首次启动后建议打开一次 `5800` 页面的 Web 界面，确认 Chromium 已正常打开并保持运行

## 3. 本地运行

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp env.example .env
```

Linux 本地运行前补充系统依赖（使用远程 CDP 时也建议执行）：

```bash
playwright install-deps chromium
# 如仍提示缺少 libatomic.so.1，可执行跨发行版兜底脚本：
python scripts/install_system_deps.py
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

## 4. 验证码识别策略

九宫格识别按以下顺序推进，任一步命中即提交；所有步骤统一使用 `AI_MODEL_VISION` 指定的模型：

1. 等待格子图片加载完成（`img.complete` + 容器不透明度稳定）后再截图
2. 整图直选：把完整九宫格交给模型，一次返回命中编号
3. 回退逐格识别：切成 9 张单格图并发识别，再交同一个模型做文本语义裁决
4. 兜底名称匹配：目标与格子描述互为子串即命中
5. 提交后校验，出现「验证失败」文案立即刷新换题，不浪费重试轮次

## 5. 故障排查

### 5.1 AI 接口不可达或超时

- 先确认面板容器到 `AI_BASE_URL` 的网络连通性
- 容器无法直连 `generativelanguage.googleapis.com` 时，将 `AI_BASE_URL` 改为可访问的中转/代理地址，并保留末尾 `/v1` 或 `/v1beta/openai/` 格式
- 返回 401/403 时检查 `AI_API_KEY`
- 模型名不可用时修改 `AI_MODEL_VISION`，默认值为 `gemini-flash-lite-latest`
- `AI_TIMEOUT_SECONDS` / `AI_CALL_MAX_RETRIES` 默认分别为 60 秒和 2 次；通常无需配置

### 5.2 远程浏览器连接失败

- 确认 `BROWSER_CDP_URL` 指向的 Chromium 已开启远程调试且容器可访问
- 使用 jlesage/chromium 时确认 `CHROMIUM_REMOTE_DEBUGGING=1`、`CHROMIUM_REMOTE_DEBUGGING_PORT=9222`，并映射了 `9222` 端口
- 可用 `curl http://<宿主机IP>:9222/json/version` 验证 CDP 是否可访问
- 不要使用会被 Chromium Host 校验拒绝的主机名（如 `host.docker.internal`），改用实际 IP 或域名
- CDP 连接不读取 `HTTP_PROXY`

### 5.3 验证码连续失败

- 检查 AI 接口配额与 `AI_MODEL_VISION` 模型可用性
- 默认会在基础尝试后追加 2 次验证码重试；可通过可选变量 `CAPTCHA_EXTRA_ROUND_ENABLED` / `CAPTCHA_EXTRA_ROUND_ATTEMPTS` 调整，查看面板任务日志中的 `[AI]` 输出定位原因

## 6. 安全建议

- 不要把 `.env`、`account.txt`、`state.json` 提交到 Git
- 不要在 Issue / 日志中粘贴明文密钥或账号
- `9222` CDP 端口没有认证，仅内网使用，不要暴露公网
- 建议定期轮换 API Key 与登录密码

## 7. 免责声明

本项目仅用于个人学习与自动化实践。请遵守目标网站服务条款与当地法律法规。
