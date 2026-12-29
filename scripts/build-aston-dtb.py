#!/usr/bin/env python3
"""Compile the board DTS into the firmware device tree consumed by bootimg.

Runs as a [firmware] preflight with cwd = the assembled UniXNU build tree and
UNIXNU_DEVICE pointing at this device repository. The SoC include (sm8550.dtsi)
comes from the pinned UniXNU-sm8550-common feed under <unixnu>/out/feeds.
"""
import os
from pathlib import Path
import shutil
import subprocess


def unixnu_root(start: Path) -> Path:
    for directory in [start, *start.parents]:
        if (directory / 'unixnu').is_file() and (directory / 'out/feeds').is_dir():
            return directory
    raise SystemExit(f'UniXNU root not found above {start}')


def main() -> None:
    here = Path(__file__).resolve()
    device = Path(os.environ.get('UNIXNU_DEVICE', here.parents[1]))
    root = unixnu_root(Path.cwd())
    feeds = sorted((root / 'out/feeds').glob('UniXNU-sm8550-common-*/dts'))
    if not feeds:
        raise SystemExit(f'sm8550-common dts not found under {root / "out/feeds"}')
    source = device / 'dts/aston.dts'
    if not source.is_file():
        raise SystemExit(f'missing board DTS: {source}')
    output_dir = Path('build/aston')
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / 'aston.dtb'
    dtc = shutil.which('dtc') or 'dtc'
    command = [dtc, '-I', 'dts', '-O', 'dtb', '-o', str(output), '-i', str(feeds[0]), str(source)]
    print('+ ' + ' '.join(command), flush=True)
    subprocess.run(command, check=True)
    print(f'aston.dtb: {output} ({output.stat().st_size} bytes)', flush=True)


if __name__ == '__main__':
    main()
