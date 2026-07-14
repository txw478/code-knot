# CodeKnot CLI

A lightweight Python command-line tool designed to consolidate multiple source code files from a directory into a single, well-formatted, self-contained HTML page or a plain text document. 

It is ideal for code reviews, offline archiving, printing source trees, or sharing compact codebases as a single file.

## Features

- **HTML Layout**: Renders an IDE-like monospace code structure preserving indentation, featuring an optional Table of Contents (TOC) driven by native HTML anchors.
- **Plain Text Mode**: Generates flat, lightweight text ledgers separated by clear ASCII borders. This format is fully optimized for LLMs and AI coding agents (such as ChatGPT, Claude, and DeepSeek), allowing you to inject full-project context into AI chats without wasting token overhead on HTML markup.
- **Tab Normalization**: Automatically converts mixed indentation, preventing layouts from breaking in browsers.
- **Configuration as Code**: Automatically detects and respects `.ckinclude` (files/wildcards to include) and `.ckignore` (files/wildcards to ignore) profiles placed directly in your project folder, reducing CLI syntax clutter.
- **Hierarchical Filtering**: Implements a strict, deterministic evaluation pipeline: **Exclusions (Blacklist) ➔ Binary Checks ➔ Inclusions (Whitelist)**. This ensures that explicit exclusions always take absolute priority and console logs accurately report the true reason a file was skipped.

---

## Installation

Just download `code-knot.py` and run it directly with your Python interpreter:

```bash
python code-knot.py [PATH] [OPTIONS]
```

---

## CLI Reference

### Required Arguments
* `folder` (Positional): Path to the target project directory. Use `.` for the current working directory.

### Optional Selection & Control Flags

| Flag | Long Option | Default | Description |
| :--- | :--- | :--- | :--- |
| `-i` | `--include` | `""` | Inclusion white-list. Comma-separated file masks to include (e.g., `*.c,*.h`). If empty, all non-binary files are processed. Can be combined with `-it`. |
| `-it`| `--include-list`| `None` | Path to a plain text file containing a list of specific files or patterns to include (one per line). If omitted or passed without a path, the tool automatically checks for a local `.ckinclude` file. |
| `-e` | `--exclude` | `""` | Comma-separated black-list patterns (e.g., `*.bat,*.log`). Can be combined with `-et`. |
| `-et`| `--exclude-list` | `None` | Path to a plain text file containing a list of specific files or patterns to exclude (one per line). If omitted or passed without a path, the tool automatically checks for a local `.ckignore` file. |
| `-eg`| `--use-gitignore`| *Disabled* | Flag. Parses the `.gitignore` file in the root of the input directory and appends rules to the blacklist. |
| `-q` | `--quiet` | *Disabled* | Flag. Disables verbose console output for every processed file. Shows only the final report. |

### Layout & Formatting Options (HTML & TXT)

| Flag | Long Option | Default | Description |
| :--- | :--- | :--- | :--- |
| `-o` | `--output` | *Auto-gen* | Name of the output file. Defaults to `[ProjectFolderName]_[YYYYMMDD_HHMMSS].[mode]`. |
| `-m` | `--mode` | `html` | Output document format. Choices: `html`, `txt`. |
| `-t` | `--title` | Project folder name| Custom project title displayed in the header. |
| `-s` | `--spacing` | `2` | Number of blank lines acting as vertical margins between file blocks. |
| `-n` | `--line-numbers` | *Disabled* | Flag. Enables absolute line numbering column for each file block. |
| `-c` | `--add-toc` | *Disabled* | Flag (HTML only). Generates an interactive Table of Contents with jump-anchors at the top of the page. |

### HTML Styling Arguments
- `--bg-color` : Document background color (Default: `#ffffff`).
- `--text-color` : Code block text color (Default: `#000000`).
- `--title-color` : Headers, links, and file paths color (Default: `#0056b3`).
- `--font-family` : Monospace font stack (Default: `Consolas, Monaco, 'Courier New', monospace`).

---

## Profile Isolation & Fallback Logic

- If `-it` or `-et` flags are **omitted**, the tool will silently search for and apply `.ckinclude` and `.ckignore` from the root of your target `folder`.
- If you pass **explicit file paths** (e.g., `code-knot . -it custom_includes.txt -et custom_excludes.txt`), the tool will process that specific files and **ignore** the default local `.ckinclude` or `.ckignore` rules, ensuring isolation for your custom build profiles.

---

## Practical Examples

### 1. Code Review Setup (C/C++ Header Audit)
Consolidate only header files from a source directory, generate a jump-list (ToC) at the top, and apply line numbers for tracking:
```bash
python code-knot.py /path/to/project -i "*.h" -c -n
```

### 2. Dark Theme
Export an entire project codebase in the current directory skipping standard dependencies via `.gitignore` rules into a custom dark ConEmu-style palette:
```bash
python code-knot.py . -eg --bg-color "#002b36" --text-color "#eee8d5" --title-color "#2aa198"
```

### 3. Plain Text Assembly
Compile Python files into a single flat text ledger separated by 4 blank lines for traditional textual diffing or storage pipelines:
```bash
python code-knot.py /path/to/src -i "*.py" -m txt -s 4 -o codebase_backup.txt
```

