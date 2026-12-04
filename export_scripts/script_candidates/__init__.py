"""Modular components for script candidate extraction."""

from script_candidates.asm_parser import (
    append_text_macro_page,
    camel_to_upper_snake,
    dedupe_dicts,
    detect_block_kind,
    extract_label_blocks,
    extract_object_refs,
    extract_text_labels,
    normalize_text,
    parse_coord_array,
    parse_db_constants_array,
    parse_dw_const_map,
    parse_local_dbmapcoords,
    parse_text_pointer_entries,
    parse_text_pointer_map,
    strip_comment,
    unique_sorted,
)
from script_candidates.runtime_diagnostics import classify_special_text_asm_runtime

__all__ = [
    "append_text_macro_page",
    "camel_to_upper_snake",
    "classify_special_text_asm_runtime",
    "dedupe_dicts",
    "detect_block_kind",
    "extract_label_blocks",
    "extract_object_refs",
    "extract_text_labels",
    "normalize_text",
    "parse_coord_array",
    "parse_db_constants_array",
    "parse_dw_const_map",
    "parse_local_dbmapcoords",
    "parse_text_pointer_entries",
    "parse_text_pointer_map",
    "strip_comment",
    "unique_sorted",
]
