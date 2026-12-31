# ts-android-zh-patch

Tailscale Android 客户端**二进制级中文化补丁**（非官方、社区维护）。

不重编译、不改 smali，直接对官方 APK 的 `resources.arsc` 字符串池做原地替换，
再把 APK 按原样重打包。适用于任意官方小版本，且**不会丢失登录状态**。

- 目标版本：`1.106.7-t6e0a772fa-gcadacfb78`（package `com.tailscale.ipn`）
- 已汉化条目：**421 条**（其中资源池实际替换 400 条）
- 许可证：本仓库脚本与译文为 MIT；被修改的 Tailscale 客户端为 BSD-3-Clause（见 `LICENSE`）

> ⚠️ 非官方项目。与 Tailscale Inc. 无任何关联。
> "Tailscale" 是 Tailscale Inc. 的注册商标，本仓库仅作兼容性说明用途。

## 为什么做这个

官方 Android 客户端没有简体中文。源码级汉化（改 Go/Kotlin 源码重编译）每次官方发版都要跟着改，
而且编译产物和官方签名不一致，装上去必须卸载原版 —— 登录态、节点列表全丢。

本方案走另一条路：

1. 只改 `resources.arsc` 里的 **global string pool**（键值对的“值”侧），不动资源表结构
2. 用**自己写的最小 ZIP 打包器**（`tools/repack.py`）重建 APK，保证 `resources.arsc` 保持 **STORED（不压缩）+ 4 字节对齐**
3. 重签名后直接覆盖安装（原版签名已被 CorePatch 绕过签名校验，或卸载重装）

好处：译文与 APK 结构解耦，官方发新版本时只要重跑一遍脚本即可。

## 目录

```
zh.json            译文表：资源键 -> 中文（421 条）
allstrings.json    资源键 -> 字符串池索引/原值 全量映射（由 dump3.py 生成）
tools/dump3.py     从 resources.arsc 导出 type=15(string) 全量表 -> allstrings.json
tools/rebuild.py   读 base_res.arsc + poolzh.json，重写字符串池 -> new_res.arsc
tools/repack.py    最小 ZIP 打包器：替换 resources.arsc 并重建 APK
tools/axml.py      读 AndroidManifest.xml 取 versionName / package / split
tools/zhdump.py    转储资源池与字符串池的调试工具
```

## 使用

前提：已装好 `python3`，并且有官方的 `base.apk`（可从 `apkmirror` 等抓取，或 `adb shell pm path com.tailscale.ipn`）。

```bash
# 0) 取官方包
unzip -o orig_base.apk resources.arsc -d .
mv resources.arsc base_res.arsc

# 1) 导出键->索引映射（只需做一次，官方发新版时重跑）
python3 tools/dump3.py          # 输出 allstrings.json

# 2) 由 zh.json + allstrings.json 生成 poolzh.json（索引 -> 中文）
python3 - <<'PY'
import json
zh = json.load(open('zh.json'))
alls = json.load(open('allstrings.json'))
pool = {}
for k, v in zh.items():
    for idx, vt, vd, _ in alls.get(k, []):
        if vt == 3:
            pool[str(vd)] = v
json.dump(pool, open('poolzh.json', 'w'), ensure_ascii=False)
PY

# 3) 重写字符串池
python3 tools/rebuild.py        # -> new_res.arsc

# 4) 重打包
python3 tools/repack.py zh_base.apk
```

签名（任选其一）：

```bash
apksigner sign --ks ts.ks --ks-pass pass:**** zh_base.apk
# 或 android 上用 uber-apk-signer
```

**请自备签名密钥**，不要复用仓库作者的密钥（仓库里也不会有）。

## 安装注意（踩过的坑）

- **必须用 `pm install-create` + `pm install-write` 装**，不要直接 `adb install` 分卷 APK：

```bash
pm install-create -r -i com.tailscale.ipn -S $(stat -c%s zh_base.apk) > /tmp/sid
SID=$(grep -o '[0-9]*' /tmp/sid | head -1)
pm install-write -S $(stat -c%s zh_base.apk) $SID base.apk
pm install-commit $SID
```

- 如果签名不一致导致安装失败，需要先**卸载原版**（会丢登录态），或者用 CorePatch（LSPosed）绕过签名校验后再 `pm install -r`
- 重启后 `tun0` 可能没起，需要在 App 里点一次“已连接”（或在系统设置里给 Tailscale 开“始终开启 VPN”）
- **不要在仓库里放 `ts.ks` 或密钥口令**

## 译文约定

- 术语沿用 Tailscale 官方中文习惯：Tailscale 保留不译，exit node = “出口节点”，tailnet = “Tailnet”
- `%s` `%d` `%.1f` 等占位符原样保留，顺序不变
- 含有商标声明（`about_view_footnotes`）的段落按原文保留
- 未翻译条目（21 条）是纯技术字符串（URL、正则、包名），故意保留英文

## 已知问题

- 部分系统级 UI（如通知渠道名、系统设置里的 VPN 名称）来自 AndroidManifest 里的 `label`，本方案不动 AXML，仍为英文
- 每次官方发版需要重跑 dump3 → rebuild → repack；键名若被上游改掉，对应译文会静默失效（不会崩溃）

## 许可

本仓库的脚本与译文：MIT。
Tailscale 客户端及原 `resources.arsc`：BSD-3-Clause，见 `LICENSE`。
