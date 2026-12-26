import sys
from pathlib import Path

from club.cli import ClubCLI
from club.system import ClubSystem


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    base_dir = Path(__file__).resolve().parent
    system = ClubSystem(base_dir / "data")
    try:
        ClubCLI(system).run()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")


if __name__ == "__main__":
    main()
