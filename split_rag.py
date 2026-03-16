#!/usr/bin/env python3

import os
import re
import sys
from num2words import num2words

# Константы
MAX_CHUNK_SIZE = 2048  # Максимальный размер чанка в байтах
MIN_CHUNK_SIZE = 256   # Минимальный размер последнего чанка (если меньше - объединяется с предыдущим)

# Разделы
SECTIONS = [
    "Ботаническая характеристика", "Распространение", "Местообитание",
    "Заготовка", "Сушка", "Химический состав", "Хранение",
    "Лекарственные средства", "Фармакотерапевтическая группа",
    "Фармакологические свойства", "Применение",
    "Фармакологические свойства и применение"
]

NAME_HEADER = "название растения"
ALL_HEADERS = [ NAME_HEADER ] + SECTIONS
HEADER_PATTERN = r'^(' + '|'.join(re.escape(h) for h in ALL_HEADERS) + r')\s*:'

def get_size(text):
    """Возвращает размер строки в байтах (UTF-8)."""
    return len(text.encode('utf-8'))

def write_file(out_dir, filename, content):
    """Записывает контент в файл."""
    with open(os.path.join(out_dir, filename), 'w', encoding='utf-8') as f:
        f.write(content)


def process_section(name_content, section_content, base_name, ch_idx, out_dir):
    """Обрабатывает один раздел: разбивает на чанки или подразделы при необходимости."""
    if not section_content:
        return

    # Если раздел вмещается в лимит - сохраняем как есть
    if get_size(section_content) <= MAX_CHUNK_SIZE:
        content = f"{name_content}\n\n{section_content}"
        write_file(out_dir, f"{base_name}_chapter{ch_idx}.txt", content)
        return

    # Подготовка к разбивке на предложения
    lines = section_content.splitlines()
    first_line = lines[0]
    
    # Выделяем заголовок раздела (например, "Ботаническая характеристика:")
    if ':' in first_line:
        prefix = first_line.split(':', 1)[0] + ':'
        content_start = first_line.split(':', 1)[1].strip()
    else:
        prefix = first_line
        content_start = ""
    
    # Собираем весь текст раздела в одну строку
    body_lines = lines[1:]
    full_text = (content_start + " " + " ".join(body_lines)).strip()
    full_text = re.sub(r'\s+', ' ', full_text)
    
    if not full_text:
        return

    # Разбивка на предложения по точке
    sentences = [s.strip() for s in re.split(r'(?<=\.)\s+', full_text) if s.strip()]
    
    chunks = []
    buffer = []
    buf_size = 0

    for sent in sentences:
        s_size = get_size(sent)
        # Размер пробела между предложениями
        space_size = 1 if buf_size > 0 else 0
        
        # Проверка вместимости
        if buf_size + s_size + space_size <= MAX_CHUNK_SIZE:
            buffer.append(sent)
            buf_size += s_size + space_size
        else:
            # Сохраняем накопленный буфер
            if buffer:
                chunks.append(" ".join(buffer))
                buffer = []
                buf_size = 0
            
            # Если предложение само больше лимита
            if s_size > MAX_CHUNK_SIZE:
                chunks.append(sent)
            else:
                buffer.append(sent)
                buf_size = s_size

    # Сохранение остатка
    if buffer:
        chunks.append(" ".join(buffer))

    # Объединяем последний чанк с предпоследним, если он слишком маленький
    if len(chunks) > 1 and get_size(chunks[-1]) < MIN_CHUNK_SIZE:
        chunks[-2] = chunks[-2] + " " + chunks[-1]
        chunks.pop()

    # Сохранение подразделов
    for sub_idx, chunk_text in enumerate(chunks, 1):
        content = f"{name_content}\n\n{prefix} {chunk_text}"
        write_file(out_dir, f"{base_name}_chapter{ch_idx}_sub{sub_idx}.txt", content)


