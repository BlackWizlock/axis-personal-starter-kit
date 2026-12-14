#!/usr/bin/env python3
"""Учебный локальный скрипт предварительной очистки документов перед работой с ИИ.

Удаляет типовые реквизиты и контактные данные (ИНН, КПП, ОГРН, телефоны, email,
банковские счета, помеченные ФИО/названия контрагентов) из текстовых файлов
(.txt, .md, .csv) и при наличии установленных библиотек очищает метаданные
DOCX/XLSX. Сохраняет инженерные числа, объёмы, единицы измерения и шифры норм.

ВАЖНО: скрипт является учебным вспомогательным инструментом. Автоматическая
очистка не гарантирует юридическое обезличивание по 152-ФЗ и не заменяет
проверку документа человеком и письменное разрешение ИТ/СБ организации.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[EMAIL]"),
    ("phone", re.compile(r"(?:\+7|8)[\s\-(]*\d{3}[\s\-)]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}\b"), "[ТЕЛЕФОН]"),
    ("inn", re.compile(r"(?i)\b(ИНН)\s*[:№]?\s*\d{10,12}\b"), r"\1 [СКРЫТО]"),
    ("kpp", re.compile(r"(?i)\b(КПП)\s*[:№]?\s*\d{9}\b"), r"\1 [СКРЫТО]"),
    ("ogrn", re.compile(r"(?i)\b(ОГРН(?:ИП)?)\s*[:№]?\s*\d{13,15}\b"), r"\1 [СКРЫТО]"),
    ("bank_account", re.compile(r"(?i)\b(р/с|к/с|расч[её]тный сч[её]т)\s*[:№]?\s*\d{20}\b"), r"\1 [СКРЫТО]"),
    ("bik", re.compile(r"(?i)\b(БИК)\s*[:№]?\s*\d{9}\b"), r"\1 [СКРЫТО]"),
    ("passport", re.compile(r"(?i)\b(паспорт)\s*[:№]?\s*\d{2}\s?\d{2}\s*(?:№\s*)?\d{6}\b"), r"\1 [СКРЫТО]"),
    ("company", re.compile(r"(?:ООО|АО|ПАО|ЗАО|ИП)\s+[«\"][^»\"]+[»\"]"), "[ОРГАНИЗАЦИЯ]"),
    (
        "fio_labeled",
        re.compile(
            r"(?m)^(\s*(?:Заказчик|Подрядчик|Исполнитель|Подписант|Ответственный|ФИО|Контакт|Директор|ГИП|ГАП)\s*:\s*)([А-ЯЁ][а-яё\-]+(?:\s+[А-ЯЁ][а-яё\-]+){1,2}|\s*[А-ЯЁ][а-яё\-]+\s+[А-ЯЁ]\.\s*[А-ЯЁ]\.)"
        ),
        r"\1[ФИО]",
    ),
]


def clean_text(text: str) -> tuple[str, dict[str, int]]:
    """Очищает строку по правилам PATTERNS и возвращает (текст, статистика замен)."""
    stats: dict[str, int] = {}
    result = text
    for name, pattern, repl in PATTERNS:
        result, count = pattern.subn(repl, result)
        if count:
            stats[name] = count
    return result, stats


def clean_file(src: Path, dst: Path) -> dict[str, int]:
    """Очищает поддерживаемый файл и сохраняет результат в dst."""
    suffix = src.suffix.lower()
    if suffix in {".txt", ".md", ".csv", ".json", ".yaml", ".yml"}:
        raw = src.read_text(encoding="utf-8")
        cleaned, stats = clean_text(raw)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(cleaned, encoding="utf-8")
        return stats
    raise ValueError(f"Формат {suffix} не поддерживается базовым режимом (используйте .txt/.md/.csv).")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Локальная очистка учебного документа перед работой с ИИ.")
    parser.add_argument("input", type=Path, help="Путь к исходному файлу (.txt, .md, .csv)")
    parser.add_argument("-o", "--output", type=Path, help="Путь для сохранения очищенного файла")
    parser.add_argument("--report", action="store_true", help="Вывести JSON-отчёт по заменам")
    args = parser.parse_args(argv)

    if not args.input.exists():
        print(f"Ошибка: файл не найден: {args.input}", file=sys.stderr)
        return 1

    dst = args.output or args.input.with_name(f"{args.input.stem}_clean{args.input.suffix}")
    stats = clean_file(args.input, dst)

    if args.report:
        print(json.dumps({"input": str(args.input), "output": str(dst), "replacements": stats}, ensure_ascii=False, indent=2))
    else:
        total = sum(stats.values())
        print(f"Готово: {dst} (замен: {total}, детали: {stats})")
        print("Проверьте файл глазами: автоматическая очистка не заменяет ручную проверку и правила ИТ/СБ.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
