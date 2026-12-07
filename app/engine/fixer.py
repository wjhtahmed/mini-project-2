import difflib
import ast
import io
import re
import tokenize
from typing import List
from app.models import CodeIssue


def _fix_python_mutable_defaults(code: str) -> str:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code

    source_bytes = code.encode("utf-8")
    lines = source_bytes.splitlines(keepends=True)
    line_offsets = [0]
    for line in lines:
        line_offsets.append(line_offsets[-1] + len(line))

    def offset(line_number: int, column: int = 0) -> int:
        return line_offsets[line_number - 1] + column

    edits = []
    newline = "\r\n" if "\r\n" in code else "\n"

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        positional_args = node.args.posonlyargs + node.args.args
        defaults = list(zip(positional_args[len(positional_args) - len(node.args.defaults):], node.args.defaults))
        defaults.extend(
            (argument, default)
            for argument, default in zip(node.args.kwonlyargs, node.args.kw_defaults)
            if default is not None
        )
        mutable_defaults = [
            (argument, default)
            for argument, default in defaults
            if isinstance(default, (ast.List, ast.Dict, ast.Set))
        ]
        if not mutable_defaults:
            continue

        body = node.body
        if body[0].lineno == node.lineno:
            continue

        insertion_statement = body[0]
        insertion_offset = offset(insertion_statement.lineno)
        if (
            isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)
        ):
            if len(body) > 1:
                insertion_statement = body[1]
                insertion_offset = offset(insertion_statement.lineno)
            else:
                insertion_offset = line_offsets[body[0].end_lineno]

        indentation_line = insertion_statement.lineno if len(body) > 1 else body[0].lineno
        line_start = offset(indentation_line)
        line = source_bytes[line_start:line_offsets[indentation_line]]
        indentation = line[:len(line) - len(line.lstrip(b" \t"))]
        if not indentation:
            continue

        guards = []
        default_edits = []
        can_fix_all = True
        for argument, default in mutable_defaults:
            original_default = ast.get_source_segment(code, default)
            if original_default is None:
                can_fix_all = False
                break
            guards.append(
                f"{indentation.decode('utf-8')}if {argument.arg} is None:{newline}"
                f"{indentation.decode('utf-8')}    {argument.arg} = {original_default}{newline}"
            )
            default_edits.append((
                offset(default.lineno, default.col_offset),
                offset(default.end_lineno, default.end_col_offset),
                b"None",
            ))

        if not can_fix_all:
            continue

        edits.extend(default_edits)
        guards_text = "".join(guards)
        if insertion_offset == len(source_bytes) and source_bytes and not source_bytes.endswith((b"\n", b"\r")):
            guards_text = newline + guards_text
        edits.append((insertion_offset, insertion_offset, guards_text.encode("utf-8")))

    for start, end, replacement in sorted(edits, key=lambda edit: edit[0], reverse=True):
        source_bytes = source_bytes[:start] + replacement + source_bytes[end:]
    return source_bytes.decode("utf-8")


def _fix_python_none_comparisons(code: str) -> str:
    lines = code.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))

    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(code).readline))
    except (tokenize.TokenError, IndentationError):
        return code

    ignored = {
        tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE,
        tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER,
    }
    edits = []
    for index, token in enumerate(tokens):
        if token.type != tokenize.OP or token.string not in ("==", "!="):
            continue
        next_index = index + 1
        while next_index < len(tokens) and tokens[next_index].type in ignored:
            next_index += 1
        if next_index >= len(tokens) or tokens[next_index].type != tokenize.NAME or tokens[next_index].string != "None":
            continue
        replacement = "is" if token.string == "==" else "is not"
        start = offsets[token.start[0] - 1] + token.start[1]
        end = offsets[token.end[0] - 1] + token.end[1]
        edits.append((start, end, replacement))

    for start, end, replacement in reversed(edits):
        code = code[:start] + replacement + code[end:]
    return code


def generate_heuristic_fix(code: str, language: str, issues: List[CodeIssue]) -> str:
    """Generates an automatically corrected and cleaned version of code based on detected issues."""
    fixed = code
    lang = language.lower()

    if lang in ("python", "py"):
        try:
            ast.parse(code)
        except SyntaxError:
            return code
        fixed = _fix_python_mutable_defaults(fixed)
        fixed = _fix_python_none_comparisons(fixed)
        fixed = re.sub(r'(?m)^([ \t]*)except[ \t]*:(?=[ \t]*(?:#.*)?$)', r'\1except Exception:', fixed)

    return fixed

def compute_unified_diff(original: str, corrected: str, filename: str = "code") -> str:
    """Computes a unified diff between original code and corrected code."""
    orig_lines = original.splitlines(keepends=True)
    corr_lines = corrected.splitlines(keepends=True)
    
    # Ensure all lines end with newline for clean diff headers
    orig_lines = [l if l.endswith('\n') else l + '\n' for l in orig_lines]
    corr_lines = [l if l.endswith('\n') else l + '\n' for l in corr_lines]
    
    diff = difflib.unified_diff(
        orig_lines,
        corr_lines,
        fromfile=f"a/{filename} (original)",
        tofile=f"b/{filename} (corrected)",
        lineterm="\n"
    )
    return "".join(diff)
