import argparse
import datetime
import fnmatch
import html
import os
import sys
import time
import locale
from pathlib import Path
from string import Template

program_name = "code-knot"
version_major = 0
version_minor = 1

# Встроенный черный список расширений и папок (уровень защиты 1)
DEFAULT_IGNORE_PATTERNS = [
    # Папки
    "*.git*", "*__pycache__*", "*.idea*", "*.vscode*", "*node_modules*", "*venv*", "*.metadata*",
    # Архивы
    "*.zip", "*.rar", "*.7z", "*.tar", "*.gz", "*.bz2",
    # Исполняемые файлы и библиотеки
    "*.exe", "*.dll", "*.so", "*.dylib", "*.bin", "*.msi", "*.obj", "*.o", "*.a", "*.lib",
    # Изображения и шрифты
    "*.png", "*.jpg", "*.jpeg", "*.gif", "*.ico", "*.bmp", "*.svg", "*.ttf", "*.woff", "*.woff2",
    # Документы и медиа
    "*.pdf", "*.doc", "*.docx", "*.xls", "*.xlsx", "*.mp3", "*.mp4", "*.avi", "*.mkv",
    # Базы данных и кэш
    "*.db", "*.sqlite", "*.sqlite3", "*.pyc", "*.pyo", "*.pyd", ".DS_Store"
]

