"""
Program Pengambilan Gambar Webcam Berkala & Unggah Otomatis ke Google Drive
Mata Kuliah : Pemrograman Internet of Things (IoT) - Pekan 14
Nama        : Nanda Ilham Fadlika
NIM         : 0110223051
"""

import argparse
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/drive.file"]
DEFAULT_INTERVAL_SECONDS = int(os.getenv("CAPTURE_INTERVAL_SECONDS", "300"))
DEFAULT_CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
DEFAULT_OUTPUT_DIR = os.getenv("LOCAL_CAPTURE_DIR", "captures")
DEFAULT_DRIVE_FOLDER_NAME = os.getenv("GDRIVE_FOLDER_NAME", "IoT_Webcam_Captures")
DEFAULT_DRIVE_FOLDER_ID = os.getenv("GDRIVE_FOLDER_ID", "").strip()
CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
TOKEN_FILE = os.getenv("GOOGLE_TOKEN_FILE", "token.json")
SERVICE_ACCOUNT_FILE = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "").strip()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("iot-webcam-uploader")


def authenticate_drive():
    """Autentikasi ke Google Drive API v3 menggunakan OAuth 2.0 atau Service Account."""
    if SERVICE_ACCOUNT_FILE and Path(SERVICE_ACCOUNT_FILE).exists():
        logger.info("Menggunakan autentikasi Service Account: %s", SERVICE_ACCOUNT_FILE)
        creds = service_account.Credentials.from_service_account_file(
            SERVICE_ACCOUNT_FILE, scopes=SCOPES
        )
        return build("drive", "v3", credentials=creds)

    creds = None
    token_path = Path(TOKEN_FILE)
    creds_path = Path(CREDENTIALS_FILE)

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            logger.info("Memperbarui token akses OAuth Google Drive...")
            creds.refresh(Request())
        else:
            if not creds_path.exists():
                raise FileNotFoundError(
                    f"Berkas kredensial OAuth '{CREDENTIALS_FILE}' tidak ditemukan. "
                    "Unduh OAuth 2.0 Client ID (Desktop App) dari Google Cloud Console "
                    "dan simpan sebagai 'credentials.json'."
                )
            logger.info("Membuka browser untuk otorisasi OAuth 2.0 Google Drive...")
            flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), SCOPES)
            creds = flow.run_local_server(port=0)

        token_path.write_text(creds.to_json(), encoding="utf-8")
        logger.info("Token autentikasi tersimpan di '%s'.", TOKEN_FILE)

    return build("drive", "v3", credentials=creds)


def get_or_create_drive_folder(service, folder_name: str, folder_id: str = "") -> str:
    """Mencari folder tujuan di Google Drive atau membuatnya jika belum tersedia."""
    if folder_id:
        return folder_id

    query = (
        f"name = '{folder_name}' and "
        "mimeType = 'application/vnd.google-apps.folder' and "
        "trashed = false"
    )
    response = (
        service.files()
        .list(q=query, spaces="drive", fields="files(id, name)", pageSize=1)
        .execute()
    )
    files = response.get("files", [])
    if files:
        existing_id = files[0]["id"]
        logger.info("Menggunakan folder Google Drive '%s' (ID: %s)", folder_name, existing_id)
        return existing_id

    metadata = {
        "name": folder_name,
        "mimeType": "application/vnd.google-apps.folder",
    }
    folder = service.files().create(body=metadata, fields="id, webViewLink").execute()
    created_id = folder["id"]
    logger.info(
        "Folder Google Drive baru dibuat: '%s' (ID: %s | Link: %s)",
        folder_name,
        created_id,
        folder.get("webViewLink", "-"),
    )
    return created_id


