"""Tests of the command line tools. They record the current behavior, so that a rewrite of the
tools does not change it by accident.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parent.parent

HASH = bytes(32)
VRF_SIGNATURE = bytes(96)
NONE = b"\x00"
EMPTY_SEQUENCE = b"\x00"
TREE_ROOT = "0x" + "11" * 32


def run(command, *args):
    """Run the script of the working tree, not an installed copy, as `python -m` from the
    repository root.

    Run without `JAM_SPEC`, so that the result does not depend on the shell of the user.
    """
    module = "jam_types.scripts." + command.replace("-", "_")
    env = {name: value for name, value in os.environ.items() if name != "JAM_SPEC"}
    result = subprocess.run(
        [sys.executable, "-m", module, *map(str, args)],
        check=False,
        capture_output=True,
        text=True,
        env=env,
        cwd=REPOSITORY,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def import_spec(index):
    return TREE_ROOT + index.to_bytes(2, "little").hex()


def trace_step(slot, author_index):
    raw_state = HASH + EMPTY_SEQUENCE
    header = (
        HASH * 3
        + slot.to_bytes(4, "little")
        + NONE * 2
        + author_index.to_bytes(2, "little")
        + VRF_SIGNATURE
        + EMPTY_SEQUENCE
        + VRF_SIGNATURE
    )
    # tickets, preimages, guarantees, assurances, and the 3 lists of the disputes
    extrinsic = EMPTY_SEQUENCE * 7
    return raw_state + header + extrinsic + raw_state


def test_decode_keeps_field_order():
    """The JSON output must keep the field order of the type (commit 1f79931)."""
    output = run("jam-decode", "-d", import_spec(5), "-t", "ImportSpec")
    assert list(json.loads(output).items()) == [("tree_root", TREE_ROOT), ("index", 5)]


def test_decode_accepts_snake_case_type_name():
    """The README promises CamelCase and snake_case type names."""
    camel_case = run("jam-decode", "-d", import_spec(5), "-t", "ImportSpec")
    assert run("jam-decode", "-d", import_spec(5), "-t", "import_spec") == camel_case


def test_decode_infers_trace_step_from_file_name(tmp_path):
    """The fuzzer writes trace steps as `nnnnnnnn.bin`, and users decode them with `-f` only."""
    path = tmp_path / "00000007.bin"
    path.write_bytes(trace_step(slot=7, author_index=3))
    decoded = json.loads(run("jam-decode", "-f", path))
    assert list(decoded) == ["pre_state", "block", "post_state"]
    assert decoded["block"]["header"]["slot"] == 7
    assert decoded["block"]["header"]["author_index"] == 3


def test_decode_reads_hex_file(tmp_path):
    """`-x` accepts hex text with a `0x` prefix and whitespace, as a person copies it."""
    path = tmp_path / "value.hex"
    path.write_text("0x 2a\n")
    assert json.loads(run("jam-decode", "-x", "-f", path, "-t", "U8")) == 42


def test_decode_uses_sizes_of_selected_spec():
    """The size of a spec-dependent type must follow `--spec`. AvailabilityBitfield has one bit
    for each core: 2 cores in tiny (1 byte), 341 cores in full (43 bytes).
    """
    tiny = run("jam-decode", "-d", "0x01", "-t", "AvailabilityBitfield", "--spec", "tiny")
    assert json.loads(tiny) == "0x01"
    full_data = "0x01" + "00" * 42
    full = run("jam-decode", "-d", full_data, "-t", "AvailabilityBitfield", "--spec", "full")
    assert json.loads(full) == full_data


def test_diff_of_equal_inputs():
    """jam-diff must say clearly that two values are equal."""
    assert run("jam-diff", "-d", "0x2a", "-d", "0x2a", "-t", "U8") == "No differences found.\n"


def test_diff_compares_data_with_file(tmp_path):
    """The README promises that `-d` and `-f` inputs can be mixed."""
    path = tmp_path / "value.bin"
    path.write_bytes(b"\x2b")
    output = run("jam-diff", "-d", "0x2a", "-f", path, "-t", "U8")
    assert "-42" in output
    assert "+43" in output


def test_diff_verbose_shows_equal_lines():
    """`-v` also shows the equal lines, so that the reader sees the context of a difference."""
    output = run("jam-diff", "-v", "-d", import_spec(5), "-d", import_spec(6), "-t", "ImportSpec")
    assert f'   "tree_root": "{TREE_ROOT}",' in output
    assert '-    "index": 5' in output
    assert '+    "index": 6' in output


def test_info_shows_struct_fields_in_order():
    """jam-types-info shows the fields of a struct in encoding order."""
    output = run("jam-types-info", "--type", "WorkPackageAvailSpec")
    assert "\nFields:\n  hash: OpaqueHash\n  len: U32\n  root: OpaqueHash\n" in output


def test_info_lists_types_of_all_modules():
    """`--types` must also list the types of `fuzzer.py`, which `jam_types` does not import."""
    listed = {line.strip() for line in run("jam-types-info", "--types").splitlines()}
    assert {"Block", "WorkReport", "TicketsMark", "FuzzerReport"} <= listed


def test_info_shows_values_of_other_spec():
    """`--spec` shows a spec that is not the current one."""
    assert "  validators_count: 6\n" in run("jam-types-info", "--spec", "tiny")


def test_info_shows_default_spec():
    """Without `JAM_SPEC`, the library uses `full`. Note that `jam-decode` uses `tiny` by default."""
    assert "Current spec: full\n" in run("jam-types-info")
