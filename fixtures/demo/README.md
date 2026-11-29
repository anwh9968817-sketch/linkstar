# 合成演示资料

所有记录均由 `scripts/generate_fixtures.py` 固定生成，不代表真实产品、达人、账号或广告表现。预期结果见 `expected.json`。

M1 的演示 worker 从入库的同源合成记录读取；CSV/XLSX 字段映射、错误行处理和用户新文件业务分析在 M2-B 实施。当前上传这些文件只会保存原文件，不能声称已完成业务导入。

`creators-invalid.csv` 是故意损坏的 CSV；缺语言、重复、无匹配、零分母、混币种和缺成本的样例用于后续导入验收。