def capture_webcam_image(
    camera_index: int = 0,
    output_dir: str = "captures",
    warmup_frames: int = 10,
    add_watermark: bool = True,
) -> Path:
    """Mengambil satu citra dari webcam, menambahkan stempel waktu, dan menyimpannya ke lokal."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    backend = cv2.CAP_DSHOW if sys.platform.startswith("win") else cv2.CAP_ANY
    cap = cv2.VideoCapture(camera_index, backend)
    if not cap.isOpened():
        cap = cv2.VideoCapture(camera_index)

    if not cap.isOpened():
        raise RuntimeError(
            f"Gagal mengakses perangkat webcam pada indeks {camera_index}. "
            "Pastikan webcam terhubung dan tidak sedang dikunci aplikasi lain."
        )

    try:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        frame = None
        for _ in range(max(1, warmup_frames)):
            ret, current_frame = cap.read()
            if ret and current_frame is not None:
                frame = current_frame
            time.sleep(0.05)

        if frame is None:
            raise RuntimeError("Gagal membaca frame citra dari webcam.")

        now = datetime.now()
        if add_watermark:
            stamp = now.strftime("%Y-%m-%d %H:%M:%S")
            label = f"{stamp} | IoT Webcam - Nanda Ilham Fadlika (0110223051)"
            height = frame.shape[0]
            cv2.rectangle(frame, (10, height - 42), (620, height - 10), (0, 0, 0), -1)
            cv2.putText(
                frame,
                label,
                (18, height - 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

        filename = f"webcam_{now.strftime('%Y%m%d_%H%M%S')}.jpg"
        saved_file = output_path / filename

        success = cv2.imwrite(
            str(saved_file), frame, [int(cv2.IMWRITE_JPEG_QUALITY), 90]
        )
        if not success:
            raise IOError(f"Gagal menyimpan berkas gambar ke '{saved_file}'.")

        size_kb = saved_file.stat().st_size / 1024
        logger.info("Gambar berhasil diambil: %s (%.1f KB)", saved_file, size_kb)
        return saved_file
    finally:
        cap.release()


def upload_image_to_drive(
    service, file_path: Path, folder_id: str, max_retries: int = 3
) -> dict:
    """Mengunggah berkas gambar lokal ke folder tujuan di Google Drive."""
    file_metadata = {
        "name": file_path.name,
        "parents": [folder_id],
    }
    media = MediaFileUpload(str(file_path), mimetype="image/jpeg", resumable=True)

    for attempt in range(1, max_retries + 1):
        try:
            uploaded = (
                service.files()
                .create(
                    body=file_metadata,
                    media_body=media,
                    fields="id, name, size, createdTime, webViewLink",
                )
                .execute()
            )
            logger.info(
                "Unggah ke Google Drive berhasil: %s | ID: %s | Link: %s",
                uploaded.get("name"),
                uploaded.get("id"),
                uploaded.get("webViewLink", "-"),
            )
            return uploaded
        except HttpError as err:
            logger.warning(
                "Percobaan unggah %d/%d gagal (HTTP %s): %s",
                attempt,
                max_retries,
                err.resp.status,
                err,
            )
            if attempt == max_retries:
                raise
            time.sleep(2 * attempt)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Pengambilan Gambar Webcam Berkala (Setiap 5 Menit) & Unggah ke Google Drive"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=DEFAULT_INTERVAL_SECONDS,
        help="Interval waktu antar pengambilan gambar dalam detik (bawaan: 300 detik / 5 menit).",
    )
    parser.add_argument(
        "--camera",
        type=int,
        default=DEFAULT_CAMERA_INDEX,
        help="Indeks perangkat webcam pada sistem operasi (bawaan: 0).",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=DEFAULT_OUTPUT_DIR,
        help="Direktori penyimpanan berkas gambar lokal sebelum diunggah.",
    )
    parser.add_argument(
        "--folder-name",
        type=str,
        default=DEFAULT_DRIVE_FOLDER_NAME,
        help="Nama folder tujuan di Google Drive.",
    )
    parser.add_argument(
        "--folder-id",
        type=str,
        default=DEFAULT_DRIVE_FOLDER_ID,
        help="ID folder Google Drive tujuan (opsional, melampaui --folder-name).",
    )
    parser.add_argument(
        "--max-captures",
        type=int,
        default=0,
        help="Batas jumlah pengambilan gambar (0 = berjalan terus-menerus tanpa batas).",
    )
    parser.add_argument(
        "--delete-local",
        action="store_true",
        help="Hapus berkas gambar lokal setelah berhasil diunggah ke Google Drive.",
    )
    parser.add_argument(
        "--no-watermark",
        action="store_true",
        help="Nonaktifkan teks stempel waktu pada gambar.",
    )
    parser.add_argument(
        "--skip-upload",
        action="store_true",
        help="Hanya ambil gambar dari webcam tanpa mengunggah ke Google Drive (mode uji kamera).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    logger.info("=== Sistem Pemantauan Webcam Berkala IoT ===")
    logger.info("Praktikan : Nanda Ilham Fadlika (0110223051)")
    logger.info(
        "Interval  : %d detik (%.1f menit) | Kamera: indeks %d",
        args.interval,
        args.interval / 60.0,
        args.camera,
    )

    drive_service = None
    target_folder_id = ""
    if not args.skip_upload:
        drive_service = authenticate_drive()
        target_folder_id = get_or_create_drive_folder(
            drive_service, args.folder_name, args.folder_id
        )

    capture_count = 0
    try:
        while True:
            cycle_start = time.monotonic()
            capture_count += 1
            logger.info("--- Siklus Pengambilan #%d ---", capture_count)

            try:
                image_file = capture_webcam_image(
                    camera_index=args.camera,
                    output_dir=args.output_dir,
                    add_watermark=not args.no_watermark,
                )

                if drive_service is not None:
                    upload_image_to_drive(drive_service, image_file, target_folder_id)
                    if args.delete_local:
                        image_file.unlink(missing_ok=True)
                        logger.info("Berkas lokal dihapus: %s", image_file)
            except Exception as exc:
                logger.error("Terjadi kesalahan pada siklus #%d: %s", capture_count, exc)

            if args.max_captures > 0 and capture_count >= args.max_captures:
                logger.info(
                    "Mencapai batas %d pengambilan gambar. Program selesai.",
                    args.max_captures,
                )
                break

            elapsed = time.monotonic() - cycle_start
            sleep_duration = max(0.0, args.interval - elapsed)
            logger.info(
                "Menunggu %.1f detik hingga pengambilan berikutnya (tekan Ctrl+C untuk berhenti)...",
                sleep_duration,
            )
            time.sleep(sleep_duration)

    except KeyboardInterrupt:
        logger.info("Program dihentikan oleh pengguna (Ctrl+C). Total tangkapan: %d", capture_count)


if __name__ == "__main__":
    main()
