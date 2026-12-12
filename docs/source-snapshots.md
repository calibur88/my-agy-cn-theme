# 上游源码快照与离线恢复

主仓保存下游补丁、配置、脚本、维护测试和文档。上游源码及其 ZIP 只在临时目录、Actions 构建产物和 Release 附件中保存，不加入 Git 历史。

## 发布附件

手动触发 Release 工作流并指定已有 `v*` 标签后，流程会应用两份源码的补丁、运行回归、校验第三个上游的外观模块、打包并核验离线重建，再上传下列附件。

| 附件 | 内容 |
|---|---|
| `upstream-source-800235239856.zip` | 未打补丁的主题上游源码 |
| `upstream-source-c26332e5aa84.zip` | 未打补丁的本体汉化上游源码 |
| `downstream-patched-<下游短提交>.zip` | 下游脚本、配置、补丁、已定制主题安装器、外观模块与汉化引擎 |
| `release-manifest.json` | 三个上游的锁定信息、目标版本、各 ZIP 大小与 SHA-256 |
| `SHA256SUMS` | 所有 ZIP 与发布清单的 SHA-256 |

源码快照名称使用上游提交前 12 位，内部 `_upstream_snapshot.json` 保存完整提交号和源码树校验值。所有层级的 `.git` 文件与目录都剔除；`.gitignore`、`.gitattributes` 等正常源码文件保留。快照取自原始下载包，不从已经打补丁的目录反向备份。

成品工具包的 `patched/theme` 排除了重复本体翻译、输入预测和上游安装指南。`patched/localization` 只保留汉化引擎、控制中心页面、包信息及许可。编辑器配置、历史验证材料、上游测试和发布脚本不随成品分发。构建本体汉化仍需对应版本的官方原版 `app.asar`。未打补丁源码快照保留上游原始内容，和可用工具包分开保存。

同一份工具包内的 `appearance-source/` 含锁定的三份外观源码。构建前逐文件校验字节数和 SHA-256，再生成主题 CSS 和丝绸引擎。离线缺件、被改动或混用其他版本时直接报错。只保存两份完整源码快照无法重建主题，需要同时保留定制工具包。

同一版本重新运行发布时，已有附件先下载比对，相同则跳过，不同则失败并要求使用新版本；不会覆盖已有时间胶囊。

## 本地生成

```powershell
# 仅备份两个未打补丁的固定提交，默认输出到 .work/release
python scripts/manage.py snapshot

# 生成全部发布附件；可指定输出目录
python scripts/manage.py package-release --output-dir dist

# 校验附件及两个上游的完全离线重建
python scripts/verify_release.py dist
```

`package-release` 在源码副本上应用补丁，源码 ZIP 保持原样。发布清单会记录下游提交及工作树是否包含未提交修改；正式发布使用干净的标签提交。

## 上游失效后的恢复

下载对应 Release 的两份源码 ZIP，并解压同一 Release 的 `downstream-patched` 工具包。需要 Python、Git、Node.js；本地 ZIP 模式不访问上游网络。

下面从解压后的工具包根目录运行，保留其中的 `appearance-source/`。`./example-backups/` 是示例目录，使用时换成实际存放快照和官方原版 `app.asar` 的路径。

```powershell
# 只恢复主题上游；路径支持空格和任意绝对位置
python scripts/manage.py prepare --kind theme --upstream-zip "./example-backups/upstream-source-800235239856.zip"

# 同时恢复两个上游；可重复传入参数，顺序不限
python scripts/manage.py prepare --upstream-zip "./example-backups/upstream-source-800235239856.zip" --upstream-zip "./example-backups/upstream-source-c26332e5aa84.zip"

# 完全离线运行上游回归
python scripts/manage.py check --upstream-zip "./example-backups/upstream-source-800235239856.zip" --upstream-zip "./example-backups/upstream-source-c26332e5aa84.zip"

# 直接离线构建本体汉化；不会安装或重启客户端
python scripts/manage.py build-localization --asar "./example-backups/app.asar" --upstream-zip "./example-backups/upstream-source-c26332e5aa84.zip"

# 安装主题也支持本地快照
python scripts/manage.py install-theme --upstream-zip "./example-backups/upstream-source-800235239856.zip"
```

一旦指定任意 `--upstream-zip`，本次命令所需组件都必须有本地 ZIP；缺少另一份会明确报错，不会悄悄联网补拉。也接受 SHA-256 与锁文件一致的原始 GitHub 下载 ZIP。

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
