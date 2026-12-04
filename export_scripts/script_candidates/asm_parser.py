"""Pure assembly and dialogue-text parsing helpers for script candidate extraction."""

from __future__ import annotations

import json
import re

from text_tokens import normalize_game_text_tokens


def normalize_text(text):
    return re.sub(r"\s+", " ", normalize_game_text_tokens(text)).strip()


def append_text_macro_page(pages, current_lines):
    joined = normalize_text(" ".join(current_lines))
    if joined:
        pages.append(joined)
    current_lines.clear()


def extract_text_labels(text_path):
    """Extract clean dialogue lines per top-level label from a pokered text/*.asm file."""
    if not text_path.exists():
        return {}

    content = text_path.read_text()
    labels = {}
    current_label = None
    current_pages = []
    current_lines = []

    def flush():
        nonlocal current_label, current_pages, current_lines
        if current_label is None:
            return
        append_text_macro_page(current_pages, current_lines)
        if current_pages:
            labels[current_label] = list(current_pages)
        current_pages = []
        current_lines = []

    for raw_line in content.splitlines():
        line = raw_line.split(";", 1)[0].strip()
        if not line:
            continue
        label_match = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):$", line)
        if label_match:
            flush()
            current_label = label_match.group(1)
            continue
        if current_label is None:
            continue
        if line in {"done", "prompt", "text_end"}:
            append_text_macro_page(current_pages, current_lines)
            continue
        if line == "para" or line.startswith("para "):
            append_text_macro_page(current_pages, current_lines)
        text_match = re.match(r'^(?:text|line|cont|para|page)\s+"(.*)"$', line)
        if text_match:
            current_lines.append(text_match.group(1))
            continue
        if line.startswith("text_ram "):
            ram_sym = line.split(None, 1)[1].strip()
            if ram_sym == "wPlayerName":
                current_lines.append("<PLAYER>")
            elif ram_sym == "wRivalName":
                current_lines.append("<RIVAL>")
            elif ram_sym == "wStringBuffer":
                current_lines.append("<STRING>")
            continue
        if line == "text_promptbutton":
            append_text_macro_page(current_pages, current_lines)

    flush()
    return labels


def parse_coord_array(script_content, label):
    """Parse a dbmapcoord array terminated by db -1 ; end."""
    match = re.search(
        rf"^{re.escape(label)}:\s*\n(.*?)(?=^\S|\Z)",
        script_content,
        re.MULTILINE | re.DOTALL,
    )
    if not match:
        return []
    coords = []
    for line in match.group(1).splitlines():
        clean = line.split(";", 1)[0].strip()
        if clean.startswith("db -1"):
            break
        coord_match = re.match(r"dbmapcoord\s+(\d+)\s*,\s*(\d+)", clean)
        if coord_match:
            coords.append({"x": int(coord_match.group(1)), "y": int(coord_match.group(2))})
    return coords


def camel_to_upper_snake(value):
    step1 = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", value)
    step2 = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", step1)
    step3 = re.sub(r"([A-Za-z])(\d+[Ff])\b", r"\1_\2", step2)
    step4 = re.sub(r"(Route|Tunnel|Road|Floor|Tower|Mansion|Hideout|Co|Gate)(\d+)", r"\1_\2", step3)
    return step4.upper()


def parse_db_constants_array(script_content, label):
    """Parse a byte table of constants terminated by -1."""
    match = re.search(
        rf"^{re.escape(label)}:\s*\n(.*?)(?=^\S|\Z)",
        script_content,
        re.MULTILINE | re.DOTALL,
    )
    if not match:
        return []
    values = []
    for line in match.group(1).splitlines():
        clean = line.split(";", 1)[0].strip()
        if not clean.startswith("db "):
            continue
        for token in clean[3:].split(","):
            item = token.strip()
            if item in {"-1", "$ff", "$FF"}:
                return values
            if item:
                values.append(item)
    return values