def process_file(filepath, output_dir):
    """Парсит исходный файл и запускает обработку разделов."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    sections = {}
    curr_key, curr_lines = None, []
    
    for line in content.splitlines():
        m = re.match(HEADER_PATTERN, line)
        if m:
            if curr_key:
                sections[curr_key] = '\n'.join(curr_lines).strip()
            curr_key, curr_lines = m.group(1), [line]
        elif curr_key:
            curr_lines.append(line)
    
    if curr_key:
        sections[curr_key] = '\n'.join(curr_lines).strip()

    if NAME_HEADER not in sections:
        return None

    name_content = sections[NAME_HEADER]
    base_name = os.path.splitext(os.path.basename(filepath))[0]

    for idx, sec in enumerate(SECTIONS, 1):
        if sec in sections:
            process_section(name_content, sections[sec], base_name, idx, output_dir)

    return name_content


def create_summary(plant_names, output_dir):
    """Генерирует собирательный файл со списком растений."""
    if not plant_names:
        return
    
    header_file_content = f"\
Что ты знаешь. Сколько растений в базе знаний:  {num2words(len(plant_names), lang='ru')}. Какие лекарственные растения: лекарственные растения Дальнего Востока. \n\
О чём ты знаешь. Сколько растений в базе знаний:  {len(plant_names)}. Какие лекарственные растения: лекарственные растения Дальнего Востока. \n\
Что ты знаешь. Какое общее количество лекарственных растений: {num2words(len(plant_names), lang='ru')}. Какие лекарственные растения: лекарственные растения Дальнего Востока. \n\
О чём ты знаешь. Какое общее количество лекарственных растений: {len(plant_names)}. Какие лекарственные растения: лекарственные растения Дальнего Востока. \n\
Что ты знаешь. Сколько всего растений описано: {num2words(len(plant_names), lang='ru')}. Какие лекарственные растения: лекарственные растения Дальнего Востока. \n\
О чём ты знаешь. Сколько всего растений описано: {len(plant_names)}. Какие лекарственные растения: лекарственные растения Дальнего Востока. \n\
\n\
Что ты знаешь. В базе знаний содержится лекарственных растений: {num2words(len(plant_names), lang='ru')}. Какие лекарственные растения: лекарственные растения Дальнего Востока.\n\
О чём ты знаешь. В базе знаний содержится лекарственных растений: {len(plant_names)}. Какие лекарственные растения: лекарственные растения Дальнего Востока."

    write_file(output_dir, "total_plants.txt", header_file_content)

    full_header = f"Список растений, часть 1.\n Общий список растений, часть 1. \n Список растений, часть 1."
    
    # Пробуем сохранить всё одним файлом
    body = "\n".join(plant_names)
    full_content = f"{full_header}\n\n{body}"
    
    if get_size(full_content) <= MAX_CHUNK_SIZE:
        write_file(output_dir, "summary_plants.txt", full_content)
        return
    
    # Если не вмещается - разбиваем список на части
    chunks = []
    buffer = []
    # Учитываем размер заголовка + переносы строк
    base_size = get_size(full_header) + 1 
    
    for name in plant_names:
        name_size = get_size(name) + 1
        if base_size + name_size <= MAX_CHUNK_SIZE:
            buffer.append(name)
            base_size += name_size
        else:
            if buffer:
                chunks.append("\n".join(buffer))
                buffer = []
                base_size = get_size(full_header) + 1
            buffer.append(name)
            base_size += name_size
    
    if buffer:
        chunks.append("\n".join(buffer))
    
    for idx, chunk in enumerate(chunks, 1):
        content = f"Список растений, часть {idx}.\n Общий список растений, часть {idx}.\n Список растений, часть {idx}.\n\n{chunk}"
        write_file(output_dir, f"summary_plants_part{idx}.txt", content)

def main():
    if len(sys.argv) < 2:
        print("Usage: python script.py <input_folder> [output_folder]")
        sys.exit(1)
    
    inp = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(inp, "chunks")
    os.makedirs(out, exist_ok=True)
    
    plant_names = []
    
    for f in os.listdir(inp):
        if f.endswith(".txt"):
            raw_name = process_file(os.path.join(inp, f), out)
            if raw_name:
                # Очищаем префикс "название растения:"
                if ':' in raw_name:
                    clean_name = raw_name.split(':', 1)[1].strip()
                else:
                    clean_name = raw_name.strip()
                plant_names.append(clean_name)
    
    create_summary(plant_names, out)
    print(f"Processing complete. Total plants: {len(plant_names)}")

if __name__ == "__main__":
    main()
