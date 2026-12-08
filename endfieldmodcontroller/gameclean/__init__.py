# SPDX-License-Identifier: AGPL-3.0-only
"""游戏目录净化的接口层：名单、分类、备份目录名，以及文件与清单原语。

这一层只回答「东西叫什么、放在哪、怎么动」，**不做判断**：

```text
usecases/gameclean/     （什么算原版、先备份还是先移走、什么时候跳过）
        ↓ 只依赖
usecases/gameclean/ports.py  （Protocol）
        ↑ 实现
adapters/gameclean_ports.py  （薄转发：本层的原语 + 别的卡的能力）
game_clean.py                （组合根：注入端口，其余全是转发）
```
"""