def parse_gitignore(input_dir):
    """Считывает простые правила из .gitignore, если он существует."""
    patterns = []
    gitignore_path = Path(input_dir) / ".gitignore"
    if gitignore_path.exists():
        try:
            with open(gitignore_path, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    line = line.strip()
                    # Пропускаем пустые строки и комментарии
                    if line and not line.startswith("#"):
                        # Если правило описывает папку (например, "build/"),
                        # превращаем его в маску для fnmatch
                        if line.endswith("/"):
                            patterns.append(f"*{line}*")
                            patterns.append(line[:-1])
                        else:
                            patterns.append(f"*{line}*")
                            patterns.append(line)
        except Exception:
            pass  # Если не удалось прочитать, просто игнорируем
    return patterns

def is_binary_file(file_path):
    """Проверяет файл на наличие нулевого байта в начале (уровень защиты 2)."""
    try:
        with open(file_path, "rb") as f:
            chunk = f.read(1024)
            if b"\x00" in chunk:
                return True
    except Exception:
        return True  # Если файл нельзя открыть на чтение, считаем его бинарным/недоступным
    return False

def matches_any_pattern(filename, patterns):
    """Проверяет, подходит ли имя файла или путь под какую-либо маску."""
    for pattern in patterns:
        if fnmatch.fnmatch(filename, pattern) or fnmatch.fnmatch(os.path.basename(filename), pattern):
            return True
    return False

def generate_html(title, code_blocks, args, current_timestamp):
    """Формирует итоговый HTML-файл на основе шаблона string.Template."""
    html_template = Template("""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>${project_title}</title>
    <style>
        body {
            background-color: ${bg_color};
            color: ${text_color};
            font-family: sans-serif;
            margin: 0;
            padding: 20px;
        }
        .header {
            text-align: center;
            margin-bottom: 30px;
            color: ${title_color};
        }
        .toc-container {
            margin-bottom: 40px;
            padding: 15px;
            border: 1px solid rgba(128, 128, 128, 0.3);
            border-radius: 4px;
            background-color: rgba(128, 128, 128, 0.05);
        }
        .toc-title {
            font-weight: bold;
            margin-bottom: 10px;
            color: ${text_color};
        }
        .toc-list {
            margin: 0;
            padding-left: 20px;
            font-family: monospace;
            font-size: 14px;
        }
        .toc-item a {
            color: ${title_color};
            text-decoration: none;
        }
        .toc-item a:hover {
            text-decoration: underline;
        }
        .file-container {
            margin-bottom: ${margin_bottom}px;
            border: 1px solid rgba(128, 128, 128, 0.2);
            border-radius: 4px;
            padding: 15px;
            background-color: rgba(128, 128, 128, 0.03);
        }
        .file-path {
            font-family: monospace;
            font-weight: bold;
            color: ${title_color};
            margin-bottom: 10px;
            border-bottom: 1px solid rgba(128, 128, 128, 0.2);
            padding-bottom: 5px;
        }
        .code-table {
            border-collapse: collapse;
            width: 100%;
            font-family: ${font_family};
            font-size: 14px;
            line-height: 1.5;
            white-space: pre;
        }
        .line-num {
            text-align: right;
            padding-right: 15px;
            color: rgba(128, 128, 128, 0.6);
            user-select: none;
            width: 1%;
            white-space: nowrap;
            border-right: 1px solid rgba(128, 128, 128, 0.2);
        }
        .code-cell {
            padding-left: 15px;
            text-align: left;
        }
        .code-raw {
            font-family: ${font_family};
            font-size: 14px;
            line-height: 1.5;
            white-space: pre-wrap;
            word-wrap: break-word;
            margin: 0;
        }
        .footer {
            text-align: center;
            margin-top: 50px;
            font-size: 11px;
            font-style: italic;
            color: rgba(128, 128, 128, 0.5);
            font-family: sans-serif;
            user-select: none;
        }        
    </style>
</head>
<body>
    <div class="header">
        <h1>${project_title}</h1>
    </div>
    
    ${toc_block}
    
    ${content}

    <div class="footer">Generated by ${prog_name} ${v_major}.${v_minor} on ${timestamp}</div>    
</body>
</html>
""")

    # Генерируем оглавление (TOC), если включен соотв. флаг
    toc_block = ""
    if args.add_toc and code_blocks:
        toc_items = []
        for idx, (file_path, _) in enumerate(code_blocks):
            # Создаем безопасный ID для ссылки (заменяем спецсимволы на дефисы)
            file_id = f"file-{idx}"
            safe_path = html.escape(file_path)
            toc_items.append(f'<li class="toc-item"><a href="#{file_id}">{safe_path}</a></li>')
        
        toc_block = (
            '<div class="toc-container">\n'
            '    <div class="toc-title">Files:</div>\n'
            '    <ul class="toc-list">\n'
            + "\n".join(toc_items) +
            '\n    </ul>\n'
            '</div>\n'
        )

    blocks_html = []
    margin_px = args.spacing * 22

    # Собираем сами блоки с кодом
    for idx, (file_path, lines) in enumerate(code_blocks):
        file_id = f"file-{idx}"
        safe_path = html.escape(file_path)
        
        # Добавляем id="file-X" к контейнеру, чтобы на него вела ссылка из оглавления
        block = f'<div class="file-container" id="{file_id}">\n<div class="file-path">{safe_path}</div>\n'
        
        if args.line_numbers:
            block += '<table class="code-table">\n'
            for line_idx, line in enumerate(lines, 1):
                safe_line = html.escape(line.rstrip('\r\n'))
                block += f'<tr><td class="line-num">{line_idx}</td><td class="code-cell">{safe_line}</td></tr>\n'
            block += '</table>\n'
        else:
            block += '<pre class="code-raw">'
            for line in lines:
                block += html.escape(line)
            block += '</pre>\n'
            
        block += '</div>\n'
        blocks_html.append(block)

    return html_template.substitute(
        project_title=html.escape(title),
        bg_color=args.bg_color,
        text_color=args.text_color,
        title_color=args.title_color,
        font_family=args.font_family,
        margin_bottom=margin_px,
        toc_block=toc_block,
        content="".join(blocks_html),
        prog_name=html.escape(program_name),
        v_major=version_major,
        v_minor=version_minor,
        timestamp=html.escape(current_timestamp)
    )


def generate_txt(title, code_blocks, args, current_timestamp):
    """Формирует итоговый текстовый файл."""
    separator = "=" * 80 + "\n"
    spacing_lines = "\n" * args.spacing
    
    content = f"PROJECT: {title}\n" + separator + "\n"
    
    for file_path, lines in code_blocks:
        content += f"FILE: {file_path}\n" + separator
        
        for idx, line in enumerate(lines, 1):
            if args.line_numbers:
                content += f"{idx:5}: {line}"
            else:
                content += line
                
        if not content.endswith('\n'):
            content += '\n'
        content += separator + spacing_lines
    
    footer_separator = "-" * 80 + "\n"
    content += "\n\n"
    content += footer_separator
    content += f"Generated by {program_name} {version_major}.{version_minor} on {current_timestamp}\n"
            
    return content

def main():

    global program_name, version_major, version_minor

    print(f"{program_name} {version_major}.{version_minor}")

    # Настройка парсера аргументов командной строки
    parser = argparse.ArgumentParser(description="Объединение исходных кодов проекта в один файл.")
    
    #parser.add_argument("-i", "--input", default=".", help="Путь к папке проекта (по умолчанию: текущая).")
    parser.add_argument("folder", help="Путь к папке проекта.")
    parser.add_argument("-i", "--include", default="", help="Маски включаемых файлов через запятую (например: *.h,*.c).")
    #parser.add_argument("-it", "--include-list", default=None, help="Путь к текстовому файлу со списком включаемых файлов/масок (по одной на строку).")
    parser.add_argument("-e", "--exclude", default="", help="Маски исключаемых файлов через запятую (например, *.log,*.bak).")
    #parser.add_argument("-et", "--exclude-list", default=None, help="Путь к текстовому файлу со списком исключаемых файлов/масок (по одной на строку).")
    parser.add_argument("-eg", "--use-gitignore", action="store_true", help="Использовать список исключений из файла .gitignore проекта.")

    parser.add_argument(
        "-it", "--include-list", 
        nargs="?", const="", default=None, 
        help="Путь к файлу со списком включений. Если указан без пути или опущен, ищется .ckinclude в папке."
    )
    parser.add_argument(
        "-et", "--exclude-list", 
        nargs="?", const="", default=None, 
        help="Путь к файлу со списком исключений. Если указан без пути или опущен, ищется .ckignore в папке."
    )


    #parser.add_argument("-o", "--output", default=None, help="Путь к выходному файлу (по умолчанию авто-имя).")
    
    # Взаимоисключающая группа для логики вывода файла
    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument("-o", "--output", default=None, help="Путь к выходному файлу (по умолчанию авто-имя в указанной папке).")
    output_group.add_argument("-od", "--output-dest", action="store_true", help="Записать выходной файл непосредственно в целевую папку.")
    
    parser.add_argument("-m", "--mode", choices=["html", "txt"], default="html", help="Формат результата: html или txt.")
    parser.add_argument("-t", "--title", default=None, help="Название проекта (по умолчанию: имя папки).")
    parser.add_argument("-c", "--add-toc", action="store_true", help="Добавить список файлов с быстрыми ссылками в начале страницы (для режима HTML).")
    parser.add_argument("-s", "--spacing", type=int, default=2, help="Интервал между файлами в строках (по умолчанию: 2).")
    parser.add_argument("-n", "--line-numbers", action="store_true", help="Включить нумерацию строк.")
    parser.add_argument("-q", "--quiet", action="store_true", help="Отключить подробный вывод прогресса.")
    
    # Специфичные настройки для HTML
    parser.add_argument("--bg-color", default="#ffffff", help="HTML: Цвет фона страницы.")
    parser.add_argument("--text-color", default="#000000", help="HTML: Цвет текста кода.")
    parser.add_argument("--title-color", default="#0056b3", help="HTML: Цвет заголовков.")
    parser.add_argument("--font-family", default="Consolas, Monaco, 'Courier New', monospace", help="HTML: Шрифт кода.")

    args = parser.parse_args()

    input_path = Path(args.folder).resolve()
    if not input_path.is_dir():
        print(f"Error: The specified path is not a directory: {input_path}")
        sys.exit(1)

    # Поехали
    start_time = time.time()

    print(f"Processing: {input_path}")


    # Определение заголовка проекта
    project_title = args.title if args.title else input_path.name
    if not project_title: # На случай, если выбрали корень диска
        project_title = "My_Project"

    # Формирование имени файла по умолчанию
    if not args.output:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_title = "".join([c if c.isalnum() or c in "-_" else "_" for c in project_title])
        #args.output = f"{safe_title}_{timestamp}.{args.mode}"
        default_filename = f"{safe_title}_{timestamp}.{args.mode}"
    
        if args.output_dest:
        # Если указан флаг -od, сохраняем в папку проекта с дефолтным именем
            args.output = str(input_path / default_filename)
        else:
        # Иначе сохраняем в текущую рабочую директорию, откуда запущен скрипт
            args.output = default_filename


    # 1. СБОР МАСОК ДЛЯ ВКЛЮЧЕНИЯ
    include_patterns = []
    target_include_path = None

    if args.include_list is None:
        # Сценарий А: Флаг вообще не указан. Тихо ищем .ckinclude в папке проекта.
        default_file = input_path / ".ckinclude"
        if default_file.is_file():
            target_include_path = default_file
    elif args.include_list == "":
        # Сценарий Б: Флаг указан, но пустой. Предупреждаем и ищем .ckinclude.
        print("Notice: No path provided for --include-list (-it). Searching for default '.ckinclude' in the project folder...")
        default_file = input_path / ".ckinclude"
        if default_file.is_file():
            target_include_path = default_file
        else:
            print("Notice: Default '.ckinclude' file not found.")
    else:
        # Сценарий В: Явно указан путь. Игнорируем стандартный .ckinclude.
        explicit_path = Path(args.include_list).resolve()
        if explicit_path.is_file():
            target_include_path = explicit_path
        else:
            print(f"Warning: Specified include list file not found: {args.include_list}")

    # Чтение файла включений, если он определен
    if target_include_path:
        try:
            with open(target_include_path, "r", encoding="utf-8", errors="ignore") as lf:
                for line in lf:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        include_patterns.append(line)
            if not args.quiet:
                print(f"[CONFIG]: Loaded inclusion rules from {target_include_path.name}")
        except Exception as e:
            print(f"Warning: Failed to read include file {target_include_path.name}: {e}")

    # Добавляем маски из обычного флага -i, если они есть
    if args.include:
        include_patterns.extend([p.strip() for p in args.include.split(",") if p.strip()])


    # 2. СБОР МАСОК ДЛЯ ИСКЛЮЧЕНИЯ (ЧЕРНЫЙ СПИСОК)
    ignore_patterns = list(DEFAULT_IGNORE_PATTERNS)
    target_exclude_path = None

    if args.exclude_list is None:
        # Сценарий А: Флаг вообще не указан. Тихо ищем .ckignore в папке проекта.
        default_file = input_path / ".ckignore"
        if default_file.is_file():
            target_exclude_path = default_file
    elif args.exclude_list == "":
        # Сценарий Б: Флаг указан, но пустой. Предупреждаем и ищем .ckignore.
        print("Notice: No path provided for --exclude-list (-et). Searching for default '.ckignore' in the project folder...")
        default_file = input_path / ".ckignore"
        if default_file.is_file():
            target_exclude_path = default_file
        else:
            print("Notice: Default '.ckignore' file not found.")
    else:
        # Сценарий В: Явно указан путь. Игнорируем стандартный .ckignore.
        explicit_path = Path(args.exclude_list).resolve()
        if explicit_path.is_file():
            target_exclude_path = explicit_path
        else:
            print(f"Warning: Specified exclude list file not found: {args.exclude_list}")

    # Чтение файла исключений, если он определен
    if target_exclude_path:
        try:
            with open(target_exclude_path, "r", encoding="utf-8", errors="ignore") as ef:
                for line in ef:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        ignore_patterns.append(line)
            if not args.quiet:
                print(f"[CONFIG]: Loaded exclusion rules from {target_exclude_path.name}")
        except Exception as e:
            print(f"Warning: Failed to read exclude file {target_exclude_path.name}: {e}")

    # Добавляем маски из .gitignore (-eg) и обычного флага -e
    if args.use_gitignore:
        ignore_patterns.extend(parse_gitignore(input_path))
    if args.exclude:
        user_patterns = [p.strip() for p in args.exclude.split(",") if p.strip()]
        ignore_patterns.extend(user_patterns)





    code_blocks = []
    files_added = 0
    files_ignored = 0

    # Обходим дерево папок
    for root, dirs, files in os.walk(input_path):
        # Фильтруем папки на лету
        dirs[:] = [d for d in dirs if not matches_any_pattern(os.path.join(root, d), ignore_patterns)]
        
        for file in files:
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(full_path, input_path)

            # Оптимальная последовательность проверок: белый список -> черный список -> бинарность

            # Проверка по белому списку
            if include_patterns and not matches_any_pattern(rel_path, include_patterns):
                # Файл не подходит под маску включения, пропускаем его
                files_ignored += 1  # Учитываем пропущенный файл в статистике
                if not args.quiet:
                    print(f"[SKIPPED (filtered)]: {rel_path}")
                continue

            # Проверка по черному списку + .gitignore + кастомные
            if matches_any_pattern(rel_path, ignore_patterns):
                files_ignored += 1
                if not args.quiet:
                    print(f"[SKIPPED (excluded)]: {rel_path}")
                continue

            # Проверка на бинарность    
            if is_binary_file(full_path):
                files_ignored += 1
                if not args.quiet:
                    print(f"[SKIPPED (binary)]:   {rel_path}")
                continue



            # Чтение текстового контента    
            try:
                with open(full_path, "r", encoding="utf-8", errors="replace") as f:
                    lines = [line.expandtabs(4) for line in f.readlines()]
                    code_blocks.append((rel_path, lines))
                    files_added += 1
                    if not args.quiet:
                        print(f"[ADDED]:              {rel_path}")
            except Exception as e:
                files_ignored += 1
                if not args.quiet:
                    print(f"[READ ERROR]:         {rel_path} ({e})")


    # Инициализируем региональные настройки системы для корректного формата даты
    try:
        locale.setlocale(locale.LC_TIME, '')
    except Exception:
        pass  # Если в системе сбиты локали, Python продолжит работу со стандартным форматом
        
    # Формируем строку времени по стандарту текущей локали
    current_timestamp = time.strftime("%c")


    # Генерация файла результата на основе выбранного режима
    if args.mode == "html":
        output_content = generate_html(project_title, code_blocks, args, current_timestamp)
    else:
        output_content = generate_txt(project_title, code_blocks, args, current_timestamp)
    
    # Запись в файл
    try:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output_content)
    except Exception as e:
        print(f"\nError writing the output file: {e}")
        sys.exit(1)

    # Итоговая статистика
    duration = time.time() - start_time

    print("\n" + "=" * 40)
    print(" PROCESSING SUMMARY")
    print("=" * 40)
    print(f"Output file created:  {Path(args.output).resolve()}")
    print(f"Files added:          {files_added}")
    print(f"Files skipped:        {files_ignored}")
    print(f"Execution time:       {duration:.2f} sec.")


# --------- MAIN ------------
if __name__ == "__main__":
    main()
