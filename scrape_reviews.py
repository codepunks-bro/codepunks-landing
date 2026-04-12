#!/usr/bin/env python3
"""
Scrape all posts from t.me/bestitteam and generate static HTML review cards.
Replaces Telegram widget embeds that fail to load.
"""

import re
import json
import urllib.request
import html as html_mod
import time
import sys

CHANNEL = "bestitteam"
POST_IDS = [50, 48, 47, 46, 45, 43, 42, 41, 40, 39, 38, 37, 36, 35, 34, 33, 32, 31, 30, 29, 28, 27, 26, 25, 24, 23, 22, 21, 20, 19, 18, 17, 16, 15, 14, 13, 12, 8, 7, 5, 4, 3, 2]


def fetch_embed(post_id):
    url = f"https://t.me/{CHANNEL}/{post_id}?embed=1&mode=tme"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read().decode("utf-8", errors="replace")


def strip_html(text):
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    return html_mod.unescape(text).strip()


def extract_post(raw_html, post_id):
    post = {"id": post_id, "text": "", "photo": None, "video_thumb": None, "date": "", "views": "", "link": f"https://t.me/{CHANNEL}/{post_id}", "has_media": False}

    text_m = re.search(r'class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', raw_html, re.DOTALL)
    if text_m:
        post["text"] = text_m.group(1).strip()

    photo_m = re.search(r"tgme_widget_message_photo_wrap[^\"]*\"[^>]*style=\"[^\"]*url\('([^']+)'\)", raw_html, re.DOTALL)
    if photo_m:
        post["photo"] = photo_m.group(1)
        post["has_media"] = True

    video_m = re.search(r'tgme_widget_message_video_thumb"[^>]*style="[^"]*url\(\'([^\']+)\'\)', raw_html, re.DOTALL)
    if video_m:
        post["video_thumb"] = video_m.group(1)
        post["has_media"] = True

    roundvideo_m = re.search(r'tgme_widget_message_roundvideo_thumb"[^>]*style="[^"]*url\(\'([^\']+)\'\)', raw_html, re.DOTALL)
    if roundvideo_m:
        post["video_thumb"] = roundvideo_m.group(1)
        post["has_media"] = True

    date_m = re.search(r'<time[^>]*datetime="([^"]+)"[^>]*>([^<]+)</time>', raw_html)
    if date_m:
        post["date"] = date_m.group(2).strip()

    views_m = re.search(r'class="tgme_widget_message_views">([^<]+)</span>', raw_html)
    if views_m:
        post["views"] = views_m.group(1).strip()

    if "Service message" in raw_html and not post["text"] and not post["has_media"]:
        return None

    return post


def text_to_html(raw_text):
    """Clean up telegram HTML for display: keep <br>, <b>, <i>, <a>, strip the rest."""
    text = re.sub(r'<tg-emoji[^>]*>.*?</tg-emoji>', '', text if (text := raw_text) else '', flags=re.DOTALL)
    text = re.sub(r'<i class="emoji"[^>]*><b>([^<]*)</b></i>', r'\1', text)
    allowed = re.compile(r'<(?:/?(?:br|b|i|a|strong|em)\b[^>]*)>', re.I)
    parts = allowed.split(text)
    tags = allowed.findall(text)
    clean = ""
    for i, part in enumerate(parts):
        clean += re.sub(r'<[^>]+>', '', part)
        if i < len(tags):
            clean += tags[i]
    return clean.strip()


def truncate_text(html_text, max_chars=600):
    plain = strip_html(html_text)
    if len(plain) <= max_chars:
        return html_text, False
    cut = plain[:max_chars].rsplit(" ", 1)[0] + "..."
    return html_mod.escape(cut).replace("\n", "<br/>"), True


def build_card_html(post):
    media_html = ""
    if post["photo"]:
        media_html = f'<div class="review-card-media"><img src="{post["photo"]}" alt="Отзыв" loading="lazy" decoding="async"/></div>'
    elif post["video_thumb"]:
        media_html = f'''<div class="review-card-media review-card-video">
<img src="{post["video_thumb"]}" alt="Видео-отзыв" loading="lazy" decoding="async"/>
<div class="review-card-play">&#9654;</div>
</div>'''

    display_text = text_to_html(post["text"])
    display_text, was_truncated = truncate_text(display_text, 600)

    text_html = ""
    if display_text:
        text_html = f'<div class="review-card-text">{display_text}</div>'

    read_more = ""
    if was_truncated or post["has_media"]:
        read_more = f'<a class="review-card-link" href="{post["link"]}" target="_blank" rel="noopener noreferrer">Читать в Telegram</a>'

    meta_parts = []
    if post["views"]:
        meta_parts.append(f'<span>{post["views"]} views</span>')
    if post["date"]:
        meta_parts.append(f'<span>{post["date"]}</span>')
    meta_html = f'<div class="review-card-meta">{"&nbsp;·&nbsp;".join(meta_parts)}</div>' if meta_parts else ""

    return f'''            <div class="reviews-widget-cell review-card-static">
              <a class="review-card-inner" href="{post["link"]}" target="_blank" rel="noopener noreferrer">
                {media_html}
                {text_html}
                {meta_html}
              </a>
            </div>'''


def main():
    posts = []
    total = len(POST_IDS)
    for i, pid in enumerate(POST_IDS):
        sys.stderr.write(f"\r  Fetching post {pid} ({i+1}/{total})...")
        sys.stderr.flush()
        try:
            raw = fetch_embed(pid)
            post = extract_post(raw, pid)
            if post and (post["text"] or post["has_media"]):
                posts.append(post)
        except Exception as e:
            sys.stderr.write(f"\n  [WARN] Failed to fetch post {pid}: {e}\n")
        time.sleep(0.3)

    sys.stderr.write(f"\n  Scraped {len(posts)} posts.\n")

    cards_html = "\n".join(build_card_html(p) for p in posts)

    json.dump(posts, open("reviews_data.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    sys.stderr.write("  Saved reviews_data.json\n")

    print(cards_html)


if __name__ == "__main__":
    main()
