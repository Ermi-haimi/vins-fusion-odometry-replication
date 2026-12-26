import requests
import struct
import time
import zlib
import zipfile
from pathlib import Path
from tqdm import tqdm

URL = (
    "https://www.research-collection.ethz.ch/"
    "server/api/core/bitstreams/"
    "7b2419c1-62b5-4714-b7f8-485e5fe3e5fe/content"
)

OFFSET = 11578555345
COMPRESSED_SIZE = 1105171496
ORIGINAL_SIZE = 1105301873
EXPECTED_CRC = 4245617160
ARCHIVE_SIZE = 12683729426
CHUNK = 4 * 1024 * 1024

folder = Path.home() / "datasets" / "euroc"
folder.mkdir(parents=True, exist_ok=True)

partial = folder / "MH_03_medium.deflate.part"
output = folder / "MH_03_medium.zip"
temporary = folder / "MH_03_medium.zip.tmp"

session = requests.Session()


def fetch(start, end):
    for attempt in range(1, 11):
        try:
            headers = {
                "Range": f"bytes={start}-{end}",
                "Accept-Encoding": "identity"
            }

            with session.get(
                URL, headers=headers,
                timeout=(20, 120), stream=True
            ) as response:

                expected = f"bytes {start}-{end}/{ARCHIVE_SIZE}"

                if response.status_code != 206:
                    raise ValueError(
                        f"HTTP {response.status_code}"
                    )

                if response.headers.get("Content-Range") != expected:
                    raise ValueError("Incorrect byte range")

                data = response.content

                if len(data) != end - start + 1:
                    raise ValueError("Incomplete chunk")

                return data

        except (requests.RequestException, ValueError) as error:
            print(f"\nAttempt {attempt}/10: {error}")

            if attempt == 10:
                raise

            time.sleep(min(attempt * 5, 60))


print("Reading archive header...")

header = fetch(OFFSET, OFFSET + 29)

if header[:4] != b"PK\x03\x04":
    raise ValueError("Invalid ZIP header")

name_length, extra_length = struct.unpack_from(
    "<HH", header, 26
)

start = OFFSET + 30 + name_length + extra_length

downloaded = partial.stat().st_size if partial.exists() else 0

if downloaded > COMPRESSED_SIZE:
    raise ValueError("Unexpected partial file size")

print(f"Resuming from {downloaded / 1024**2:.2f} MB")

with partial.open("ab") as file, tqdm(
    total=COMPRESSED_SIZE,
    initial=downloaded,
    unit="B",
    unit_scale=True,
    desc="Downloading"
) as progress:

    while downloaded < COMPRESSED_SIZE:

        size = min(CHUNK, COMPRESSED_SIZE - downloaded)

        data = fetch(
            start + downloaded,
            start + downloaded + size - 1
        )

        file.write(data)
        file.flush()

        downloaded += len(data)
        progress.update(len(data))


print("Decompressing dataset...")

decoder = zlib.decompressobj(-15)
crc = 0

with partial.open("rb") as source, temporary.open("wb") as target:

    while chunk := source.read(CHUNK):
        data = decoder.decompress(chunk)
        target.write(data)
        crc = zlib.crc32(data, crc)

    data = decoder.flush()
    target.write(data)
    crc = zlib.crc32(data, crc)


if not decoder.eof:
    raise ValueError("Incomplete compressed stream")

if temporary.stat().st_size != ORIGINAL_SIZE:
    raise ValueError("File size verification failed")

if crc != EXPECTED_CRC:
    raise ValueError("CRC verification failed")

with zipfile.ZipFile(temporary) as archive:
    if archive.testzip() is not None:
        raise ValueError("Dataset ZIP is corrupted")

if output.exists():
    raise FileExistsError(output)

temporary.rename(output)

print("Download and verification successful!")
print(output)
