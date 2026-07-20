#!/usr/bin/env python3
"""
PREPARE FOR DEEPSEEK – Python replacement for the batch script
Step 1: Generate FILE_STRUCTURE.md (project tree)
Step 2: Copy code files into tmp/ (flat structure)

Usage:
    python prepare_for_deepseek.py
    (run from the root of your project)
"""

import os
import sys
import shutil
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

# ==================================================
# CONFIGURATION – Edit these sets to match your needs
# ==================================================

# Code extensions to copy
CODE_EXTS = {'.php', '.js', '.css', '.html'}

# Folders to skip when they appear as the FIRST directory in the relative path
# (matches the first findstr in the batch: "^archive\\ ^.git\\ ...")
SKIP_TOP_LEVEL = {
    'archive', '.git', '.github', '.agents', 'tmp',
    'journal', 'data', 'deploy', 'versions'
}

# Folders to skip if they appear ANYWHERE in the relative path
# (matches the second findstr: "\\archive\\ \\parsedown\\ ...")
SKIP_ANY_DEPTH = {
    'archive', 'parsedown', 'icons', '__pycache__',
    '.venv', 'server-logs', 'trash', 'previous-version', 'tmp'
}

# Tree generation settings
TREE_OUTPUT_FILE = 'FILE_STRUCTURE.md'
TREE_EXCLUDE = {'.git', '.agents', TREE_OUTPUT_FILE}       # hidden from tree
TREE_SUMMARIZE = {'__pycache__', '.pytest_cache', '.ruff_cache'}  # shown as "summary"
MAX_TREE_DEPTH = 10

# Temporary output directory
TMP_DIR = 'tmp'

# ==================================================
# STEP 1 – Build the file tree (Markdown)
# ==================================================
def human_size(size_bytes: int) -> str:
    """Return human-readable file size."""
    for unit in ('B', 'KB', 'MB', 'GB', 'TB'):
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}" if unit != 'B' else f"{size_bytes} B"
        size_bytes /= 1024
    return f"{size_bytes:.2f} PB"

