"""Runs one machine's trials with Docker."""

import subprocess
import tarfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from config import (ALL_PAIRS, BENCHMARKS, DATA_DIR, MODES, STATE_DIR,
                    runner_image)


def log(message):
    """Print a message with the time, immediately (even under nohup)."""
    print(f'{datetime.now():%Y-%m-%d %H:%M:%S} {message}', flush=True)


class Campaign:
    """The trials that one machine runs."""

    def __init__(self, machine, mode, cores):
        self.trial = machine
        self.cores = cores
        settings = MODES[mode]
        self.experiment = settings['experiment']
        self.max_total_time = settings['max_total_time']
        self.snapshot_period = settings['snapshot_period']
        self.state_dir = STATE_DIR / self.experiment

    def cores_for_batch(self, number):
        """Rotate the cores for each machine and batch, so a pair does not get
        the same core on every machine."""
        shift = (self.trial + number) % len(self.cores)
        return self.cores[shift:] + self.cores[:shift]

    def done_file(self, fuzzer, benchmark):
        """Marker file that exists once this trial has succeeded."""
        return self.state_dir / f'{fuzzer}-{benchmark}-{self.trial}.done'

    def unfinished(self, pairs):
        """Return the pairs that have not succeeded yet."""
        return [pair for pair in pairs if not self.done_file(*pair).exists()]

    def already_running(self):
        """Return True if containers of this experiment are running here."""
        result = subprocess.run(
            ['docker', 'ps', '-q', '--filter', f'name=fb-{self.experiment}-'],
            stdout=subprocess.PIPE,
            check=True)
        return bool(result.stdout.strip())

    def docker_command(self, core, fuzzer, benchmark):
        """The docker run command for one trial."""
        environment = {
            'FUZZER': fuzzer,
            'BENCHMARK': benchmark,
            'FUZZ_TARGET': BENCHMARKS[benchmark],
            'EXPERIMENT': self.experiment,
            'TRIAL_ID': self.trial,
            'MAX_TOTAL_TIME': self.max_total_time,
            'SNAPSHOT_PERIOD': self.snapshot_period,
            'EXPERIMENT_FILESTORE': '/data',
            'LOCAL_EXPERIMENT': 'True',
        }
        name = f'fb-{self.experiment}-{fuzzer}-{benchmark}-{self.trial}'
        command = [
            'docker', 'run', '--rm', '--name', name,
            '--cpus=1', f'--cpuset-cpus={core}', '--shm-size=2g',
            '--cap-add', 'SYS_NICE', '--cap-add', 'SYS_PTRACE',
            '--security-opt', 'seccomp=unconfined',
            '-v', f'{DATA_DIR}:/data',
        ]
        for key, value in environment.items():
            command += ['-e', f'{key}={value}']
        command.append(runner_image(fuzzer, benchmark))
        return command

    def run_trial(self, core, fuzzer, benchmark):
        """Run one trial on one core and wait for it to finish."""
        log_path = self.state_dir / f'{fuzzer}-{benchmark}-{self.trial}.log'
        with open(log_path, 'wb') as log_file:
            result = subprocess.run(self.docker_command(core, fuzzer,
                                                        benchmark),
                                    stdout=log_file,
                                    stderr=subprocess.STDOUT,
                                    check=False)
        # The runner can exit with 0 even though the fuzzer did not work, so
        # also look at what was saved.
        trial_dir = (DATA_DIR / self.experiment / 'experiment-folders' /
                     f'{benchmark}-{fuzzer}' / f'trial-{self.trial}')
        has_output = fuzzer_left_output(trial_dir)
        if result.returncode == 0 and has_output:
            self.done_file(fuzzer, benchmark).touch()
            log(f'ok     {fuzzer}/{benchmark} core {core}')
        else:
            log(f'FAILED {fuzzer}/{benchmark} core {core} '
                f'exit={result.returncode} fuzzer_output={has_output} '
                f'(see {log_path})')

    def run(self, loaded):
        """Run the unfinished trials of the loaded pairs. Return True if every
        trial succeeded."""
        pairs = self.unfinished(loaded)
        batch_size = len(self.cores)
        batches = [
            pairs[start:start + batch_size]
            for start in range(0, len(pairs), batch_size)
        ]
        log(f'{self.experiment} trial {self.trial}: {len(loaded)} images loaded, '
            f'{len(loaded) - len(pairs)} already finished, {len(pairs)} to run '
            f'on cores {self.cores}')
        for fuzzer, benchmark in pairs:
            log(f'to run {fuzzer}/{benchmark}')

        for number, batch in enumerate(batches, start=1):
            log(f'batch {number} of {len(batches)}')
            # One thread per core. Leaving the "with" block waits for them all.
            with ThreadPoolExecutor(max_workers=batch_size) as pool:
                futures = [
                    pool.submit(self.run_trial, core, fuzzer, benchmark)
                    for core, (fuzzer, benchmark) in zip(
                        self.cores_for_batch(number), batch)
                ]
            for future in futures:
                future.result()  # Raises here if our own code had an error.

        failed = self.unfinished(pairs)
        for fuzzer, benchmark in failed:
            log(f'not finished: {fuzzer}/{benchmark}')
        done = len(ALL_PAIRS) - len(self.unfinished(ALL_PAIRS))
        log(f'{done} of {len(ALL_PAIRS)} pairs done on this machine so far')
        log(f'finished, {len(failed)} failed')
        return not failed


def fuzzer_left_output(trial_dir):
    """Return True if a snapshot holds a file only a running fuzzer writes:
    fuzzer_stats (the AFL family) or something in corpus/ (honggfuzz)."""
    for archive in sorted(trial_dir.glob('corpus/corpus-archive-*.tar.gz')):
        try:
            with tarfile.open(archive) as tar:
                for member in tar:
                    if (member.name.split('/')[-1] == 'fuzzer_stats' or
                            member.name.startswith('corpus/')):
                        return True
        except (tarfile.TarError, EOFError, OSError):
            continue  # Unreadable snapshot: try the next one.
    return False


def loaded_pairs():
    """Return the pairs whose runner image is loaded on this machine."""
    return [
        pair for pair in ALL_PAIRS
        if subprocess.run(['docker', 'image', 'inspect', runner_image(*pair)],
                          stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL,
                          check=False).returncode == 0
    ]
