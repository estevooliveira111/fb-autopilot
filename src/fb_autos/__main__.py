"""Ponto de entrada: `python -m fb_autos <comando>`."""

import argparse

from fb_autos import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="fb_autos", description=__doc__)
    parser.add_argument("--version", action="version", version=f"fb_autos {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    build_parser().parse_args(argv)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
