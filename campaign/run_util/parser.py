"""Reads the command line of run.py."""

import argparse

from config import DEFAULT_CORES, MODES, NUM_MACHINES


def parse_cores(text):
    """Turn '0-3,6' into [0, 1, 2, 3, 6]."""
    cores = []
    for part in text.split(','):
        first, _, last = part.partition('-')
        cores.extend(range(int(first), int(last or first) + 1))
    if not cores or len(set(cores)) != len(cores):
        raise ValueError(text)
    return cores


def parse_args(description):
    """Read the command line. The description is shown by --help."""
    parser = argparse.ArgumentParser(
        description=description,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('machine',
                        type=int,
                        choices=range(1, NUM_MACHINES + 1),
                        help='this machine\'s number, also its trial number')
    parser.add_argument('mode', nargs='?', choices=list(MODES),
                        default='full')
    parser.add_argument('--cores', type=parse_cores, default=DEFAULT_CORES)
    return parser.parse_intermixed_args()  # Allow any argument order.
