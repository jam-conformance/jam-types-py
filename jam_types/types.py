from scalecodec import (
    U8,
    U32,
    BoundedVec,
    Enum,
    FixedLengthArray,
    Struct,
    Vec,
)

from .spec import spec_param
from .simple import *
from .simple import OpaqueHash, TimeSlot, ServiceId, ByteArray, Gas, n
from .crypto import BandersnatchRingCommitment
from .work import WorkReport

#
# Disputes
#

class Disputes(Struct):
    type_mapping = [
        # Good verdicts sequence
        ('good', 'Vec<WorkReportHash>'),
        # Bad verdicts sequence
        ('bad', 'Vec<WorkReportHash>'),
        # Wonky verdicts sequence
        ('wonky', 'Vec<WorkReportHash>'),
        # Offenders sequence
        ('offenders', 'Vec<WorkReportHash>')
    ]

##
# Validator Data
##

class ValidatorMetadata(ByteArray):
    element_count = 128

class ValidatorData(Struct):
    type_mapping = [
        ("bandersnatch", 'BandersnatchPublic'),
        ("ed25519", 'Ed25519Public'),
        ("bls", 'BlsPublic'),
        ("metadata", 'ValidatorMetadata')
    ]

@spec_param(max_elements='validators_count')
class ValidatorsData(BoundedVec):
    sub_type = n(ValidatorData)

#
# Availability Assigments
#

class AvailabilityAssignment(Struct):
    type_mapping = [
        # Full guarantee for the report (report, slot, signatures).
        ('guarantee', 'ReportGuarantee'),
        # Slot at which the guarantee was registered on-chain.
        # Unlike `guarantee.slot`, this is the reference point for the availability timeout.
        ('registered_slot', n(TimeSlot))
    ]

@spec_param(element_count='core_count')
class AvailabilityAssignments(FixedLengthArray):
    sub_type = 'Option<AvailabilityAssignment>'

#
# Statistics
#

class ValidatorActivityRecord(Struct):
    type_mapping = [
        ("blocks", "Compact<U32>"),
        ("tickets", "Compact<U32>"),
        ("pre_images", "Compact<U32>"),
        ("pre_images_size", "Compact<U64>"),
        ("guarantees", "Compact<U32>"),
        ("assurances", "Compact<U32>"),
    ]

@spec_param(max_elements='validators_count')
class ValidatorsStatistics(BoundedVec):
    sub_type = n(ValidatorActivityRecord)

class CoreActivityRecord(Struct):
    type_mapping = [
        # Amount of bytes which are placed into either Audits or Segments DA.
        # This includes the work-bundle (including all extrinsics and imports) as well as all
        # (exported) segments.
        ('da_load', 'Compact<U32>'),
        # Number of validators which formed super-majority for assurance.
        ('popularity', 'Compact<U16>'),
        # Number of segments imported from DA made by core for reported work.
        ('imports', 'Compact<U16>'),
        # Total number of extrinsics used by core for reported work.
        ('extrinsic_count', 'Compact<U16>'),
        # Total size of extrinsics used by core for reported work.
        ('extrinsic_size', 'Compact<U32>'),
        # Number of segments exported into DA made by core for reported work.
        ('exports', 'Compact<U16>'),
        # The work-bundle size. This is the size of data being placed into Audits DA by the core.
        ('bundle_size', 'Compact<U32>'),
        # Total gas consumed by core for reported work. Includes all refinement and authorizations.
        ('gas_used', 'Compact<Gas>'),
    ]

@spec_param(element_count='core_count')
class CoresStatistics(FixedLengthArray):
    sub_type = n(CoreActivityRecord)

class ServiceActivityRecord(Struct):
    type_mapping = [
        # Number of preimages provided to this service.
        ('provided_count', 'Compact<u32>'),
        # Total size of preimages provided to this service.
        ('provided_size', 'Compact<u64>'),
        # Number of work-items refined by service for reported work.
        ('refinement_count', 'Compact<u32>'),
        # Amount of gas used for refinement by service for reported work.
        ('refinement_gas_used', 'Compact<Gas>'),
        # Number of segments imported from the DL by service for reported work.
        ('imports', 'Compact<u32>'),
        # Total number of extrinsics used by service for reported work.
        ('extrinsic_count', 'Compact<u32>'),
        # Total size of extrinsics used by service for reported work.
        ('extrinsic_size', 'Compact<u64>'),
        # Number of segments exported into the DL by service for reported work.
        ('exports', 'Compact<u32>'),
        # Number of work-items accumulated by service.
        ('accumulate_count', 'Compact<u32>'),
        # Number of transfers processed by service during accumulation.
        ('accumulate_transfer_count', 'Compact<u32>'),
        # Amount of gas used for accumulation by service.
        ('accumulate_gas_used', 'Compact<Gas>')
    ]

class ServicesStatisticsMapEntry(Struct):
    type_mapping = [
        ("id", n(ServiceId)),
        ("record", n(ServiceActivityRecord))
    ]