### 4. Bundling Specific Files Directly (No Wildcards)
If you need to combine specific files rather than entire extensions, list them directly inside the inclusion parameter:

```bash
python code-knot.py /path/to/project -i "main.c, support.c, iodriver.h" -c -n -o review_package.html
```

* **Use-Case (On-the-Go Code Review):** Imagine a reviewer who is traveling and only has a tablet on hand without any development environment installed. A developer can package just the modified files for review. The reviewer receives a single `review_package.html` file, opens it in any mobile browser, uses the top anchors to jump between files, and can comfortably leverage the browser's native **Back** button/gesture to return to the file list.


### 5. AI Prompt & Context Packaging (LLM / Coding Agents)
When working with AI models (e.g., ChatGPT, Claude, DeepSeek) or coding agents, you often need to provide the entire project context at once. To avoid copying files manually or wasting tokens on binary clutter, you can flatten your source tree into a single lightweight text ledger:

```bash
python code-knot.py /path/to/project -eg -m txt -s 3 -o project_context.txt
```

* **Use-Case:** This command filters out compiler artifacts, node modules, and assets using your `.gitignore` (`-eg`), then formats all source code into `project_context.txt`. You can drag-and-drop this single file directly into the AI chat interface. The clear file path headers and strict indentation allow the model to immediately grasp your system architecture and generate accurate refactoring or debugging solutions.


### 6. Combining File Lists and Dynamic Masks
For repetitive builds, you can maintain a static list of specific files or patterns in a plain text file (e.g., `files_to_pack.txt`), where each line represents a file name or path. You can combine this file list with dynamic CLI inclusions:

```bash
python code-knot.py /path/to/project -it files_to_pack.txt -i "*.md" -l -n
```

* **Use-Case:** If `files_to_pack.txt` contains files like `main.c` and `*.h`, this command will automatically bundle those specific core files **AND** search the directory for any markdown (`*.md`) documentation files on the fly. Both sources are merged into a single comprehensive HTML package with line numbers and a table of contents.


### 7. Advanced Profiles Using Include and Exclude Lists
For complex enterprise environments or massive codebases, you can completely isolate your sync profile by maintaining both an inclusion list (e.g. `dev_files.txt`) and a custom exclusion ledger (e.g. `legacy_ignore.txt`):
```bash
python code-knot.py /path/to/project -it dev_files.txt -et legacy_ignore.txt -c -n
```

* **Use-Case:** The tool will strictly scan the workspace for assets matching the patterns in `dev_files.txt`, but will forcefully drop any matches found inside `legacy_ignore.txt` (such as outdated vendor libraries or giant autogenerated boilerplate blocks).


### 8. Zero-Configuration Automation (.ckinclude & .ckignore)
Instead of passing long strings of arguments in your terminal every time, you can drop two configuration files directly into the root of your project folder:

**`.ckinclude`**:
```text
# Only pack core source and headers
src/*.c
include/*.h
```

**`.ckignore`**:
```text
# Skip experimental legacy modules
src/experimental/*
```

Now, simply run the tool pointing to that folder. It will automatically detect `.ckinclude` and `.ckignore`, applying your rules with zero CLI overhead:
```bash
python code-knot.py /path/to/project -c -n
```

---

## Creating a Standalone Executable & Global CLI Access

If you want to run `code-knot` as a standard system utility, follow these steps to build a standalone executable and make it accessible globally across your system.

### Step 1: Package into a Standalone Executable
Use **PyInstaller** (works perfectly on Windows 7/10/11, Linux, and macOS). 

1. Install PyInstaller via terminal:
   ```bash
   pip install pyinstaller
   ```
2. Build a single-file executable (the `--onefile` flag bundles everything into one binary, and `--clean` clears the cache):
   ```bash
   pyinstaller --onefile --clean code-knot.py
   ```
3. Once the build finishes, find your compiled binary inside the generated **`dist/`** folder (`code-knot.exe` on Windows or `code-knot` on Linux/macOS). You can delete the `build/` directory and `.spec` file.

---

### Step 2: Make it Accessible Globally

To invoke `code-knot` from any folder in your terminal, place the executable into a directory tracked by your system's environment variables.

#### On Windows (7, 10, 11)
1. Move your compiled `code-knot.exe` from the `dist/` folder into a dedicated folder, for example: `C:\tools`.
2. Add this folder to your system `PATH`.
3. Restart your terminal (Command Prompt or PowerShell) to apply changes.

#### On Linux / macOS
1. Move the compiled binary into your local binary directory:
   ```bash
   mv dist/code-knot ~/.local/bin/
   ```
   *(Alternatively, use `/usr/local/bin/` if you want it available for all users via sudo).*
2. Ensure the file has execution permissions:
   ```bash
   chmod +x ~/.local/bin/code-knot
   ```
3. If `~/.local/bin` is not yet in your PATH, append it to your shell configuration file (`.bashrc` or `.zshrc`):
   ```bash
   echo 'export PATH="HOME/.local/bin:PATH"' >> ~/.bashrc
   source ~/.bashrc
   ```

---

## License

This utility is distributed under the MIT License. Feel free to fork, modify, and integrate it into your automated deployment pipelines.