def generate_tree(root: Path, output_path: Path) -> None:
    """Write FILE_STRUCTURE.md with a directory tree."""
    dir_count = 0
    file_count = 0
    lines = []

    def walk(directory: Path, prefix: str = '', depth: int = 0):
        nonlocal dir_count, file_count
        if depth > MAX_TREE_DEPTH:
            return

        try:
            entries = sorted(directory.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except PermissionError:
            return

        for i, entry in enumerate(entries):
            # Exclude certain names completely
            if entry.name in TREE_EXCLUDE:
                continue

            is_last = (i == len(entries) - 1)
            branch = '└── ' if is_last else '├── '
            indent_cont = '    ' if is_last else '│   '

            # Summarise cache folders without showing their content
            if entry.is_dir() and entry.name in TREE_SUMMARIZE:
                lines.append(f'{prefix}{branch}{entry.name}/ (summary: compiled/pycache)')
                dir_count += 1
                continue

            line = f'{prefix}{branch}{entry.name}'
            if entry.is_dir():
                line += '/'
                lines.append(line)
                dir_count += 1
                walk(entry, prefix + indent_cont, depth + 1)
            else:
                size = human_size(entry.stat().st_size)
                line += f' ({size})'
                lines.append(line)
                file_count += 1

    walk(root)

    # Header with metadata
    now = datetime.now(timezone.utc).astimezone().isoformat(timespec='seconds')
    header = (
        f"# Repository file structure\n\n"
        f"Generated: {now}\n\n"
        f"A cleaner, hierarchical view of the repository. Directories end with '/'.\n"
        f"Cache folders ({', '.join(TREE_SUMMARIZE)}) are summarised.\n"
        f"Excluded: {', '.join(sorted(TREE_EXCLUDE))}.\n\n"
        f"## Summary\n"
        f"- Directories: {dir_count}\n"
        f"- Files: {file_count}\n\n"
        f"## Tree\n"
    )

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(header)
        f.write('\n'.join(lines))
        f.write('\n')

    print(f"   {output_path.name} generated successfully ({dir_count} dirs, {file_count} files).")

# ==================================================
# STEP 2 – Copy code files flat into tmp/
# ==================================================
def should_skip(rel_path: Path, ext: str) -> tuple[bool, str]:
    """
    Returns (skip_flag, reason_string).
    Mimics the batch file's skip logic exactly.
    """
    # 1. Extension check
    if ext.lower() not in CODE_EXTS:
        return True, f'not code ext ({ext})'

    parts = rel_path.parts

    # 2. Top-level skip (first directory in relative path)
    if parts and parts[0] in SKIP_TOP_LEVEL:
        return True, f'in skipped folder: {parts[0]}'

    # 3. Any-depth skip (any path component matches)
    for part in parts:
        if part in SKIP_ANY_DEPTH:
            return True, 'in skipped subfolder'

    return False, ''

def copy_flat(root: Path, dest: Path) -> tuple[int, int, list[str]]:
    """
    Walk the project and copy code files flat into dest.
    Returns (copied_count, skipped_count, log_lines).
    """
    # Prepare fresh destination
    if dest.exists():
        print("   Removing old tmp folder...")
        shutil.rmtree(dest)
    dest.mkdir()

    copied = 0
    skipped = 0
    log = []  # list of strings to print as skipped files log

    # Collect all files (recursive)
    for file_path in root.rglob('*'):
        if file_path.is_file():
            rel = file_path.relative_to(root)

            # Skip the dest folder itself and the tree output file
            if rel.parts and rel.parts[0] == TMP_DIR:
                continue
            if rel.name == TREE_OUTPUT_FILE:
                # The tree file is handled separately at the end
                continue

            ext = file_path.suffix
            skip, reason = should_skip(rel, ext)

            if skip:
                skipped += 1
                log.append(f"   {rel}  [{reason}]")
                continue

            # Determine destination name (handle duplicates)
            dest_name = file_path.name
            dest_path = dest / dest_name
            if dest_path.exists():
                # Duplicate name – prefix with immediate parent folder
                parent = file_path.parent.name
                dest_name = f"{parent}--{file_path.name}"
                dest_path = dest / dest_name
                print(f"     {dest_name}  (from {file_path.name})")
            else:
                print(f"     {dest_name}")

            try:
                shutil.copy2(file_path, dest_path)
                copied += 1
            except Exception as e:
                print(f"     WARNING: Failed to copy {file_path}: {e}")

    # Copy the tree output file into tmp/ as well
    tree_file = root / TREE_OUTPUT_FILE
    if tree_file.exists():
        shutil.copy2(tree_file, dest / TREE_OUTPUT_FILE)
        copied += 1
        print(f"     {TREE_OUTPUT_FILE}  (project tree)")

    return copied, skipped, log

# ==================================================
# MAIN
# ==================================================
def main():
    # Change to the directory where the script lives (like %~dp0)
    script_dir = Path(__file__).parent.resolve()
    os.chdir(script_dir)
    project_root = Path.cwd()

    print("=" * 55)
    print(" PREPARE FOR DEEPSEEK - All-in-one script (Python)")
    print(" Step 1: Generate FILE_STRUCTURE.md (project tree)")
    print(" Step 2: Copy code files to tmp/ (flat)")
    print("=" * 55)
    print()

    # --- Step 1 ---
    print("[STEP 1] Generating FILE_STRUCTURE.md ...")
    print()
    tree_output = project_root / TREE_OUTPUT_FILE
    generate_tree(project_root, tree_output)
    print()
    print("[STEP 1] Done.")
    print()

    # --- Step 2 ---
    print("[STEP 2] Copying code files to tmp/ ...")
    print()
    print(f"   Scanning files from: {project_root}")
    print()
    print("   --- Copied files ---")

    tmp_path = project_root / TMP_DIR
    copied, skipped, skip_log = copy_flat(project_root, tmp_path)

    # Print skipped files log
    print()
    print("   --- Skipped files ---")
    for line in skip_log:
        print(line)

    print()
    print("=" * 55)
    print(" ALL DONE!")
    print("-" * 55)
    print(f" FILE_STRUCTURE.md:  generated")
    print(f" Code files copied:  {copied}")
    print(f" Files skipped:      {skipped}")
    print("=" * 55)
    print()

    # Open the tmp folder in the system file explorer
    print("Opening tmp folder in Explorer...")
    try:
        if platform.system() == 'Windows':
            os.startfile(tmp_path)
        elif platform.system() == 'Darwin':
            subprocess.run(['open', str(tmp_path)])
        else:
            subprocess.run(['xdg-open', str(tmp_path)])
    except Exception as e:
        print(f"Could not open folder automatically: {e}")
        print(f"Please open {tmp_path} manually.")

    input("Press Enter to exit...")  # equivalent to pause

if __name__ == '__main__':
    main()