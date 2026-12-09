# 資本論 第三卷（第三篇）：抽取、對齊與驗證紀錄

- 抓取日期：2026-12-09（`raw/capital-v3/`，`SHA256SUMS`）
- 中文：《馬克思恩格斯全集》第二十五卷，https://www.marxists.org/chinese/marx-engels/25/014.htm、015.htm、016.htm（目錄頁 `chinese/marx/capital/marxist.org-chinese-marx-capital-vol3-01.htm`）
- 英文：https://www.marxists.org/archive/marx/works/1894-c3/ch13.htm–ch15.htm（"Source: Institute of Marxism-Leninism, USSR, 1959; Publisher: International Publishers, NY"）
- 抽取程式：沿用 `pipeline/adapters/capital_v2_build.py`（頁面結構與第二卷相同）；驗證：`pipeline/verify.py`

## 範圍

使用者指定先只做**第三篇「利潤率趨向下降的規律」**（第十三至十五章）。中英都依恩格斯 1894 年編輯出版的版本，章節編號相同，一章一頁。其餘各篇（序言、第一、二、四至七篇）尚未加入，網站首段說明已寫明。

## 數量

| 章 | 中文段 | 英文段 | 對照組 | 非一對一 | 人工錨點 |
|---|---|---|---|---|---|
| ch13 第十三章　规律本身 | 59 | 57 | 55 | 3 | ✓ |
| ch14 第十四章　起反作用的各种原因 | 27 | 28 | 27 | 1 |  |
| ch15 第十五章　规律的内部矛盾的展开 | 81 | 81 | 81 | 0 |  |
| **合計** | 167 | 166 | **163** | 4 | |

註釋：中文 11 條（《全集》編者註，正文註號是不帶連結的「[n]」，做成可點開的註號，文字不變）；英文 3 條。
核對方式：163 組**逐組**比對中英最後一段的結句（`pipeline/ends.py`），結句不同處讀全文（`ht.py`／`show.py`）。

## 人工錨點

- ch13：利潤率的五個算例中文一行一個（中 3–7），英文一段（英 3）；Ⅰ、Ⅱ兩個公式中文是表格（中 21），英文兩行（英 17–18）。
- ch14、ch15：自動對齊逐組核對無誤（ch15 全部一對一）。

## 資料特性與處理

- 恩格斯的說明（｛…｝與［注：……——弗·恩·］）中文排在正文，英文多為頁末註（如 ch15 第 64 段英文的 [1]）。
- **中文 `zh_014` 的註 80 有一個沒有分號的實體 `&oumlkonomie`**：瀏覽器（HTML5 legacy entity）顯示為「Nationalökonomie」，lxml 卻當成字面文字，驗證因此失敗。adapter 的 `as_browser()` 改為照瀏覽器規則解碼這類實體（不會解出 `<` `>` `&`）。第二卷重建結果逐檔相同。
- 沒有圖片、沒有來源缺漏。

## 驗證結果

`VERIFY OK (6 files)`。未收錄的原文只有：中文頁首導覽、各章頁首小目錄、「注釋：」；英文頁首書名列、「Notes」標題、頁尾導覽。

## 授權

英文來源頁面沒有注明授權條款（已列入 `site/legal.html` 的「其他各篇」）。

## 繁體轉換

OpenCC `s2tw`；長度全部相同。
