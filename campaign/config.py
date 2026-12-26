"""The campaign: what to run and how. This is all that run.py needs."""

from pathlib import Path

# ---- What to run ----

FUZZERS = [
    'afl',
    'aflplusplus',
    'aflsmart',
    'aflfast',
    'eclipser',
    'fairfuzz',
    'honggfuzz',
    'mopt',
]

# Benchmark name -> fuzz target (from benchmarks/<name>/benchmark.yaml).
# Machines run the benchmarks in this order.
BENCHMARKS = {
    'lcms': 'cms_transform_fuzzer',
    'binutils-fuzz_cxxfilt': 'fuzz_cxxfilt',
    'binutils-fuzz_disassemble': 'fuzz_disassemble',
    'curl': 'curl_fuzzer_http',
    'libpcap': 'fuzz_both',
    'libxml2_reader': 'libxml2_xml_reader_for_file_fuzzer',
    'libxml2_xml': 'xml',
    'proj4': 'standard_fuzzer',
    'usrsctp': 'fuzzer_connect',
    'zstd': 'stream_decompress',
}

# Every (fuzzer, benchmark), one benchmark after another.
ALL_PAIRS = [(fuzzer, benchmark) for benchmark in BENCHMARKS
             for fuzzer in FUZZERS]

# ---- How to run it ----

# Times are in seconds.
MODES = {
    'full': {
        'experiment': 'revbugbench',
        'max_total_time': 24 * 60 * 60,
        'snapshot_period': 15 * 60,
    },
    'smoke': {
        'experiment': 'smoke',
        'max_total_time': 2 * 60,
        'snapshot_period': 60,
    },
}
DEFAULT_CORES = '0-7'
NUM_MACHINES = 10  # Each machine runs one trial of every pair.

# ---- Images ----

REGISTRY = 'localhost:5000/fuzzbench'


def runner_image(fuzzer, benchmark):
    """Return the name of the Docker image that runs this pair."""
    return f'{REGISTRY}/runners/{fuzzer}/{benchmark}:latest'


# ---- Folders ----

CAMPAIGN_DIR = Path(__file__).resolve().parent
DATA_DIR = CAMPAIGN_DIR / 'data'  # Results.
STATE_DIR = CAMPAIGN_DIR / 'state'  # Which trials are finished, and logs.
