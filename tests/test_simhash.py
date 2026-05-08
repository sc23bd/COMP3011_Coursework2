from simhash import get_64bit_hash, compute_simhash, hamming_distance, SimHashIndex

def test_hamming_distance():
    # Only 1 bit differs (8 vs 0)
    assert hamming_distance(0b1010, 0b0010) == 1
    # All bits differ
    assert hamming_distance(0xFFFFFFFFFFFFFFFF, 0) == 64
    # Identical
    assert hamming_distance(12345, 12345) == 0

def test_simhash_similarity():
    features1 = ["a b c", "b c d", "c d e", "d e f"]
    features2 = ["a b c", "b c d", "c d e", "x y z"] # 1 diff
    
    h1 = compute_simhash(features1)
    h2 = compute_simhash(features2)
    
    # Distance should be small (usually < 15 for 1 differing shingle out of 4)
    assert hamming_distance(h1, h2) <= 20
    assert hamming_distance(h1, h2) > 0
    assert hamming_distance(h1, h1) == 0

def test_simhash_index():
    index = SimHashIndex(tolerance=3)
    
    # Insert target
    index.add(1, 0b11110000)
    
    # Differ by 1 bit (within tolerance)
    index.add(2, 0b11110001)
    
    # Differ by 4 bits (outside tolerance, might not be returned depending on block distribution,
    # but LSH guarantees finding <= 3. For this specific test, we'll ensure 2 is found).
    index.add(3, 0xFFFFFFFFFFFFFFFF)
    
    cands = index.get_candidates(0b11110000)
    
    assert 1 in cands
    assert 2 in cands
    assert 3 not in cands
    
    # Test removal
    index.remove(1, 0b11110000)
    cands_after = index.get_candidates(0b11110000)
    assert 1 not in cands_after