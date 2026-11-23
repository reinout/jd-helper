import logging
from pathlib import Path

from jd_helper import core

JD_ROOT = Path("~/jd").expanduser()  # Duplicated at the moment from scripts.py

AREA_PATTERN = "[0-9]0_*"  # J0_
CATEGORY_PATTERN = "[0-9][0-9]_*"  # JD_
ID_PATTERN = "[0-9][0-9].[0-9][0-9]_*"  # JD.ID_
SPECIAL_FILENAMES = ["links.txt", "locations.txt"]  # "index.md" TODO

logger = logging.getLogger(__name__)


def number_and_title(dirname: str) -> tuple[str, str]:
    number = dirname.split("_", 1)[0]
    title = dirname.split("_", 1)[1]
    title = title.replace("-", " ")
    return number, title


def read_folder_structure(root: Path = JD_ROOT) -> core.JDStructure:
    logger.debug(f"Reading folder structure from {root}...")
    jd_structure = core.JDStructure()

    for area_path in root.glob(AREA_PATTERN):
        number, title = number_and_title(area_path.name)
        logger.debug(f"Adding {number}...")
        area = core.Area(number=number, title=title, path=area_path)
        jd_structure.add_area(area)

        for category_path in area_path.glob(CATEGORY_PATTERN):
            number, title = number_and_title(category_path.name)
            logger.debug(f"Adding {number}...")
            category = core.Category(number=number, title=title, path=category_path)
            jd_structure.add_category(category)

            for id_path in category_path.glob(ID_PATTERN):
                number, title = number_and_title(id_path.name)
                logger.debug(f"Adding {number}...")
                id = core.ID(number=number, title=title, path=id_path)
                # Read ID's contents
                id.files_and_folders = find_files_and_folders(id_path)
                id.locations = find_pointers(id_path / "locations.txt")
                id.links = find_pointers(id_path / "links.txt")
                id.documents = find_documents(id_path)
                jd_structure.add_id(id)

    return jd_structure


def uri_and_title_from_line(line: str) -> tuple[str, str | None]:
    if " " in line:
        uri, title = line.split(" ", 1)
        return uri, title
    else:
        return line, None


def uris_and_titles_from_file(uri_file: Path) -> list[tuple[str, str | None]]:
    """Return pointers from file. Ok if file doesn't exist."""
    if not uri_file.exists():
        return []
    lines = uri_file.read_text().split("\n")
    return [uri_and_title_from_line(line) for line in lines if line.strip()]


def find_files_and_folders(path: Path) -> list[core.FileOrFolder]:
    """Return files and folders (direct children only)"""
    logger.debug(f"Finding files and folders in {path}...")
    result: list[core.FileOrFolder] = []
    relevant_extensions = [".jpg", ".jpeg", ".png", ".gif", ".pdf", ".odt", ".pages"]
    # Perhaps only exclude stuff, like md/rst/txt?

    for item in path.iterdir():
        if item.is_dir():
            result.append(core.FileOrFolder(path=item))
        elif item.suffix in relevant_extensions:
            result.append(core.FileOrFolder(path=item))
        else:
            logger.debug(f"Skipped file {item}")

    return result


def _line_to_pointer(line: str) -> core.Pointer:
    if " " in line:
        uri, name = line.split(" ", 1)
        return core.Pointer(uri=uri, description=name)
    else:
        return core.Pointer(uri=line)


def find_pointers(pointers_file: Path) -> list[core.Pointer]:
    """Return pointers from a file. Ok if file doesn't exist."""
    if not pointers_file.exists():
        return []
    lines = pointers_file.read_text().split("\n")
    return [_line_to_pointer(line) for line in lines if line.strip()]


def find_documents(path: Path) -> list[core.Document]:
    result: list[core.Document] = []
    for extension in ["md", "rst", "txt"]:
        relevant_files = path.glob(f"*.{extension}")
        for relevant_file in relevant_files:
            if relevant_file.name in SPECIAL_FILENAMES:
                continue
            if relevant_file.name.startswith("."):
                # Also matches `.#xxxxxx.md` temp files that can't be loaded.
                continue
            content = relevant_file.read_text(errors="replace")
            first_line = content.split("\n", maxsplit=1)[0]
            title = first_line.lstrip("#").strip()
            result.append(core.Document(path=relevant_file, title=title))

    return result
