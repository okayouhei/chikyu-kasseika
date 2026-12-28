"""🐱ねこの安佐みなみくをねっこからカエル会🐸サイトのビルド。
posts/*.md（先頭に title / date / summary、表紙画像があれば image: img/blog/○○.png）を読み、docs/（GitHub Pagesで公開）と artifact/（プレビュー用）を作る。
使い方: python3 build.py
"""
import html, json, pathlib, re, shutil
import markdown

ROOT = pathlib.Path(__file__).parent
SITE = "🐱ねこの安佐みなみくをねっこからカエル会🐸"
BASE = "https://okayouhei.github.io/chikyu-kasseika/"
DESC = "岡ちゃんが入って一緒に活動する「🐱ねこの安佐みなみくをねっこからカエル会🐸」。障がいがあってもなくても自然につながれる場所づくり、暮らしと政治のブログ、仲間100人募集（現在0人）。"
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Zen+Maru+Gothic:wght@500;700;900&family=Noto+Sans+JP:wght@400;500;700&display=swap">')


def load_posts():
    posts = []
    for f in sorted((ROOT / "posts").glob("*.md"), reverse=True):
        raw = f.read_text(encoding="utf-8")
        m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
        meta = dict(line.split(":", 1) for line in m.group(1).splitlines() if ":" in line)
        meta = {k.strip(): v.strip() for k, v in meta.items()}
        meta["slug"] = f.stem
        meta["html"] = markdown.markdown(m.group(2), extensions=["extra"])
        posts.append(meta)
    return posts


def blog_ld(p):
    d = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"],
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
                   f'<h3>{html.escape(p["title"])}</h3><p>{html.escape(p.get("summary", ""))}</p></a>')
    out.append("</div>")
    return "\n".join(out)


def header(prefix):
    return (f'<header><div class="wrap"><a class="logo" href="{prefix}index.html">{SITE}</a>'
            f'<nav aria-label="メニュー"><a href="{prefix}index.html#about">岡ちゃん</a><a href="{prefix}index.html#event">イベント</a>'
            f'<a href="{prefix}seisaku.html">政策</a><a href="{prefix}blog/index.html">ブログ</a><a href="{prefix}index.html#join">仲間募集</a><a href="{prefix}arigatou.html">🐱ねこの安佐みなみくをねっこからカエル会🐸</a><a href="{prefix}index.html#contact">連絡先</a></nav></div></header>')


FOOTER = (f'<footer><p>障がいがあってもなくても、自然につながれる場所を広島に。</p>'
          f'<p><a href="https://okayouhei.github.io/chikyu-kasseika/arigatou.html">🐱ねこの安佐みなみくをねっこからカエル会🐸・仲間募集</a> ・ <a href="https://okayouhei.github.io/chikyu-kasseika/blog/index.html">ブログ一覧</a> ・ <a href="https://www.instagram.com/ayu19841002/" target="_blank" rel="noopener">Instagram @ayu19841002</a> ・ <a href="https://line.me/R/ti/p/@265aeget" target="_blank" rel="noopener">公式LINE</a> ・ <a href="https://okayouhei.github.io/chikyu-kasseika/privacy.html">プライバシーポリシー</a></p>'
          f'<p>© 2026 {SITE} ・ 広島</p><p style="font-size:10px;color:#888">Impact-Site-Verification: eb285a4a-7dae-4ef5-91d3-5a9f347ef386</p></footer>\n<!-- Impact-Site-Verification: eb285a4a-7dae-4ef5-91d3-5a9f347ef386 -->')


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


