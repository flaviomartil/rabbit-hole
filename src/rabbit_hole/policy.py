"""Safety policy, path containment, and digest-bound ActionIntent guards."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .models import ActionIntent


class PolicyViolation(PermissionError):
    """Raised when an operation violates Rabbit Hole's safety policy."""


def sha256_bytes(data: bytes) -> str:
    """Return canonical lowercase hex SHA-256 digest."""
    return hashlib.sha256(data).hexdigest()


def sha256_json(obj: Any) -> str:
    """Return deterministic SHA-256 digest of a JSON-serializable object."""
    encoded = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return sha256_bytes(encoded)


def ensure_contained_path(target: Path, root: Path | None = None) -> Path:
    """Resolve target and enforce containment within root (default: CWD)."""
    base = (root or Path.cwd()).resolve()
    resolved = target.expanduser().resolve()
    try:
        resolved.relative_to(base)
    except ValueError as exc:
        raise PolicyViolation(
            f"Path '{resolved}' escapes allowed workspace root '{base}'."
        ) from exc
    return resolved


def build_action_intent(
    action: str,
    target_path: Path,
    payload: bytes,
    *,
    dry_run: bool = False,
    approved: bool = False,
) -> ActionIntent:
    """Construct a digest-bound ActionIntent for a file write or state mutation."""
    return ActionIntent(
        action=action,
        target_path=str(target_path),
        payload_sha256=sha256_bytes(payload),
        dry_run=dry_run,
        approved=approved,
    )


def verify_and_write_bytes(
    intent: ActionIntent,
    payload: bytes,
    *,
    root: Path | None = None,
) -> Path:
    """Verify digest binding, containment, and approval before writing bytes."""
    actual_digest = sha256_bytes(payload)
    if actual_digest != intent.payload_sha256:
        raise PolicyViolation(
            f"Digest mismatch for action '{intent.action}': expected {intent.payload_sha256}, got {actual_digest}."
        )
    target = ensure_contained_path(Path(intent.target_path), root=root)
    if intent.dry_run:
        return target
    if not intent.approved:
        raise PolicyViolation(
            f"Action '{intent.action}' requires explicit approval (read-only default)."
        )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)
    return target
