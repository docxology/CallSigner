# Optional index sidecar: format, admission, and lifecycle

Status: experimental, in `experiments/lookup/sidecar.py`. The installed package neither writes nor reads a sidecar.

A sidecar holds the sorted 128-bit values of one registry snapshot, a reference from each value to its registry entry, and optionally a bounded piecewise-linear rank model. It exists to test whether a compact exact table or a rank model is worth adopting. It is acceleration data produced locally from an admitted snapshot. It is never an authority for a lookup result.

## Bytes

All integers are big-endian.

| Field | Bytes | Meaning |
| --- | --- | --- |
| Magic | 4 | `CSIX` |
| Format version | 2 | `1` |
| Algorithm | 1 | `0` sorted table with binary search; `1` piecewise-linear window, then binary search |
| Flags | 1 | `0`; any other value is unsupported |
| Epsilon | 4 | The declared construction target for rank error |
| Parent digest | 32 | Canonical SHA-256 of the registry snapshot |
| Namespace | 1 + n | Length, then ASCII |
| Epoch | 4 | |
| Entries | 4 | Number of keys |
| Segments | 4 | Number of model segments; `0` for the sorted table |
| Proven error | 4 | Largest distance between prediction and true position over all members |
| Keys | 16 per entry | Strictly increasing unsigned 128-bit values |
| References | 4 per entry | Position of the entry in the registry's canonical UUID order |
| Segments | 44 per segment | First key (16), first position (4), slope as a 192-bit fixed-point number scaled by 2^-160 (24) |
| Trailer | 32 | SHA-256 of all preceding bytes |

Construction is deterministic: the same snapshot, algorithm, and epsilon give the same bytes. The graph pin is not part of the sidecar, because the sidecar indexes registry values only. A graph keeps its own binding to the registry digest.

## Admission

A sidecar is admitted against a `Registry` that was itself validated. The checks run in this order and the first failure names the reason.

| Check | Reason code |
| --- | --- |
| The parent is a validated `Registry` | `parent-not-validated` |
| Size within the sidecar byte budget | `sidecar-byte-budget-exceeded` |
| Long enough for its declared counts | `truncated` |
| Magic | `not-a-sidecar` |
| Version, flags, algorithm | `unsupported-format` |
| Epsilon and segment count within budget | `unsupported-parameters`, `segment-budget-exceeded` |
| No bytes after the trailer | `trailing-bytes` |
| Trailer digest | `damaged` |
| Parent digest, namespace, and epoch equal the registry's | `stale-parent` |
| Entry count equals the registry's | `inconsistent-with-parent` |
| Keys strictly increase | `keys-not-strictly-increasing` |
| References are a permutation of the entry positions | `references-not-a-permutation` |
| Each key equals the value of the entry it references | `inconsistent-with-parent` |
| Segment starts increase and positions are in range | `segments-malformed` |
| The recomputed error over all members is within the stored error | `window-does-not-cover-members` |

The last five checks rebuild the sidecar's meaning from the registry. They establish that a lookup through the sidecar equals the exact lookup. The trailer digest detects accidental damage and plays no part in that argument: a party who can write the file can also write a matching trailer.

**Negatives.** After admission, every member lies inside the search window for its own value. A window that does not contain the value therefore proves the value is absent from this snapshot. No separate negative structure is needed.

**Fallback.** `Resolver` returns the registry's own result and error for every lookup. When no sidecar was admitted it calls the exact path and counts a fallback. With `audit=True` it also runs the exact path and counts any disagreement. The counters hold integers only: no key, label, or identity.

## Trust policy

A serialized model is admitted only when all of these hold.

1. The parent registry was validated, and pinned where the caller has a pin.
2. The sidecar passes every admission check against that registry.
3. The file comes from a directory that only the local user can write. A sidecar received from another party is rebuilt locally from the snapshot, which costs less than establishing trust in the sender.

## Lifecycle

`Cache` stores one file per (parent digest, format version, algorithm, epsilon).

- **Reuse.** A second load for the same digest admits the existing file.
- **Invalidation.** A new registry version or epoch has a new canonical digest and so a new file name. An old sidecar is never offered to a new snapshot by name, and `stale-parent` refuses it if it is offered by hand.
- **Atomic publication.** A build writes a `.pending` file, flushes, syncs, and renames. A reader opens a complete file or none.
- **Interrupted builds.** A leftover `.pending` file is never opened by a reader. `clean` removes it.
- **Damage.** A file that fails admission is rebuilt from the registry.
- **Concurrent readers.** Two readers pinned to two snapshots use two files and share no mutable state.
- **Bounds.** The cache holds a fixed number of files. A build that would exceed it is refused with `cache-full`. Cleanup is explicit and keeps the digests the caller names.

## Budgets

| Budget | Value | Result when exceeded |
| --- | --- | --- |
| Sidecar bytes | 4 MiB | `sidecar-byte-budget-exceeded` |
| Segments | 16,384 | `segment-budget-exceeded` |
| Epsilon | 4,096 | `unsupported-parameters` |
| Build time | 30 s | `build-time-budget-exceeded` |
| Cache files | 16 | `cache-full` |
| Exact fallback | One dictionary lookup | Always available for a validated snapshot |

A breach raises `SidecarUnavailable` with the reason code and leaves the validated snapshot untouched. An invalid registry is a different outcome: it raises `RegistryError` at admission and no sidecar is considered.

## Break-even

Let `B` be the build time per snapshot, `A` the admission time per process, `e` the exact per-lookup time, and `s` the per-lookup time through the sidecar, all in seconds. With `p` processes loading the sidecar, the sidecar repays its cost after

`(B + p * A) / (e - s)` lookups

when `e > s`, and never when `e <= s`. [The measured values](lookup-evidence.md#sidecar) decide which case holds.
