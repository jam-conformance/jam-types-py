import collections
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from scalecodec.base import (
    RuntimeConfiguration,
    RuntimeConfigurationObject,
    ScaleDecoder,
)

from jam_types.spec import SPECS, get_current_spec, set_spec

SNAPSHOT = Path(__file__).parent / "data" / "structure.json"
ATTRIBUTES = ("type_mapping", "value_list", "sub_type", "element_count", "max_elements")


def codec_classes():
    return RuntimeConfigurationObject.all_subclasses(ScaleDecoder)


def package_types():
    return sorted(
        (cls for cls in codec_classes() if cls.__module__.partition(".")[0] == "jam_types"),
        key=lambda cls: cls.__name__,
    )


def describe_item(item):
    if isinstance(item, tuple):
        name, type_string = item
        return f"{name}: {type_string}"
    return item


def describe(value):
    if isinstance(value, dict):
        return [f"{index} {describe_item(item)}" for index, item in value.items()]
    if isinstance(value, (list, tuple)):
        return [describe_item(item) for item in value]
    return value


def type_record(cls):
    record = {"bases": [base.__name__ for base in cls.__bases__]}
    for attribute in ATTRIBUTES:
        value = getattr(cls, attribute, None)
        if value not in (None, []):
            record[attribute] = describe(value)
    return record


def merge_specs(structure_by_spec):
    merged = {}
    for type_name, record in next(iter(structure_by_spec.values())).items():
        merged[type_name] = {}
        for attribute, value in record.items():
            by_spec = {
                spec_name: structure[type_name][attribute]
                for spec_name, structure in structure_by_spec.items()
            }
            same_in_all_specs = all(other == value for other in by_spec.values())
            merged[type_name][attribute] = value if same_in_all_specs else by_spec
    return merged


def structure_of_all_specs():
    original_spec = get_current_spec()
    structure_by_spec = {}
    try:
        for spec_name in SPECS:
            set_spec(spec_name)
            structure_by_spec[spec_name] = {
                cls.__name__: type_record(cls) for cls in package_types()
            }
    finally:
        set_spec(original_spec)
    return merge_specs(structure_by_spec)


def test_structure_matches_snapshot():
    """A refactor must not change the encoding of a type. A change of this snapshot is a change of
    the wire format. Update the snapshot only for a Gray Paper change: `UPDATE_SNAPSHOT=1 pytest`.
    """
    structure = structure_of_all_specs()
    if os.environ.get("UPDATE_SNAPSHOT"):
        SNAPSHOT.write_text(json.dumps(structure, indent=2, sort_keys=True) + "\n")
    assert structure == json.loads(SNAPSHOT.read_text())


def type_strings(cls):
    mapping = cls.type_mapping or ()
    if isinstance(mapping, dict):
        mapping = mapping.values()
    strings = [type_string for _, type_string in mapping]
    if cls.sub_type:
        strings.append(cls.sub_type)
    return strings


def unresolved_names(type_string):
    generic = re.fullmatch(r"(\w+)<(.+)>", type_string)
    if generic:
        return unresolved_names(generic[1]) + unresolved_names(generic[2])
    if RuntimeConfiguration().get_decoder_class(type_string) is None:
        return [type_string]
    return []


def test_type_strings_resolve():
    """The codec resolves a type name in a string only at decode time. A typo, or a class that a
    refactor removes from the imported modules, must fail here and not at the first decode.
    """
    unresolved = {}
    for cls in package_types():
        names = [name for string in type_strings(cls) for name in unresolved_names(string)]
        if names:
            unresolved[cls.__name__] = names
    assert unresolved == {}


FUZZER_DECODE_AFTER_OTHER_DECODE = """
import jam_types
from scalecodec import ScaleBytes

jam_types.U8(ScaleBytes("0x2a")).decode()

from jam_types.fuzzer import KeyValues

one_pair = "0x01" + "00" * 31 + "00"
assert KeyValues(ScaleBytes(one_pair)).decode() == [{"key": "0x" + "00" * 31, "value": "0x"}]
assert not hasattr(jam_types, "KeyValues")
"""


def test_fuzzer_types_are_registered_on_import():
    """The codec builds its type registry once, at the first decode. `import jam_types` must
    define the fuzzer types before that, so that a later decode of a fuzzer type finds the types
    of its fields. The fuzzer names stay in `jam_types.fuzzer`.

    Run in a new process: in this process, the registry already exists.
    """
    subprocess.run(
        [sys.executable, "-c", FUZZER_DECODE_AFTER_OTHER_DECODE],
        check=True,
        cwd=Path(__file__).parent.parent,
    )


def test_type_names_are_unique():
    """The codec registry finds a class by its lower-case name. For two classes with the same name,
    it keeps one of them, and the choice is not known. The snapshot also uses the name as the key.
    """
    classes_by_name = collections.defaultdict(list)
    for cls in codec_classes():
        if "<" not in cls.__name__ and "::" not in cls.__name__:
            classes_by_name[cls.__name__.lower()].append(f"{cls.__module__}.{cls.__name__}")
    clashes = {
        name: paths
        for name, paths in classes_by_name.items()
        if len(paths) > 1 and any(path.startswith("jam_types") for path in paths)
    }
    assert clashes == {}
