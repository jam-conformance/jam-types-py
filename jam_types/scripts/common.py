"""Type lookup that the CLI tools share."""

import inspect

from scalecodec.base import ScaleDecoder

from jam_types import block, crypto, fuzzer, history, simple, types, work

MODULES = (block, crypto, fuzzer, history, simple, types, work)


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
