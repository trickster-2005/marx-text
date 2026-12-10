# marx-parallel：馬克思主義文庫 中英段落對照閱讀站

個人閱讀用的靜態網站：把 marxists.org 上同一篇著作的中文版與英文版，按段落左右對照顯示。
與使用者對話請用**繁體中文**。

## 最高原則：資料正確性（不可妥協）

1. **不虛構、不增減、不改寫任何原文文字。** 所有正文都必須由程式從 `raw/` 裡的原始 HTML 抽出，不可由模型「轉抄」或「憑記憶補上」。
2. 只允許的變動：去掉 HTML 標籤與導覽列；依瀏覽器規則合併空白（CJK 字元之間的換行直接去掉）；去掉段首全形縮排。字元本身一個都不能動。
3. 每篇都必須通過 `verify`：每個抽出的段落要能在原始頁面的純文字中**逐字、按順序**找到；沒被收錄的原文要全部列出，人工確認只剩導覽、目錄、致謝之類。
4. **對齊要人工把關。** 自動對齊後用 `review.py` 逐組讀過中英文；有錯就在 `work.json` 的 `anchors` 加人工錨點（並在 `anchor_notes` 說明原因），不要調整演算法去「湊」結果。
5. **簡轉繁只換字形、不改用詞**：OpenCC `s2tw`（不可用 `s2twp`）。`tradify.py` 會檢查每段轉換前後長度相同。
6. **來源缺漏要明說**，例如文庫某頁少了註腳，就在網頁上標示，不要從別處補（除非使用者提供來源並同意）。
7. **找不到可靠來源就停下來問。** 例如日文版：文庫日文區沒有的，不用其他未經確認的文字湊數。
8. `raw/` 是快照：`fetch.py` 預設不重抓已存在的檔案，`SHA256SUMS` 記錄雜湊。要更新原文時用 `--refresh`，並重新跑完整驗證與對齊檢查。

## 目錄結構

```
works/<slug>/work.json   每篇的設定：來源網址、章節對應、人工錨點、已知差異（唯一的真實來源）
raw/<slug>/              原始 HTML 快照 + SHA256SUMS
pipeline/
  ctx.py                 共用路徑／設定（每支腳本都以 <slug> 為第一個參數）
  fetch.py               下載 raw
  extract.py             通用：HTML → 段落（保留粗體、斜體、註號、編者註）；
                         另有共用的 zh_page()（中文文庫頁）與 en_page()（MIA 英文頁）
  adapters/<adapter>_build.py   每篇的頁面結構不同，抽取分節寫在 adapter；寫出 provenance 供驗證
  adapters/<adapter>_verify.py  （可省略）該篇專用的逐字驗證；沒有時 run.py 用通用的 verify.py
  adapters/paged_build.py       通用 adapter：每節＝一或多個中文頁＋零或多個英文頁（社會主義從空想到科學）
  adapters/capital_v2_build.py  資本論第二卷、第三卷：中文正文「[n]」做成註號、公式圖片、照瀏覽器規則清理標記與實體
  adapters/capital_v1_build.py  資本論第一卷：front（題獻、序和跋，中文一頁切成多節）＋build_chapters（中英章號對應見 chapter_map）
  verify.py              通用逐字驗證：依 sections.json 的 provenance，逐檔按順序比對並列出未收錄文字
  align.py               段落對齊（長度比例 + 年份錨點的動態規劃；人工錨點之間分段對齊；meta 段兩側都不配對）
  tradify.py             產生繁體版本並檢查（長度改變即失敗）
  bundle.py              輸出 site/<slug>/manifest.json、site/<slug>/s/<節>.json、site/works.json
                         （只允許 b/i/br/span.ed/sup.fn/sup.gl/table/tr/td 與公式圖片 img.f）；每節附原始網頁網址（src）；
                         work.json 的 assets（圖片快照）複製到 site/<slug>/img/
  review.py              列出每組對照的頭尾，供人工核對（--odd 只看非一對一與長度異常的組）
  ends.py                列出每組中英最後一段的結句（找錯開的組最快）
  suspect.py             只列值得讀的組：非一對一、單側、數字完全不重疊的一對一組
  make_legal.py          產生 site/legal.html（著作權與授權說明，中簡／中繁／英）；各篇授權照來源頁面所注，新增作品時要更新 WORKS 再執行
  show.py                印出指定段落全文：show.py <slug> <節> zh 3-5 en 4,7
  set_anchors.py         用「中:英」對應式寫入一節的人工錨點：set_anchors.py <slug> <節> "3:3 4,5:4 6-12:5" "理由"
                         （先讀過兩邊全文才用；理由寫進 anchor_notes）
  run.py                 一鍵跑完整流程
build/<slug>/            中間產物（可重建，不進版控）
site/                    部署用的靜態檔：
  index.html             書架首頁（讀 works.json）
  read.html              共用閱讀頁：read.html?w=<slug>#<節>[-<列號>]
  works.json             已發布作品清單（bundle 產生）
  <slug>/manifest.json   作品資訊、來源、目錄、統計
  <slug>/s/<節>.json     一節一檔，讀到才載入（含該節引用的註釋）
reports/                 每篇的對齊與驗證紀錄
```

