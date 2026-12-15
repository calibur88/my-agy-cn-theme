# my-agy-cn-theme

适用于 Windows 版 **Antigravity 2.41.0**。八套主题与背景来自 Shikasar7，Codex 插件负责侧栏、额度和统计，社区汉化引擎负责客户端中文。

[下载正式版](https://github.com/calibur88/my-agy-cn-theme/releases/latest) · [外观验证](docs/appearance-suite-validation.md) · [离线恢复](docs/source-snapshots.md) · [上游与许可](UPSTREAMS.md)

## 选择外观

点击侧栏「主题」或按 `Ctrl+Alt+Shift+U`。默认跟随 Antigravity，浅色和深色分别使用霜瓷极简和黑银丝绸。也可固定任意一套，或选择「Antigravity 原版」。

主题画廊使用 75% 透明度和 24px 背景模糊，面板外不加遮罩。切换主题时，空输入栏保留一行，输入多行后仍由客户端自动调整高度。

| 浅色主题 | 背景 | 深色主题 | 背景 |
|---|---|---|---|
| 霜瓷极简 | 冷白瓷面 | 黑银丝绸 | WebGL 互动波浪 |
| 暖纸莫兰迪 | 米色纸面 | 墨玉暖暗 | 暖棕底色 |
| 绯墨撞色 | 红黑排版与 SVG 纸纹 | 苹果液态玻璃 | 深蓝渐变与磨砂玻璃 |
| 国风水墨 | SVG 竹影与题跋 | | |
| 极简纯白 | 灰白层次 | | |

「主题壁纸」控制波浪、渐变和 SVG 背景，纯色主题保持原有底色。黑银丝绸的动画需要同时开启壁纸和界面特效，系统减少动态效果或 WebGL 不可用时保留静态深色。「界面特效」按明暗分别保存，「主题壁纸」和「项目列表折叠」各自跨主题共享。

从旧版升级时，固定深色对应黑银丝绸，固定浅色对应霜瓷极简，跟随与原版选择保留。旧版的冰晶和雨夜图片已移除。使用自定义 CSS 时，可用 `html[data-agy-suite-theme="warm-paper"]` 匹配单套主题，用 `html[data-ag-theme-mode="dark"]` 匹配所有深色外观。

## 侧栏与统计

- **用量与分析**的筛选栏、卡片、趋势图、环图和六档热力图实时跟随主题。切换外观保留筛选条件。统计与活动视图可在「Codex 主题」设置中开启。
- 侧栏按官方数据展示各模型池，`7d` 周额度在上，`5h` 在下，每行五格。缺失的周期显示无数据，重置时间使用本地时间。
- `Ctrl+Alt+U` 切换活动视图，重启后恢复打开状态。项目折叠只作用于原生项目栏。`Ctrl+Alt+Z` 进入禅意模式，按 `Esc` 退出。
- 「插件汉化」只控制插件自身界面。安装包排除了插件内的本体翻译和输入预测模块。SSH 会话统计需自行添加允许的主机。

## 安装和升级

从正式版下载 `downstream-patched-*.zip` 并解压，在解压目录中运行下列命令。也可从本仓库根目录运行。在线模式按锁文件下载依赖，离线模式另需同版两份上游快照，详见[离线恢复](docs/source-snapshots.md)。

**只换主题或从已汉化的 2.41.0 升级时，仅执行 `python scripts/manage.py install-theme` 即可。** 无需另装外观套件，也无需重新处理本体归档。

本体汉化沿用社区 2.40.0 引擎，使用官方 2.41.0 原版归档在下游重建。新版新增文本可能仍显示英文。请勿直接覆盖旧版归档。

需要 Python 3.12+、Git、Node.js 22.13+。Windows 本机已验证。

```powershell
# 拉取锁定提交到临时目录并套用本仓库补丁
python scripts/manage.py prepare

# 检查插件和汉化引擎
python scripts/manage.py check

# 安装插件增强，保留本机个人配置，不启用本体翻译或输入预测
python scripts/manage.py install-theme

# 从本机干净原版 app.asar 构建匹配版本汉化
python scripts/manage.py build-localization

# 等任务结束并退出客户端，核对 .work/build/receipt.json 后安装。默认备份并重启，可加 --no-launch 后自行从桌面打开
python scripts/manage.py install-localization

# 完成后清理临时上游源码、下载包和构建产物
python scripts/manage.py clean
```

默认读取 `%LOCALAPPDATA%/Programs/antigravity/resources/app.asar`，也可传 `--asar`。已汉化的归档不能作为构建原料，可改用同版本纯净备份。

插件安装到 `~/.gemini/antigravity/codex-theme`。客户端原版备份保存在其 resources 目录。恢复本体时退出客户端，用同版本备份还原 `app.asar`。

### Windows 按需启动

安装主题时会启动当前会话的主题进程，不注册 Windows 登录或开机自启。若希望重启电脑后从桌面或开始菜单打开 Antigravity 时加载主题，安装主题后执行一次：

```powershell
python scripts/manage.py theme-shortcuts
```

适用于安装在当前用户 `%LOCALAPPDATA%/Programs/antigravity` 下的稳定版。只处理当前用户已有的标准 `Antigravity.lnk`，跳过附带自定义参数的入口。快捷方式先打开客户端，再检查并按需启动主题进程。关闭窗口后主题进程可在当前会话继续运行。直接打开 EXE 或使用旧的任务栏固定项会绕过此入口。

首次备份位于插件目录的 `backups/shortcuts`。更新客户端重置快捷方式或移动 Node.js 后可重跑配置。卸载主题前运行 `python scripts/manage.py restore-shortcuts` 恢复备份。未配置快捷方式时，也可用 `node "$env:USERPROFILE/.gemini/antigravity/codex-theme/install.mjs" relaunch` 手动启动，运行任务期间请勿重启客户端。

## 源码快照

手动触发 Release 工作流并指定已有 `v*` 标签后，流程将主题插件和本体汉化的两份**未打补丁源码 ZIP**、含外观模块的定制工具包、发布清单及校验文件上传到 GitHub Release。快照剔除 `.git`，按锁文件校验完整提交及源码树。主分支推送触发 CI。

## 维护

1. 对照主题和本体汉化的正式发布、本机客户端版本，以及外观套件的正式版。
2. 更新对应的锁定项。主题与本体汉化核对下载包及源码树 SHA-256，外观套件核对三个视觉模块的大小及 SHA-256。
3. 在临时源码中应用并审查 `patches/`，解决真实冲突，保留自定义行为。
4. 生成新 manifest，完成上游检查、归档逐文件校验和真实界面验证。
5. 只提交下游代码、默认配置、许可与非敏感验证记录。清理命令保留 `.work` 顶层的 Markdown 维护账本。

**不要直接使用插件内部的上游“一键升级”覆盖定制核心。** 后续更新通过本仓库流程维护，避免丢失本地定制。

三个上游分别提供 Codex 主题插件、本体汉化引擎以及统一的外观和背景。完整来源、锁定提交和许可见 [上游与许可](UPSTREAMS.md)。维护流程见 [AGENTS.md](AGENTS.md)。
