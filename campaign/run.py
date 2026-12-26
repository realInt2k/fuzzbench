#!/usr/bin/env python3
"""Run one machine's share of the campaign.

    python3 run.py 3                 machine 3: trial 3 of each pair, 24h each
    python3 run.py 3 smoke           the same pairs, but only 2 minutes each
    python3 run.py 3 --cores 4-7     use only these cores

Only pairs whose image is loaded on this machine are run, so you can load a few
images each day and run the same command again.

Trials run in batches, one trial per core. Rerunning the same command skips
finished trials and restarts unfinished ones from zero.
"""

import sys

from config import DATA_DIR
from run_util.campaign import Campaign, loaded_pairs
from run_util.parser import parse_args


def main():
    """Check that this machine is ready, then run its trials."""
    args = parse_args(__doc__)
    campaign = Campaign(args.machine, args.mode, args.cores)
    DATA_DIR.mkdir(exist_ok=True)
    campaign.state_dir.mkdir(parents=True, exist_ok=True)

    if campaign.already_running():
        sys.exit(f'ERROR: {campaign.experiment} trials are already running '
                 'here (see docker ps).')
    loaded = loaded_pairs()
    if not loaded:
        sys.exit('ERROR: no runner images are loaded here. Load them with '
                 '"docker load -i <tar>".')
    return 0 if campaign.run(loaded) else 1


if __name__ == '__main__':
    sys.exit(main())
