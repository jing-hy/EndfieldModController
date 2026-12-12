# SPDX-License-Identifier: AGPL-3.0-only
"""程序自更新的用例层：**要不要更新、装哪一份、按什么顺序**，只经端口与外部打交道。

不 import appupdate/（除纯数据的 appupdate.constants）、不 import adapters/，
也不碰 os / subprocess / winreg / urllib —— 由
tests/architecture/test_arch_layering.py 与 test_appupdate_module_layout.py 钉住。

| 文件 | 负责什么（纯判断 / 唯一顺序） |
| --- | --- |
| channel | 通道合法化、按通道选路线 |
| check | 缓存命中与有效期、按通道隔离、写缓存 |
| peek | 只读窥视（**绝不联网**，首屏用） |
| choose | 载荷挑选（版本形态过滤 + 主程序优先 + 版本比较） |
| pending | 待安装判据（是不是 latest 那一份 / 已是最新 / 装过没生效） |
| download | 下载 + 独立复核（大小 / sha256 / PE 头） |
| apply | **唯一顺序**：打包检查 -> 选载荷 -> 过期校验 -> 解包 -> 写副本 -> 写脚本 -> 起脚本 -> 记安装记录 |
| cleanup | 启动清理（上次替换的残留 + 与 latest 对不上的旧包） |
"""