## 常用指令

```bash
pip install -r requirements.txt
python pipeline/run.py communist-manifesto            # 用 raw 快照重建
python pipeline/run.py <slug> --fetch                 # 先下載缺少的 raw
python pipeline/review.py <slug> [section-key ...]    # 逐組核對對齊（加 --odd 只看可疑的組）
python -m http.server -d site 8000                    # 本機預覽 http://localhost:8000/
```

## 新增一篇的步驟

1. 在 `works/<slug>/work.json` 寫來源網址與章節對應（參考 `capital-v1`、`eighteenth-brumaire` 的草稿與 `recon_notes`）。
2. `python pipeline/fetch.py <slug>`。
3. 先看 raw HTML 的實際結構（編碼、用 `<p>` 還是 `<br><br>` 分段、註腳標記、章節錨點），再寫 `adapters/<adapter>_build.py` 和 `_verify.py`；能共用的就搬進 `extract.py`。
4. `python pipeline/run.py <slug>`，驗證必須 `VERIFY OK`。
5. 用 `review.py` 逐組讀過所有對照，特別看非一對一的組與長度比例異常的組；需要時加 `anchors`。
   常見錯誤：一方把引文或「…如下：」另起一段，自動對齊把它接到下一段；超過 1:3 的組自動對齊做不出來；
   一邊是表格、一邊是逐行文字時一定錯開；年份／數字寫法不同（207億美元 vs $20,700,000,000）時同一段可能被拆開。
   段落種類：h、p、sig、meta（出處說明，不配對）、note（隨文腳註，不配對）、tbl（表格）。
6. 在 `reports/<slug>.md` 記錄：段落數、非一對一組數、人工錨點與原因、資料缺漏、未收錄文字清單。
   網站上要讓讀者看到的說明寫在 `work.json`：`notices`（來源缺漏，頁首⚠提示＋目錄標記）、`remarks`（中性說明）。
7. 把 `work.json` 的 `status` 改成 `published`，網站首頁才會列出。
8. 查來源頁面有無授權說明（Copyleft／Public Domain／Copyright），寫進 `pipeline/make_legal.py` 的 `WORKS` 後執行；有第三方著作權的文字要特別標出。

## 已完成

- **共產黨宣言**（`communist-manifesto`）：12 節、291 組對照、32 組非一對一、3 節有人工錨點；驗證全數通過。
  細節見 `reports/communist-manifesto.md`、`works/communist-manifesto/work.json`。
- **路易·波拿巴的霧月十八日**（`eighteenth-brumaire`）：9 節、241 組對照、14 組非一對一、3 節有人工錨點；驗證全數通過（20 個原始檔）。
  細節見 `reports/eighteenth-brumaire.md`。
