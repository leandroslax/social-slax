"""Phase 4.4: cards must follow sentence boundaries and never be punctuation-only."""

from app.production35.design38 import card_texts


def test_cards_end_on_sentence_boundaries():
    text = (
        "Primeira frase curta. Segunda frase com mais palavras para preencher. "
        "Terceira frase final do trecho."
    )
    cards = card_texts(text, 3)
    assert len(cards) == 3
    assert all(card.strip().endswith(".") for card in cards)
    assert all(any(ch.isalnum() for ch in card) for card in cards)


def test_no_punctuation_only_card():
    text = "Palavras aqui . mais palavras depois . fim do trecho sintético"
    for cards in (2, 3, 4):
        result = card_texts(text, cards)
        assert result
        assert all(any(ch.isalnum() for ch in card) for card in result)


def test_short_text_returns_single_card():
    assert card_texts("Texto curto.", 5) == ["Texto curto."]


def test_empty_text_returns_no_cards():
    assert card_texts("   ", 3) == []
