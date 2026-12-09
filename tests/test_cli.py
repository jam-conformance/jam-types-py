"""Tests of the command line tools. They record the current behavior, so that a rewrite of the
tools does not change it by accident.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parent.parent

HASH = bytes(32)
VRF_SIGNATURE = bytes(96)
NONE = b"\x00"
EMPTY_SEQUENCE = b"\x00"
TREE_ROOT = "0x" + "11" * 32


def start(command, *args, jam_spec=None):
    """Run the script of the working tree, not an installed copy, as `python -m` from the
    repository root.

    Run without `JAM_SPEC`, so that the result does not depend on the shell of the user. Give
    `jam_spec` to set it.
    """
    module = "jam_types.scripts." + command.replace("-", "_")
    env = {name: value for name, value in os.environ.items() if name != "JAM_SPEC"}
    if jam_spec is not None:
        env["JAM_SPEC"] = jam_spec
    result = subprocess.run(
        [sys.executable, "-m", module, *map(str, args)],
        check=False,
        capture_output=True,
        text=True,
        env=env,
        cwd=REPOSITORY,
    )
    return result


def run(command, *args, jam_spec=None):
    """Run a script that must succeed, and return its output."""
    result = start(command, *args, jam_spec=jam_spec)
    assert result.returncode == 0, result.stderr
    return result.stdout


def fail(command, *args):
    """Run a script that must fail with exit code 1, and return its error output."""
    result = start(command, *args)
    assert result.returncode == 1, result.stdout
    return result.stderr


def without_colors(text):
    return re.sub(r"\033\[[0-9;]*m", "", text)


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


def test_decode_accepts_all_specs():
    """`--spec` accepts each spec of `SPECS`. The fuzz spec has 51 validators, thus 17 cores, and
    an AvailabilityBitfield of 3 bytes.
    """
    output = run("jam-decode", "-d", "0x010000", "-t", "AvailabilityBitfield", "--spec", "fuzz")
    assert json.loads(output) == "0x010000"


def test_decode_default_spec_is_tiny():
    """Without `--spec` and `JAM_SPEC`, jam-decode uses `tiny`, the spec of the conformance
    traces, and not `full`, the default of the library.
    """
    output = run("jam-decode", "-d", "0x01", "-t", "AvailabilityBitfield")
    assert json.loads(output) == "0x01"


def test_decode_follows_jam_spec():
    """Without `--spec`, jam-decode uses `JAM_SPEC`."""
    output = run("jam-decode", "-d", "0x01", "-t", "AvailabilityBitfield", jam_spec="tiny")
    assert json.loads(output) == "0x01"


def test_decode_spec_option_overrides_jam_spec():
    """`--spec` wins over `JAM_SPEC`."""
    output = run(
        "jam-decode", "-d", "0x01", "-t", "AvailabilityBitfield", "--spec", "tiny", jam_spec="full"
    )
    assert json.loads(output) == "0x01"


def test_decode_accepts_fuzzer_aliases_as_in_help():
    """The help text gives `Message` and `WireMessage`. The snake_case forms also work."""
    message = "0x02" + "00" * 32
    expected = run("jam-decode", "-d", message, "-t", "message")
    assert run("jam-decode", "-d", message, "-t", "Message") == expected
    wire_message = "0x" + (33).to_bytes(4, "little").hex() + message[2:]
    expected = run("jam-decode", "-d", wire_message, "-t", "wire_message")
    assert run("jam-decode", "-d", wire_message, "-t", "WireMessage") == expected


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


def test_diff_unified_output_has_one_line_each():
    """Each line of the unified diff, also the header lines and the last line, ends with a line
    break.
    """
    output = without_colors(run("jam-diff", "-d", "0x2a", "-d", "0x2b", "-t", "U8"))
    assert output == "--- Data: 0x2a\n+++ Data: 0x2b\n@@ -1 +1 @@\n-42\n+43\n"


def test_diff_uses_selected_spec():
    """jam-diff gives `-s` to the decode. A tiny AvailabilityBitfield has 1 byte."""
    output = run("jam-diff", "-d", "0x01", "-d", "0x01", "-t", "AvailabilityBitfield", "-s", "tiny")
    assert output == "No differences found.\n"


def test_diff_default_spec_is_tiny():
    """Without `-s` and `JAM_SPEC`, jam-diff uses `tiny`, as jam-decode does."""
    output = run("jam-diff", "-d", "0x01", "-d", "0x01", "-t", "AvailabilityBitfield")
    assert output == "No differences found.\n"


def test_diff_follows_jam_spec():
    """Without `-s`, jam-diff uses `JAM_SPEC`. A full AvailabilityBitfield has 43 bytes."""
    full_data = "0x01" + "00" * 42
    output = run(
        "jam-diff", "-d", full_data, "-d", full_data, "-t", "AvailabilityBitfield", jam_spec="full"
    )
    assert output == "No differences found.\n"


def test_diff_finds_types_as_decode_does():
    """jam-diff accepts the same type names as jam-decode: snake_case names and fuzzer aliases."""
    output = run("jam-diff", "-d", import_spec(5), "-d", import_spec(5), "-t", "import_spec")
    assert output == "No differences found.\n"
    message = "0x02" + "00" * 32
    assert run("jam-diff", "-d", message, "-d", message, "-t", "Message") == output


def test_diff_reports_unknown_type():
    assert "Unknown type 'Nope'" in fail("jam-diff", "-d", "0x2a", "-d", "0x2a", "-t", "Nope")


def test_diff_reports_decode_error_of_input():
    """A decode error names the input that has the error, and shows no traceback."""
    error = fail("jam-diff", "-d", "0x2a", "-d", "0x2a00", "-t", "U8")
    assert "Data: 0x2a00" in error
    assert "Traceback" not in error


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


def test_info_shows_fields_of_tuple_type_mapping():
    """A struct can give its `type_mapping` as a tuple, as `ImportSpec` does."""
    output = run("jam-types-info", "--type", "ImportSpec")
    assert "\nFields:\n  tree_root: OpaqueHash\n  index: U16\n" in output


def test_info_shows_only_attributes_of_the_type():
    """A struct has no element type, and no class of the package uses annotations."""
    output = run("jam-types-info", "--type", "WorkPackageAvailSpec")
    assert "Element type" not in output
    assert "Annotations" not in output


def test_info_finds_fuzzer_aliases_as_decode_does():
    """The README says that `--type` accepts the same names as jam-decode, also the fuzzer
    aliases of its help text.
    """
    for alias, type_name in [
        ("Message", "FuzzerMessage"),
        ("wire_message", "FuzzerWireMessage"),
        ("Report", "FuzzerReport"),
        ("TraceStep", "TraceStep"),
        ("genesis", "Genesis"),
    ]:
        assert f"Type: {type_name}\n" in run("jam-types-info", "--type", alias)


def test_info_shows_type_with_selected_spec():
    """`--spec` also applies to `--type`. A tiny epoch has 12 slots."""
    output = run("jam-types-info", "--spec", "tiny", "--type", "TicketsMark")
    assert "Element count: 12\n" in output


def test_info_finds_types_as_decode_does():
    """jam-types-info accepts the same type names as jam-decode: codec types and snake_case."""
    assert "Type: U8\n" in run("jam-types-info", "--type", "U8")
    assert "Type: ImportSpec\n" in run("jam-types-info", "--type", "import_spec")


def test_info_lists_types_of_all_modules():
    """`--types` lists the types of all modules, also those of `fuzzer.py`."""
    listed = {line.strip() for line in run("jam-types-info", "--types").splitlines()}
    assert {"Block", "WorkReport", "TicketsMark", "FuzzerReport"} <= listed


def test_info_shows_values_of_other_spec():
    """`--spec` shows a spec that is not the current one."""
    assert "  validators_count: 1023\n" in run("jam-types-info", "--spec", "full")


def test_info_shows_default_spec():
    """Without `JAM_SPEC`, the CLI tools use `tiny`, as jam-decode does."""
    assert "Current spec: tiny\n" in run("jam-types-info")


def test_info_follows_jam_spec():
    """Without `--spec`, jam-types-info uses `JAM_SPEC`."""
    assert "Current spec: full\n" in run("jam-types-info", jam_spec="full")
