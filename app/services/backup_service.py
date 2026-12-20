
import sqlite3
import os

from pathlib import Path
from datetime import datetime

from config import DATABASE_PATH, BACKUP_DIR
from app.database.db import engine


def get_backup_directory():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    return BACKUP_DIR


def validate_database(path):
    path = Path(path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("فایل دیتابیس پیدا نشد.")

    if path.stat().st_size == 0:
        raise ValueError("فایل دیتابیس خالی است.")

    connection = sqlite3.connect(str(path))

    try:
        result = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        if not result or result[0] != "ok":
            raise ValueError("ساختار دیتابیس سالم نیست.")

    finally:
        connection.close()


def create_backup(destination=None):
    database_path = Path(DATABASE_PATH)

    if not database_path.exists():
        raise FileNotFoundError("دیتابیس اصلی پیدا نشد.")

    if destination:
        destination = Path(destination)
    else:
        timestamp = datetime.now().strftime(
            "%Y-%m-%d_%H-%M-%S"
        )

        destination = (
            get_backup_directory()
            / f"MoneyMind_Backup_{timestamp}.db"
        )

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if destination.resolve() == database_path.resolve():
        raise ValueError("مسیر بکاپ نمی‌تواند همان دیتابیس اصلی باشد.")

    source_connection = None
    backup_connection = None

    try:
        source_connection = sqlite3.connect(
            str(database_path),
            timeout=30
        )

        backup_connection = sqlite3.connect(
            str(destination),
            timeout=30
        )

        source_connection.backup(backup_connection)

        result = backup_connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        if not result or result[0] != "ok":
            raise ValueError("نسخه پشتیبان سالم ایجاد نشده است.")

    except Exception:
        if destination.exists():
            destination.unlink()
        raise

    finally:
        if backup_connection:
            backup_connection.close()

        if source_connection:
            source_connection.close()

    return destination


def get_backups():
    backup_directory = get_backup_directory()

    backups = []

    for file in backup_directory.glob("*.db"):
        try:
            backups.append({
                "name": file.name,
                "path": file,
                "size": file.stat().st_size,
                "modified": datetime.fromtimestamp(
                    file.stat().st_mtime
                )
            })
        except OSError:
            continue

    return sorted(
        backups,
        key=lambda item: item["modified"],
        reverse=True
    )


def restore_backup(backup_path):
    backup_path = Path(backup_path).resolve()
    database_path = Path(DATABASE_PATH).resolve()

    if not backup_path.exists():
        raise FileNotFoundError("فایل پشتیبان پیدا نشد.")

    if backup_path == database_path:
        raise ValueError("انتخاب دیتابیس اصلی برای بازیابی مجاز نیست.")

    validate_database(backup_path)

    timestamp = datetime.now().strftime(
        "%Y-%m-%d_%H-%M-%S"
    )

    temporary_path = database_path.with_name(
        f"restore_temp_{timestamp}.db"
    )

    emergency_backup = None
    source_connection = None
    temporary_connection = None

    try:
        temporary_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        source_connection = sqlite3.connect(
            str(backup_path),
            timeout=30
        )

        temporary_connection = sqlite3.connect(
            str(temporary_path),
            timeout=30
        )

        source_connection.backup(
            temporary_connection
        )

        result = temporary_connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        if not result or result[0] != "ok":
            raise ValueError("نسخه انتخاب‌شده قابل بازیابی نیست.")

        temporary_connection.close()
        temporary_connection = None

        source_connection.close()
        source_connection = None

        emergency_backup = create_backup()

        engine.dispose()

        for suffix in ("-wal", "-shm"):
            sidecar = Path(str(database_path) + suffix)

            if sidecar.exists():
                sidecar.unlink()

        os.replace(
            temporary_path,
            database_path
        )

        engine.dispose()

        return {
            "restored": True,
            "emergency_backup": emergency_backup
        }

    except Exception:
        if temporary_path.exists():
            temporary_path.unlink()

        raise

    finally:
        if temporary_connection:
            temporary_connection.close()

        if source_connection:
            source_connection.close()
