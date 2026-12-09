from .simple import *
from . import spec as spec
from .spec import SPECS, get_current_spec, set_spec
from .crypto import *
from .types import *
from .block import *
from .work import *
from .history import *
from .utils import *
from . import fuzzer as fuzzer

from scalecodec import ScaleBytes

__all__ = ['ScaleBytes']


def __getattr__(name):
    """Return the current value of a spec constant, such as `jam_types.epoch_length`.

    The constants are not copied into this module, because a copy does not follow `set_spec`.
    """
    if name in spec._CONSTANT_NAMES:
        return getattr(spec, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
