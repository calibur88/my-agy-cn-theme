# 上游源码快照与离线恢复

主仓保存下游补丁、配置、脚本、维护测试和文档。上游源码及其 ZIP 只在临时目录、Actions 构建产物和 Release 附件中保存，不加入 Git 历史。

## 发布附件

从原生中文方案起，手动发布包含四份附件。旧版发布的社区汉化快照仅用于对应历史版本。

| 附件 | 内容 |
|---|---|
| `upstream-source-<主题短提交>.zip` | 未打补丁的 Codex 插件源码 |
| `downstream-patched-<下游短提交>.zip` | 下游工具、主题补丁、定制插件、三个视觉模块与许可 |
| `release-manifest.json` | 两个上游的锁定信息、目标版本、两个 ZIP 的大小与 SHA-256 |
| `SHA256SUMS` | 两个 ZIP 与发布清单的 SHA-256 |

快照使用提交前 12 位命名，剔除所有层级的 .git。保留工具包中的 `appearance-source/`，离线构建时按锁文件逐个核对视觉模块。客户端使用 Google 自带语言包，无需下载汉化源码或打包客户端文件。

## 本地生成

```powershell
# 仅备份未打补丁的主题插件，默认输出到 .work/release
python scripts/manage.py snapshot

# 生成全部发布附件；可指定输出目录
python scripts/manage.py package-release --output-dir dist

# 校验附件及主题插件的完全离线重建
python scripts/verify_release.py dist
```

`package-release` 在源码副本上应用补丁，源码 ZIP 保持原样。发布清单会记录下游提交及工作树是否包含未提交修改；正式发布使用干净的标签提交。

## 上游失效后的恢复

解压工具包，将同版主题快照放在解压目录旁。进入工具包根目录运行以下 PowerShell 命令。需要 Python、Git 和 Node.js。

```powershell
$lock = Get-Content ./upstreams.lock.json -Raw | ConvertFrom-Json
$source = "../upstream-source-$($lock.theme.commit.Substring(0,12)).zip"
python scripts/manage.py prepare --upstream-zip $source
python scripts/manage.py check --upstream-zip $source
# 需要安装时执行
python scripts/manage.py install-theme --upstream-zip $source
```

指定本地快照时，缺少文件或哈希不符会直接报错，不会回退到在线下载。

恢复会校验源码树与主仓 `upstreams.lock.json` 中的 `sourceTreeSha256`，同时检查快照的仓库、完整提交号和格式。更改 ZIP 内容、写错提交号或使用打过补丁的源码都会拒绝。校验依据是主仓锁文件，不只相信 ZIP 自己声明的哈希。

更新上游时，核验官方原始 ZIP 的 `archiveSha256`，从未打补丁源码计算 `sourceTreeSha256`，更新锁文件后重新生成快照并发布新版本。已有 Release 附件不变。

## 发布与清理

```powershell
# 确认 master 的 CI 通过后，使用尚未发布的新版本号
$tag = Read-Host '新标签（例如 v0.10.0）'
git tag -a $tag -m $tag
git push origin "refs/tags/$tag"
```

随后在 Actions 的 Release 工作流中填写已存在的版本标签并手动运行。只有发布任务具有 `contents: write`；构建和回归任务仅只读。上传功能使用 GitHub 自带 CLI 的 [Release 创建](https://cli.github.com/manual/gh_release_create)与[附件上传](https://cli.github.com/manual/gh_release_upload)命令。

`python scripts/manage.py clean` 清理 `.work` 内的临时文件和子目录，保留顶层 Markdown 账本。手动指定的 `dist` 或外部备份目录由维护者保管，不会被该清理命令删除。源码 ZIP、成品 ZIP 和 `dist/` 已忽略，提交时仍应检查暂存区。
