"""🐱ねこの安佐みなみくをねっこからカエル会🐸サイトのビルド。
posts/*.md（先頭に title / date / summary、表紙画像があれば image: img/blog/○○.png）を読み、docs/（GitHub Pagesで公開）と artifact/（プレビュー用）を作る。
使い方: python3 build.py
"""
import html, json, pathlib, re, shutil
import markdown

ROOT = pathlib.Path(__file__).parent
SITE = "🐱ねこの安佐みなみくをねっこからカエル会🐸"
BASE = "https://okayouhei.github.io/chikyu-kasseika/"
DESC = "広島市安佐南区の暮らしの困りごとを聞いて、政治につなげる「ねこの安佐みなみくをねっこからカエル会」。電動車椅子で暮らす岡ちゃんが、暮らしと政治のブログを書いています。困りごとはスマホから一言で送れます。"
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Zen+Maru+Gothic:wght@500;700;900&family=Noto+Sans+JP:wght@400;500;700&display=swap">')


PLAIN = SITE.strip("🐱🐸")

# ブログのテーマ分け（上から順に、題名とタグの言葉で決める）
GROUPS = [
    ("senkyo", "選挙・安佐南区", ("選挙", "投票", "安佐南区", "市議会", "パブリックコメント")),
    ("bousai", "防災・くらしの備え", ("災害", "防災", "避難", "ごみ")),
    ("kosodate", "子育て", ("子育て", "子ども", "高校")),
    ("kaigo", "介護・障がい福祉", ("介護", "障害", "障がい", "車椅子", "バリアフリー", "ユニバーサル", "ヘルプマーク", "思いやり駐車場", "福祉", "移動のむずかしさ", "補助犬", "手話", "点字", "合理的配慮", "あいサポート", "ヘルパー")),
    ("iryou", "医療・健康", ("医療", "病院", "体調", "ヒートショック", "健康")),
    ("okane", "物価・お金・仕事", ("物価", "消費税", "税", "電気", "ガス", "ガソリン", "灯油", "家賃", "住まい", "年金", "給付", "予算", "賃金", "仕事", "働", "買い物", "生活保護", "最低賃金")),
    ("sonota", "活動の記録・そのほか", ()),
]


def split_title(t):
    """「会の名前 ネット街頭演説 第N回｜テーマ」を、回数とテーマに分ける"""
    m = re.match(r".*?ネット街頭演説\s*(第\d+回|番外編)｜(.+)$", t)
    return ("ネット街頭演説 " + m.group(1), m.group(2)) if m else ("", t)


def group_of(p):
    tags = p.get("tags", "").replace(SITE, "").replace(PLAIN, "")
    for text in (p["theme"], tags):  # 題名を先に見る
        for key, _, words in GROUPS:
            if any(w in text for w in words):
                return key
    return "sonota"


def load_posts():
    posts = []
    for f in sorted((ROOT / "posts").glob("*.md"), reverse=True):
        raw = f.read_text(encoding="utf-8")
        m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
        meta = dict(line.split(":", 1) for line in m.group(1).splitlines() if ":" in line)
        meta = {k.strip(): v.strip() for k, v in meta.items()}
        for k in ("title", "summary", "date", "image"):  # 前後に付いた " を外す
            if k in meta:
                meta[k] = meta[k].strip('"').strip()
        meta["label"], meta["theme"] = split_title(meta["title"])
        meta["group"] = group_of(meta)
        meta["slug"] = f.stem
        meta["html"] = markdown.markdown(m.group(2), extensions=["extra"])
        posts.append(meta)
    return posts


def blog_ld(p):
    d = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["theme"],
         "datePublished": p["date"], "description": p.get("summary", ""), "inLanguage": "ja",
         "author": {"@type": "Person", "name": "岡ちゃん（岡洋平）"},
         "mainEntityOfPage": BASE + f'blog/{p["slug"]}.html'}
    if p.get("image"):
        d["image"] = BASE + p["image"]
    return f'<script type="application/ld+json">{json.dumps(d, ensure_ascii=False)}</script>\n'


def jdate(d):
    y, mo, da = d.split("-")
    return f"{int(y)}年{int(mo)}月{int(da)}日"


def cards(posts, prefix):
    if not posts:
        return '<p class="note">記事はまだありません。</p>'
    out = ['<div class="posts">']
    for p in posts:
        out.append(f'<a class="post-card" href="{prefix}{p["slug"]}.html"><time datetime="{p["date"]}">{jdate(p["date"])}</time>'
                   f'<h3>{html.escape(p["theme"])}</h3><p>{html.escape(p.get("summary", ""))}</p></a>')
    out.append("</div>")
    return "\n".join(out)


