import sys
import timeit
import random
from pathlib import Path

# Add src to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from simhash import compute_simhash, SimHashIndex, hamming_distance

def run_simhash_benchmarks():
    print("=" * 40)
    print("SIMHASH & LSH BENCHMARKS")
    print("=" * 40)
    
    # 1. Benchmark SimHash fingerprint generation
    # Simulating 300 shingles
    features = ["word1 word2 word3", "word2 word3 word4", "word3 word4 word5"] * 100 
    
    def bench_compute():
        compute_simhash(features)
        
    t_compute = timeit.timeit(bench_compute, number=1000) / 1000
    print(f"compute_simhash (300 shingles): {t_compute*1000:.2f} ms per call")
    
    # 2. Benchmark Index Insertion
    index = SimHashIndex(tolerance=3)
    fingerprints = [random.getrandbits(64) for _ in range(10000)]
    
    def bench_insert():
        for i, fp in enumerate(fingerprints):
            index.add(i, fp)
            
    # Inserting 10,000 items
    t_insert = timeit.timeit(bench_insert, number=10) / 10
    print(f"Index insertion (10,000 items): {t_insert*1000:.2f} ms total")
    
    # 3. Benchmark LSH Candidate Lookup vs All-Pairs
    target = fingerprints[0]
    
    def bench_lsh_lookup():
        cands = index.get_candidates(target)
        # 2nd stage verify
        for c in cands:
            hamming_distance(target, fingerprints[c])
            
    t_lsh = timeit.timeit(bench_lsh_lookup, number=1000) / 1000
    print(f"LSH candidate lookup & verify (10,000 item index): {t_lsh*1000:.4f} ms per call")
    
    def bench_all_pairs():
        for i in range(10000):
            if hamming_distance(target, fingerprints[i]) <= 3:
                pass
                
    t_all = timeit.timeit(bench_all_pairs, number=1000) / 1000
    print(f"All-pairs linear scan (10,000 items): {t_all*1000:.4f} ms per call")
    
    speedup = t_all / t_lsh if t_lsh > 0 else float('inf')
    print(f"\nSpeedup: LSH is {speedup:.1f}x faster than a linear scan!")
    print()

if __name__ == "__main__":
    run_simhash_benchmarks()