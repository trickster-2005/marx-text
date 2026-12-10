"""Write site/legal.html: the copyright and licence notice (Chinese, simplified + traditional via OpenCC s2tw, and
English). The per-work statements repeat what each source page says (checked 2026-11-27); edit WORKS when a work
is added.     python pipeline/make_legal.py"""
import pathlib, html
from opencc import OpenCC

ROOT = pathlib.Path(__file__).resolve().parents[1]
s2t = OpenCC('s2tw').convert
REPO = 'https://github.com/trickster-2005/marx-text/issues'

# (Chinese title, English title, what the English source page states (zh, en))
WORKS = [
    ('共产党宣言', 'Manifesto of the Communist Party',
     '“Copyleft: Marx/Engels Internet Archive”，以知识共享 署名-相同方式共享 2.0（CC BY-SA 2.0）授权。',
     '“Copyleft: Marx/Engels Internet Archive”, licensed under Creative Commons Attribution-ShareAlike 2.0 (CC BY-SA 2.0).'),
    ('帝国主义是资本主义的最高阶段', 'Imperialism, the Highest Stage of Capitalism',
     '“Public Domain: Lenin Internet Archive”（公有领域；MIA 请求注明出处）。',
     '“Public Domain: Lenin Internet Archive” (MIA asks to be credited as the source).'),
    ('论民族自决权', 'The Right of Nations to Self-Determination',
     '“Public Domain: Lenin Internet Archive”（公有领域；MIA 请求注明出处）。',
     '“Public Domain: Lenin Internet Archive” (MIA asks to be credited as the source).'),
    ('社会改良还是革命？', 'Reform or Revolution',
     '正文：Militant Publications, London, 1986，页面注明“no copyright”。附录《民兵与军国主义》（节录）：页面注明“Copyright: Random House, 1972 … Printed with the permission of Random House”，即 MIA 经授权刊登，本站转载并未另获授权。',
     'Main text: Militant Publications, London, 1986, marked “no copyright”. Appendix Militia and Militarism (excerpt): marked “Copyright: Random House, 1972 … Printed with the permission of Random House”, i.e. published by MIA with permission; this site has no permission of its own.'),
    ('其他各篇（1844年经济学哲学手稿、关于费尔巴哈的提纲、共产主义原理、雇佣劳动与资本、路易·波拿巴的雾月十八日、工资价格和利润、社会主义从空想到科学的发展、家庭私有制和国家的起源、资本论第一卷、资本论第二卷、资本论第三卷第二、三篇）',
     'All other works (Economic and Philosophic Manuscripts of 1844, Theses on Feuerbach, Principles of Communism, Wage Labour and Capital, The Eighteenth Brumaire, Value, Price and Profit, Socialism: Utopian and Scientific, The Origin of the Family, Capital Volumes One and Two, Parts II and III of Capital Volume Three)',
     '来源页面没有注明授权条款。各篇的译本与出版信息见每部作品页尾；授权状态以 MIA 原页面为准。',
     'The source pages state no licence terms. Translation and edition of each are given at the foot of every work; the status is as on the MIA source pages.'),
]

ZH = '''<h1>著作权与授权说明</h1>
<p>本站是个人阅读用的非营利网站，把马克思主义文库（marxists.org）上同一部著作的中文版与英文版逐段对照。网站上的文字全部取自文库网页，本站不拥有其中任何文字的著作权。</p>
<h2>中文译文</h2>
<p>中文文本录自<a href="https://www.marxists.org/chinese/">中文马克思主义文库</a>。译文的著作权属于原译者和出版者（多为中共中央马克思恩格斯列宁斯大林著作编译局、人民出版社）。各篇的译本出处见每部作品页尾。中文马克思主义文库声明其网站“属非谋利性质”，“凡刊登的著作文献侵犯了作者、译者或版权持有人权益的，可来信联系本站删除”。本站同样不作任何商业用途，<b>著作权人如不同意本站转载，请<a href="{repo}">在此提出</a>，本站将移除相关内容。</b></p>
<h2>英文文本</h2>
<p>英文文本录自 <a href="https://www.marxists.org/">Marxists Internet Archive（MIA）</a>，各篇的译者、版本与来源页面见每部作品页尾，每一节都有“英文原文”链接。各篇来源页面上的授权说明如下：</p>
{works}
<p>MIA 的说明：凡属公有领域的作品，可自由复制、散布与改作，请注明 Marxists Internet Archive 为来源并附上原网址。</p>
<h2>本站的整理</h2>
<p>段落对齐、标题与说明文字是本站的整理。其中依据 CC BY-SA 文本的部分，依同一授权（CC BY-SA）提供。简体转繁体使用 OpenCC s2tw，只换字形、不改用词。</p>
<p>本站与马克思主义文库（MIA）及中文马克思主义文库没有隶属关系。转录难免有误，引用时请以原网页为准。</p>'''