def header(prefix):
    return (f'<header><div class="wrap"><a class="logo" href="{prefix}index.html">{SITE}</a>'
            f'<nav aria-label="メニュー"><a href="{prefix}asaminami.html">安佐南区</a><a href="{prefix}seisaku.html">政策</a>'
            f'<a href="{prefix}blog/index.html">ブログ</a><a href="{prefix}index.html#about">岡ちゃん</a>'
            f'<a href="{prefix}arigatou.html">会について</a><a href="{prefix}arigatou.html#ari-join">仲間募集</a></nav></div></header>')


FOOTER = (f'<footer><p>障がいがあってもなくても、自然につながれる場所を広島に。</p>'
          f'<p><a href="https://okayouhei.github.io/chikyu-kasseika/asaminami.html">安佐南区の暮らしと選挙</a> ・ <a href="https://okayouhei.github.io/chikyu-kasseika/arigatou.html">🐱ねこの安佐みなみくをねっこからカエル会🐸・仲間募集</a> ・ <a href="https://okayouhei.github.io/chikyu-kasseika/blog/index.html">ブログ一覧</a> ・ <a href="https://www.instagram.com/ayu19841002/" target="_blank" rel="noopener">Instagram @ayu19841002</a> ・ <a href="https://line.me/R/ti/p/@265aeget" target="_blank" rel="noopener">公式LINE</a> ・ <a href="https://okayouhei.github.io/chikyu-kasseika/privacy.html">プライバシーポリシー</a></p>'
          f'<p>© 2026-2027 {SITE} ・ 広島</p><p style="font-size:10px;color:#888">Impact-Site-Verification: eb285a4a-7dae-4ef5-91d3-5a9f347ef386</p></footer>\n<!-- Impact-Site-Verification: eb285a4a-7dae-4ef5-91d3-5a9f347ef386 -->')


OGP_DEFAULT = "img/ogp.png"  # 共有したときに出る画像（記事に image が無いとき）

GA_TAG = ('<script async src="https://www.googletagmanager.com/gtag/js?id=G-NY83EEJ8YC"></script>\n'
          '<script>\n'
          '  window.dataLayer = window.dataLayer || [];\n'
          '  function gtag(){dataLayer.push(arguments);}\n'
          "  gtag('js', new Date());\n"
          "  gtag('config', 'G-NY83EEJ8YC');\n"
          '</script>\n')


ADSENSE_TAG = ('<meta name="google-adsense-account" content="ca-pub-4221770714209014">\n'
               '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-4221770714209014" crossorigin="anonymous"></script>\n')

IMPACT_TAG = ("<script type=\"text/javascript\">(function(i,m,p,a,c,t){c.ire_o=p;c[p]=c[p]||function(){(c[p].a=c[p].a||[]).push(arguments)};t=a.createElement(m);var z=a.getElementsByTagName(m)[0];t.async=1;t.src=i;z.parentNode.insertBefore(t,z)})('https://utt.impactcdn.com/P-A8482635-5372-448a-966a-f33258d485c41.js','script','impactStat',document,window);impactStat('transformLinks');impactStat('trackImpression');</script>\n")

def share_tags(url, image, kind="website"):
    img = BASE + (image or OGP_DEFAULT)
    return (f'<meta property="og:type" content="{kind}">\n'
            f'<meta property="og:url" content="{url}">\n<meta property="og:image" content="{img}">\n'
            f'<meta name="twitter:card" content="summary_large_image">\n<link rel="canonical" href="{url}">\n')


