"""Minimal, safe CIF reader (single data block): cell, atom sites, symmetry operations.
No code execution, size-limited. Not a full CIF implementation (no multi-block, no magnetic CIF)."""
from __future__ import annotations
import re
import numpy as np
from fractions import Fraction
from .lattice import Lattice
from .structure import Structure

MAX_CIF_BYTES = 2_000_000


def _tokens(line: str):
    return re.findall(r"'[^']*'|\"[^\"]*\"|\S+", line)


def _num(s: str) -> float:
    s = re.sub(r"\(\d+\)$", "", s.strip())
    return float(s)


def _parse_symop(op: str):
    op = op.strip().strip("'\"").lower().replace(" ", "")
    parts = op.split(",")
    if len(parts) != 3:
        raise ValueError(f"bad symmetry op '{op}'")
    R = np.zeros((3, 3)); t = np.zeros(3)
    for i, p in enumerate(parts):
        for sign, term in re.findall(r"([+-]?)([^+-]+)", p):
            sg = -1.0 if sign == "-" else 1.0
            if term in "xyz" and len(term) == 1:
                R[i, "xyz".index(term)] += sg
            else:
                m = re.fullmatch(r"(\d+)/(\d+)", term) or re.fullmatch(r"(\d+)()", term)
                if m:
                    t[i] += sg * float(Fraction(int(m.group(1)), int(m.group(2) or 1)))
                else:
                    m2 = re.fullmatch(r"(\d*\.\d+|\d+)\*?([xyz])", term)
                    if not m2:
                        raise ValueError(f"cannot parse term '{term}' in '{op}'")
                    R[i, "xyz".index(m2.group(2))] += sg * float(m2.group(1))
    return R, t


def parse_cif(text: str, name: str = "", *, max_site_operations: int = 4096) -> Structure:
    if len(text.encode("utf-8", "ignore")) > MAX_CIF_BYTES:
        raise ValueError("CIF too large")
    lines = [l.split("#", 1)[0].rstrip() if not l.lstrip().startswith(";") else l for l in text.splitlines()]
    if sum(line.strip().lower().startswith("data_") for line in lines) != 1:
        raise ValueError("Provide a single CIF data block")
    if any(line.startswith(";") for line in lines):
        raise ValueError("Multiline CIF text fields are unsupported")
    items, loops = {}, []
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1; continue
        if s.lower() == "loop_":
            i += 1; heads = []
            while i < len(lines) and lines[i].strip().startswith("_"):
                heads.append(lines[i].strip().lower()); i += 1
            vals = []
            while i < len(lines):
                t = lines[i].strip()
                if not t or t.startswith("_") or t.lower() == "loop_" or t.lower().startswith("data_"):
                    if not t: i += 1; continue
                    break
                vals += _tokens(t); i += 1
            if not heads or len(vals) % len(heads):
                raise ValueError("Incomplete CIF loop")
            loops.append((heads, [vals[k:k + len(heads)] for k in range(0, len(vals), len(heads))]))
            continue
        if s.startswith("_"):
            tk = _tokens(s)
            if len(tk) >= 2:
                items[tk[0].lower()] = tk[1].strip("'\"")
            elif i + 1 < len(lines):
                items[tk[0].lower()] = lines[i + 1].strip().strip("'\""); i += 1
        i += 1

    try:
        p = [_num(items[f"_cell_{k}"]) for k in ("length_a", "length_b", "length_c", "angle_alpha", "angle_beta", "angle_gamma")]
    except KeyError as e:
        raise ValueError(f"missing cell parameter {e}")
    lat = Lattice.from_parameters(*p)

    def find(prefix_set):
        for heads, rows in loops:
            if prefix_set <= set(heads):
                return heads, rows
        return None
    atoms = find({"_atom_site_fract_x", "_atom_site_fract_y", "_atom_site_fract_z"})
    if not atoms:
        raise ValueError("no atom_site loop with fractional coordinates")
    heads, rows = atoms
    ix = [heads.index(f"_atom_site_fract_{c}") for c in "xyz"]
    isym = heads.index("_atom_site_type_symbol") if "_atom_site_type_symbol" in heads else heads.index("_atom_site_label")
    ops = [(np.eye(3), np.zeros(3))]
    explicit_ops = False
    for hs, rs in loops:
        for key in ("_symmetry_equiv_pos_as_xyz", "_space_group_symop_operation_xyz"):
            if key in hs:
                k = hs.index(key)
                if explicit_ops or not rs or len(rows) * len(rs) > max_site_operations:
                    raise ValueError("Unsupported CIF symmetry operation count")
                ops = [_parse_symop(r[k]) for r in rs]
                explicit_ops = True
    if not explicit_ops:
        group = items.get("_space_group_name_h-m_alt", items.get("_symmetry_space_group_name_h-m", ""))
        number = items.get("_space_group_it_number", items.get("_symmetry_int_tables_number", ""))
        normalized_group = group.replace(" ", "").upper()
        if (not (normalized_group or number) or normalized_group not in ("", "P1") or number not in ("", "1")):
            raise ValueError("Provide explicit symmetry operations or declare P1")
    if len(rows) * len(ops) > max_site_operations:
        raise ValueError("CIF expansion exceeds the site-operation budget")
    fr, sp = [], []
    for r in rows:
        symbol = re.match(r"[A-Z][a-z]?", r[isym].strip("'\""))
        if symbol is None:
            raise ValueError("Invalid atom-site symbol")
        sym = symbol.group(0)
        if "_atom_site_occupancy" in heads and _num(r[heads.index("_atom_site_occupancy")]) != 1:
            raise ValueError("Partial or unknown atom-site occupancy is unsupported")
        x0 = np.array([_num(r[k]) for k in ix])
        if not np.all(np.isfinite(x0)):
            raise ValueError("Non-finite fractional coordinates")
        for R, t in ops:
            x = (R @ x0 + t) % 1.0
            x[np.isclose(x, 1.0, atol=1e-6)] = 0.0
            if not any(s == sym and np.allclose(((x - f + .5) % 1.0) - .5, 0, atol=1e-4) for f, s in zip(fr, sp)):
                fr.append(x); sp.append(sym)
    return Structure(lat, np.array(fr), tuple(sp), name or items.get("data_", "CIF structure"), "literature",
                     "User-supplied CIF; provenance/licence not verified by PHYSICA-X.")
