import sys
import timeit
from pathlib import Path

# Add src to the Python path so we can import the modules
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from crawler import Crawler

def run_crawler_benchmarks():
    print("=" * 40)
    print("CRAWLER BENCHMARKS")
    print("=" * 40)
    
    crawler = Crawler()
    
    # Generate a reasonably large HTML document
    html_content = """
    <html>
        <head><title>Benchmark Page</title></head>
        <body>
            <div class="container">
                <div class="header-box">Header</div>
                <h1>Welcome to the benchmark</h1>
    """
    
    for i in range(1000):
        html_content += f'<p>This is paragraph {i} with some <a href="/link/{i}">Link {i}</a>.</p>\n'
        
    html_content += """
            </div>
        </body>
    </html>
    """
    
    # Replace old compute_signature usage with extract_features + compute_simhash
    # We will just benchmark extract_text and extract_links here since SimHash is benchmarked separately.
    
    # 1. Benchmark extract_text
    def bench_extract_text():
        crawler.extract_text(html_content)
        
    time_extract_text = timeit.timeit(bench_extract_text, number=100) / 100
    print(f"extract_text (1000 paragraphs): {time_extract_text*1000:.2f} ms per call")

    # 2. Benchmark extract_features (New)
    def bench_extract_features():
        crawler.extract_features(html_content)
        
    time_extract_features = timeit.timeit(bench_extract_features, number=100) / 100
    print(f"extract_features (shingling 1000 p): {time_extract_features*1000:.2f} ms per call")

    # 3. Benchmark extract_links
    def bench_extract_links():
        crawler.extract_links(html_content, "http://example.com")
        
    time_extract_links = timeit.timeit(bench_extract_links, number=100) / 100
    print(f"extract_links (1000 links): {time_extract_links*1000:.2f} ms per call\n")

if __name__ == "__main__":
    run_crawler_benchmarks()