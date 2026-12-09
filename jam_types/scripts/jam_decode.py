#!/usr/bin/env python3

from jam_types.fuzzer import Genesis, TraceStep, FuzzerMessage, FuzzerWireMessage, FuzzerReport
from jam_types import spec, ScaleBytes
from jam_types.scripts.common import find_type
import json
import argparse
import os
import re
import sys

def process_hex_string(hex_string):
    """Process hex string by removing whitespace and optional '0x' prefix"""
    hex_string = hex_string.strip()
    # Remove any whitespace and optional '0x' prefix
    hex_string = hex_string.replace(' ', '').replace('\n', '').replace('\t', '')
    if hex_string.startswith('0x'):
        hex_string = hex_string[2:]
    return bytes.fromhex(hex_string)


def read_input(filename=None, is_hex=False, hex_data=None):
    """Return the bytes to decode: from `hex_data`, or from a binary or hex file."""
    if hex_data:
        # Process hex data directly
        blob = process_hex_string(hex_data)
    elif is_hex:
        with open(filename, 'r') as file:
            hex_string = file.read()
            blob = process_hex_string(hex_string)
    else:
        with open(filename, 'rb') as file:
            blob = file.read()
    return blob


def decode(type_class, blob):
    """Decode `blob` as `type_class` and return the value."""
    return type_class(data=ScaleBytes(blob)).decode()


def alias_key(name):
    """Key of a type alias: case and `_` do not matter, so `WireMessage` is `wire_message`."""
    return name.lower().replace('_', '')


FUZZER_ALIASES = {
    alias_key('genesis'): Genesis,
    alias_key('trace_step'): TraceStep,
    alias_key('message'): FuzzerMessage,
    alias_key('wire_message'): FuzzerWireMessage,
    alias_key('report'): FuzzerReport,
}


def resolve_type(name):
    """Return the type class for a fuzzer alias or a type name, or None."""
    return FUZZER_ALIASES.get(alias_key(name)) or find_type(name)


def main():
    parser = argparse.ArgumentParser(description='Decode binary files to JSON',
                                   formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument('-x', '--hex', action='store_true',
                       help='Treat input file as hex string instead of binary data')
    parser.add_argument('-d', '--data', type=str,
                       help='Hex data to decode directly (alternative to filename)')
    parser.add_argument('-f', '--file', dest='filename', type=str,
                       help='Binary file to decode')
    parser.add_argument('--spec', type=str, choices=list(spec.SPECS),
                       help='Specification to use (default: $JAM_SPEC, or full)')

    type_help = "Type to use for decoding:\n"
    type_help += " * Report: fuzzer report (generally `report.bin`)\n"
    type_help += " * Genesis: trace genesis (generally `genesis.bin`)\n"
    type_help += " * TraceStep: trace step (generally `nnnnnnnn.bin`)\n"
    type_help += " * Message: fuzzer protocol message (with no length prefix)\n"
    type_help += " * WireMessage: fuzzer protocol message (with length prefix)\n"
    type_help += " * Or any type name from jam_types (e.g., 'Block', 'block', 'EntropyBuffer', 'entropy_buffer')\n"

    parser.add_argument('-t', '--type', type=str, help=type_help)

    args = parser.parse_args()

    if args.spec:
        spec.set_spec(args.spec)

    # Validate input arguments
    if not args.data and not args.filename:
        print("Error: Must specify either --file or --data option", file=sys.stderr)
        sys.exit(1)

    if args.data and args.filename:
        print("Error: Cannot specify both --file and --data option", file=sys.stderr)
        sys.exit(1)

    if args.data and args.hex:
        print("Error: --hex option is not needed when using --data (data is always treated as hex)", file=sys.stderr)
        sys.exit(1)

    if not args.type:
        if args.data:
            print("Error: Type must be specified when using --data option", file=sys.stderr)
            sys.exit(1)

        filename = os.path.basename(args.filename)
        inferred_type = os.path.splitext(filename)[0]
        if re.match(r'^\d{8}$', inferred_type):
            inferred_type = 'trace_step'
        print(f"No type specified, attempting to decode as '{inferred_type}' based on filename", file=sys.stderr)
        if alias_key(inferred_type) not in FUZZER_ALIASES:
            print(f"Error: Cannot infer type from filename '{filename}'. Please specify a type.", file=sys.stderr)
            sys.exit(1)
        args.type = inferred_type

    decode_type = resolve_type(args.type)
    if decode_type is None:
        print(f"Error: Unknown type '{args.type}'. Please specify a valid type.", file=sys.stderr)
        sys.exit(1)

    blob = read_input(args.filename, args.hex, args.data)
    print(json.dumps(decode(decode_type, blob), indent=4))

if __name__ == '__main__':
    main()
