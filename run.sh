PYTHONPATH=. python3 experiment/run_experiment.py \
--experiment-config experiment-config.yaml \
--benchmarks lcms \
--experiment-name "revbugbench2" \
--fuzzers aflplusplus_um_parallel

# --runners-cpus 10 --measurers-cpu 4

