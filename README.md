# my-agy-cn-theme

Antigravity 的个人独立下游：Codex 外观、插件增强与客户端中文。

本仓库保存**定制补丁、默认配置、构建与安装脚本**。对接上游固定提交，构建时临时获取源码；不提交整份上游源码、截图、依赖包、客户端二进制或子模块。

## 当前定制

- 原“中文界面汉化”开关改为**插件汉化**，实际控制插件自己的设置、额度、状态提示语言。
- 客户端本体汉化独立构建；插件自带的本体翻译引擎与词典不部署，避免重复翻译。
- 所有模型池均为 **7d 周额度在上、5h 额度在下**；其他模型池默认“跟随当前”，统一标签、字号、重置时间与进度条样式。
- 中文重置时间使用本地绝对时间，例如 `12月3日周四20:17重置`；5 小时额度使用同样格式，满额时显示“满额”。
- 保留会话统计、额度面板、快捷键与设置修复、SSH 统计组件。SSH 需要自行添加允许的主机。
- 输入预测模块与对应设置项已移除，避免生成预测会话。
- 目前目标客户端 **2.36.0**；先从本机官方归档构建自己的匹配补丁，再等待上游更新后合并。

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

## 源码时间胶囊

手动触发 Release 工作流并指定已有 `v*` 标签后，自动把两份**未打补丁的固定提交源码 ZIP** 和独立命名的定制工具包上传到 GitHub Release。普通提交及标签推送不自动发布。快照剔除 `.git`，按主仓锁文件校验完整提交及源码树；上游源码不进入主仓历史。

```powershell
python scripts/manage.py snapshot
python scripts/manage.py prepare --kind theme --upstream-zip "./example-backups/upstream-source-68d2fa75086e.zip"
```

将 `./example-backups/` 换成实际存放快照的目录。指定本地 ZIP 后不再联网拉取。恢复两个上游可重复传入 `--upstream-zip`。完整的附件说明、离线构建和发布步骤见 [源码快照与离线恢复](docs/source-snapshots.md)。

## 相关笔记

插件版本、安装方式以及搜索和记忆设置见 [DeepSeek Harness（DSH）桌面端插件配置](docs/dsh-plugins.md)。

## 维护

1. 检查两个上游的新提交及本机客户端版本。
2. 修改 `upstreams.lock.json` 中的固定提交、源码归档 SHA-256 与目标版本。
3. 在临时源码中应用并审查 `patches/`，解决真实冲突，保留自定义行为。
4. 生成新 manifest，完成上游检查、归档逐文件校验和真实界面验证。
5. 只提交补丁、脚本、默认配置和非敏感验证记录；清理 `.work`。

**不要直接使用插件内部的上游“一键升级”覆盖定制核心。** 后续更新通过本仓库流程维护，避免丢失本地定制。

上游来源与许可见 [UPSTREAMS.md](UPSTREAMS.md)，维护约定见 [AGENTS.md](AGENTS.md)。这不是 Google 官方项目。
