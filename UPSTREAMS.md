# 上游对接

本项目通过固定提交与补丁对接以下上游。

| 组件 | 上游 | 固定基线 | 下游方式 |
|---|---|---|---|
| 功能插件 | [nkjDSLcvanv/antigravity-codex-theme](https://github.com/nkjDSLcvanv/antigravity-codex-theme) | v1.6.4，`ae550a05ce5d` | 沿用 Codex 界面与 Windows 注入，依次应用 `theme.patch`、`appearance.patch`、`activity-view-state.patch` |
| 本体汉化引擎 | [antigravity-cn-community/Antigravity-Chinese-Localization](https://github.com/antigravity-cn-community/Antigravity-Chinese-Localization) | v2.43.0，`44d7c644ec37` | 应用 `localization.patch`，从官方 2.43.0 原版重建，见[下游验证](https://github.com/calibur88/my-agy-cn-theme/blob/master/docs/updates-2026-12-23.md) |
| 主题与背景 | [Shikasar7/antigravity-cn-theme-suite](https://github.com/Shikasar7/antigravity-cn-theme-suite/tree/a96f3d97ec31882a6e921b77b941ffc0d1fa4942/theme-suite/src) | v4.2.2，`a96f3d97ec31` | 编译八套主题、SVG 底纹、渐变、光学样式和 WebGL 丝绸背景 |

[`upstreams.lock.json`](upstreams.lock.json) 记录三个完整提交。功能插件与本体汉化锁定下载包和源码树的 SHA-256，外观套件锁定 `themes.mjs`、`optical-module.mjs`、`silk-waves-gl.mjs` 的大小和 SHA-256。三处来源均采用 MIT 许可，见 [LICENSES](LICENSES/)。

`scripts/build-appearance.mjs` 只构建样式表、主题目录与丝绸引擎。外观套件的安装器、守护进程、汉化、遥测、会话树、全局快捷键和热更新均不装入客户端。Codex 插件保留 UI、活动视图、官方额度、用量分析和主题切换，社区引擎负责本体汉化。历史记录中的旧壁纸来源仅适用于旧版本。
