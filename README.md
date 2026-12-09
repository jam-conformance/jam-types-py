# JAM Types

Python implementation of types and codecs for the [JAM Protocol](https://graypaper.com).

This package provides SCALE codec implementations for all JAM protocol data
structures, including blocks, work packages, tickets, state transitions, and
cryptographic primitives.

## JAM Codec

The JAM codec is derived from SCALE (Simple Concatenated Aggregate Little-Endian)
with one key difference: **compact integer encoding**. While SCALE uses a
prefix-based compact encoding, JAM codec implements a different approach for
compact integer representation as specified in the JAM protocol.

All other encoding rules (structs, enums, vectors, fixed arrays, etc.) remain
compatible with SCALE.

## Features

- Complete type definitions for JAM protocol structures
- JAM codec encoding/decoding support (SCALE-derived with custom compact integers)
- Multiple specification profiles (full/fuzz/tiny)
- CLI tools for decoding and analyzing JAM data
- Fuzzer support for protocol testing
- Type introspection utilities

## Installation

### Direct Installation

Install from source:

```bash
pip install .
```

Or install in development mode:

```bash
pip install -e .
```

### Shared Virtual Environment

To use the CLI tools and import `jam_types` from your own scripts (such as
`generate-report.py`), install the package into one virtual environment.

Create the virtual environment:

```bash
python3 -m venv ~/.local/pip/jam-types
```

Install the package into it, with the `pip` of the new environment:

```bash
~/.local/pip/jam-types/bin/pip install .
```

Run the tools from `~/.local/pip/jam-types/bin`, or activate the environment first:

```bash
source ~/.local/pip/jam-types/bin/activate
```

### CLI Tools Only

To install only the CLI tools, each in an isolated environment:

```bash
uv tool install .
```

Or, with pipx:

```bash
pipx install .
```

## Usage

### As a Library

```python
from jam_types import Block, WorkReport, ScaleBytes
from jam_types.spec import set_spec

# Use tiny spec (6 validators, 12 epoch length)
set_spec('tiny')

# Decode a block from binary data
blob = open('block.bin', 'rb').read()
scale_bytes = ScaleBytes(blob)
block = Block(data=scale_bytes)
decoded = block.decode()

# Access block fields
print(decoded['header'])
print(decoded['extrinsic'])
```

### CLI Tools

#### jam-decode

Decode binary JAM data to JSON:

```bash
# Decode from file (type inferred from filename)
jam-decode -f report.bin

# Decode with explicit type
jam-decode -f data.bin -t Block

# Decode hex string directly
jam-decode -d "0x2a000000" -t TimeSlot

# Use specific spec
jam-decode -f block.bin -t Block --spec tiny
```

Supported types include:
- Protocol types: `Block`, `Header`, `WorkReport`, `WorkPackage`, etc.
- Fuzzer types: `Genesis`, `TraceStep`, `Report`, `Message`, `WireMessage`. These names
  ignore case and `_`, so `WireMessage` and `wire_message` both work.
- Any type from `jam_types` modules (supports both CamelCase and snake_case)

#### jam-diff

Compare two decoded structures:

```bash
# Compare two files
jam-diff -f block1.bin -f block2.bin -t Block

# Compare hex data
jam-diff -d "0x2a000000" -d "0x2b000000" -t TimeSlot

# Mix files and hex data
jam-diff -f genesis.bin -d "0xabcd" -t genesis

# Verbose mode (show full content with inline markers)
jam-diff -f data1.bin -f data2.bin -t WorkReport -v

# Use specific spec
jam-diff -f block1.bin -f block2.bin -t Block -s tiny
```

#### jam-types-info

Display type and spec information:

```bash
# Show current spec
jam-types-info

# List all available types
jam-types-info --types

# Show structure of specific type
jam-types-info --type Block

# Show spec details
jam-types-info --spec full

# Show structure of specific type with specific spec
jam-types-info --spec tiny --type TicketsMark
```

`jam-types-info --type` accepts the same type names as `jam-decode`.

## Specifications

JAM Types supports multiple protocol specifications:

### Full Spec
- 1023 validators
- 600 epoch length
- 16 max tickets per block

### Fuzz Spec
- 51 validators
- 30 epoch length
- 4 max tickets per block

### Tiny Spec
- 6 validators
- 12 epoch length
- 3 max tickets per block

The library uses the `full` spec by default. The CLI tools use the `tiny` spec by default,
because the conformance traces use it. The `JAM_SPEC` environment variable overrides both
defaults, and the `--spec` option of a CLI tool overrides `JAM_SPEC`.

Set the spec programmatically or via environment variable:

```python
from jam_types.spec import set_spec
set_spec('tiny')
```

```bash
export JAM_SPEC=tiny
```

An unknown `JAM_SPEC` value makes `import jam_types` fail with a `ValueError` that lists the known
specs.

`jam_types.epoch_length` and `jam_types.spec.epoch_length` (and the other spec constants) always
give the value of the current spec. A name imported with `from jam_types import epoch_length` is a
copy: it keeps its value when `set_spec` changes the spec later.

## Development

### Dependencies

This package depends on a custom SCALE codec implementation:
- [jam-codec-py](https://github.com/davxy/jam-codec-py)

`pyproject.toml` pins it to a commit. To update it, change the commit in `pyproject.toml`, then
run `uv lock`.

### Tests

```bash
uv run pytest
```

### Version Bump

`uv.lock` records the project version, and CI runs with `--locked`. Bump the version with
`uv`, which updates `pyproject.toml` and `uv.lock` together:

```bash
uv version --bump patch   # or minor, major
```

If you edit the version in `pyproject.toml` by hand, run `uv lock` afterwards, or CI fails.

## References

- [JAM Protocol Specification](https://graypaper.com)
