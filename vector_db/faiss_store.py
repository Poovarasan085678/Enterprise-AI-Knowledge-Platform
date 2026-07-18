import os
import json
import numpy as np
import faiss
from typing import List, Dict, Any
from loguru import logger


class FAISSStore:
    """
    Manages the FAISS vector index.
    FAISS = Facebook AI Similarity Search
    Finds the most similar vectors to a query vector — extremely fast.
    """

    def __init__(self, index_path: str, dimension: int = 384):
        self.index_path = index_path
        self.dimension = dimension
        self.index = None
        self.chunk_ids = []  # maps FAISS position → chunk_id in DB

        os.makedirs(os.path.dirname(index_path), exist_ok=True)

        # Load existing index if it exists
        if os.path.exists(index_path):
            self.load()
        else:
            self._create_new_index()

    def _create_new_index(self):
        """Create a new FAISS index using L2 distance."""
        self.index = faiss.IndexFlatL2(self.dimension)
        self.chunk_ids = []
        logger.info(f"Created new FAISS index with dimension {self.dimension}")

    def add_vectors(self, vectors: List[List[float]], chunk_ids: List[int]):
        """Add vectors to the FAISS index."""
        if not vectors:
            return

        vectors_np = np.array(vectors, dtype=np.float32)
        self.index.add(vectors_np)
        self.chunk_ids.extend(chunk_ids)

        logger.info(f"Added {len(vectors)} vectors to FAISS index")
        self.save()

    def search(self, query_vector: List[float], top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Find top_k most similar chunks to the query vector.
        Returns list of {chunk_id, score, rank}
        """
        if self.index.ntotal == 0:
            logger.warning("FAISS index is empty")
            return []

        query_np = np.array([query_vector], dtype=np.float32)
        distances, indices = self.index.search(query_np, min(top_k, self.index.ntotal))

        results = []
        for rank, (dist, idx) in enumerate(zip(distances[0], indices[0])):
            if idx == -1:
                continue
            results.append({
                "chunk_id": self.chunk_ids[idx],
                "score": float(1 / (1 + dist)),  # convert distance to similarity score
                "rank": rank + 1,
            })

        logger.info(f"FAISS search returned {len(results)} results")
        return results

    def save(self):
        """Save FAISS index and chunk_ids mapping to disk."""
        faiss.write_index(self.index, self.index_path)

        mapping_path = self.index_path.replace(".faiss", "_mapping.json")
        with open(mapping_path, "w") as f:
            json.dump(self.chunk_ids, f)

        logger.info(f"FAISS index saved to {self.index_path}")

    def load(self):
        """Load FAISS index from disk."""
        self.index = faiss.read_index(self.index_path)

        mapping_path = self.index_path.replace(".faiss", "_mapping.json")
        if os.path.exists(mapping_path):
            with open(mapping_path, "r") as f:
                self.chunk_ids = json.load(f)

        logger.info(f"FAISS index loaded: {self.index.ntotal} vectors")

    def reset(self):
        """Clear the index and start fresh."""
        self._create_new_index()
        if os.path.exists(self.index_path):
            os.remove(self.index_path)
        logger.info("FAISS index reset")

    @property
    def total_vectors(self) -> int:
        return self.index.ntotal if self.index else 0