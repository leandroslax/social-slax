from copy import deepcopy
import pytest
from sqlalchemy import select
from app.db import SessionLocal
from app.intelligence.feeds import category_for, parse_feed
from app.intelligence.models import Source, Trend
from app.intelligence.service import diversify_editorial, ingest
from test_intelligence import seeded as seeded, rss


def test_top_one_preserved_with_no_hidden_or_rescored_items():
    rows = [
        {"id": "politics-1", "category": "Política", "editorial_score": 99},
        {"id": "politics-2", "category": "Política", "editorial_score": 98},
        {"id": "football", "category": "Futebol", "editorial_score": 96},
        {"id": "skate", "category": "Skate", "editorial_score": 90},
        {"id": "football-2", "category": "Futebol", "editorial_score": 80},
    ]
    before = deepcopy(rows)
    selected = diversify_editorial(rows)
    assert [r["id"] for r in selected[:3]] == ["politics-1", "football", "skate"]
    assert {r["id"] for r in selected} == {r["id"] for r in rows}
    assert rows == before and selected[0] is rows[0]
    assert selected[3]["id"] == "politics-2"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Deputados debatem eleições no Congresso Nacional", "Política"),
        ("Campeonato de futebol tem nova rodada", "Futebol"),
        ("Atletas de skate chegam a Florianópolis", "Skate"),
        ("UFSC apresenta concerto da orquestra", "Cultura"),
        ("Governo amplia atendimento no hospital municipal", "Saúde"),
        ("Pesquisa científica apresenta resultados", "Ciência"),
    ],
)
def test_topic_cues_are_not_partisan_preferences(text, expected):
    assert category_for(text) == expected


def test_diversity_api_and_category_filter_preserve_history(request):
    client = request.getfixturevalue("seeded")
    with SessionLocal() as db:
        source = db.get(Source, "one")
        titles = [
            "Deputados discutem eleições no Congresso Nacional",
            "Futebol reúne equipes em campeonato",
            "Skate recebe competição no litoral",
        ]
        for i, title in enumerate(titles):
            result = ingest(
                db,
                source,
                parse_feed(
                    rss(
                        title=title,
                        link=f"https://one.example.com/topic-{i}",
                        excerpt="Informações do evento.",
                    ),
                    source.feed_url,
                ),
            )
            assert result["created"] == 1
        db.commit()
        before = len(list(db.scalars(select(Trend))))
    regular = client.get("/api/radar/trends?region=Santa%20Catarina&limit=50").json()
    diverse = client.get(
        "/api/radar/trends?region=Santa%20Catarina&limit=50&diversify=true"
    ).json()
    assert regular["items"][0]["id"] == diverse["items"][0]["id"]
    assert {i["id"] for i in regular["items"]} == {i["id"] for i in diverse["items"]}
    assert len({i["category"] for i in diverse["items"][:3]}) == 3
    assert diverse["ranking_mode"] == "editorial_diverse"
    politics = client.get(
        "/api/radar/trends?category=Pol%C3%ADtica&diversify=true"
    ).json()
    assert politics["items"] and all(
        i["category"] == "Política" for i in politics["items"]
    )
    with SessionLocal() as db:
        assert len(list(db.scalars(select(Trend)))) == before
        # Existing stored labels may predate the new classifier; never rewrite history.
        item = db.get(Trend, politics["items"][0]["id"])
        item.category = "Geral"
        db.commit()
    detail = client.get("/api/radar/trends/" + politics["items"][0]["id"]).json()
    converted = client.post(
        "/api/radar/trends/" + detail["id"] + "/convert",
        json={"fingerprint": detail["fingerprint"]},
    )
    assert converted.status_code == 201
    from app.models import Brief

    with SessionLocal() as db:
        assert db.get(Brief, converted.json()["brief_id"]).category == "Política"
        assert db.get(Trend, detail["id"]).category == "Geral"


def test_only_one_category_falls_back_without_inventing_news():
    rows = [{"id": str(i), "category": "Política"} for i in range(5)]
    assert diversify_editorial(rows) == rows
    assert diversify_editorial([]) == []
