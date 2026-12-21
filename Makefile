.PHONY: test demo report benchmark all

test:
	python3 -m unittest discover -s tests -v

demo:
	python3 metaforge.py --seed 7 --generations 60

report:
	python3 run_all.py --seed 7 --generations 60

benchmark:
	python3 benchmark.py --seeds 5 --generations 40

all: test report benchmark
