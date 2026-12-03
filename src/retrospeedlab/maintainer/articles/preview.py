from base64 import b64encode
from html import escape

from markdown_it import MarkdownIt

from retrospeedlab.maintainer.articles.writer import COVER, Draft

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>{title}</title>
<style>
body{{max-width:46rem;margin:2rem auto;padding:0 1rem;font:1.05rem/1.65 Georgia,serif;color:#1d171c;background:#fff8e8}}
img{{max-width:100%;height:auto;border-radius:.5rem}} table{{border-collapse:collapse}}
td,th{{border:1px solid #c8bda9;padding:.3rem .6rem}} pre{{overflow:auto;background:#f1e7cf;padding:1rem}}
aside{{white-space:pre-wrap;background:#fff;border:1px solid #c8bda9;border-radius:.5rem;padding:1rem}}
</style>
<img src="{cover}" alt="{cover_alt}"><h1>{title}</h1><p><em>{description}</em></p>
{article}
<hr><h2>LinkedIn text</h2><aside>{linkedin}</aside></html>"""


def data_uri(media_type: str, data: bytes) -> str:
    return f"data:{media_type};base64,{b64encode(data).decode()}"


def preview(draft: Draft, files: dict[str, bytes]) -> bytes:
    article = MarkdownIt("commonmark").enable("table").render(draft.markdown)
    for name in draft.figures:
        article = article.replace(f'src="/blog/{draft.slug}/{name}"', f'src="{data_uri("image/png", files[name])}"')
    page = PAGE.format(
        title=escape(draft.title),
        description=escape(draft.description),
        cover=data_uri("image/jpeg", files[COVER]),
        cover_alt=escape(draft.cover_alt),
        article=article,
        linkedin=escape(draft.linkedin),
    )
    return page.encode()
