# blog.yukiway.com
新增文章：在 `content/zh/` 或 `content/en/` 新增一個檔案（開頭 `<!-- title / date / description / lang / tag / summary -->` 照現有檔案格式）。
然後執行 `python scripts/build.py`：產生文章獨立頁，並更新 `blog.html`／`blog-en.html` 列表與 `sitemap.xml`。
最後 commit + push。CTA 在 `partials/cta-zh.html`、`partials/cta-en.html`，樣式在 `assets/blog.css`。
整篇 `<article class="full-post">` 直接加進列表頁的舊做法也能用：執行 build.py 會自動收進 `content/`。
