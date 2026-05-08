import sys
from pathlib import Path

# Import and run all benchmarks sequentially
from bench_crawler import run_crawler_benchmarks
from bench_indexer import run_indexer_benchmarks
from bench_search import run_search_benchmarks
from bench_simhash import run_simhash_benchmarks

if __name__ == "__main__":
    print("\nSTARTING ALL BENCHMARKS...\n")
    run_crawler_benchmarks()
    run_simhash_benchmarks()
    run_indexer_benchmarks()
    run_search_benchmarks()
    print("ALL BENCHMARKS COMPLETED.")