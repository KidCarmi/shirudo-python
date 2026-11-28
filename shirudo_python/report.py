"""Immutable projections of Shirudo's schema-1 status document."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Final, Literal

from ._summary import StatusSummary


class Missing(Enum):
    """A field omitted by the producer. Compare with MISSING by identity."""

    MISSING = "missing"


MISSING: Final[Literal[Missing.MISSING]] = Missing.MISSING


@dataclass(frozen=True, slots=True)
class Condition:
    type: str
    status: str
    detail: str


@dataclass(frozen=True, slots=True)
class Certificate:
    sha256: str
    fingerprint: str
    primary: bool


@dataclass(frozen=True, slots=True)
class KeyringCertificate:
    sha256: str
    fingerprint: str
    primary: bool | Missing
    config: bool | Missing
    subject: str | None
    algorithm: str | None
    not_before: str | None
    key_serial: int | None
    key_description: str | None
    frozen: bool | None


@dataclass(frozen=True, slots=True)
class KeyringLink:
    serial: int
    type: str | None
    description: str | None
    frozen: bool


@dataclass(frozen=True, slots=True)
class Keyring:
    present: bool
    serial: int | None
    serial_pinned: int | None
    serial_matches: bool | None
    certs: tuple[KeyringCertificate, ...]
    other_links: tuple[KeyringLink, ...]


@dataclass(frozen=True, slots=True)
class LoadedUpatch:
    name: str
    location: str
    status: str
    n_maps: int
    missed_runs: int | None | Missing
    loaded_at: str
    age_sec: int | None
    payload_sha256: str | None


@dataclass(frozen=True, slots=True)
class Assets:
    root: str
    cert: bool
    signing_key: bool
    eventlog: bool
    eventlog_bytes: int
    upatches: int | None
    bpffs_mounted: bool


@dataclass(frozen=True, slots=True)
class AttemptCounts:
    total: int
    counters: Mapping[str, int]


@dataclass(frozen=True, slots=True)
class ConfigActivation:
    root_hash: str
    activation_pending: bool
    error: str | None


@dataclass(frozen=True, slots=True)
class EventUpatch:
    name: str
    payload_sha256: str


@dataclass(frozen=True, slots=True)
class Event:
    type: str
    ts: str | Missing
    digest: str | Missing
    set_digest: str | Missing
    upatch: EventUpatch | Missing


@dataclass(frozen=True, slots=True)
class EventLog:
    present: bool
    entries: int
    bytes: int
    events: tuple[Event, ...] | Missing


@dataclass(frozen=True, slots=True)
class Tpm:
    reachable: bool
    nv_index: str
    chain: str | None
    nv_name: str | None
    register_bound: bool
    register_anchored: bool
    init_records: int
    register_rebound: bool
    pcr: int
    phase_pcr: int
    pcr_before: str | None
    phase_before: str | None
    bound_in: str | None
    chain_matches_eventlog: bool | None
    eventlog: EventLog


@dataclass(frozen=True, slots=True)
class UpatchTree:
    configured: bool
    pending: bool
    state: Missing | None
    tree_id: str | Missing
    generation: int | Missing
    last_seq: int | Missing
    projection_root: str | Missing
    manifest_digest: str | Missing
    eventlog_projection_root: str | None
    eventlog_matches_state: bool | None


@dataclass(frozen=True, slots=True)
class SystemInventory:
    hostname: str
    os: str
    kernel_release: str
    kernel_version: str
    kernel_build_id: str
    kernel_config: Mapping[str, str]
    architecture: str
    machine_id: str
    boot_id: str
    nproc: int
    mem_total_kb: int
    mem_avail_kb: int
    disk_total_kb: int
    disk_used_kb: int
    uptime_seconds: int


@dataclass(frozen=True, slots=True)
class StatusReport:
    """Host-reported data. The producer supplies all verdicts and measurements."""

    summary: StatusSummary
    conditions: tuple[Condition, ...]
    lsm_attached: bool
    keyring_mode: str
    keyring_present: bool
    keyring_serial: int | None
    keyring_serial_pinned: int | None
    keyring_serial_matches: bool | None
    cert_present: bool
    certs: tuple[Certificate, ...]
    certs_revoked: int
    certs_unvouched: int
    certs_enrolled: int | None
    bpf_keyring: Keyring
    dm_verity_keyring: Keyring
    signing_key_present: bool
    upatches_loaded: tuple[LoadedUpatch, ...]
    assets: Assets
    tamper_attempts: AttemptCounts | None
    integrity_attempts: AttemptCounts | None | Missing
    config: ConfigActivation | None
    system: SystemInventory | Missing
    tpm: Tpm
    upatch_tree: UpatchTree