- **雇傭勞動與資本**（`wage-labour-capital`）：6 節、174 組、5 節有人工錨點；中文頁缺大部分註釋（已標示）。`reports/wage-labour-capital.md`。
- **工資、價格和利潤**（`value-price-profit`）：15 節、151 組；英文是馬克思原文、中文是譯文（頁面未注明譯本）；英文的導言、Aveling 序言、報告提綱無中文，未收。`reports/value-price-profit.md`。
- **家庭、私有制和國家的起源**（`origin-of-the-family`）：11 節、397 組；中英都是 1891 年第四版；中文頁有不帶括號的《全集》尾註編號但無註文（已標示）。`reports/origin-of-the-family.md`。
- **社會主義從空想到科學的發展**（`socialism-utopian-scientific`）：7 節、178 組；正文三章大多人工對齊；英文缺 1891 年序言。`reports/socialism-utopian-scientific.md`。
- **社會改良還是革命？**（`reform-or-revolution`，盧森堡）：12 節、293 組；中英都以 1908 年第二版為準，中文〔〕內的第一版文字英文沒有；附錄英文只有節錄。`reports/reform-or-revolution.md`。
- **帝國主義是資本主義的最高階段**（`imperialism`）：12 節、356 組；統計表中文為逐行文字、英文為表格，全部人工對齊；中文頁無任何註釋（已標示）。`reports/imperialism.md`。
- **關於費爾巴哈的提綱**（`theses-on-feuerbach`）：2 節（馬克思 1845 年稿本／恩格斯 1888 年稿本，中英各用同一版）、64 組。版本判斷依據見 `reports/theses-on-feuerbach.md`。
- **論民族自決權**（`self-determination`，列寧）：10 節、297 組，分段幾乎一一對應；中文據《列寧選集》第 2 卷、英文據《列寧全集》英文版第 20 卷；列寧原註中文在正文方括號內（已說明）。`reports/self-determination.md`。
- **共產主義原理**（`principles-of-communism`）：1 節、102 組，全部人工對齊（題號＋答案結句）；第 9、22、23 問中英本來不同（英文印 1847 年六月草案的答案），已說明。`reports/principles-of-communism.md`。
- **資本論 第一卷**（`capital-v1`）：全書收齊（分篇加入）：題獻、序和跋 8 節＋正文二十五章（中文第四章＝英文第 4–6 章，第二十四章＝英文第 26–32 章）、1969 組；中文第十至十六、二十一至二十五章網頁沒有註釋，第二十三章缺多個統計表（已標示）；中文 [n] 馬克思原註與【n】編者註分組顯示；英文是 1887 年英譯本。`reports/capital-v1.md`。
- **資本論 第二卷**（`capital-v2`）：兩篇序言＋二十一章、1910 組；中文《全集》第 24 卷、英文 Lasker 譯本（都依 1893 年第二版）；公式圖片照樣顯示（`assets`）；中文正文的「[n]」做成可點開的編者註註號。`reports/capital-v2.md`。
- **資本論 第三卷**（`capital-v3`，目前有第二、三篇）：第八至十五章、354 組，逐組核對；中文《全集》第 25 卷、英文 1959 年蘇聯版，都依恩格斯 1894 年版；沿用 `capital_v2_build.py`。`reports/capital-v3.md`。
- **1844年經濟學哲學手稿**（`manuscripts-1844`）：11 節、572 組，逐組核對；中文《全集》中文第二版第三卷、英文 Milligan 譯本（Progress 1959）；英文序言的圓括號段落與另兩篇短文中文沒有（已說明）。`reports/manuscripts-1844.md`。
- **前端**：書架首頁 `site/index.html`＋共用閱讀頁 `site/read.html`（一節一檔延遲載入、可拖拉中線、字級、
  記住閱讀位置、上一章／下一章、來源缺漏提示、日文切換預留）。2026-11-26 改為素雅配色（紙白／墨黑＋石板藍）、
  加淺色／深色切換（預設跟隨系統，選擇存在 localStorage `mp-prefs.theme`）、每節「中文原文／英文原文 ↗」按鈕。
  舊網址 `site/communist-manifesto/` 會轉到新閱讀頁。
  JSON（works.json、manifest、各節）一律用 `fetch(..., {cache:"no-cache"})` 讀取，網站更新後不會讀到瀏覽器快取的舊檔（2026-11-27）。

## 下一步

### 《政治經濟學批判》— 先不做（使用者 2026-11-26 選擇）
中文文庫只有 1859 年〈序言〉（`chinese/marx/06.htm`）和 1857 年〈導言〉（`marxist.org-chinese-marx-1860.htm`），沒有正文（第一章商品、第二章貨幣、附註 A–C）；英文 MIA 有全書。依規則不從別處補。使用者若之後提供可靠的中文全文來源再議。

### 日文
閱讀頁已預留（manifest 的 `langs` 含 `ja` 時才出現切換鈕，右欄換成日文；資料格式為各節 `ja` 段落與 `rowsJa` 對照）。沒有可靠來源前不放資料。

## 部署（個人 server）

整個 `site/` 是純靜態檔，不需要後端。例如：

```bash
rsync -av --delete site/ user@server:/var/www/marx-parallel/   # 首頁是 index.html，閱讀頁 read.html?w=<slug>
```

nginx：
```nginx
server {
    server_name marx.example.com;
    root /var/www/marx-parallel;
    index index.html;
    location ~* \.json$ { add_header Cache-Control "no-cache"; }
    gzip on; gzip_types application/json text/css application/javascript;
}
```

## 授權備註

英文文本為 MIA，CC BY-SA。中文譯文（中共中央編譯局等）可能仍受著作權保護；此站定位為個人閱讀，若要公開請先確認。
