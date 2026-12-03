# LinkStar 知识库品牌定制

基于 Tencent/WeKnora v0.9.1，固定提交 `71c32af9273482e0dad013d0e3bea2f4d719516c`。本目录保存本地定制，原项目源码在主项目同级的 `weknora` 目录，不将整份上游源码及其依赖重复上传。

- `weknora-brand.patch`：累计前端改动，包括品牌、助手工作台、设置与菜单精简、文件抽屉、短账号登录和测试。
- `weknora-added-files.json`：补丁包含的新增文件清单。
- `weknora-index.html`：品牌化的前端入口，保留 Vue/Vite 启动引用。
- `linkstar-brand.png`：用户提供的原始品牌图片。
- `upstream/`：上游许可证与第三方声明。

在固定版本、未定制的源码上恢复，PowerShell 示例：

```powershell
git -C ../weknora/frontend apply --check --ignore-space-change ../../linkstar-main/assets/branding/weknora-brand.patch
git -C ../weknora/frontend apply --ignore-space-change ../../linkstar-main/assets/branding/weknora-brand.patch
Copy-Item assets/branding/weknora-index.html ../weknora/frontend/index.html
Copy-Item assets/branding/linkstar-brand.png ../weknora/frontend/public/linkstar-brand.png
npm --prefix ../weknora/frontend ci
npm --prefix ../weknora/frontend run build
```

重复应用前先用 `git apply --reverse --check` 检查是否已应用。升级上游版本前核对补丁，不能用强制覆盖替代冲突处理。实际 API 字段、存储键、工具 ID、第三方服务和命令名称保持兼容。

服务端、数据库、AES/JWT 密钥与各平台凭据不在补丁中；部署及迁移见主项目的知识库文档。
