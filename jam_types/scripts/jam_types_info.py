#!/usr/bin/env python3
"""
JAM Types information tool.
"""

import argparse
import sys
from jam_types.spec import get_current_spec, get_spec_params, set_spec, SPECS
from jam_types.scripts.common import find_type, types_by_module

def print_type_structure(type_class):
    """Print the structure of a type class."""
    print(f"Type: {type_class.__name__}")
    print(f"Module: {type_class.__module__}")
    print(f"Base classes: {[base.__name__ for base in type_class.__bases__]}")

    # Print docstring if available
    if type_class.__doc__:
        print(f"\nDocumentation: {type_class.__doc__.strip()}")

    # Print type_mapping for Struct types
    if hasattr(type_class, 'type_mapping'):
        type_mapping = type_class.type_mapping
        if isinstance(type_mapping, (list, tuple)):
            print("\nFields:")
            for field_name, field_type in type_mapping:
                print(f"  {field_name}: {field_type}")
        elif isinstance(type_mapping, dict):
            print("\nEnum variants:")
            for variant_id, (variant_name, variant_type) in type_mapping.items():
                print(f"  {variant_id}: {variant_name} -> {variant_type}")

    # Print sub_type for Vec/Array types
    if getattr(type_class, 'sub_type', None) is not None:
        print(f"\nElement type: {type_class.sub_type}")

    # Print element_count for FixedLengthArray
    if hasattr(type_class, 'element_count'):
        print(f"Element count: {type_class.element_count}")

    # Print max_elements for BoundedVec
    if hasattr(type_class, 'max_elements'):
        print(f"Max elements: {type_class.max_elements}")

    # Print spec-dependent attributes if available
    spec_params = get_spec_params(type_class)
    if spec_params:
        print("\nSpec-dependent attributes:")
        for attr_name, attr_value in spec_params.items():
            print(f"  {attr_name}: {attr_value}")

def main():
    """Display information about jam_types."""
    parser = argparse.ArgumentParser(description="Display jam_types information")
    parser.add_argument("--spec", choices=list(SPECS),
                        help="Show information for specific spec, or use it for --type")
    parser.add_argument("--types", action="store_true", help="Show all defined types")
    parser.add_argument("--type", help="Show structure of a specific type")
    args = parser.parse_args()

    if args.spec:
        set_spec(args.spec)

    if args.type:
        type_class = find_type(args.type)
        if type_class is None:
            print(f"Error: Type '{args.type}' not found")
            sys.exit(1)
        print_type_structure(type_class)
    elif args.types:
        all_types = types_by_module()
        print("All types defined in jam_types modules:")
        for module_name, types_list in all_types.items():
            print(f"\n{module_name}:")
            for type_name in types_list:
                print(f"  {type_name}")
    elif args.spec:
        spec_info = SPECS[args.spec]
        print(f"Spec: {args.spec}")
        for key, value in spec_info.items():
            print(f"  {key}: {value}")
    else:
        current_spec = get_current_spec()
        print(f"Current spec: {current_spec}")
        print(f"Available specs: {list(SPECS.keys())}")
        print("\nUse --types to see all defined types")
        print("Use --type <TypeName> to see structure of a specific type")


if __name__ == "__main__":
    main()
