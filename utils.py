# utils.py — SHA-256 + manifeste, V2.2
import os
import json
import hashlib
import datetime

def sha256_file(path):
    if not os.path.exists(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def write_manifest(results=None):
    # Version protocole, version script, date, graines, paramètres,
    # n_générées, n_admissibles, n_exclusions, SHA-256 de chaque fichier
    import config as C

    files = [
        "README.md", "PROTOCOL.md", "config.py", "generator.py",
        "conditioning.py", "randomization.py", "identification.py",
        "validation.py", "regulation.py", "statistics.py",
        "utils.py", "main.py", "tests/test_feasibility.py",
    ]
    hashes = {}
    for fp in files:
        hashes[fp] = sha256_file(fp)

    manifest = {
        "version": "TTD V2.2",
        "date": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "protocole": "TTD V2.2 — Consolidation méthodologique",
        "seeds": C.SEEDS,
        "params": {
            "T_CIBLE": C.T_CIBLE, "A": C.A, "K_TH": C.K_TH,
            "K_P": C.K_P, "K_I": C.K_I, "K_D": C.K_D, "K_T": C.K_T,
            "BETA": C.BETA, "LAMBDA_RIDGE": C.LAMBDA_RIDGE,
            "B_PERM": C.B_PERM, "ALPHA": C.ALPHA, "K_CV": C.K_CV,
        },
        "hashes_fichiers": hashes,
        "results_summary": results if results is not None else {},
    }
    if results is not None:
        manifest["n_D_ident"] = results.get("n_D_ident")
        manifest["n_exclusions"] = results.get("n_exclusions")
        manifest["T3_obs"] = results.get("T3_obs")
        manifest["p_value"] = results.get("p_value")

    with open("MANIFEST.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    return manifest