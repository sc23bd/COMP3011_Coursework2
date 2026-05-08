import hashlib
from collections import defaultdict

def get_64bit_hash(text: str) -> int:
    """Returns a 64-bit integer hash of a string using MD5."""
    # MD5 hexdigest is 32 hex chars (128 bits). We take the first 16 chars (64 bits).
    return int(hashlib.md5(text.encode('utf-8')).hexdigest()[:16], 16)

def compute_simhash(features: list[str]) -> int:
    """
    Computes a 64-bit SimHash fingerprint from a list of features.
    
    Complexity Analysis:
        - Time: O(F) where F is the number of features (shingles).
        - Space: O(1) for the fixed-size 64-element accumulation array.
    """
    v = [0] * 64
    for feature in features:
        h = get_64bit_hash(feature)
        for i in range(64):
            if (h >> i) & 1:
                v[i] += 1
            else:
                v[i] -= 1
    
    fingerprint = 0
    for i in range(64):
        if v[i] > 0:
            fingerprint |= (1 << i)
    return fingerprint

def hamming_distance(a: int, b: int) -> int:
    """
    Computes the Hamming distance between two 64-bit integers.
    
    Complexity Analysis:
        - Time: O(1) constant time bitwise operations.
        - Space: O(1).
    """
    x = (a ^ b) & ((1 << 64) - 1)
    return bin(x).count("1")

class SimHashIndex:
    """
    A Locality-Sensitive Hashing (LSH) index for 64-bit SimHashes using
    partitioned Hamming buckets (multi-index hashing).
    
    By the Pigeonhole Principle, if two 64-bit hashes differ by at most k bits,
    and we split the hashes into k+1 blocks, at least one block must match exactly.
    """
    def __init__(self, tolerance: int = 3):
        self.tolerance = tolerance
        self.num_blocks = tolerance + 1
        self.block_size = 64 // self.num_blocks
        self.tables = [defaultdict(set) for _ in range(self.num_blocks)]
        
    def _get_blocks(self, fingerprint: int) -> list[int]:
        """Splits a 64-bit fingerprint into k+1 blocks."""
        blocks = []
        for i in range(self.num_blocks):
            shift = i * self.block_size
            if i == self.num_blocks - 1:
                # Last block takes all remaining bits
                mask = (1 << (64 - shift)) - 1
            else:
                mask = (1 << self.block_size) - 1
            blocks.append((fingerprint >> shift) & mask)
        return blocks

    def add(self, doc_id: int, fingerprint: int) -> None:
        """
        Adds a document fingerprint to the multi-index.
        
        Complexity Analysis:
            - Time: O(B) where B is the number of blocks (tolerance + 1).
            - Space: O(B) to store the mapping in the hash tables.
        """
        for i, block in enumerate(self._get_blocks(fingerprint)):
            self.tables[i][block].add(doc_id)

    def remove(self, doc_id: int, fingerprint: int) -> None:
        """Removes a document fingerprint from the multi-index."""
        for i, block in enumerate(self._get_blocks(fingerprint)):
            if doc_id in self.tables[i][block]:
                self.tables[i][block].remove(doc_id)
            if not self.tables[i][block]:
                del self.tables[i][block]

    def get_candidates(self, fingerprint: int) -> set[int]:
        """
        Returns a set of candidate doc_ids that might be within the Hamming
        distance tolerance. 
        
        Complexity Analysis:
            - Time: O(B + C) where B is the number of blocks and C is the number
              of candidates retrieved across matching buckets.
            - Space: O(C) for the returned candidate set.
        """
        candidates = set()
        for i, block in enumerate(self._get_blocks(fingerprint)):
            candidates.update(self.tables[i].get(block, set()))
        return candidates