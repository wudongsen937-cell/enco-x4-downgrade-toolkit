# OPPO Enco X4 固件降级工具包（133 → 112）

一键式、可复现的 Enco X4 固件降级方案。已实测：V133 → V128 → V112 全链路成功，最终耳机版本回读为 `112/112`。

---

## 1. 这套工具解决什么

官方欢律只会推送更高或同版本固件，且 Enco X4 Bootloader 存在防回滚：从高版本直刷低版本会被耳机拒绝（日志表现 `start confirm failure code=1` 或 `onUpgradeFinish: 5`）。

工具包通过两步解决：

1. 补丁版欢律把固件接口指向本地代理，统一对外报告“新版本 999.999.100”；
2. 代理返回特制固件包：把 OPKG 容器内 `0x65`（即文件偏移 101–103）的 `SW_VER` 从 `112` 伪装为 `126`，使耳机端防回滚校验通过，实际写入的仍是原始 V112 固件载荷。

从当前已是 V112 的耳机再次刷机时，可直接使用包内原始未修改固件 `firmware/x4_112_original.bin`。

---

## 2. 适用范围与已验证条件

| 项目 | 内容 |
|---|---|
| 耳机型号 | OPPO Enco X4（Product ID `06EC10`） |
| 已验证起点 | V133.133.100、V128、V126 |
| 目标版本 | V112 |
| 验证结果 | `MSG_RECEIVE_REMOTE_VERSION left version = 112, right version =112` |
| 手机系统 | Android，需开启 USB 调试并安装 adb |
| 电脑系统 | Windows / macOS / Linux；一键脚本仅 Windows 提供 |
| 网络 | 手机与电脑在同一 Wi-Fi/局域网 |

---

## 3. 文件清单

```
x4_downgrade_release/
├─ README.md                        本说明
├─ heymelody_downgrade.apk          补丁版欢律（会读取 x4_host.txt 获取电脑 IP）
├─ whitelist.json                   明文白名单（含 Enco X4）
├─ x4_downgrade_proxy.py            本地代理（自动识别电脑 IP）
├─ firmware/
│  ├─ x4_112.bin                    V112 伪装包（SW_VER 改为 126，用于高版本降级）
│  ├─ x4_112_original.bin           V112 原始未修改固件（用于 V112 同版本复刷）
│  ├─ x4_112_spoof126.bin           与 x4_112.bin 相同的伪装包备份
│  ├─ x4_126.bin                    V126 官方固件（可选，中转/回退用）
│  └─ x4_128.bin                    V128 官方固件（可选，中转/回退用）
├─ tools/                           Windows adb 及驱动库
│  ├─ adb.exe
│  ├─ AdbWinApi.dll
│  └─ AdbWinUsbApi.dll
└─ scripts/
   ├─ setup.bat                     一键准备：写 IP、装 App、推白名单、设代理、启动代理
   ├─ restore.bat                   一键恢复：清除手机代理并提示关闭代理窗口
   └─ check_version.bat             查看耳机当前固件版本
```

---

## 4. 小白一键操作（Windows，推荐）

### 4.1 准备

1. 下载并解压整个 `x4_downgrade_release` 文件夹到任意目录（路径不要有中文更稳）。
2. 电脑安装 Python 3.9 或以上，安装时勾选 **Add Python to PATH**。
3. 手机开启「开发者选项 → USB 调试」，用数据线连接电脑。
4. 手机上允许 USB 调试授权。
5. 手机与电脑连接同一个 Wi-Fi。
6. 耳机放入充电盒并保持开盖，双耳都在盒内，电量 30% 以上。

### 4.2 一键部署

双击运行：

```
scripts\setup.bat
```

脚本会自动完成：

- 检测 adb 设备；
- 自动获取电脑局域网 IP，写入手机 `/data/local/tmp/x4_host.txt`；
- 安装补丁版欢律；
- 推送 `whitelist.json` 到手机；
- 设置手机 Wi-Fi 代理为 `电脑IP:8090`；
- 启动代理窗口（标题 `X4 Proxy`，请保持该窗口打开）。

看到提示「准备完成」后继续下一步。

### 4.3 在手机里点击升级

1. 打开欢律，等待自动弹出「发现新版本 999.999.100」。
2. 点击「更新」。
3. 弹出「开始升级前请将耳机放入耳机盒，并保持开盖状态」时点击「确定」。
4. 保持耳机电量充足、双耳在盒开盖、蓝牙不中断，等待约 3 分钟。
5. 出现「升级成功，耳机将断连重启」后，等待耳机重新连接。

### 4.4 验证版本

双击运行：

```
scripts\check_version.bat
```

看到如下日志即为成功：

```
MSG_RECEIVE_REMOTE_VERSION left version = 112, right version =112
```

### 4.5 收尾

双击运行：

```
scripts\restore.bat
```

然后关闭标题为 `X4 Proxy` 的黑色代理窗口。手机代理已恢复为 `:0`。

---

## 5. 手动操作步骤（不使用一键脚本时）

### 5.1 查看电脑 IP

Windows 命令行执行：

```bat
ipconfig
```

找到当前联网网卡的 `IPv4 地址`，例如 `192.168.1.23`。

### 5.2 写入电脑 IP 到手机

把 IP 保存为纯文本文件并推送到手机：

