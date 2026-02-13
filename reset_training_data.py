import os
import shutil
import glob
import time


def cleanup_training_data():
    print("🧹 Cleaning up training data...")

    # 1. Delete SQLite database
    db_file = "chroma.sqlite3"
    if os.path.exists(db_file):
        try:
            os.remove(db_file)
            print(f"✓ Deleted {db_file}")
        except PermissionError:
            print(f"❌ Could not delete {db_file}. It is currently in use.")
            print(
                "⚠️ Please STOP the running 'app.py' or any other python scripts using the database and try again."
            )
            return False
        except Exception as e:
            print(f"❌ Error deleting {db_file}: {e}")
            return False
    else:
        print(f"ℹ️ {db_file} not found.")

    # 2. Delete UUID directories (ChromaDB collections)
    # We look for directories that look like UUIDs and contain .bin files
    uuid_pattern = "*-*-*-*-*"
    dirs = glob.glob(uuid_pattern)

    cleaned_count = 0
    for d in dirs:
        if os.path.isdir(d):
            # Check if it looks like a Chroma directory (has bin files)
            bin_files = glob.glob(os.path.join(d, "*.bin"))
            if bin_files:
                try:
                    shutil.rmtree(d)
                    print(f"✓ Deleted vector index directory: {d}")
                    cleaned_count += 1
                except Exception as e:
                    print(f"❌ Error deleting {d}: {e}")

    if cleaned_count == 0 and not os.path.exists(db_file):
        print("✨ No training data found to clean.")
    else:
        print("✨ Training data cleared successfully.")

    return True


if __name__ == "__main__":
    cleanup_training_data()
