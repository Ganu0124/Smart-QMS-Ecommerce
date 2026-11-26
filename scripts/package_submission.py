import os
import zipfile

def make_clean_zip(output_path="ShopAssure_QMS_Submission.zip"):
    root_dir = os.path.abspath(".")
    
    exclude_dirs = {
        "venv",
        "node_modules",
        "dist",
        ".git",
        "__pycache__",
        ".pytest_cache",
        "edge-profile",
    }
    
    exclude_extensions = {
        ".pyc",
        ".db",
        ".db-wal",
        ".db-shm",
        ".log",
    }
    
    exclude_files = {
        output_path,
        "ShopAssure_QMS_Submission.zip",
    }
    
    files_added = []
    total_uncompressed = 0

    if os.path.exists(output_path):
        os.remove(output_path)

    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(root_dir):
            # Prune excluded directories
            dirs[:] = [d for d in dirs if d not in exclude_dirs and not d.startswith(".")]
            
            for f in files:
                ext = os.path.splitext(f)[1].lower()
                if ext in exclude_extensions or f in exclude_files:
                    continue
                if f.startswith("."):
                    continue

                full_path = os.path.join(root, f)
                rel_path = os.path.relpath(full_path, root_dir)
                
                # Double check no excluded dir in rel_path parts
                parts = rel_path.replace("\\", "/").split("/")
                if any(p in exclude_dirs for p in parts):
                    continue

                zipf.write(full_path, rel_path)
                files_added.append(rel_path)
                total_uncompressed += os.path.getsize(full_path)

    zip_size = os.path.getsize(output_path)
    print(f"Packaged {len(files_added)} files into {output_path}")
    print(f"Uncompressed size: {total_uncompressed:,} bytes")
    print(f"Compressed archive size: {zip_size:,} bytes (~{round(zip_size / 1024 / 1024, 2)} MB)")
    return len(files_added), zip_size

if __name__ == "__main__":
    make_clean_zip()

