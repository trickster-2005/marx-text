# 關於費爾巴哈的提綱：抽取、對齊與驗證紀錄

- 抓取日期：2026-11-26
- 中文：https://www.marxists.org/chinese/marx/marxist.org-chinese-marx-1845.htm（一頁收兩個版本：馬克思 1845 年稿本，全集第 3 卷第 6–8 頁；恩格斯 1888 年發表的稿本，全集第 3 卷第 3–6 頁，「按照已根據卡·馬克思的手稿校訂過的 1888 年的版本刊印」）
- 英文：https://www.marxists.org/archive/marx/works/1845/theses/
  - `original.htm`：馬克思原稿，1938 年英譯（MECW Volume 5, p. 3）；註 [1] [2] 在 MECW 第 5 卷註釋頁 `cw/volume05/footnote.htm`
  - `engels.htm`：恩格斯 1888 年稿本英譯（頁面標 Progress Publishers 1946；MIA 導覽稱 MECW translation）
- 原始檔雜湊：`raw/theses-on-feuerbach/SHA256SUMS`
- 抽取程式：`pipeline/adapters/theses_on_feuerbach_build.py`；驗證：`pipeline/verify.py`

## 版本選擇（中英同一版）

兩節，各自中英同版：

| 節 | 中文 | 英文 |
|---|---|---|
| marx1845 馬克思 1845 年稿本 | 頁面第一部分 | `original.htm` |
| engels1888 恩格斯 1888 年稿本 | 頁面第二部分（〈馬克思論費爾巴哈〉） | `engels.htm` |

判斷依據（中英兩邊一致）：

- 第 11 條：原稿「问题在于改变世界」＝「the point is to change it」；1888 年稿本「**而**问题在于改变世界」＝「the point, **however**, is to change it」。
- 第 3 條：1888 年稿本多「（例如，在罗伯特·欧文那里就是如此。）」＝「(in Robert Owen for example)」，原稿沒有。

不用的英文版本：`index.htm`（Cyril Smith 2002 年據原稿的新譯）、`theses.htm`（1969 年 Selected Works；標為恩格斯修訂版，但頁面自注與 MECW 不同，兩版特徵混雜）。

網站兩節頁首都有說明。

## 數量

| 節 | 中文段 | 英文段 | 對照組 |
|---|---|---|---|
| marx1845 | 30 | 28 | 30 |
| engels1888 | 33 | 28 | 34 |
| **合計** | 63 | 56 | **64** |

所有 64 組都已逐組讀過中英文確認對應（2026-11-26）。11 條逐條對齊，第 6 條的兩點也一對一。

## 人工錨點

| 節 | 內容 | 原因 |
|---|---|---|
| marx1845 | 中 2–3（「１．关于费尔巴哈」「一」）↔ 英 2（「1) ad Feuerbach / 1」） | 英文把原稿標題和第一條編號放在同一個標題裡 |

## 驗證結果

`VERIFY OK (4 files)`。未收錄的原文只有：中文頁首導覽、「注释：」；英文兩頁頁首「Karl Marx」／「Marx/Engels Internet Archive」與頁尾版本切換、導覽連結；MECW 第 5 卷註釋頁只取註 1、2（其餘是該卷其他著作的註）。

## 註釋

- 中文 [1]：頁面上的註號是純文字（不是連結），註文在頁尾也是純文字。網站把標題中的「[1]」改成連結（只改標記、不改字元），可點開註文。
- 英文 [1] [2]：取自 MECW 第 5 卷註釋頁。

## 其他

- 恩格斯稿本英文第 6 條的兩點是 HTML 編號清單（編號不在文字裡）；中文寫「（１）（２）」。
- 兩節末尾的中文出處說明行為 meta（不配對）。

## 繁體轉換

OpenCC `s2tw`；長度全部相同。無法來回還原的字：象→像（s2tw 依詞組轉換）。
