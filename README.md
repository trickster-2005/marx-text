# marx-parallel

馬克思主義文庫（marxists.org）中英段落對照閱讀站。純靜態網站，可直接架在個人 server。

- 規則與流程：見 `CLAUDE.md`
- 已完成：《1844年經濟學哲學手稿》《關於費爾巴哈的提綱》《共產主義原理》《共產黨宣言》《雇傭勞動與資本》《路易·波拿巴的霧月十八日》《工資、價格和利潤》《社會主義從空想到科學的發展》《家庭、私有制和國家的起源》《社會改良還是革命？》《帝國主義是資本主義的最高階段》《論民族自決權》、《資本論》第一卷、第二卷、第三卷第二、三篇（各篇紀錄見 `reports/`）
- 先不做：政治經濟學批判（中文文庫只有序言與導言，沒有正文）

```bash
pip install -r requirements.txt
python pipeline/run.py theses-on-feuerbach
python pipeline/run.py principles-of-communism
python pipeline/run.py communist-manifesto
python pipeline/run.py eighteenth-brumaire
python pipeline/run.py wage-labour-capital
python pipeline/run.py value-price-profit
python pipeline/run.py socialism-utopian-scientific
python pipeline/run.py origin-of-the-family
python pipeline/run.py reform-or-revolution
python pipeline/run.py imperialism
python pipeline/run.py capital-v1
python pipeline/run.py capital-v2
python pipeline/run.py capital-v3
python pipeline/run.py manuscripts-1844
python pipeline/run.py self-determination
python -m http.server -d site 8000   # 開 http://localhost:8000/
```
