#==========================================
#============ Fuzzer Protocol =============
#==========================================

from scalecodec import Bool, Enum, F64, String, Struct, U8, U32, U64, Vec

from .block import Block, Header
from .simple import ByteArray, ByteSequence, OpaqueHash, TimeSlot
from .utils import class_name as n

# Feature flags for fuzzer capabilities
FEATURE_ANCESTRY = 1 << 0
FEATURE_FORKS = 1 << 1
FEATURES_MASK = FEATURE_ANCESTRY | FEATURE_FORKS

class TrieKey(ByteArray):
    """A 31-byte trie key."""
    element_count = 31

class KeyValue(Struct):
    """Key-value pair structure."""
    type_mapping = [
        ('key', n(TrieKey)),
        ('value', n(ByteSequence))
    ]

class KeyValues(Vec):
    """Vector of key-value pairs."""
    sub_type = n(KeyValue)

class RawState(Struct):
    """Raw blockchain state with root hash and key-value pairs."""
    type_mapping = [
        ('state_root', n(OpaqueHash)),
        ('keyvals', n(KeyValues))
    ]

class Genesis(Struct):
    """Genesis block structure."""
    type_mapping = [
        ('header', n(Header)),
        ('state', n(RawState))
    ]

class TraceStep(Struct):
    """Single step in a fuzzer trace."""
    type_mapping = [
        ('pre_state', n(RawState)),
        ('block', n(Block)),
        ('post_state', n(RawState)),
    ]


class PeerVersion(Struct):
    type_mapping = [
        ('major', n(U8)),
        ('minor', n(U8)),
        ('patch', n(U8)),
    ]

class PeerInfo(Struct):
    type_mapping = [
        ('fuzz_version', n(U8)),
        ('fuzz_features', n(U32)),
        ('jam_version', n(PeerVersion)),
        ('app_version', n(PeerVersion)),
        ('app_name', n(String)),
    ]

class JamSpec(Enum):
    value_list = {
        0: "tiny",
        1: "fuzz",
        2: "full",
    }

class Profile(Enum):
    value_list = {
        0: "empty",
        1: "storage",
        2: "preimages",
        3: "validators_management",
        4: "storage_and_preimages",
        5: "preimages_l0",
        6: "misc",
        7: "management",
        254: "fuzzy",
        255: "full",
    }

class FuzzyProfile(Enum):
    value_list = {
        0: "empty",
        1: "memcheck",
        2: "storage",
        3: "preimages",
        4: "management",
        5: "services",
        10: "misc",
        254: "rand",
        255: "full",
    }

class SourceKind(Enum):
    value_list = {
        0: "local",
        1: "trace",
        2: "remote",
    }

class ReportConfig(Struct):
    type_mapping = [
        ('seed', n(String)),
        ('jam_spec', n(JamSpec)),
        ('max_steps',  n(U32)),
        ('safrole', n(Bool)),
        ('disputes', n(Bool)),
        ('profile', n(Profile)),
        ('fuzzy_profile', n(FuzzyProfile)),
        ('max_work_items', n(U32)),
        ('mutation_ratio', n(F64)),
        ('max_mutations', n(U32)),
        ('source', n(SourceKind)),
        ('skip_slots', n(Bool)),
        ('version', n(String)),
    ]

class RootDiff(Struct):
    type_mapping = [
        ('exp', n(OpaqueHash)),
        ('got', n(OpaqueHash))
    ]

class ValueDiff(Struct):
    type_mapping = [
        ('exp', n(ByteSequence)),
        ('got', n(ByteSequence)),
    ]

class KeyValueDiff(Struct):
    type_mapping = [
        ('key', n(TrieKey)),
        ('diff', n(ValueDiff)),
    ]

class KeyValueDiffs(Vec):
    sub_type = n(KeyValueDiff)

class StateDiff(Struct):
    type_mapping = [
        ('roots', n(RootDiff)),
        ('keyvals', n(KeyValueDiffs)),
    ]

class ImportDiff(Struct):
    type_mapping = [
        ('exp', n(String)),
        ('got', n(String)),
    ]

class FuzzerError(Enum):
    type_mapping = {
        0: ("state_diff", n(StateDiff)),
        1: ("import_result_diff", n(ImportDiff)),
        2: ("communication", n(String)),
        3: ("local_fatal", n(String)),
    }

class ReportStatistics(Struct):
    type_mapping = [
        ('steps', n(U64)),
        ('imported', n(U64)),
        ('import_max_step', n(U64)),
        ('import_min', n(F64)),
        ('import_max', n(F64)),
        ('import_mean', n(F64)),
        ('import_p50', n(F64)),
        ('import_p75', n(F64)),
        ('import_p90', n(F64)),
        ('import_p99', n(F64)),
        ('import_std_dev', n(F64))
    ]

class TargetReport(Struct):
    type_mapping = [
        ('info', n(PeerInfo)),
        ('stats', n(ReportStatistics))
    ]

class Mutations(Vec):
    sub_type = n(String)

class FuzzerReport(Struct):
    type_mapping = [
        ('config', n(ReportConfig)),
        ('stats', n(ReportStatistics)),
        ('target', "Option<TargetReport>"),
        ('error', "Option<FuzzerError>"),
        ('mutant_of', "Option<OpaqueHash>"),
        ('mutations', n(Mutations)),
    ]

class AncestryItem(Struct):
    type_mapping = [
        ('slot', n(TimeSlot)),
        ('header_hash', n(OpaqueHash))
    ]

class Ancestry(Vec):
    sub_type = n(AncestryItem)

class Initialize(Struct):
    type_mapping = [
        ('header', n(Header)),
        ('state', n(KeyValues)),
        ('ancestry', n(Ancestry))
    ]

class FuzzerMessage(Enum):
    type_mapping = {
        0: ("peer_info", n(PeerInfo)),
        1: ("initialize", n(Initialize)),
        2: ("state_root", n(OpaqueHash)),
        3: ("import_block", n(Block)),
        4: ("get_state", n(OpaqueHash)),
        5: ("state", n(KeyValues)),
        255: ("error", n(String))
    }

class FuzzerWireMessage(Struct):
    type_mapping = [
        ('length', n(U32)),
        ('message', n(FuzzerMessage))
    ]
