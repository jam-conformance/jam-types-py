"""Spec selection and type lookup that the CLI tools share."""

import inspect
import os

from scalecodec.base import ScaleDecoder

from jam_types import block, crypto, fuzzer, history, simple, types, work
from jam_types.fuzzer import FuzzerMessage, FuzzerReport, FuzzerWireMessage, Genesis, TraceStep
from jam_types.spec import set_spec

# Spec of the CLI tools when neither `--spec` nor `JAM_SPEC` gives one. The conformance traces use
# `tiny`, so the tools use it too, although the library defaults to `full`.
CLI_DEFAULT_SPEC = 'tiny'

SPEC_HELP = f'Specification to use (default: $JAM_SPEC, or {CLI_DEFAULT_SPEC})'

MODULES = (block, crypto, fuzzer, history, simple, types, work)


def select_spec(spec_name):
    """Set the spec of a CLI tool: `spec_name` (the `--spec` option), else `JAM_SPEC`, else
    `CLI_DEFAULT_SPEC`.
    """
    if spec_name:
        set_spec(spec_name)
    elif 'JAM_SPEC' not in os.environ:
        set_spec(CLI_DEFAULT_SPEC)


def snake_to_camel(name):
    """Convert snake_case to CamelCase."""
    return ''.join(word.capitalize() for word in name.split('_'))


def find_type(name):
    """Find a type class by name in the modules of the package.

    The modules also give the codec types that they import, such as `U8`. The name can also be in
    snake_case: `entropy_buffer` finds `EntropyBuffer`. Return None if no type has the name.
    """
    for candidate in (name, snake_to_camel(name)):
        for module in MODULES:
            obj = getattr(module, candidate, None)
            if inspect.isclass(obj) and issubclass(obj, ScaleDecoder):
                return obj
    return None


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


def types_by_module():
    """Map the short name of each module to the sorted names of the classes that it defines."""
    all_types = {}
    for module in MODULES:
        names = sorted(
            name
            for name, obj in inspect.getmembers(module, inspect.isclass)
            if obj.__module__ == module.__name__
        )
        if names:
            all_types[module.__name__.split('.')[-1]] = names
    return all_types
