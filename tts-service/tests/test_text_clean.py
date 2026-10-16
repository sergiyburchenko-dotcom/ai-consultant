"""Unit tests for TTS text cleanup (no model needed)."""
from services.text_clean import clean_text_for_tts


def test_bold_and_headers_removed():
    out = clean_text_for_tts("## Вступ\n**Важливо:** подайте заяву")
    assert "**" not in out and "##" not in out
    assert "Вступ" in out and "подайте заяву" in out


def test_links_become_plain_text():
    out = clean_text_for_tts("Деталі на [сайті](https://start.karazin.ua/) та https://karazin.ua/")
    assert "http" not in out and "[" not in out
    assert "сайті" in out


def test_lists_and_brackets_unwrapped():
    out = clean_text_for_tts("- Паспорт\n1. Заява\nспеціальність [F3] (денна)")
    assert out.startswith("Паспорт")
    assert "*" not in out and "(" not in out
    assert "F3" in out and "денна" in out


def test_slash_and_emoji():
    out = clean_text_for_tts("бакалавр/магістр 🎓")
    assert "/" not in out and "🎓" not in out
    assert "бакалавр" in out and "магістр" in out


def test_prosody_punctuation_kept():
    out = clean_text_for_tts("Привіт! Як справи? Все добре — чекаємо.")
    assert out == "Привіт! Як справи? Все добре — чекаємо."


def test_empty_after_cleanup():
    assert clean_text_for_tts("** ## []()") == ""
    assert clean_text_for_tts("") == ""
