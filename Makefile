.PHONY: test sim

test:            ## run the simulator tests
	python3 -m pytest tests -q

sim:             ## default market-making simulation
	python3 scripts/run_simulation.py --steps 20000 --runs 3
