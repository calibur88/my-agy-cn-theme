# my-agy-cn-theme

Antigravity 的个人独立下游：Codex 外观、插件增强与客户端中文。

本仓库保存**定制补丁、默认配置、构建与安装脚本**。对接上游固定提交，构建时临时获取源码；不提交整份上游源码、截图、依赖包、客户端二进制或子模块。

## 当前定制

- 原“中文界面汉化”开关改为**插件汉化**，实际控制插件自己的设置、额度、状态提示语言。
- 客户端本体汉化独立构建；插件自带的本体翻译引擎与词典不部署，避免重复翻译。
- 侧边栏所有模型池统一使用**分段格**，按 **7d 周额度在上、5h 额度在下**显示。设置中保留额度开关。
- 中文重置时间使用本地绝对时间，例如 `12月3日周四20:17重置`；5 小时额度使用同样格式，满额时显示“满额”。
- 保留会话统计、额度面板、快捷键与设置修复、SSH 统计组件。SSH 需要自行添加允许的主机。
- 「主题」画廊提供黑曜深色与日光水晶，可固定其中一套、跟随 Antigravity 的明暗外观，或还原原版。画廊只显示当前主题的选项，选择原版时收起定制选项。
- 两套主题共用「主题壁纸」和「项目列表折叠」，分别保存「界面特效」。折叠作用于原生项目栏，打开活动视图时原生项目栏会隐藏。黑曜深色可使用雨夜窗棂和银灰反光，日光水晶可使用冰晶壁纸和浅色折光。Windows 上按 `Ctrl+Alt+Shift+U` 打开画廊，按 `Ctrl+Alt+Z` 进入禅意模式。右上角「退出禅意模式」和 `Esc` 均可退出。
- 输入预测模块与对应设置项已移除，避免生成预测会话。
- 侧栏活动视图和本地用量分析随插件提供，默认关闭。启用活动视图后，手动打开或关闭的状态会在下次启动时恢复。两项功能使用同一个「插件汉化」开关。
- 目前目标客户端 **2.40.0**，本体汉化从匹配的官方原版归档构建。

## 使用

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

# 核对 .work/build/receipt.json 后安装；会备份原版并重启客户端
python scripts/manage.py install-localization

# 完成后清理临时上游源码、下载包和构建产物
python scripts/manage.py clean
```

默认读取 `%LOCALAPPDATA%/Programs/antigravity/resources/app.asar`，也可传 `--asar`。已汉化的归档不能作为构建原料，可改用同版本纯净备份。

插件安装到 `~/.gemini/antigravity/codex-theme`。客户端原版备份保存在其 resources 目录。恢复本体时退出客户端，用同版本备份还原 `app.asar`。

Windows 上下游安装器在当前会话启动主题进程，不注册登录或开机自启。重新登录 Windows 后，需要主题时可通过 `node "$env:USERPROFILE/.gemini/antigravity/codex-theme/install.mjs" relaunch` 手动启动带主题的 Antigravity。该命令会检查活动中的任务。

## 源码时间胶囊

手动触发 Release 工作流并指定已有 `v*` 标签后，流程将主题插件和本体汉化的两份**未打补丁源码 ZIP**、含壁纸的定制工具包、发布清单及校验文件上传到 GitHub Release。快照剔除 `.git`，按锁文件校验完整提交及源码树。主分支推送触发 CI。

```powershell
python scripts/manage.py snapshot
python scripts/manage.py prepare --kind theme --upstream-zip "./example-backups/upstream-source-800235239856.zip"
```

将 `./example-backups/` 换成实际存放快照的目录。指定本地 ZIP 后使用离线模式，同时恢复主题和汉化时可重复传入 `--upstream-zip`。附件、壁纸和离线构建说明见 [源码快照与离线恢复](docs/source-snapshots.md)。

## 维护

1. 对照主题和本体汉化的正式发布、本机客户端版本，以及壁纸固定提交。
2. 更新对应的锁定项。主题与本体汉化核对下载包及源码树 SHA-256，壁纸核对文件大小及 SHA-256。
3. 在临时源码中应用并审查 `patches/`，解决真实冲突，保留自定义行为。
4. 生成新 manifest，完成上游检查、归档逐文件校验和真实界面验证。
5. 只提交补丁、脚本、默认配置和非敏感验证记录；清理 `.work`。

**不要直接使用插件内部的上游“一键升级”覆盖定制核心。** 后续更新通过本仓库流程维护，避免丢失本地定制。

三个上游分别提供 Codex 主题插件、本体汉化引擎和两张可选壁纸。完整来源、锁定提交和许可见 [上游与许可](UPSTREAMS.md)。维护流程见 [AGENTS.md](AGENTS.md)。
