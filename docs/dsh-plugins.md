# DeepSeek Harness（DSH）桌面端插件笔记

这是一份独立存档的个人使用记录，文中的插件和命令均针对 DeepSeek Harness 桌面端。

版本核对日期为 2026-11-28，以官方更新清单、GitHub Releases 和 npm 分发记录为准。下表记录发布状态，插件与桌面端的组合兼容性待实测。

## 应用版本

- Windows x64 桌面端的开发渠道提供 `0.2.2-rc.5`。 [DeepSeek 官方更新清单](https://download.deepseek.com/dsh-desk/feeds/win-x64/nightly.yml)
- CLI / Web 的 `@deepseek-ai/dsh` 在 npm 上的 `latest` 和 `next` 均为 `0.2.2-rc.5`，`alpha` 为 `0.2.3-alpha.2`。 [npm 分发记录](https://www.npmjs.com/package/@deepseek-ai/dsh?activeTab=versions) · [RC 发布说明](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.2-rc.5) · [Alpha 发布说明](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.2)

## 第三方插件版本

| npm 包名 | npm `latest` | GitHub 发布 | 用途 |
| --- | --- | --- | --- |
| `dsh-free-search` | 0.9.91 | [0.9.91](https://github.com/DDDMUC/dsh-free-search/releases/tag/v0.9.91) | 网页搜索与抓取 |
| `dsh-auto-memory` | 1.11.0 | [1.11.0](https://github.com/AskTheWay/dsh-auto-memory/releases/tag/v1.11.0) | 本地持久记忆 |
| `@ebony-vinyl/dsh-our-free-model` | [2.8.5](https://www.npmjs.com/package/@ebony-vinyl/dsh-our-free-model/v/2.8.5) | [2.9.1](https://github.com/Ebony-Vinyl/dsh-our-free-model/releases/tag/v2.9.1) | 第三方模型提供方，GitHub 版本附独立安装器 |
| `dsh-claude-style` | 0.22.4 | [0.22.4](https://github.com/Nwflower/dsh-claude-style/releases/tag/v0.22.4) | 桌面界面主题 |
| `dshmarket` | 1.85.0 | [1.85.0](https://github.com/dsh-market/dsh-market/releases/tag/v1.85.0) | 可视化插件市场 |
| `dsh-better-sidebar` | 0.33.0 | [0.33.0](https://github.com/omdsh-dev/DSH-better-sidebar/releases/tag/v0.33.0)，另有 [0.34.0-alpha.1](https://github.com/omdsh-dev/DSH-better-sidebar/releases/tag/v0.34.0-alpha.1) | 侧边栏增强 |
| `@xiaoso/dsh-workflow-lite` | 0.11.1 | [0.11.1](https://github.com/xiaoso456/dsh-workflow-lite/releases/tag/workflow-lite-v0.11.1) | 画布式工作流 |
| `@michengai/dsh-archive-manager` | 1.5.0 | [1.5.0](https://github.com/MichengAI/dsh-archive-manager/releases/tag/v1.5.0) | 归档会话管理 |

## 安装和配置

桌面端可在插件页安装。使用命令行时，先在应用菜单注册桌面版自带的 `dsh` 命令，让桌面端完成 `desktop` 配置初始化，彻底退出应用后再执行命令。安装完成后重新打开桌面端。 [DSH 桌面端命令说明](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.2.2-rc.5/apps/desktop/README.md#bundled-command-runtime)

```powershell
dsh plugin --profile desktop add dsh-free-search@0.9.91
dsh plugin --profile desktop add dsh-auto-memory@1.11.0
dsh plugin --profile desktop list
# 需要卸载时，执行 dsh plugin --profile desktop remove <包名>
```

- **搜索与抓取**。`web_search` 查找网页，`web_fetch` 读取指定网页。DSH `0.2.2-rc.5` 的发布说明称，DeepSeek 模型使用服务端搜索，搜索不按次收费。其他模型默认使用 DeepSeek Search API。 [DSH 发布说明](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.2-rc.5)
- **保留内置抓取**。`dsh-free-search` 可以接管搜索，也可以接管抓取。若只想用它搜索，可显式设置 `web.fetchProvider: http`，并将插件的 `fetchProviderTakeover` 设为 `false`。 [dsh-free-search 配置说明](https://github.com/DDDMUC/dsh-free-search/blob/v0.9.91/README.md)
- **本地记忆**。`dsh-auto-memory` 提供记忆面板，`autoSummarize` 默认关闭。通过记忆工具写入的内容从下一次请求起生效。 [dsh-auto-memory 配置说明](https://github.com/AskTheWay/dsh-auto-memory/blob/v1.11.0/README.md#configuration)
- **插件加载**。通过插件管理器安装，避免将 `@deepseek-ai/*` 核心包复制到插件目录。若出现 `provider is not registered`，先确认对应插件已启用，再检查 `cordis.patch.yml` 指定的提供方 ID。主题插件每次只启用一个，便于排查界面冲突。 [DSH 插件加载说明](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.2.2-rc.5/apps/desktop/README.md#runtime-and-plugin-activation)
