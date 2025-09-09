import asyncio
import aiofiles.os
import aiofiles.ospath
from pathlib import Path
import argparse
import logging
import shutil
import os


# Налаштування логування
logging.basicConfig(
    level=logging.ERROR,
    format="%(asctime)s - %(levelname)s - %(message)s",
    filename="file_sorter_errors.log",
    filemode="w",
)


async def copy_file(file_path: Path, output_dir: Path):
    try:
        ext = file_path.suffix[1:].lower() or "no_extension"
        dest_dir = output_dir / ext
        await aiofiles.os.makedirs(dest_dir, exist_ok=True)

        dest_file = dest_dir / file_path.name

        # shutil.copy2 – неасинхронна, викликаємо через executor
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, shutil.copy2, file_path, dest_file)

        print(f"[✓] Скопійовано: {file_path} -> {dest_file}")

    except Exception as e:
        logging.error(f"Помилка при копіюванні {file_path}: {e}")


async def read_folder(source_dir: Path, output_dir: Path):
    tasks = []

    async def walk(directory: Path):
        try:
            for root, dirs, files in await asyncio.to_thread(
                lambda: list(os.walk(directory))
            ):
                for file in files:
                    full_path = Path(root) / file
                    tasks.append(copy_file(full_path, output_dir))
        except Exception as e:
            logging.error(f"Помилка при читанні папки {directory}: {e}")

    await walk(source_dir)
    print(f"[i] Знайдено файлів: {len(tasks)}")

    if tasks:
        await asyncio.gather(*tasks)
    else:
        print("[!] Не знайдено жодного файлу для копіювання.")


async def main():
    parser = argparse.ArgumentParser(
        description="Асинхронне сортування файлів за розширенням."
    )
    parser.add_argument("--source", required=True, help="Шлях до вихідної папки")
    parser.add_argument("--output", required=True, help="Шлях до папки призначення")
    args = parser.parse_args()

    source_path = Path(args.source)
    output_path = Path(args.output)

    if not source_path.exists() or not source_path.is_dir():
        print(f"[✘] Невірний шлях до вихідної папки: {source_path}")
        logging.error(f"Невірний шлях до вихідної папки: {source_path}")
        return

    try:
        await read_folder(source_path, output_path)
        print("[✔] Сортування завершено.")
    except Exception as e:
        logging.error(f"Невідома помилка: {e}")
        print("[✘] Сталася помилка. Перевірте лог-файл.")


if __name__ == "__main__":
    asyncio.run(main())
