"""Guarded entry point shared by source, GUI launcher and frozen builds."""

from multiprocessing import freeze_support


def main() -> int:
    # Precede CLI parsing and Qt imports, including in a frozen child process.
    freeze_support()
    from geopy_lepro.bootstrap import main as bootstrap_main

    return bootstrap_main()


if __name__ == "__main__":
    raise SystemExit(main())