EN = '''<h1>Copyright and licence notice</h1>
<p>This is a non-profit site for personal reading. It sets the Chinese and English texts of the same work from the Marxists Internet Archive (marxists.org) side by side, paragraph by paragraph. All text is taken from the archive’s pages; this site holds no copyright in any of it.</p>
<h2>Chinese translations</h2>
<p>The Chinese texts are taken from the <a href="https://www.marxists.org/chinese/">Chinese section of the Marxists Internet Archive</a>. Copyright in the translations belongs to their translators and publishers (mostly the Central Compilation and Translation Bureau and the People’s Publishing House); the source of each is given at the foot of every work. The Chinese archive states that it is non-profit and will remove any text on request of the author, translator or copyright holder. This site is non-commercial as well: <b>copyright holders who object to its use of a text can <a href="{repo}">say so here</a>, and the text will be removed.</b></p>
<h2>English texts</h2>
<p>The English texts are taken from the <a href="https://www.marxists.org/">Marxists Internet Archive (MIA)</a>; translator, edition and source page of each work are given at the foot of every work, and every section links to its English source page. The source pages state:</p>
{works}
<p>MIA notes that works in the public domain may be freely copied, distributed and adapted; please credit the Marxists Internet Archive as the source and include the URL.</p>
<h2>This site’s own work</h2>
<p>The paragraph alignment, headings and explanatory notes are this site’s own work; where they build on CC BY-SA texts they are offered under the same licence (CC BY-SA).</p>
<p>This site is not affiliated with the Marxists Internet Archive or its Chinese section. Transcription errors are possible; please check quotations against the source pages.</p>'''


def works(lang):
    rows = ''.join('<tr><th>%s</th><td>%s</td></tr>' % (html.escape(w[0] if lang == 'zh' else w[1]),
                                                     html.escape(w[2] if lang == 'zh' else w[3])) for w in WORKS)
    return '<table class="lic">%s</table>' % rows


zh = ZH.replace('{repo}', REPO).replace('{works}', works('zh'))
page = '''<!DOCTYPE html>
<html lang="zh-Hans">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>著作权与授权说明 · Copyright and licence</title>
<style>
:root{--bg:#fbfaf7;--ink:#1f2328;--mut:#5e6670;--rule:#dcd8cf;--acc:#3d5a73}
@media (prefers-color-scheme: dark){:root:not([data-theme=light]){--bg:#16181b;--ink:#e6e3dc;--mut:#9aa1a9;--rule:#33373c;--acc:#8fb0c9}}
:root[data-theme=dark]{--bg:#16181b;--ink:#e6e3dc;--mut:#9aa1a9;--rule:#33373c;--acc:#8fb0c9}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.8 "Noto Serif SC","Noto Serif TC","Songti SC",serif}
main{max-width:860px;margin:0 auto;padding:28px max(16px,4vw) 64px}
nav a,a{color:var(--acc)}nav{font:14px system-ui,sans-serif;margin-bottom:8px}
h1{font-size:28px;margin:18px 0 10px}h2{font-size:20px;margin:28px 0 6px}
section+section{border-top:1px solid var(--rule);margin-top:40px;padding-top:16px}
section.en{font-family:"Source Serif 4",Georgia,serif}
table.lic{border-collapse:collapse;width:100%;font-size:15px;margin:8px 0}
table.lic th,table.lic td{border-top:1px solid var(--rule);padding:8px 10px 8px 0;vertical-align:top;text-align:left}
table.lic th{width:34%;font-weight:600}
</style>
</head>
<body>
<main>
<nav><a href="index.html">← 书架 · Bookshelf</a></nav>
<section class="zh" data-s>''' + zh + '''</section>
<section class="zh" data-t hidden>''' + s2t(zh) + '''</section>
<section class="en" lang="en">''' + EN.replace('{repo}', REPO).replace('{works}', works('en')) + '''</section>
</main>
<script>
let p={};try{p=JSON.parse(localStorage.getItem('mp-prefs')||'{}')}catch(e){}
if(p.theme==='light'||p.theme==='dark')document.documentElement.dataset.theme=p.theme;
if(p.sc==='t'){document.querySelector('[data-s]').hidden=true;document.querySelector('[data-t]').hidden=false;document.documentElement.lang='zh-Hant'}
</script>
</body>
</html>
'''
(ROOT / 'site' / 'legal.html').write_text(page, encoding='utf-8')
print('site/legal.html written', len(page))
