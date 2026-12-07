"""ADLS access: read-only downloads with a local cache, and a no-overwrite upload."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path, PurePosixPath

from azure.core import MatchConditions
from azure.storage.filedatalake import DataLakeServiceClient

from . import config
from .auth import get_credential


@lru_cache(maxsize=1)
def get_fs():
    svc = DataLakeServiceClient(
        f"https://{config.ADLS_ACCOUNT}.dfs.core.windows.net",
        credential=get_credential())
    return svc.get_file_system_client(config.ADLS_FILESYSTEM)


def list_paths(path: str, recursive: bool = False):
    return list(get_fs().get_paths(path=path, recursive=recursive))


def read_bytes(remote: str) -> bytes:
    return get_fs().get_file_client(remote).download_file().readall()


def local_path(remote: str) -> Path:
    """rag/evaluation/x -> <cache>/evaluation/x ; other zones keep their prefix."""
    parts = PurePosixPath(remote.strip("/")).parts
    if ".." in parts or not parts:
        raise ValueError(f"bad remote path: {remote}")
    if parts[0] == "rag":
        parts = parts[1:]
    return config.CACHE_DIR.joinpath(*parts)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def download_cached(remote: str, expected_sha256: str | None = None) -> Path:
    """Download once into the local cache. Never overwrites an existing local file."""
    dest = local_path(remote)
    if dest.exists():
        if expected_sha256 and sha256_file(dest) != expected_sha256:
            raise ValueError(f"cached file hash mismatch (not overwritten): {dest}")
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    tmp.unlink(missing_ok=True)  # leftover partial download from an earlier failed run
    try:
        with open(tmp, "xb") as f:
            get_fs().get_file_client(remote).download_file().readinto(f)
        if expected_sha256 and sha256_file(tmp) != expected_sha256:
            raise ValueError(f"downloaded file hash mismatch: {remote}")
        if dest.exists():
            raise FileExistsError(dest)
        tmp.rename(dest)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    return dest


def fetch_eval_baseline() -> dict[str, Path]:
    """Copy the evaluation artifacts (v1 and v2) to the local cache and verify hashes.
    v1 files are listed in meta.json, v2 files in meta_v2.json. Never overwrites."""
    base = config.EVAL_REMOTE_DIR
    out: dict[str, Path] = {}
    for meta_name in ("meta.json", "meta_v2.json"):
        meta_path = download_cached(f"{base}/{meta_name}")
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        out[meta_name] = meta_path
        for name, sha in meta["files"].items():
            out[name] = download_cached(f"{base}/{name}", expected_sha256=sha)
    return out


def upload_new(remote: str, payload: bytes, chunk: int = 4 * 1024 * 1024) -> None:
    """Create a new ADLS file. Fails if it already exists (no overwrite)."""
    fc = get_fs().get_file_client(remote)
    fc.create_file(match_condition=MatchConditions.IfMissing)
    for off in range(0, len(payload), chunk):
        part = payload[off:off + chunk]
        fc.append_data(part, offset=off, length=len(part))
    fc.flush_data(len(payload))


def upload_new_verified(remote: str, payload: bytes, chunk: int = 4 * 1024 * 1024) -> str:
    """Create-only upload plus read-back SHA-256 check. Returns the hash.
    Existing remote file: raises at create, nothing is touched.
    Any failure after this call created the file: the file is deleted
    (it is ours, created moments ago), the outcome is printed, and the error is re-raised."""
    want = hashlib.sha256(payload).hexdigest()
    fc = get_fs().get_file_client(remote)
    fc.create_file(match_condition=MatchConditions.IfMissing)   # raises if it exists
    try:
        for off in range(0, len(payload), chunk):
            part = payload[off:off + chunk]
            fc.append_data(part, offset=off, length=len(part))
        fc.flush_data(len(payload))
        got = hashlib.sha256(fc.download_file().readall()).hexdigest()
        if got != want:
            raise ValueError(f"read-back hash mismatch for {remote}")
    except Exception:
        try:
            fc.delete_file()
            print(f"CLEANED UP incomplete remote file: {remote}")
        except Exception as e2:
            print(f"CLEANUP FAILED, remove manually: {remote} ({type(e2).__name__})")
        raise
    return want


if __name__ == "__main__":
    print("ADLS rag/ contents:")
    for p in list_paths("rag"):
        print("  ", p.name)
    print("\nBaseline v1 + v2 (hash-verified against meta.json / meta_v2.json):")
    for name, path in fetch_eval_baseline().items():
        print(f"   {name:18} {path.stat().st_size:>8} B  {path}")
    print("\nOK")