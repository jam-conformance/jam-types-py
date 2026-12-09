"""Tests of the spec handling: the spec constants and the `JAM_SPEC` environment variable."""

import os
import subprocess
import sys

import pytest

import jam_types
from jam_types.spec import SPECS, get_current_spec, set_spec

SPEC_DEPENDENT_CONSTANTS = (
    "validators_count",
    "epoch_length",
    "max_tickets_per_block",
    "core_count",
    "validators_super_majority",
    "avail_bitfield_bytes",
)


@pytest.fixture
def tiny_spec():
    original_spec = get_current_spec()
    set_spec("tiny")
    try:
        yield
    finally:
        set_spec(original_spec)


def test_set_spec_updates_spec_module(tiny_spec):
    assert jam_types.spec.epoch_length == 12
    assert jam_types.spec.validators_count == 6
    assert jam_types.spec.core_count == 2


def test_set_spec_updates_top_level_constants(tiny_spec):
    for name in SPEC_DEPENDENT_CONSTANTS:
        assert getattr(jam_types, name) == getattr(jam_types.spec, name), name


def test_unknown_top_level_attribute_raises_attribute_error():
    with pytest.raises(AttributeError):
        jam_types.no_such_name


def import_jam_types(jam_spec):
    env = dict(os.environ, JAM_SPEC=jam_spec)
    return subprocess.run(
        [sys.executable, "-c", "import jam_types; print(jam_types.spec.get_current_spec())"],
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )


def test_jam_spec_selects_spec():
    result = import_jam_types("TINY")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "tiny"


def test_unknown_jam_spec_gives_clear_error():
    result = import_jam_types("bogus")
    assert result.returncode != 0
    assert "KeyError" not in result.stderr
    assert "Unknown spec: bogus" in result.stderr
    for spec_name in SPECS:
        assert spec_name in result.stderr