```bat
echo 192.168.1.23> x4_host.txt
tools\adb.exe push x4_host.txt /data/local/tmp/x4_host.txt
```

注意把示例 IP 换成你自己的电脑 IP。

### 5.3 安装补丁版欢律与白名单

```bat
tools\adb.exe uninstall com.heytap.headset
tools\adb.exe install heymelody_downgrade.apk
tools\adb.exe push whitelist.json /data/local/tmp/whitelist.json
tools\adb.exe shell chmod 644 /data/local/tmp/whitelist.json
```

### 5.4 启动代理

在工具包根目录执行：

```bat
python x4_downgrade_proxy.py 112
```

代理窗口会打印本机 IP 和固件 SHA256，保持窗口打开。

### 5.5 设置手机代理

```bat
tools\adb.exe shell settings put global http_proxy 192.168.1.23:8090
```

同样把示例 IP 换成你的电脑 IP。

### 5.6 升级与验证

同第 4.3、4.4 节。

### 5.7 恢复代理

```bat
tools\adb.exe shell settings put global http_proxy :0
```

---

## 6. 版本选择说明

| 当前耳机版本 | 推荐固件文件 | 启动代理命令 | 说明 |
|---|---|---|---|
| V133 / V128 / V126 | `firmware/x4_112.bin`（伪装包） | `python x4_downgrade_proxy.py 112` | 绕过防回滚，刷入 V112 |
| V112 | `firmware/x4_112_original.bin` | 把原文件复制为 `firmware/x4_112.bin` 后启动代理 | 同版本复刷原始固件，已验证成功 |
| 任意 → V126 | `firmware/x4_126.bin` | `python x4_downgrade_proxy.py 126` | 中转版本，V126 在实测中可正常刷入 |

切换固件时，把对应文件复制/改名为 `firmware\x4_<版本号>.bin` 即可，代理按版本号自动读取。

---

## 7. 常见问题排查

### 7.1 欢律不弹出升级提示

- 确认手机代理已设置为 `电脑IP:8090`；
- 确认代理窗口正在运行，且没有显示报错；
- 确认 `/data/local/tmp/x4_host.txt` 内容是正确的电脑 IP；
- 确认电脑防火墙放行 8090 端口。

可用浏览器访问：

```
http://电脑IP:8090/
```

正常应返回 JSON，包含 `"status": "ok"`。

### 7.2 提示「请求失败」

检查代理窗口是否收到 `POST /v1/earphone/firmwareInfo`；如果没有，说明欢律没有走代理，重点检查第 7.1 节。

### 7.3 提示「更新失败，请保持两只耳机同时连接」

- 双耳必须都在充电盒内，盒子保持开盖；
- 电量建议 50% 以上；
- 不要取出耳机、不要通话或播放音乐；
- 若从高版本刷 V112 原始固件出现此提示，说明触发了防回滚，请改用伪装包 `x4_112.bin`。

### 7.4 升级进度很慢

实测约 3 分钟，进度条约每秒 0.7%。期间保持连接即可，不要重复点击。

### 7.5 升级后版本没有变化

等待耳机重启并重新连接，再运行 `check_version.bat`。如果仍是旧版本，检查代理窗口日志中是否出现 `onUpgradeFinish: 0`；出现 1 或 5 表示耳机端拒绝，按 7.3 处理。

---

## 8. 文件校验值

| 文件 | SHA256 |
|---|---|
| `firmware/x4_112.bin`（伪装 126） | `6a9abef296db40f4576e4b11d30e30f94426b26c91b4957b424234b917553cd7` |
| `firmware/x4_112_original.bin` | `ffa7443f9c8a349a952176ad231fff73850d4e6be5a65ec2b97e9bbe13798729` |
| `firmware/x4_126.bin` | `aad8318013471c0787f1651597124227e6fe4befa03cd32fbbbb88115b8658a1` |
| `firmware/x4_128.bin` | `75dcb5bd6dcb8b689486ebedb4e2853c6b10bc970130e30f5e213a16a5721952` |

> 校验工具：Windows 可用 `certutil -hashfile 文件名 SHA256`。

---

## 9. 原理简述

- 补丁版欢律：接口基址改为读取 `/data/local/tmp/x4_host.txt`，默认端口 8090；同时跳过 App 侧固件版本校验、白名单解密和若干签名校验，保证重签名后仍可正常扫描设备。
- 代理：`/v1/earphone/firmwareInfo` 返回伪造版本 `999.999.100`，实际 `url` 指向本地固件；`/v1/earphone/new/latestWhiteList` 返回本地白名单；其余请求透明转发。
- 固件伪装：OPKG 文件偏移 101–103 的 3 字节编码为 `SW_VER`，V112 是 `01 01 02`，V126 是 `01 02 06`。改为 `01 02 06` 可通过耳机防回滚校验，载荷保持 V112 不变。

---

## 10. 恢复官方环境

1. 运行 `scripts\restore.bat`；
2. 删除补丁版欢律，从应用商店重新安装官方欢律；
3. 如需恢复高版本固件，可使用官方欢律的在线升级，或把对应版本固件放入 `firmware/` 后按本工具流程刷入。

---

## 11. 许可与说明

本工具包用于个人设备固件研究与降级验证。发布者不对第三方修改后的固件承担任何责任。请自行备份数据并确认设备型号与版本。