def full_doc(title, desc, css, body, extra_head="", ads=True):
    # 見た目を変えたとき、ブラウザが古い style.css を使い続けないように番号を付ける
    import hashlib
    css = css + "?v=" + hashlib.md5((ROOT / "style.css").read_bytes()).hexdigest()[:8]
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:locale" content="ja_JP">
<meta property="og:site_name" content="{SITE}">
<meta name="google-site-verification" content="hpizfolThPj-HkkcKGadPxsuaJqWVsVbDw-ky93iKaU" />
<meta name='impact-site-verification' value='eb285a4a-7dae-4ef5-91d3-5a9f347ef386'>
{IMPACT_TAG if ads else ""}{GA_TAG}{ADSENSE_TAG if ads else ""}{extra_head}{FONTS}
<link rel="stylesheet" href="{css}">
</head>
<body>
{body}
</body>
</html>
"""


def links(posts, prefix):
    return '<ul class="post-links">' + "".join(
        f'<li><a href="{prefix}{p["slug"]}.html">{html.escape(p["theme"])}</a> <time datetime="{p["date"]}">{jdate(p["date"])}</time></li>' for p in posts) + "</ul>"


def post_body(p, prefix, posts=()):
    near = [q for q in posts if q["group"] == p["group"] and q is not p][:4]
    related = f'<h2>同じテーマの記事</h2>{links(near, "")}' if near else ""
    label = f'<p class="kicker">{html.escape(p["label"])}</p>' if p["label"] else ""
    return (header(prefix) + f'\n<main class="wrap article"><time datetime="{p["date"]}">{jdate(p["date"])}</time>{label}'
            f'<h1>{html.escape(p["theme"])}</h1>'
            + (f'<img class="cover" src="{prefix}{p["image"]}" alt="" width="1200" height="630">' if p.get("image") else "")
            + f'<div class="body">{p["html"]}</div>'
            f'<aside class="post-cta"><h2>あなたの困りごとを聞かせてください</h2><p>一言だけでも大丈夫です。名前は出しません。</p>'
            f'<div class="ctas"><a class="btn btn-main" href="{prefix}asaminami.html#koe">困りごとを送る</a>'
            f'<a class="btn btn-line" href="https://line.me/R/ti/p/@002airut" target="_blank" rel="noopener">公式LINEで送る</a></div></aside>'
            f'<div class="related">{related}</div>'
            f'<a class="back" href="{prefix}blog/index.html">← 記事一覧へ</a></main>\n' + FOOTER)


def list_body(posts, prefix):
    found = [(k, n, [p for p in posts if p["group"] == k]) for k, n, _ in GROUPS]
    found = [g for g in found if g[2]]
    chips = "".join(f'<a href="#{k}">{n}（{len(ps)}）</a>' for k, n, ps in found)
    groups = "".join(f'<section id="{k}"><h2>{n}</h2>{links(ps, "")}</section>' for k, n, ps in found)
    return (header(prefix) + f'\n<main class="wrap article"><p class="kicker">BLOG</p><h1>暮らしと政治のブログ</h1>'
            f'<p>広島の暮らしに関わる政治の動きを、やさしい言葉でまとめています。「{PLAIN}」で活動する岡ちゃんが書いています。</p>'
            f'<nav class="theme-nav" aria-label="テーマから探す">{chips}</nav>'
            f'<h2 class="list-h">新しい記事</h2>{cards(posts[:6], "")}{groups}</main>\n' + FOOTER)


def build():
    posts = load_posts()
    home = (ROOT / "home.html").read_text(encoding="utf-8").replace("{{POSTS}}", cards(posts[:5], "blog/"))
    org = json.dumps({"@context": "https://schema.org", "@type": "WebSite", "name": SITE,
                      "alternateName": SITE.strip("🐱🐸"), "url": BASE, "description": DESC,
                      "author": {"@type": "Person", "name": "岡ちゃん"}}, ensure_ascii=False)

    for out, kind in ((ROOT / "docs", "dist"), (ROOT / "artifact", "artifact")):
        keep = None
        if kind == "dist" and (out / "event").exists():  # 手で置いたページ（夢フェスなど）は残す
            keep = ROOT / ".keep_event"
            if keep.exists():
                shutil.rmtree(keep)
            shutil.copytree(out / "event", keep)
        if out.exists():
            shutil.rmtree(out)
        (out / "blog").mkdir(parents=True)
        if keep:
            shutil.copytree(keep, out / "event")
            shutil.rmtree(keep)
        shutil.copy(ROOT / "style.css", out / "style.css")
        shutil.copytree(ROOT / "img", out / "img")
        if kind == "dist":  # QR名刺メーカー（そのままコピー）
            shutil.copytree(ROOT / "meishi", out / "meishi")
        home_body = header("") + "\n" + home + "\n" + FOOTER
        if kind == "dist":
            (out / "index.html").write_text(full_doc(f"{PLAIN}｜広島市安佐南区の暮らしの声を、政治へ", DESC, "style.css", home_body,
                                                     share_tags(BASE, None) + f'<script type="application/ld+json">{org}</script>\n'), encoding="utf-8")
        else:  # プレビュー用: doctype なし（公開時に包まれる）
            (out / "page.html").write_text(f"<title>{SITE}</title>\n{FONTS}\n<link rel=\"stylesheet\" href=\"style.css\">\n{home_body}\n", encoding="utf-8")
        ari_src = (ROOT / "arigatou.html").read_text(encoding="utf-8")
        enz = [p for p in posts if "ネット街頭演説" in p.get("title", "")]
        if enz:
            enz_html = ('  <section id="ari-enzetsu">\n    <div class="wrap">\n      <h2>ネット街頭演説</h2>\n'
                        '      <p>街に立つかわりに、ネットで毎日、暮らしの困りごとと政治について話しています。</p>\n'
                        + cards(enz[:6], "blog/") + '\n      <p><a href="blog/index.html">ブログの記事をすべて見る →</a></p>\n    </div>\n  </section>\n\n')
            mark = '  <section class="ari-warm" id="ari-join">'
            ari_src = ari_src.replace(mark, enz_html + mark, 1) if mark in ari_src else ari_src
        ari_body = header("") + "\n" + ari_src + "\n" + FOOTER
        (out / "arigatou.html").write_text(full_doc(f"🐱ねこの安佐みなみくをねっこからカエル会🐸｜広島の政治の仲間募集・政治を、もっと身近に",
            "岡ちゃんが入って一緒に活動する「🐱ねこの安佐みなみくをねっこからカエル会🐸」のページ。2027年4月の広島市議会選挙に向けて仲間を募集しています。障がいがあってもなくても、男性も女性も関係ありません。家からスマホで小さく参加できます。暮らしの困りごとを聞くところから始めています。",
            "style.css", ari_body, share_tags(BASE + "arigatou.html", None)), encoding="utf-8")
        sei_src = (ROOT / "seisaku.html").read_text(encoding="utf-8")
        (out / "seisaku.html").write_text(full_doc("政策｜🐱ねこの安佐みなみくをねっこからカエル会🐸｜政治は、暮らしの困りごとから",
            "岡ちゃんが入って一緒に活動する「🐱ねこの安佐みなみくをねっこからカエル会🐸」の政策。柱は物価と暮らし、障がいがあっても参加できるまち、政治をもっと身近に。2027年4月の広島市議会選挙に向けて、仲間と暮らしの声を募集しています。家からスマホで参加できます。",
            "style.css", header("") + "\n" + sei_src + "\n" + FOOTER, share_tags(BASE + "seisaku.html", None)), encoding="utf-8")
        asa_src = (ROOT / "asaminami.html").read_text(encoding="utf-8")
        (out / "asaminami.html").write_text(full_doc(f"安佐南区の暮らしと、2027年4月の広島市議会議員選挙｜{PLAIN}",
            "広島市安佐南区の人口や投票率、2027年4月11日の広島市議会議員選挙の日程、体が不自由な人の投票方法をまとめました。安佐南区の困りごとも、スマホから一言で送れます。",
            "style.css", header("") + "\n" + asa_src + "\n" + FOOTER, share_tags(BASE + "asaminami.html", None), ads=False), encoding="utf-8")
        priv_src = (ROOT / "privacy.html").read_text(encoding="utf-8")
        (out / "privacy.html").write_text(full_doc(f"プライバシーポリシー｜{SITE}",
            "🐱ねこの安佐みなみくをねっこからカエル会🐸ホームページのプライバシーポリシー。アクセス解析・広告・個人情報の取り扱いについて。",
            "style.css", header("") + "\n" + priv_src + "\n" + FOOTER, share_tags(BASE + "privacy.html", None)), encoding="utf-8")
        (out / "blog" / "index.html").write_text(full_doc(f"暮らしと政治のブログ｜{PLAIN}（広島）", "広島の🐱ねこの安佐みなみくをねっこからカエル会🐸「ネット街頭演説」と活動ブログ。物価・介護・医療・福祉・仕事など、暮らしに関わる政治の動きをやさしい言葉で毎日まとめています。", "../style.css", list_body(posts, "../"), share_tags(BASE + "blog/index.html", None)), encoding="utf-8")
        for p in posts:
            (out / "blog" / f'{p["slug"]}.html').write_text(
                full_doc(f'{p["theme"]}｜{PLAIN}', p.get("summary", DESC), "../style.css", post_body(p, "../", posts),
                         share_tags(BASE + f'blog/{p["slug"]}.html', p.get("image"), "article") + blog_ld(p)), encoding="utf-8")
    # 検索エンジン向け
    docs = ROOT / "docs"
    newest = posts[0]["date"] if posts else None
    urls = [(BASE, newest), (BASE + "asaminami.html", newest), (BASE + "arigatou.html", newest), (BASE + "seisaku.html", newest), (BASE + "blog/index.html", newest), (BASE + "meishi/", None), (BASE + "privacy.html", newest)] + [(BASE + f'blog/{p["slug"]}.html', p["date"]) for p in posts]
    (docs / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{u}</loc>" + (f"<lastmod>{d}</lastmod>" if d else "") + "</url>\n" for u, d in urls) + "</urlset>\n", encoding="utf-8")
    (docs / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")
    (docs / ".nojekyll").write_text("")
    print(f"built {len(posts)} posts")


if __name__ == "__main__":
    build()
