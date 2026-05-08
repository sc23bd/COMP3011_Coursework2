import os
import shutil
import sys
import timeit
from pathlib import Path

# Add src to the Python path so we can import the modules
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from search import SearchEngine
from indexer import PageDocument

def run_search_benchmarks():
    print("=" * 40)
    print("SEARCH BENCHMARKS")
    print("=" * 40)
    
    data_dir = Path("/tmp/comp3011_benchmark_data")
    
    # Setup: Create a populated database
    engine = SearchEngine(data_dir=data_dir)
    
    print("Building test database (1000 pages)...")
    docs = []
    # Create 1000 pages. 
    # Pages 0-499 contain "python"
    # Pages 250-749 contain "programming"
    # Therefore, 250-499 contain BOTH (250 pages)
    for i in range(1000):
        words = ["common", "word", f"unique{i}"]
        if i < 500:
            words.append("python")
        if 250 <= i < 750:
            words.append("programming")
            
        docs.append(PageDocument(url=f"http://example.com/page/{i}", content=" ".join(words)))
        
    engine.indexer.build(docs)
    engine.save_index()
    engine.load_index()
    print("Database built.\n")
    
    # 1. Benchmark Single Term
    def bench_single_term():
        engine.find_query("python")
        
    time_single = timeit.timeit(bench_single_term, number=100) / 100
    print(f"find_query (Single term, 500 matches): {time_single*1000:.2f} ms per call")

    # 2. Benchmark Multiple Terms (AND logic)
    def bench_multi_term():
        engine.find_query("python programming")
        
    time_multi = timeit.timeit(bench_multi_term, number=100) / 100
    print(f"find_query (Two terms, 250 matches): {time_multi*1000:.2f} ms per call")

    # 3. Benchmark Missing Term
    def bench_missing_term():
        engine.find_query("python rust")
        
    time_missing = timeit.timeit(bench_missing_term, number=100) / 100
    print(f"find_query (Missing term, 0 matches): {time_missing*1000:.2f} ms per call")

    # Cleanup
    if engine.db_path.exists():
        engine.db_path.unlink()
        
    try:
        if data_dir.exists():
            shutil.rmtree(data_dir)
    except OSError:
        pass
    print()

if __name__ == "__main__":
    run_search_benchmarks()