def parse_local_dbmapcoords(raw_asm, label):
    """Parse a local `.Label:` dbmapcoord table inside a script block."""
    match = re.search(
        rf"^\s*{re.escape(label)}:\s*\n(.*?)(?=^\s*[A-Za-z_.][A-Za-z0-9_.]*:|\Z)",
        raw_asm,
        re.MULTILINE | re.DOTALL,
    )
    if not match:
        return []
    coords = []
    for line in match.group(1).splitlines():
        clean = line.split(";", 1)[0].strip()
        if clean.startswith("db -1"):
            break
        coord_match = re.match(r"dbmapcoord\s+(\d+)\s*,\s*(\d+)", clean)
        if coord_match:
            coords.append({"x": int(coord_match.group(1)), "y": int(coord_match.group(2))})
    return coords


def parse_text_pointer_map(script_content):
    """Map script text label -> TEXT_* constant from dw_const entries."""
    result = {}
    for line in script_content.splitlines():
        clean = line.split(";", 1)[0].strip()
        match = re.match(r"dw_const\s+(\w+)\s*,\s*(TEXT_\w+)", clean)
        if match:
            result[match.group(1)] = match.group(2)
    return result


def parse_text_pointer_entries(script_content):
    """Return ordered (pointer_index, label, text_constant) tuples from *_TextPointers."""
    entries = []
    pointer_index = 0
    for line in script_content.splitlines():
        clean = line.split(";", 1)[0].strip()
        match = re.match(r"dw_const\s+(\w+)\s*,\s*(TEXT_\w+)", clean)
        if match:
            pointer_index += 1
            entries.append((pointer_index, match.group(1), match.group(2)))
    return entries


def parse_dw_const_map(script_content):
    """Map constant -> label for all dw_const lines in a script file."""
    result = {}
    for line in script_content.splitlines():
        clean = line.split(";", 1)[0].strip()
        match = re.match(r"dw_const\s+(\w+)\s*,\s*(\w+)", clean)
        if match:
            result[match.group(2)] = match.group(1)
    return result


def strip_comment(line):
    return line.split(";", 1)[0].strip()


def unique_sorted(values):
    return sorted(set(values))


def extract_label_blocks(content):
    """Split an assembly file into top-level label blocks."""
    matches = list(re.finditer(r"^([A-Za-z_][A-Za-z0-9_]*):\s*$", content, re.MULTILINE))
    blocks = []
    for index, match in enumerate(matches):
        label = match.group(1)
        start = match.start()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(content)
        raw = content[start:end].rstrip()
        blocks.append({"label": label, "raw": raw})
    return blocks


def detect_block_kind(label, raw_asm):
    clean = "\n".join(strip_comment(line) for line in raw_asm.splitlines())
    if "text_asm" in clean:
        return "text_asm"
    if "text_far" in clean:
        return "text_far"
    if label.endswith("_ScriptPointers"):
        return "script_pointers"
    if label.endswith("_TextPointers"):
        return "text_pointers"
    if label.endswith("Coords"):
        return "coord_table"
    if "NPC_MOVEMENT_" in clean:
        return "movement_data"
    return "script"


def extract_object_refs(clean_lines):
    refs = []
    for index, line in enumerate(clean_lines):
        if "HS_" in line:
            op = "reference"
            window = "\n".join(clean_lines[index : min(len(clean_lines), index + 4)])
            if "HideObject" in window:
                op = "hide"
            elif "ShowObject" in window:
                op = "show"
            for hs_name in re.findall(r"HS_[A-Z0-9_]+", line):
                refs.append({"op": op, "target": hs_name})
        elif "SPRITE_" in line:
            for sprite_name in re.findall(r"SPRITE_[A-Z0-9_]+", line):
                refs.append({"op": "sprite", "target": sprite_name})
    return refs


def dedupe_dicts(rows):
    seen = set()
    result = []
    for row in rows:
        key = json.dumps(row, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        result.append(row)
    return result
