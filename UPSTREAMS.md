# 上游对接

本项目通过固定提交与补丁对接以下上游。

| 组件 | 上游 | 固定基线 | 下游方式 |
|---|---|---|---|
| 主题与插件 | [nkjDSLcvanv/antigravity-codex-theme](https://github.com/nkjDSLcvanv/antigravity-codex-theme) | v1.5.3，`93c729c25f78` | 沿用 Codex 界面与 Windows 注入，依次应用 `theme.patch`、`prism-crystal.patch`、`activity-view-state.patch` |
| 本体汉化引擎 | [antigravity-cn-community/Antigravity-Chinese-Localization](https://github.com/antigravity-cn-community/Antigravity-Chinese-Localization) | v2.38.0.1，`ac4f5e723a3b` | 应用 `localization.patch`，从本机官方 2.38.0 原版构建 |
| 壁纸素材 | [onlyGuo/antigravity-language](https://github.com/onlyGuo/antigravity-language/tree/ce4e1ccc468891bbf434484f67dd1d468ccd35c9) | `ce4e1ccc4688` | 随定制工具包提供冰晶壁纸和雨夜窗棂两张原图 |

[`upstreams.lock.json`](upstreams.lock.json) 记录三个完整提交。主题插件与本体汉化锁定下载包和源码树的 SHA-256，壁纸锁定两张图片的大小及 SHA-256。三处来源均采用 MIT 许可，许可文件见 [LICENSES](LICENSES/)。

维护记录中的 `ceodex-ui` 指 Codex 主题插件和下游界面，`antigravity-theme` 指壁纸来源仓。发布时保留两份完整源码快照，壁纸及其许可随定制工具包分发。

黑曜深色、暖炭深色、日光水晶和暖瓷白的侧栏与画布配色使用维护者给定的色值，风格见 [Obsidian Prism](https://github.com/RMvdesi/obsidian-prism)。开场触发时机参考 [Antigravity Context Viewer 发布记录](https://github.com/elviscjn-cjn/antigravity-context-viewer/releases)。
