import csv
import gzip
import hashlib
import json
import tarfile
import zipfile
from pathlib import Path

RAW_ROOT = Path("data/raw")
REPORT_DIR = Path("data/reports")
REPORT_DIR.mkdir(parents=True, exist_ok=True)

SOURCES = ["zenodo_dsa", "code_contests", "project_codenet"]
audit_rows = []
manifest = {}


def sha256_fast(path: Path, max_mb: int = 50) -> str:
    """Full SHA-256 for files <=50MB; fast 5MB header hash for large archives."""
    h = hashlib.sha256()
    size = path.stat().st_size
    with path.open("rb") as f:
        if size <= max_mb * 1024 * 1024:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
            return h.hexdigest()
        h.update(f.read(5 * 1024 * 1024))
        return f"head5mb:{h.hexdigest()}"


def inspect_zip(path: Path) -> dict:
    info = {"archive_type": "zip", "inner_file_count": 0, "sample_entries": [], "licence_entries": [], "sample_preview": {}}
    with zipfile.ZipFile(path, "r") as zf:
        members = [m for m in zf.infolist() if not m.is_dir()]
        info["inner_file_count"] = len(members)
        info["sample_entries"] = [
            f"{m.filename} ({round(m.file_size / (1024*1024), 2)} MB)"
            for m in members[:25]
        ]
        info["licence_entries"] = [
            m.filename for m in members
            if any(k in m.filename.lower() for k in ("license", "licence", "readme", "notice", "rights"))
        ][:15]
        # Preview first 3 lines of up to 3 text/csv/json files inside the zip
        for m in members:
            ext = Path(m.filename).suffix.lower()
            if ext in {".csv", ".tsv", ".json", ".jsonl", ".txt", ".md"} and len(info["sample_preview"]) < 3:
                try:
                    with zf.open(m, "r") as f:
                        lines = []
                        for _ in range(3):
                            line = f.readline().decode("utf-8", errors="ignore").strip()
                            if line:
                                lines.append(line[:200])
                        info["sample_preview"][m.filename] = lines
                except Exception as e:
                    info["sample_preview"][m.filename] = [f"error: {e}"]
    return info


def inspect_gz(path: Path) -> dict:
    """Handles both .tar.gz (even if named .gz) and single-file .gz using fast streaming."""
    info = {"archive_type": "gz", "sample_entries": [], "sample_preview": {}}
    try:
        # Streaming mode 'r|gz' reads only the first entries without decompressing gigabytes
        with tarfile.open(path, "r|gz") as tf:
            info["archive_type"] = "tar.gz"
            count = 0
            for member in tf:
                if member.isfile():
                    info["sample_entries"].append(
                        f"{member.name} ({round(member.size / (1024*1024), 3)} MB)"
                    )
                    ext = Path(member.name).suffix.lower()
                    if ext in {".csv", ".tsv", ".json", ".jsonl", ".txt", ".md"} and len(info["sample_preview"]) < 3:
                        f = tf.extractfile(member)
                        if f:
                            lines = [
                                f.readline().decode("utf-8", errors="ignore").strip()[:200]
                                for _ in range(3)
                            ]
                            info["sample_preview"][member.name] = [l for l in lines if l]
                    count += 1
                    if count >= 25:
                        info["note"] = "Stopped streaming after first 25 files for speed."
                        break
        return info
    except tarfile.ReadError:
        # Plain single-file gzip (e.g., csv.gz or jsonl.gz)
        with gzip.open(path, "rt", encoding="utf-8", errors="ignore") as f:
            lines = [f.readline().strip()[:200] for _ in range(5)]
        info["sample_preview"][path.name] = [l for l in lines if l]
        return info
    except Exception as e:
        info["error"] = str(e)
        return info


for src in SOURCES:
    src_dir = RAW_ROOT / src
    files = [p for p in src_dir.rglob("*") if p.is_file()]
    total_bytes = sum(p.stat().st_size for p in files)
    archive_details = {}

    for p in files[:20]:
        ext = p.suffix.lower()
        size_mb = round(p.stat().st_size / (1024 * 1024), 2)
        digest = sha256_fast(p)
        details = None
        if ext == ".zip":
            details = inspect_zip(p)
        elif ext in {".gz", ".tgz", ".tar"}:
            details = inspect_gz(p)

        if details:
            archive_details[p.name] = details

        audit_rows.append({
            "source": src,
            "relative_path": str(p.relative_to(src_dir)),
            "size_mb": size_mb,
            "extension": ext,
            "sha256": digest,
            "archive_summary": json.dumps(details)[:500] if details else "",
        })

    manifest[src] = {
        "file_count": len(files),
        "total_size_mb": round(total_bytes / (1024 * 1024), 2),
        "files": [p.name for p in files[:20]],
        "archive_inspection": archive_details,
        "redistribution_approved": False,
    }

with (REPORT_DIR / "dataset_audit.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f, fieldnames=["source", "relative_path", "size_mb", "extension", "sha256", "archive_summary"]
    )
    writer.writeheader()
    writer.writerows(audit_rows)

with (REPORT_DIR / "source_manifest.json").open("w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)

print(json.dumps(manifest, indent=2))
print("\nSaved data/reports/dataset_audit.csv and data/reports/source_manifest.json")