# SPDX-License-Identifier: AGPL-3.0-only
"""程序自更新的**接口层**：只回答「怎么动手」，不做任何判断。

这一层按能力分成七个子模块，每个只做一件事：

| 文件 | 负责什么 |
| --- | --- |
| constants | 更新目录名、缓存有效期、通道表这类**纯数据** |
| upstream | GitHub 查询包装：网页优先，API 补体积/哈希（两条路线版本不一致时不补） |
| download | 走多线下载器（fastnet）把包拉下来 |
| payload | 载荷本体的事实：sha256、PE 头、zip 里把 exe 解出来 |
| files | 更新目录与缓存读写、安装记录、残留清理、复制待替换副本 |
| runtime_env | 这台机器的事实：是否打包运行、exe 在哪、清 PyInstaller 环境、拉起脚本宿主 |
| script | VBS 模板、纯 ASCII 校验、落盘（**模板内容与行尾是硬约束**） |

分层：

    usecases/appupdate/          （要不要更新、装哪一份、按什么顺序）
            down 只依赖
    usecases/appupdate/ports.py  （Protocol）
            up 实现
    adapters/appupdate_ports.py  （薄转发，零判断）
    appupdate/                   （本层：怎么动手）
    selfupdate.py                （门面：只做 re-export + 注入）

本层不 import usecases/、不 import adapters/、也不 import 门面 selfupdate。
"""

__all__ = ["constants", "download", "files", "payload", "runtime_env", "script", "upstream"]
