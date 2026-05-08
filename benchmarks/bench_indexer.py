import sys
import timeit
from pathlib import Path

# Add src to the Python path so we can import the modules
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from indexer import Indexer, PageDocument

def run_indexer_benchmarks():
    print("=" * 40)
    print("INDEXER BENCHMARKS")
    print("=" * 40)
    
    indexer = Indexer()
    
    # Generate large text
    words = ["hello", "world", "this", "is", "a", "benchmark", "test", "for", "the", "indexer"]
    large_text = " ".join(words * 1000) # 10,000 words
    
    tokens = indexer.tokenize(large_text)
    
    # 1. Benchmark tokenize
    def bench_tokenize():
        indexer.tokenize(large_text)
        
    time_tokenize = timeit.timeit(bench_tokenize, number=500) / 500
    print(f"tokenize (10,000 words): {time_tokenize*1000:.2f} ms per call")

    # 2. Benchmark normalize
    # Normalizing a single token is fast, let's benchmark normalizing the whole list
    def bench_normalize_all():
        for t in tokens:
            indexer.normalize(t)
            
    time_normalize = timeit.timeit(bench_normalize_all, number=100) / 100
    print(f"normalize (10,000 tokens): {time_normalize*1000:.2f} ms per call")

    # 3. Benchmark add_document
    doc = PageDocument(url="http://example.com/bench", title="Bench", content=large_text)
    
    def bench_add_document():
        # Clear index to prevent memory blowing up
        indexer.index.clear()
        indexer.add_document(doc)
        
    time_add_document = timeit.timeit(bench_add_document, number=100) / 100
    print(f"add_document (10,000 words): {time_add_document*1000:.2f} ms per call\n")

if __name__ == "__main__":
    run_indexer_benchmarks()