def full_doc(title, desc, css, body, extra_head=""):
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
{IMPACT_TAG}{GA_TAG}{ADSENSE_TAG}{extra_head}{FONTS}
<link rel="stylesheet" href="{css}">
</head>
<body>
{body}
</body>
</html>
"""


def post_body(p, prefix):
    return (header(prefix) + f'\n<main class="wrap article"><time datetime="{p["date"]}">{jdate(p["date"])}</time>'
            f'<h1>{html.escape(p["title"])}</h1>'
            + (f'<img class="cover" src="{prefix}{p["image"]}" alt="{html.escape(p["title"])}" width="1200" height="630">' if p.get("image") else "")
            + f'<div class="body">{p["html"]}</div>'
            f'<p><a href="{prefix}arigatou.html">🐱ねこの安佐みなみくをねっこからカエル会🐸・仲間100人募集はこちら</a></p><a class="back" href="{prefix}blog/index.html">← 記事一覧へ</a></main>\n' + FOOTER)


def list_body(posts, prefix):
    return (header(prefix) + '\n<main class="wrap article"><p class="kicker">BLOG</p><h1>🐱ねこの安佐みなみくをねっこからカエル会🐸 ネット街頭演説・活動ブログ</h1><p>広島の暮らしに関わる政治の動きを、物価・介護・医療・福祉・仕事などのテーマで、やさしい言葉でまとめています。</p>'
            f'<div class="body" style="max-width:none">{cards(posts, "")}</div></main>\n' + FOOTER)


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
            (out / "index.html").write_text(full_doc(f"{SITE}｜岡ちゃんの活動ページ（広島）", DESC, "style.css", home_body,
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
            "岡ちゃんが入って一緒に活動する「🐱ねこの安佐みなみくをねっこからカエル会🐸」のページ。2027年4月の広島市議会選挙に向けて仲間100人を募集しています（現在0人）。障がいがあってもなくても、男性も女性も関係ありません。家からスマホで小さく参加できます。暮らしの困りごとを聞くところから始めています。",
            "style.css", ari_body, share_tags(BASE + "arigatou.html", None)), encoding="utf-8")
        sei_src = (ROOT / "seisaku.html").read_text(encoding="utf-8")
        (out / "seisaku.html").write_text(full_doc("政策｜🐱ねこの安佐みなみくをねっこからカエル会🐸｜政治は、暮らしの困りごとから",
            "岡ちゃんが入って一緒に活動する「🐱ねこの安佐みなみくをねっこからカエル会🐸」の政策。柱は物価と暮らし、障がいがあっても参加できるまち、政治をもっと身近に。2027年4月の広島市議会選挙に向けて、仲間100人（現在0人）と暮らしの声100件を募集しています。家からスマホで参加できます。",
            "style.css", header("") + "\n" + sei_src + "\n" + FOOTER, share_tags(BASE + "seisaku.html", None)), encoding="utf-8")
        priv_src = (ROOT / "privacy.html").read_text(encoding="utf-8")
        (out / "privacy.html").write_text(full_doc(f"プライバシーポリシー｜{SITE}",
            "🐱ねこの安佐みなみくをねっこからカエル会🐸ホームページのプライバシーポリシー。アクセス解析・広告・個人情報の取り扱いについて。",
            "style.css", header("") + "\n" + priv_src + "\n" + FOOTER, share_tags(BASE + "privacy.html", None)), encoding="utf-8")
        (out / "blog" / "index.html").write_text(full_doc("🐱ねこの安佐みなみくをねっこからカエル会🐸 ネット街頭演説・活動ブログ｜広島の暮らしと政治", "広島の🐱ねこの安佐みなみくをねっこからカエル会🐸「ネット街頭演説」と活動ブログ。物価・介護・医療・福祉・仕事など、暮らしに関わる政治の動きをやさしい言葉で毎日まとめています。", "../style.css", list_body(posts, "../"), share_tags(BASE + "blog/index.html", None)), encoding="utf-8")
        for p in posts:
            (out / "blog" / f'{p["slug"]}.html').write_text(
                full_doc(f'{p["title"]}｜{SITE}', p.get("summary", DESC), "../style.css", post_body(p, "../"),
                         share_tags(BASE + f'blog/{p["slug"]}.html', p.get("image"), "article") + blog_ld(p)), encoding="utf-8")
    # 検索エンジン向け
    docs = ROOT / "docs"
    newest = posts[0]["date"] if posts else None
    urls = [(BASE, newest), (BASE + "arigatou.html", newest), (BASE + "seisaku.html", newest), (BASE + "blog/index.html", newest), (BASE + "meishi/", None), (BASE + "privacy.html", newest)] + [(BASE + f'blog/{p["slug"]}.html', p["date"]) for p in posts]
    (docs / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{u}</loc>" + (f"<lastmod>{d}</lastmod>" if d else "") + "</url>\n" for u, d in urls) + "</urlset>\n", encoding="utf-8")
    (docs / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")
    (docs / ".nojekyll").write_text("")
    print(f"built {len(posts)} posts")


if __name__ == "__main__":
    build()
