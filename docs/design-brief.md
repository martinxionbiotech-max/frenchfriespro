# 视觉重设计简报 — frenchfriespro.com 静态镜像

## 目标
在**不改动任何正文文案、图片、链接、页面结构**的前提下，用一层全新的设计系统覆盖原
GeneratePress/WordPress 默认外观，做成"中国冷冻薯条工厂的现代 B2B 官网"质感。

## 约束（硬性）
- 只允许新增/修改 `theme/` 下的 CSS（`theme/site.css`）。
- 不修改 `src/html/*.html` 里的任何文字、图片、href、结构标签。
- 不隐藏任何内容（禁止为了美观 `display:none` 正文/产品/导航条目）。
- 不新增链接或按钮；只美化已存在的元素。
- 兼容 10 种语言页面（拉丁/西里尔/阿拉伯/中日韩），字体栈必须带系统回退。
- 移动端优先保证可读与可点，导航沿用原有折叠逻辑（不要用 CSS 破坏移动菜单）。

## 设计方向
- 关键词：工业化、洁净、可信、食品级；暖白纸感 + 深林绿 + 琥珀色点缀。
- 参考气质：现代食品制造企业官网（干净留白、细线、圆角卡片、克制阴影）。

## 设计令牌
```css
--ink:#0e1f17; --forest:#0f3d2e; --forest-2:#14523c;
--amber:#e9a13b; --amber-dark:#c97f1b;
--cream:#faf6ee; --paper:#ffffff; --mist:#ede7da;
--muted:#5a6b61; --line:#e3dccd;
--radius:18px; --shadow:0 10px 30px rgba(15,61,46,.08);
--wrap:1200px;
```

## 排版
- 标题（h1–h3）：`Fraunces`（已由注入层加载），serif，字重 600，字距 -0.01em，
  非拉丁语言回退 system-ui 时保持字重与行高。
- 正文/导航/按钮：`Inter`，正文 17px/1.75，颜色 `--ink`（浅底）。
- h1 clamp(2.4rem, 4.4vw, 4rem)；h2 clamp(1.9rem, 3vw, 2.6rem)；h3 1.35rem。
- 段落宽度：文章正文 max-width 78ch。

## 组件规格
1. **Header**：吸顶，奶油底 + 轻微毛玻璃（backdrop-filter: blur(10px)），底部 1px 细线；
   容器高度 76px；logo 高度 42px；主菜单链接 12.5px/600/大写/字距 .12em，hover 下方
   2px 琥珀线；当前菜单项同款下划线。
2. **Hero（首页 .wp-block-cover）**：容器内左右留白，圆角 24px，最小高度 560px，
   图片上加从左到右的深绿渐变遮罩（rgba(10,32,24,.78) → rgba(10,32,24,.25)），
   H1 白色，最大宽度 18ch，行高 1.05；段落奶白 90% 不透明，最大 46ch。
3. **按钮**（`.wp-block-button__link`、`button`、`input[type=submit]`、`.button`、
   产品页 `button.single_add_to_cart_button`）：药丸形，琥珀底 + 深墨字，600 字重，
   padding 14px 28px；hover 变 `--amber-dark`、上移 1px；focus-visible 3px 琥珀环。
   次要按钮（outline 变体）白底 + 1px ink 边。
4. **卡片**：`.wp-block-group.has-background`、WooCommerce `.products li.product`、
   文章列表卡片统一白底、radius 18px、1px `--line` 边、`--shadow`；hover 上移 4px、
   阴影加深；卡片内图片顶部圆角，`object-fit:cover`。
5. **区块节奏**：首页各 `.wp-block-group`/`section` 上下内边距 5.5rem；相邻同色区块之间
   保持 1px 分隔线或交替底色（cream/white），不要出现大片死白。
6. **标题装饰**：h2 居中时下方 3px 宽 56px 琥珀短线（用 ::after，不新增元素），
   左对齐标题不加线。
7. **正文元素**：blockquote 左侧 3px 琥珀线、斜体、奶白底；table 全宽、1px 细线、
   表头深绿底白字、隔行 `--cream`；img 圆角 16px；hr 1px `--line`。
8. **表单**：输入框 1px `--line`、radius 12px、padding 14px 16px；focus 时琥珀外环；
   标签 13px/600/大写。
9. **Footer**：深绿底（`--forest`），文字奶白 80%，链接 hover 琥珀；栏目间距 2rem；
   底栏 1px 半透明分隔线。
10. **产品页**：价格琥珀色 600；SKU/分类小号灰；产品图区域白底圆角；相关产品卡片同卡片规格。

## 响应式
- ≤1024px：容器左右 24px；h1 clamp 缩小；hero 最小高度 460px。
- ≤768px：header 高度 64px；按钮全宽可选（仅表单提交）；卡片间距 16px；
  正文 16px/1.7；hero 文案覆盖遮罩加深到 .85 保证对比度。
- ≤480px：h1 2rem；区块内边距 3rem。

## 实现提示
- 所有规则放在 `theme/site.css`；需要压过原主题时用 `!important`，但只用在颜色/间距/
  圆角/阴影这类装饰属性上，不要用 `position` 或 `display` 去改布局结构。
- 用 CSS 变量集中管理色板与间距。
- 不要引用外部图片；字体已通过 head 注入，CSS 里只写 font-family 回退栈。
- 代码要分节注释，便于后续维护。

## 验收
- 打开首页、一个产品页、一篇博客、联系页、阿拉伯语页，视觉统一且正文/图片/链接与改版前
  完全一致。
- 375px / 768px / 1440px 三档无横向滚动、无遮挡。
