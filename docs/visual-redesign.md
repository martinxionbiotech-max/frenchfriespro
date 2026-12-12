# 视觉重设计层（2026-12）

## 做了什么

在**不改动任何正文、图片、链接、HTML 结构**的前提下，为全站 895 个页面加了一层新的
视觉设计：

- `theme/site.css` — 完整设计系统（色板、排版、页头、导航、Hero、按钮、卡片、
  WooCommerce 产品页、表单、页脚、响应式、404）。
- `theme/theme.js` — 仅补齐移动端菜单展开/收起（镜像站缺少原主题 JS，菜单原本点不开）。
- `scripts/inject-theme.mjs` — 构建后向每个页面 `</head>` 注入字体与样式表引用，
  幂等（已注入的页面自动跳过）。
- `scripts/verify-theme.mjs` — 校验注入后正文与原 HTML 逐字节一致。

`src/html/`、`public/` 没有任何修改。原始页面 HTML 仍是从线上站导出的版本。

## 构建

```bash
npm run build      # 生成 dist/（895 页 + 重定向页 + 主题注入）
node scripts/verify-theme.mjs   # 应输出 895/895 与 26/26 内容一致
```

## 回滚

全部改动都在 git 里，有两个还原点：

```bash
# 方式一：回到改版前（推荐，保留历史）
git reset --hard pre-visual-redesign

# 方式二：切到备份分支
git checkout backup/pre-visual-redesign-2026-12-12

# 重新生成未改版的 dist
npm run build
```

改版前的提交：`1ee5db9`（tag `pre-visual-redesign`，branch
`backup/pre-visual-redesign-2026-12-12`）。

若已部署到线上：重新构建旧版本并重新部署即可，内容文件完全相同。

## 设计规格

详见 `docs/design-brief.md`：暖白 `#faf6ee` 底、深林绿 `#0f3d2e` 主色、琥珀
`#e9a13b` 强调；标题 Fraunces（serif），正文 Inter；卡片圆角 18px、细边 + 轻阴影；
响应式断点 1024 / 768 / 480。

## 兼容性说明

- 字体通过 Google Fonts 加载；无法访问时回退 `system-ui`，布局不受影响。
- 10 种语言（含 RTL 阿拉伯语）已验证方向与对齐正确。
- 原站静态镜像的固有限制不变：表单提交、购物车/结账仍需要后端（见 README）。
- 产品页图片原本因缺少 WooCommerce JS 而 `opacity:0` 不可见，视觉层已用 CSS 修复。
