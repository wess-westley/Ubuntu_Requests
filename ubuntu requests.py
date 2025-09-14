import os
import requests
from urllib.parse import urlparse
import uuid
import hashlib
from tqdm import tqdm

# Directory to store images
SAVE_DIR = "Fetched_Images"
os.makedirs(SAVE_DIR, exist_ok=True)

# Track already downloaded file hashes
downloaded_hashes = {}

# Counters for summary
summary = {
    "downloaded": 0,
    "renamed": 0,
    "skipped": 0,
    "errors": 0
}

# Safety limits
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def get_filename(url):
    """Extract filename from URL or generate one."""
    parsed_url = urlparse(url.strip())
    filename = os.path.basename(parsed_url.path)
    if not filename or "." not in filename:
        filename = f"image_{uuid.uuid4().hex}.jpg"
    return filename


def hash_file(filepath):
    """Generate SHA256 hash for a file."""
    sha = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha.update(chunk)
    return sha.hexdigest()


def get_unique_filename(filename):
    """Generate a unique filename if it already exists."""
    base, ext = os.path.splitext(filename)
    counter = 1
    new_filename = filename
    while os.path.exists(os.path.join(SAVE_DIR, new_filename)):
        new_filename = f"{base}_copy{counter}{ext}"
        counter += 1
    return new_filename


def download_image(url):
    """Download a single image safely with precautions."""
    url = url.strip()
    if not url:
        return

    print(f"\n📥 Fetching: {url}")
    try:
        response = requests.get(url, stream=True, timeout=10)
        response.raise_for_status()

        # --- Check important HTTP headers ---
        content_type = response.headers.get("Content-Type", "")
        if not content_type.startswith("image/"):
            print(f"⚠️ Skipped (not an image, Content-Type={content_type})")
            summary["skipped"] += 1
            return

        total_size = int(response.headers.get("Content-Length", 0))
        if total_size > MAX_FILE_SIZE:
            print(f"⚠️ Skipped (file too large: {total_size / (1024*1024):.2f} MB)")
            summary["skipped"] += 1
            return

        filename = get_filename(url)
        save_path = os.path.join(SAVE_DIR, filename)

        # Save with progress bar
        with open(save_path, "wb") as f, tqdm(
            total=total_size,
            unit="B",
            unit_scale=True,
            unit_divisor=1024,
            desc=f"💾 Saving {filename}",
            ncols=80,
        ) as bar:
            for chunk in response.iter_content(1024):
                f.write(chunk)
                bar.update(len(chunk))

        # --- Handle duplicates ---
        file_hash = hash_file(save_path)
        if file_hash in downloaded_hashes:
            # Generate a new filename for the duplicate
            new_filename = get_unique_filename(filename)
            new_path = os.path.join(SAVE_DIR, new_filename)
            os.rename(save_path, new_path)
            print(f"🔁 Duplicate detected! Renamed to {new_filename}")
            summary["renamed"] += 1
        else:
            downloaded_hashes[file_hash] = filename
            print(f"✅ Saved: {save_path}")
            summary["downloaded"] += 1

    except requests.exceptions.MissingSchema:
        print(f"❌ Invalid URL format: {url}")
        summary["errors"] += 1
    except requests.exceptions.ConnectionError:
        print(f"❌ Connection failed. Please check your internet.")
        summary["errors"] += 1
    except requests.exceptions.Timeout:
        print(f"❌ Request timed out for: {url}")
        summary["errors"] += 1
    except requests.exceptions.HTTPError as e:
        print(f"❌ HTTP error for {url}: {e}")
        summary["errors"] += 1
    except Exception as e:
        print(f"❌ Unexpected error for {url}: {e}")
        summary["errors"] += 1


def main():
    print("👋 Welcome to the Safe Image Fetcher!")
    print("You can paste one or more image URLs (comma separated),")
    print("or type 'file' to load URLs from a text file.\n")

    choice = input("👉 Enter URLs or type 'file': ").strip()

    urls = []
    if choice.lower() == "file":
        filepath = input("📂 Enter path to your text file: ").strip()
        if os.path.exists(filepath):
            with open(filepath, "r") as f:
                urls = f.readlines()
        else:
            print("❌ File not found. Exiting...")
            return
    else:
        urls = choice.split(",")

    for url in urls:
        download_image(url)

    # --- Final Summary Report ---
    print("\n📊 Download Summary:")
    print(f"   ✅ Downloaded: {summary['downloaded']}")
    print(f"   🔁 Renamed (duplicates): {summary['renamed']}")
    print(f"   ⚠️ Skipped: {summary['skipped']}")
    print(f"   ❌ Errors: {summary['errors']}")
    print("\n🎉 All done! Your safe images are inside 'Fetched_Images'.")


if __name__ == "__main__":
    main()