class ServicesStatistics(Vec):
    sub_type = n(ServicesStatisticsMapEntry)

class Statistics(Struct):
    type_mapping = [
        ("vals_curr", n(ValidatorsStatistics)),
        ("vals_last", n(ValidatorsStatistics)),
        ("cores", n(CoresStatistics)),
        ("services", n(ServicesStatistics))
    ]

#
# Misc
#

@spec_param(element_count='avail_bitfield_bytes')
class AvailabilityBitfield(FixedLengthArray):
    sub_type = n(U8)

class AvailAssurance(Struct):
    type_mapping = [
        ("bitfield", n(AvailabilityBitfield)),
        ("validator_index", "U16"),
        ("signature", "Ed25519Signature")
    ]

class Preimage(Struct):
    type_mapping = [
        ("requester", "ServiceId"),
        ("blob", "ByteSequence")
    ]

class Culprit(Struct):
    type_mapping = [
        ("target", "WorkReportHash"),
        ("key", "Ed25519Public"),
        ("signature", "Ed25519Signature")
    ]

class Fault(Struct):
    type_mapping = [
        ("target", "WorkReportHash"),
        ("vote", "Bool"),
        ("key", "Ed25519Public"),
        ("signature", "Ed25519Signature")
    ]

class Judgement(Struct):
    type_mapping = [
        ("vote", "Bool"),
        ("index", "ValidatorIndex"),
        ("signature", "Ed25519Signature")
    ]

@spec_param(max_elements='validators_super_majority')
class Judgements(BoundedVec):
    sub_type = 'Judgement'

class Verdict(Struct):
    type_mapping = [
        ("target", "WorkReportHash"),
        ("age", "EpochIndex"),
        ("votes", "Judgements")
    ]

#
# Tickets
#

class TicketId(OpaqueHash):
    pass

class TicketBody(Struct):
    type_mapping = [
        ('id', 'TicketId'),
        ('attempt', 'U8')
    ]

class TicketEnvelope(Struct):
    type_mapping = [
        ("attempt", "U8"),
        ("signature", "BandersnatchRingVrfSignature")
    ]

@spec_param(element_count='epoch_length')
class TicketsBodies(FixedLengthArray):
    sub_type = n(TicketBody)

@spec_param(max_elements='epoch_length')
class TicketsAccumulator(BoundedVec):
    sub_type = n(TicketBody)

@spec_param(element_count='epoch_length')
class EpochKeys(FixedLengthArray):
    sub_type = 'BandersnatchPublic'

class TicketsOrKeys(Enum):
    type_mapping = {
        0: ('tickets', n(TicketsBodies)),
        1: ('keys', n(EpochKeys))
    }

#
# Safole
#

class SafroleState(Struct):
    type_mapping = [
        ('waiting_validators', n(ValidatorsData)),
        ('ring_commitment', n(BandersnatchRingCommitment)),
        ('tickets_or_keys', n(TicketsOrKeys)),
        ('ticket_accumulator', n(TicketsAccumulator)),
    ]

#
# Guarantees
#

class GuaranteeSignature(Struct):
    type_mapping = [
        ('validator_index', 'ValidatorIndex'),
        ('signature', 'Ed25519Signature')
    ]

class GuaranteeSignatures(Vec):
    sub_type = 'GuaranteeSignature'

class ReportGuarantee(Struct):
    type_mapping = [
        ('report', 'WorkReport'),
        ('slot', 'TimeSlot'),
        ('signatures', 'GuaranteeSignatures')
    ]

#
# Services
#

class ServiceInfo(Struct):
    type_mapping = [
        ('version', n(U8)),
        ('code_hash', 'OpaqueHash'),
        ('supervisor', n(ServiceId)),
        ('supervisor_creation_slot', n(TimeSlot)),
        ('balance', 'U64'),
        ('supervisor_balance', 'U64'),
        ('min_item_gas', 'Gas'),
        ('min_memo_gas', 'Gas'),
        ('bytes', 'U64'),
        ('deposit_offset', 'U64'),
        ('items', n(U32)),
        ('creation_slot', n(TimeSlot)),
        ('last_accumulation_slot', n(TimeSlot)),
        ('parent_service', n(ServiceId))
    ]

class AlwaysAccumulateMapEntry(Struct):
    type_mapping = [
        ('id', n(ServiceId)),
        ('gas', n(Gas)),
    ]

@spec_param(element_count='core_count')
class CoreAssignmentPrivileges(FixedLengthArray):
    sub_type = n(ServiceId)

class Privileges(Struct):
    type_mapping = [
        ('bless', n(ServiceId)),
        ('assign', n(CoreAssignmentPrivileges)),
        ('designate', n(ServiceId)),
        ('register', n(ServiceId)),
        ('always_acc', "Vec<AlwaysAccumulateMapEntry>"),
    ]

class AccumulationOutputItem(Struct):
    type_mapping = [
        ('service_id', n(ServiceId)),
        ('output_hash', n(OpaqueHash))
    ]

class AccumulationOutput(Vec):
    sub_type = n(AccumulationOutputItem)
