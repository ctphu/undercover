"""Reset the database to the records in data/: uv run -m backend.seed"""

from backend.db import db_path, seed


def main() -> None:
    """Rebuild the database and say where it is."""
    seed()
    print(f"Seeded {db_path()} from data/")


if __name__ == "__main__":
    main()
