import os
import logging

# Names of the spec constants that `_update_globals` sets
_CONSTANT_NAMES = (
    'validators_count', 'epoch_length', 'max_tickets_per_block',
    'validators_per_core', 'core_count', 'validators_super_majority', 'avail_bitfield_bytes',
    'auth_pool_max_size', 'auth_queue_size', 'hash_size',
    'recent_blocks_max_size',
)

# Spec-dependent class attributes: class -> {attribute name: spec constant name}
_spec_params = {}

def spec_param(**params):
    """Class decorator that binds class attributes to spec constants.

    Each keyword maps an attribute name to the name of a spec constant. The decorator sets the
    attribute to the value of the current spec, and `set_spec` updates it when the spec changes.
    """
    def decorate(cls):
        for attr_name, const_name in params.items():
            if const_name not in _CONSTANT_NAMES:
                raise ValueError(f"Unknown spec constant: {const_name}")
            setattr(cls, attr_name, globals()[const_name])
        _spec_params[cls] = dict(params)
        return cls
    return decorate

def get_spec_params(cls):
    """Return the spec-dependent attributes of a class: {attribute name: spec constant name}."""
    return dict(_spec_params.get(cls, {}))

# Spec configurations
SPECS = {
    'full': {
        'validators_count': 1023,
        'epoch_length': 600,
        'max_tickets_per_block': 16,
    },
    'fuzz': {
        'validators_count': 51,
        'epoch_length': 30,
        'max_tickets_per_block': 4,
    },
    'tiny': {
        'validators_count': 6,
        'epoch_length': 12,
        'max_tickets_per_block': 3,
    }
}

def _check_spec(spec_name):
    """Return `spec_name` if it names a known spec, or raise ValueError."""
    if spec_name not in SPECS:
        raise ValueError(f"Unknown spec: {spec_name}. Available specs: {list(SPECS.keys())}")
    return spec_name

# Get spec from the JAM_SPEC environment variable, default to 'full'
_current_spec = _check_spec(os.environ.get('JAM_SPEC', 'full').lower())

def set_spec(spec_name):
    """Set the current spec configuration."""
    global _current_spec
    _current_spec = _check_spec(spec_name)
    _update_globals()
    _update_type_classes()

def get_current_spec():
    """Get the name of the current spec."""
    return _current_spec

def _update_globals():
    """Update all derived globals based on current spec."""
    global validators_count, epoch_length, max_tickets_per_block
    global validators_per_core, core_count, validators_super_majority, avail_bitfield_bytes
    global auth_pool_max_size, auth_queue_size, hash_size
    global recent_blocks_max_size

    logging.debug("Using JAM spec: %s", _current_spec)
    spec = SPECS[_current_spec]

    # Base globals from spec
    validators_count = spec['validators_count']
    epoch_length = spec['epoch_length']
    max_tickets_per_block = spec['max_tickets_per_block']

    # Derived values
    validators_per_core = 3
    core_count = validators_count // validators_per_core
    validators_super_majority = validators_count // 3 * 2 + 1
    avail_bitfield_bytes = (core_count + 7) // 8

    # Fixed values
    auth_pool_max_size = 8
    auth_queue_size = 80
    hash_size = 32
    recent_blocks_max_size = 8

def _update_type_classes():
    """Update all registered spec-dependent classes."""
    for cls, params in _spec_params.items():
        for attr_name, glob_name in params.items():
            logging.debug("Updating {} {} = {}".format(cls, attr_name, globals()[glob_name]))
            setattr(cls, attr_name, globals()[glob_name])

# Initialize globals with current spec
_update_globals()
