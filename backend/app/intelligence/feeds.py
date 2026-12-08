import hashlib
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException

from .fetch import FetchError, validate_url

STOP = set(
    "a o os as de da do das dos e em na no nas nos para por com um uma que se ao aos nesta neste sobre".split()
)


def normalized(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFKD", text.lower())
        if not unicodedata.combining(c)
    )


def words(text):
    return {
        w
        for w in re.findall(r"[a-z0-9]+", normalized(text))
        if w not in STOP and len(w) > 2
    }


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def plain(value, length):
    parser = PlainText()
    parser.feed(value or "")
    return " ".join(" ".join(parser.parts).split())[:length]


def canonical_url(value):
    parsed, host = validate_url(value)
    query = [
        (k, v)
        for k, v in parse_qsl(parsed.query)
        if not k.lower().startswith("utm_") and k.lower() not in ("fbclid", "gclid")
    ]
    return urlunsplit(
        ("https", host, parsed.path.rstrip("/") or "/", urlencode(sorted(query)), "")
    )


def parse_date(value):
    if not value:
        return None, "missing_date"
    try:
        try:
            dt = parsedate_to_datetime(value)
        except (ValueError, TypeError):
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if not dt.tzinfo:
            return None, "ambiguous_date"
        dt = dt.astimezone(timezone.utc)
        if dt > datetime.now(timezone.utc) + timedelta(minutes=10):
            return None, "future_date"
        return dt, None
    except (ValueError, TypeError, OverflowError):
        return None, "invalid_date"


def parse_feed(body, source_url):
    if len(body) > 524288:
        raise FetchError("body_too_large")
    try:
        root = ElementTree.fromstring(body)
    except (ElementTree.ParseError, DefusedXmlException):
        raise FetchError("invalid_xml") from None
    if root.tag.rsplit("}", 1)[-1] not in ("rss", "feed", "RDF"):
        raise FetchError("not_a_feed")
    articles = []
    for node in list(root.iter()):
        if node.tag.rsplit("}", 1)[-1] not in ("item", "entry"):
            continue
        fields = {}
        for child in node:
            key = child.tag.rsplit("}", 1)[-1]
            if key == "link" and child.attrib.get("rel", "alternate") == "alternate":
                fields["link"] = child.attrib.get("href") or child.text or ""
            elif key not in fields:
                fields[key] = child.text or ""
        try:
            url = canonical_url(fields.get("link", ""))
            # Syndicated external articles may be linked, but never fetched implicitly.
            if urlsplit(url).hostname != urlsplit(source_url).hostname:
                continue
        except FetchError:
            continue
        title = plain(fields.get("title", ""), 300)
        if len(title) < 8:
            continue
        excerpt = plain(
            fields.get("description")
            or fields.get("summary")
            or fields.get("encoded")
            or fields.get("content", ""),
            500,
        )
        published, warning = parse_date(
            fields.get("pubDate")
            or fields.get("published")
            or fields.get("updated")
            or fields.get("date")
        )
        articles.append(
            {
                "url": url,
                "title": title,
                "excerpt": excerpt,
                "published_at": published,
                "date_warning": warning,
                "content_hash": hashlib.sha256(
                    (title + "\n" + excerpt).encode()
                ).hexdigest(),
            }
        )
        if len(articles) == 30:
            break
    return articles


def category_for(text):
    text = normalized(text)
    # Topic cues, never party/candidate preferences or popularity predictions.
    categories = [
        ("Futebol", ("futebol", "brasileirao", "libertadores", "copa do mundo")),
        ("Skate", ("skate", "skatista")),
        (
            "Economia",
            (
                "inflacao",
                "economia",
                "taxa selic",
                "produto interno bruto",
                "desemprego",
            ),
        ),
        (
            "Segurança",
            ("seguranca publica", "policia", "homicidio", "operacao policial"),
        ),
        ("Entretenimento", ("cinema", "streaming", "celebridade", "serie de tv")),
        ("Saúde", ("saude", "vacina", "hospital")),
        ("Meio ambiente", ("chuva", "temporal", "clima", "defesa civil")),
        ("Cultura", ("cultura", "concerto", "teatro", "festival", "orquestra")),
        ("Tecnologia", ("tecnolog", "inteligencia artificial", "software")),
        ("Ciência", ("ciencia", "cientific", "pesquisa cientifica")),
        ("Educação", ("educacao", "escola", "universidade", "ufsc")),
        ("Esportes", ("esporte", "atletismo", "surfe", "voleibol", "basquete")),
    ]
    for category, patterns in categories:
        if any(pattern in text for pattern in patterns):
            return category
    if re.search(
        r"\b(eleic(?:ao|oes)|eleitoral|eleitorais|deputad[oa]s?|senador(?:es|a|as)?|partidari[oa]s?|congresso nacional|senado federal|camara dos deputados|assembleia legislativa|partidos? politicos?)\b",
        text,
    ):
        return "Política"
    return "Geral"


REGIONS = [
    "Acre",
    "Alagoas",
    "Amapá",
    "Amazonas",
    "Bahia",
    "Ceará",
    "Distrito Federal",
    "Espírito Santo",
    "Goiás",
    "Maranhão",
    "Mato Grosso do Sul",
    "Mato Grosso",
    "Minas Gerais",
    "Pará",
    "Paraíba",
    "Paraná",
    "Pernambuco",
    "Piauí",
    "Rio de Janeiro",
    "Rio Grande do Norte",
    "Rio Grande do Sul",
    "Rondônia",
    "Roraima",
    "Santa Catarina",
    "São Paulo",
    "Sergipe",
    "Tocantins",
]
CATEGORIES = [
    "Brasil",
    "Política",
    "Economia",
    "Tecnologia",
    "Segurança",
    "Saúde",
    "Educação",
    "Meio ambiente",
    "Entretenimento",
    "Esportes",
    "Notícias regionais",
    "Tendências e assuntos virais",
]


def region_for(text, default):
    value = normalized(text)
    if any(p in value for p in ("florianopolis", "floripa")):
        return "Florianópolis"
    matches = [
        r
        for r in REGIONS
        if r != "Pará" and re.search(r"\b" + re.escape(normalized(r)) + r"\b", value)
    ]
    # Multiple states imply broader coverage; ambiguous places never invent a UF.
    if len(matches) == 1:
        return matches[0]
    if re.search(r"\b(?:no estado do para|estado do para)\b", value):
        return "Pará"
    return default
