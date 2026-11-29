#!/usr/bin/env python3
"""把 https://thinkingmachines.ai/blog/ 转成 RSS 2.0（仅用标准库）。"""
import html
import sys
import urllib.request
from datetime import datetime, timezone
from email.utils import format_datetime
from html.parser import HTMLParser
from urllib.parse import urljoin

BASE = "https://thinkingmachines.ai/blog/"
OUT = sys.argv[1] if len(sys.argv) > 1 else "feed.xml"
UA = {"User-Agent": "Mozilla/5.0 (compatible; blog-rss-bot/1.0)"}


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


class ListParser(HTMLParser):
    """解析列表页：<a class="post-item-link"> 内的 h2.post-title / .author-date / time[datetime]。"""

    def __init__(self):
        super().__init__()
        self.posts, self.cur, self.field = [], None, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get("class") or "").split()
        if tag == "a" and "post-item-link" in cls:
            self.cur = {"link": urljoin(BASE, a.get("href", "")), "title": "", "author": "", "date": ""}
        elif self.cur is not None:
            if tag == "h2" and "post-title" in cls:
                self.field = "title"
            elif "author-date" in cls:
                self.field = "author"
            elif tag == "time":
                self.cur["date"] = a.get("datetime", "")

    def handle_endtag(self, tag):
        if tag in ("h2", "div"):
            self.field = None
        elif tag == "a" and self.cur is not None:
            if self.cur["title"]:
                self.posts.append(self.cur)
            self.cur = None

    def handle_data(self, data):
        if self.cur is not None and self.field:
            self.cur[self.field] += data.strip()


class MetaParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            a = dict(attrs)
            key = a.get("property") or a.get("name") or a.get("itemprop")
            if key and "content" in a:
                self.meta.setdefault(key, a["content"])


def parse_date(s):
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d"):
        try:
            d = datetime.strptime(s, fmt)
            return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        except (ValueError, TypeError):
            pass
    return None


def main():
    lp = ListParser()
    lp.feed(fetch(BASE))
    if not lp.posts:
        sys.exit("没有解析到任何文章，页面结构可能变了")

    items = []
    for p in lp.posts:
        desc, image, pub = "", "", parse_date(p["date"])
        try:
            mp = MetaParser()
            mp.feed(fetch(p["link"]))
            m = mp.meta
            desc = m.get("og:description") or m.get("description") or ""
            image = m.get("og:image", "")
            pub = parse_date(m.get("datePublished", "")) or pub
        except Exception as e:  # 单篇失败不影响整体
            print(f"warn: {p['link']}: {e}", file=sys.stderr)
        body = ""
        if image:
            body += f'<p><img src="{html.escape(image)}" alt=""></p>'
        if desc:
            body += f"<p>{html.escape(desc)}</p>"
        body += f'<p><a href="{html.escape(p["link"])}">阅读全文 →</a></p>'
        items.append(
            "    <item>\n"
            f"      <title>{html.escape(p['title'])}</title>\n"
            f"      <link>{html.escape(p['link'])}</link>\n"
            f"      <guid isPermaLink=\"true\">{html.escape(p['link'])}</guid>\n"
            + (f"      <pubDate>{format_datetime(pub)}</pubDate>\n" if pub else "")
            + (f"      <dc:creator>{html.escape(p['author'])}</dc:creator>\n" if p["author"] else "")
            + f"      <description>{html.escape(body)}</description>\n"
            "    </item>"
        )

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
        "  <channel>\n"
        "    <title>Thinking Machines Lab – Connectionism</title>\n"
        f"    <link>{BASE}</link>\n"
        "    <description>Unofficial RSS feed for the Thinking Machines Lab blog</description>\n"
        "    <language>en</language>\n"
        + "\n".join(items)
        + "\n  </channel>\n</rss>\n"
    )
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(xml)
    print(f"wrote {len(items)} items to {OUT}")


if __name__ == "__main__":
    main()
