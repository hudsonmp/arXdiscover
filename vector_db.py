import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Optional
import json

class VectorDatabase:
    def __init__(self, persist_directory: str = "./chroma_db"):
        """Initialize vector database for semantic search"""
        self.client = chromadb.Client(Settings(
            persist_directory=persist_directory,
            anonymized_telemetry=False
        ))

        # Use a lightweight but effective embedding model
        self.model = SentenceTransformer('all-MiniLM-L6-v2')

        # Create collections
        self.people_collection = self.client.get_or_create_collection(
            name="people",
            metadata={"description": "Researchers and their profiles"}
        )

        self.papers_collection = self.client.get_or_create_collection(
            name="papers",
            metadata={"description": "Research papers"}
        )

        self.notes_collection = self.client.get_or_create_collection(
            name="notes",
            metadata={"description": "User notes and descriptions"}
        )

    def add_person(self, person_id: int, name: str, role: str = None,
                   affiliation: str = None, research_interests: str = None,
                   bio: str = None):
        """Add or update a person in the vector database"""
        # Create searchable text from person info
        text_parts = [name]
        if role:
            text_parts.append(role)
        if affiliation:
            text_parts.append(affiliation)
        if research_interests:
            text_parts.append(research_interests)
        if bio:
            text_parts.append(bio)

        searchable_text = " | ".join(text_parts)

        # Generate embedding
        embedding = self.model.encode(searchable_text).tolist()

        # Store in ChromaDB
        self.people_collection.upsert(
            ids=[f"person_{person_id}"],
            embeddings=[embedding],
            documents=[searchable_text],
            metadatas=[{
                "person_id": person_id,
                "name": name,
                "role": role or "",
                "affiliation": affiliation or ""
            }]
        )

    def add_paper(self, paper_id: int, title: str, abstract: str = None,
                  authors: List[str] = None, year: int = None, venue: str = None):
        """Add or update a paper in the vector database"""
        text_parts = [title]
        if abstract:
            text_parts.append(abstract)
        if authors:
            text_parts.append(", ".join(authors))
        if venue:
            text_parts.append(venue)

        searchable_text = " | ".join(text_parts)
        embedding = self.model.encode(searchable_text).tolist()

        self.papers_collection.upsert(
            ids=[f"paper_{paper_id}"],
            embeddings=[embedding],
            documents=[searchable_text],
            metadatas=[{
                "paper_id": paper_id,
                "title": title,
                "authors": json.dumps(authors or []),
                "year": year or 0,
                "venue": venue or ""
            }]
        )

    def add_note(self, entity_type: str, entity_id: int, note_text: str):
        """Add a note to the vector database for semantic search"""
        embedding = self.model.encode(note_text).tolist()

        self.notes_collection.upsert(
            ids=[f"{entity_type}_{entity_id}_note"],
            embeddings=[embedding],
            documents=[note_text],
            metadatas=[{
                "entity_type": entity_type,
                "entity_id": entity_id
            }]
        )

    def search_people(self, query: str, n_results: int = 10) -> List[Dict]:
        """Search for people using semantic search"""
        query_embedding = self.model.encode(query).tolist()

        results = self.people_collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results
        )

        return self._format_results(results)

    def search_papers(self, query: str, n_results: int = 10) -> List[Dict]:
        """Search for papers using semantic search"""
        query_embedding = self.model.encode(query).tolist()

        results = self.papers_collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results
        )

        return self._format_results(results)

    def search_notes(self, query: str, n_results: int = 10) -> List[Dict]:
        """Search across notes using semantic search"""
        query_embedding = self.model.encode(query).tolist()

        results = self.notes_collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results
        )

        return self._format_results(results)

    def search_all(self, query: str, n_results: int = 5) -> Dict:
        """Search across all collections"""
        return {
            'people': self.search_people(query, n_results),
            'papers': self.search_papers(query, n_results),
            'notes': self.search_notes(query, n_results)
        }

    def _format_results(self, results: Dict) -> List[Dict]:
        """Format ChromaDB results"""
        formatted = []
        if results['ids'] and len(results['ids']) > 0:
            for i in range(len(results['ids'][0])):
                formatted.append({
                    'id': results['ids'][0][i],
                    'document': results['documents'][0][i],
                    'metadata': results['metadatas'][0][i],
                    'distance': results['distances'][0][i] if 'distances' in results else None
                })
        return formatted

    def delete_person(self, person_id: int):
        """Remove a person from the vector database"""
        try:
            self.people_collection.delete(ids=[f"person_{person_id}"])
        except:
            pass

    def delete_paper(self, paper_id: int):
        """Remove a paper from the vector database"""
        try:
            self.papers_collection.delete(ids=[f"paper_{paper_id}"])
        except:
            pass
