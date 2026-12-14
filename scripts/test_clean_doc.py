#!/usr/bin/env python3
"""Автотест учебного скрипта очистки clean_doc.py."""
from pathlib import Path
import tempfile

from clean_doc import clean_file, clean_text


def test_cleans_sensitive_and_preserves_engineering_numbers() -> None:
    sample = (
        'Заказчик: Иванов Иван Иванович\n'
        'Подрядчик: ООО «СтройТест-М» (ИНН 7701234567, КПП 770101001, ОГРН 1027700132195)\n'
        'Контакт: +7 (915) 123-45-67, test.engineer@example.ru\n'
        'Банк: р/с 40702810900000012345, БИК 044525225\n'
        'Бетон В25 F150 W6 — объём 142,5 м3, арматура А500С d12 — 11,8 т, СП 63.13330.2018.\n'
    )
    cleaned, stats = clean_text(sample)

    # Чувствительные поля удалены
    for forbidden in ("Иванов", "СтройТест-М", "7701234567", "770101001", "1027700132195", "915", "example.ru", "407028109", "044525225"):
        assert forbidden not in cleaned, f"Не очищено: {forbidden}"

    # Инженерный смысл и числа сохранены
    for preserved in ("В25 F150 W6", "142,5 м3", "А500С d12", "11,8 т", "СП 63.13330.2018"):
        assert preserved in cleaned, f"Повреждены инженерные данные: {preserved}"

    assert stats["inn"] == 1
    assert stats["email"] == 1
    assert stats["phone"] == 1
    assert stats["company"] == 1
    assert stats["fio_labeled"] == 1


def test_clean_file_roundtrip() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "doc.md"
        dst = Path(tmp) / "doc_clean.md"
        src.write_text("Ответственный: Петров П. П.\nПочта: p@test.ru\nПлита 220 мм, 48 м2.\n", encoding="utf-8")
        stats = clean_file(src, dst)
        out = dst.read_text(encoding="utf-8")
        assert "Петров" not in out
        assert "p@test.ru" not in out
        assert "Плита 220 мм, 48 м2." in out
        assert sum(stats.values()) == 2


if __name__ == "__main__":
    test_cleans_sensitive_and_preserves_engineering_numbers()
    test_clean_file_roundtrip()
    print("OK: all clean_doc tests passed")
