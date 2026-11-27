# 共產主義原理：抽取、對齊與驗證紀錄

- 抓取日期：2026-11-26
- 中文：https://www.marxists.org/chinese/engels/marxist.org-chinese-engels-1847a.htm（頁面標注「根據人民出版社 1995 年版《馬克思恩格斯選集》第一卷 230–247 頁輸入」；兩條註釋的頁碼據《全集》）
- 英文：https://www.marxists.org/archive/marx/works/1847/11/prin-com.htm（Paul Sweezy 譯；Selected Works, Volume One, Progress Publishers, 1969；註釋「來自北京外文出版社 1977 年英文版選集，並有 marxists.org 的補充」）
- 原始檔雜湊：`raw/principles-of-communism/SHA256SUMS`
- 抽取程式：`pipeline/adapters/principles_of_communism_build.py`；驗證：`pipeline/verify.py`

## 數量

一節（25 個問題）：中文 91 段、英文 161 段、**102 組對照**。英文把多數答案拆成好幾段（列舉逐項分段），中文答案多半是一段。

所有 102 組都已逐組讀過中英文確認對應（2026-11-26）。

## 對齊方式

全部人工設定（`work.json` 的 `anchors` 一次列出整篇對應）：

1. 25 個問題標題依題號配對（「第 N 個問題」＝「— N —」）。
2. 每個答案：中文段對到英文段，直到結句相同的那一段為止（例：第 4 問中 10 ↔ 英 9–14；第 20 問中 63 ↔ 英 116–124）。
3. 逐題比對答案長度（英／中字數比在 2.5–3.9 之間，正常約 3），確認中文沒有缺段。

## 兩邊本來就不同的地方（網頁上有說明）

- **第 9 問**：恩格斯在手稿中沒有作答，中文照手稿只有問題；英文印出 1847 年 6 月《共產主義信條草案》的答案（英文註 2）。這段英文在中文欄為空。
- **第 22、23 問**：中文是「——保留原案。」；英文印出六月草案的答案（英文註 3、4）。兩者不是互譯，各自單獨成列。
- 第 24 問英文的方括號小標題（[ Reactionary Socialists: ] 等）是英文文庫所加，英文獨有。
- 英文結尾「In the name and on the mandate of the Congress.」英文獨有；中文結尾是出處說明行（meta）。

## 註釋

- 中文 2 條（[1] 題註、[2] 保留原案的說明）。
- 英文 6 條加一篇編者導言（label「Introduction」，作為註釋 `intro` 列在節末）。英文註 5、6 在頁面上是以「Chartists」「National Reformers」這兩個詞作連結，不是註號；這兩個詞保留為正文，兩條註列在節末。
- 英文頁首「Document Introduction」只是頁內連結（導覽），不收。

## 驗證結果

`VERIFY OK (2 files)`。未收錄的原文只有：中文頁首導覽；英文頁首「Frederick Engels 1847」、「Document Introduction.」連結、「Footnotes」標題、頁尾導覽。

## 程式改動

`extract.zh_page`：頁尾沒有導覽分隔線（`<hr size='1'>`）時改以 `</body>` 為界。其餘五篇重建結果逐檔相同。

## 繁體轉換

OpenCC `s2tw`；長度全部相同。
