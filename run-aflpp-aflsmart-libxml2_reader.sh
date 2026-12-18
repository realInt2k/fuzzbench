# 24 hours, 2 fuzzers, 1 benchmark
PYTHONPATH=. python3 experiment/run_experiment.py \
--experiment-config experiment-config-aflpp-aflsmart-libxml2_reader.yaml \
--benchmarks libxml2_reader \
--experiment-name "libxml2reader0aflpp0aflsmart" \
--fuzzers aflplusplus aflsmart

