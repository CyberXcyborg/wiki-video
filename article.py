"""Link -> clean article text + free-to-use photos."""
import html, io, json, re, urllib.parse, urllib.request
from html.parser import HTMLParser
UA = {"User-Agent": "wiki-video/1.0 (personal offline video tool)"}
FREE = re.compile(r"^(public domain|pd\b|cc0|cc[ -]by[ -]\d|attribution$|copyrighted free use|no restrictions)", re.I)  # no ShareAlike / NC / ND

def get(url, limit=25_000_000):
    if urllib.parse.urlparse(url).scheme not in ("http", "https"): raise SystemExit("Please give a normal http(s) link.")
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r: return r.read(limit), r.headers.get_content_charset() or "utf-8"

def strip(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def wikipedia(host, title):
    api = f"https://{host}/w/api.php?format=json&formatversion=2&action=query&redirects=1&titles={urllib.parse.quote(title)}"
    q = json.loads(get(api + "&prop=extracts|pageimages&explaintext=1&piprop=name")[0])["query"]["pages"][0]
    if q.get("missing") or not q.get("extract"): raise SystemExit(f"Wikipedia has no article called '{title}'.")
    text = re.split(r"\n=+ *(See also|References|Notes|Further reading|External links|Bibliography) *=+", q["extract"])[0]
    im = json.loads(get(api + "&generator=images&gimlimit=max&prop=imageinfo&iiprop=url|extmetadata|size|mime&iiurlwidth=1280")[0])
    photos = []
    for p in im.get("query", {}).get("pages", []):
        i = (p.get("imageinfo") or [{}])[0]; m = {k: strip(str(v.get("value", ""))) for k, v in i.get("extmetadata", {}).items()}
        if i.get("mime") not in ("image/jpeg", "image/png") or min(i["width"], i["height"]) < 450 or not .45 < i["width"]/i["height"] < 2.2: continue
        if not FREE.match(m.get("LicenseShortName", "")): continue
        name = re.sub(r"^\w+:|\.\w+$", "", p["title"]); d = m.get("ImageDescription", "")
        if re.search(r"\b(map|diagram|chart|graph|logo|icon|plot|screenshot|signature|coat of arms)\b", name + " " + d[:80], re.I): continue
        photos.append(dict(caption=(name + ". " + d)[:170], url=i.get("thumburl") or i["url"], page=i["descriptionurl"], artist=(m.get("Artist") or "unknown")[:90], license=m["LicenseShortName"], lead=p["title"].split(":", 1)[1].replace(" ", "_") == q.get("pageimage")))
    photos.sort(key=lambda p: not p["lead"])
    return dict(title=q["title"], text=text, photos=photos[:24], credit=f'Text facts: Wikipedia, "{q["title"]}" (CC BY-SA 4.0)')

class Paragraphs(HTMLParser):
    KEEP, SKIP = {"p", "h1", "h2", "h3", "li", "blockquote"}, {"script", "style", "nav", "footer", "aside", "form", "header", "noscript"}
    def __init__(s): super().__init__(); s.out, s.buf, s.skip, s.on, s.title, s.t = [], [], 0, 0, "", False
    def handle_starttag(s, t, a):
        if t in s.SKIP: s.skip += 1
        elif t in s.KEEP: s.flush(); s.on = 1
        s.t = t == "title"
    def handle_endtag(s, t):
        if t in s.SKIP: s.skip = max(0, s.skip-1)
        elif t in s.KEEP: s.flush(); s.on = 0
        s.t = False
    def handle_data(s, d):
        if s.t: s.title += d
        elif s.on and not s.skip: s.buf.append(d)
    def flush(s):
        x = re.sub(r"\s+", " ", "".join(s.buf)).strip(); s.buf = []
        if len(x) > 60: s.out.append(x)

def load(url):
    if "://" not in url: url = "https://" + url
    u = urllib.parse.urlparse(url)
    if u.netloc.endswith("wikipedia.org") and "/wiki/" in u.path:
        a = wikipedia(u.netloc.replace(".m.", "."), urllib.parse.unquote(u.path.split("/wiki/")[1]))
    else:
        raw, cs = get(url); p = Paragraphs(); p.feed(raw.decode(cs, "replace")); p.flush()
        name = re.split(r" [|–—-] ", strip(p.title))[0] or u.netloc
        a = dict(title=name, text="\n".join(p.out), photos=[], credit=f'Facts: "{name}", {u.netloc}')
    if len(a["text"]) < 900: raise SystemExit("I could not read enough text on that page (it may need a login or JavaScript). Try another link.")
    return a | {"url": url}
