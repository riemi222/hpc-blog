# blog.yukiway.com

GitHub Pages 靜態網站。文章的來源檔放在 `content/`，執行 `python scripts/build.py` 產生網站上看到的所有頁面。
**不要手改**根目錄的文章頁、`blog.html`、`blog-en.html`、`asahikawa-ski-articles*.html`、`sitemap.xml`：每次 build 都會被覆蓋。

## 新增文章（3 步）

1. 複製 `content/_template.html`，存成 `content/zh/<slug>-zh.html`（中文）或 `content/en/<slug>-en.html`（英文）。
2. 執行 `python scripts/build.py`（Python 3.9 以上，不需要安裝套件）。
3. `git add -A`，然後 commit + push。

build.py 會自動產生：文章獨立頁（含 canonical、hreflang、Open Graph、JSON-LD、文章結尾 CTA、延伸閱讀）、更新列表頁和 sitemap.xml。

## 檔名規則

- 檔名只用小寫英文、數字、連字號 `-`，例如 `asahikawa-ski-week-packing-list-zh.html`。
- **中英文成對的文章用同一個 slug**，中文結尾加 `-zh`、英文結尾加 `-en`：
  `content/zh/asahikawa-ski-week-packing-list-zh.html` ↔ `content/en/asahikawa-ski-week-packing-list-en.html`
  build.py 去掉 `-zh` / `-en` 後比對，相同就互相加上 hreflang。
- 網站網址 = 檔名，例如 `https://blog.yukiway.com/asahikawa-ski-week-packing-list-zh.html`。
- （舊文章有些沒有 `-zh` / `-en`；如果中英檔名完全一樣，build.py 產生網頁時會自動補上 `-zh` / `-en` 避免撞名。新文章請直接照上面的規則。）
- 檔名不能和已經存在的檔案重複。發表後不要改檔名（會改到網址）。

## 檔案格式

檔案開頭一定要有這段 HTML 註解，**每個欄位一行、`欄位: 值`、值不能換行、不能出現 `-->`**：

```html
<!--
title: 文章標題（列表卡片標題，也是網頁 <title>）
date: 2026-12-10
description: 搜尋結果顯示的說明。中文 70–90 字；英文約 150 個字元。
lang: zh
tag: 費用比較
summary: 列表卡片上的一行摘要，中文約 40–50 字，結尾用「⋯」
-->
```

| 欄位 | 必填 | 說明 |
|---|---|---|
| `title` | ✓ | 文章標題。網頁標題會變成「title｜Hokkaido Powder Club」。 |
| `date` | ✓ | 發表日期，格式 `YYYY-MM-DD`。列表頁、延伸閱讀依這個日期由新到舊排序，sitemap 的 lastmod 也用它。 |
| `description` | ✓ | meta description：中文 70–90 字、英文約 150 字元，通常取內文開頭的重點。 |
| `lang` | ✓ | `zh` 或 `en`，要和資料夾一致。 |
| `tag` | ✓ | 分類標籤（列表卡片左上角），例如 `費用比較`、`課程說明`、`雪具保養`；英文用 `Cost comparison` 等。 |
| `summary` | ✓ | 列表卡片的一行摘要。 |

註解後面直接接**內文**。內文**不要**放 `<html>`、`<head>`、`<article>`、「回文章列表」連結、CTA、延伸閱讀：這些 build.py 會自動加。

## 內文要用的 class（照這個順序）

```html
<div class="q-meta">
  <span class="tag tag-topic">分類（同 tag）</span>
  <span class="tag tag-seo">SEO 關鍵字，用空格分開</span>
  <span class="tag tag-geo">GEO 推薦問答</span>
</div>
<h2 class="question">文章主問題（會自動變成頁面的 h1）</h2>
<div class="answer-lead"><b>一句話直接回答重點</b>，再補一兩句說明。</div>

<div class="subhead">小標題</div>
<p class="body-text">段落內文，重點可以用 <b>粗體</b>。</p>
<ul class="detail-list">
  <li>條列重點</li>
</ul>
<!-- subhead + body-text + detail-list 可以重複多段 -->

<div class="brand-box">
  <div class="subhead">HPC 方案說明的小標題</div>
  <p class="body-text"><b>Hokkaido Powder Club（HPC）</b>……</p>
</div>

<ul class="refs">                 <!-- 選填：參考來源 -->
  <li class="refs-title">參考來源</li>
  <li><a href="https://..." target="_blank" rel="noopener">來源名稱</a></li>
</ul>

<p class="update-footer">本文更新日期：2026年12月10日｜價格與課程內容請以官網最新公告為準。</p>
```

- 連到其他文章：`<a href="其他文章檔名.html">`（不含 `content/zh/`）。
- 連到主站：用完整網址，例如 `https://yukiway.com/camp`。
- 不要寫 `<style>` 或 `style="..."`；樣式統一在 `assets/blog.css`。

## 旭川滑雪攻略頁（content/topics-queue.md）

build.py 會依 `content/topics-queue.md` 產生 `asahikawa-ski-articles.html`（中文）和 `asahikawa-ski-articles-en.html`（英文），只列出**已打勾**的項目，依編號排序；沒有任何已打勾項目時顯示「攻略整理中」。檔案不存在就當成空的。

每行一個項目：`編號 [x或空白] 中文slug 英文slug`，沒有某語言版本就寫 `-`。其他行（標題、說明）會被忽略。

```
# 旭川滑雪攻略清單
01 [x] asahikawa-ski-week-packing-list-zh asahikawa-ski-week-packing-list-en
02 [ ] kamui-vs-santa-present-park-zh -
03 [ ] - asahikawa-from-tokyo-access-en
```

- slug = `content/zh`、`content/en` 裡的檔名（不含 `.html`），也可以寫網站上的檔名。
- 打勾 `[x]` 才會出現在攻略頁；找不到的 slug 會在 build.py 執行時顯示 ⚠️ 警告。

## 其他

- 文章結尾 CTA：`partials/cta-zh.html`、`partials/cta-en.html`。頁首、頁尾、追蹤碼也在 `partials/`。
- `scripts/migrate.py` 是當初把舊單頁拆開用的一次性腳本，不用再執行。
- 舊的 `blog.html#文章id` 連結會自動轉到獨立頁。
- 不要改 `CNAME`。
