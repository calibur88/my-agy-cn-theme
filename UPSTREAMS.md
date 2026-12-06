# 上游对接

本项目通过固定提交与补丁对接以下上游。

| 组件 | 上游 | 固定基线 | 下游方式 |
|---|---|---|---|
| 主题与插件 | https://github.com/nkjDSLcvanv/antigravity-codex-theme | v1.5.3，93c729c | 临时下载固定提交，应用 theme.patch |
| 本体汉化引擎 | https://github.com/antigravity-cn-community/Antigravity-Chinese-Localization | v2.38.0.1，ac4f5e7 | 临时下载固定提交，应用 localization.patch，从本机官方 2.38.0 原版构建 |

完整提交与源码归档校验在 upstreams.lock.json。

两个上游均采用 MIT 许可。本仓库补丁含少量上下文，保留上游许可通知于 LICENSES/；归属与上游功能不作自行原创宣称。
