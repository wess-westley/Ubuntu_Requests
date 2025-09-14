import os
import requests
from urllib.parse import urlparse
import uuid
from tqdm import tqdm  # progress bar

def get_filenames_from_urls(urls):
    """Generate filenames from URLs or fallback to UUIDs."""
    filenames = []
    for url in urls:
        parsed_url = urlparse(url.strip())
        filename = os.path.basename(parsed_url.path)
        if not filename or "." not in filename:
            filename = f"image_{uuid.uuid4().hex}.jpg"
        filenames.append(filename)
    return filenames

def download_images(urls):
    """Download and save images from a list of URLs with progress bars."""
    save_dir = "Fetched_Images"
    os.makedirs(save_dir, exist_ok=True)

    filenames = get_filenames_from_urls(urls)

    for url, filename in zip(urls, filenames):
        url = url.strip()
        if not url:
            continue

        print(f"\n📥 Fetching: {url}")
        try:
            response = requests.get(url, stream=True, timeout=10)
            response.raise_for_status()

            total_size = int(response.headers.get("content-length", 0))
            save_path = os.path.join(save_dir, filename)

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

            print(f"✅ Done! Saved as: {save_path}")

        except requests.exceptions.MissingSchema:
            print(f"❌ Skipped (invalid URL format): {url}")
        except requests.exceptions.ConnectionError:
            print(f"❌ Connection failed. Please check your internet.")
        except requests.exceptions.Timeout:
            print(f"❌ Request timed out for: {url}")
        except requests.exceptions.HTTPError as e:
            print(f"❌ HTTP error for {url}: {e}")
        except Exception as e:
            print(f"❌ Oops! Something went wrong with {url}: {e}")

def main():
    print("👋 Welcome to the Image Fetcher!")
    print("You can paste one or more image URLs (separated by commas).")
    print("Or type 'file' to load URLs from a text file.\n")

    choice = input("👉 Enter URLs or type 'file': ").strip()

    if choice.lower() == "file":
        filepath = input("📂 Enter the path to your text file: ").strip()
        if os.path.exists(filepath):
            with open(filepath, "r") as f:
                urls = f.readlines()
            download_images(urls)
        else:
            print("❌ File not found. Please check the path.")
    else:
        urls = choice.split(",")
        download_images(urls)

    print("\n🎉 All done! Your images are safe inside the 'Fetched_Images' folder.")

if __name__ == "__main__":
    main()
