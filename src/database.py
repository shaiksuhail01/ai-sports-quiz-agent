import os
import json

import chromadb


# =========================================================
# Paths and Constants
# =========================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

DATA_FILE = os.path.join(
    BASE_DIR,
    "data",
    "sports_facts.json"
)

CHROMA_PATH = os.path.join(
    BASE_DIR,
    "chroma_db"
)

COLLECTION_NAME = "sports_knowledge"


# =========================================================
# ChromaDB Client
# =========================================================

def get_chroma_client():
    """
    Create and return the persistent ChromaDB client.
    """

    return chromadb.PersistentClient(
        path=CHROMA_PATH
    )


# =========================================================
# Get Collection
# =========================================================

def get_collection():
    """
    Get or create the sports knowledge collection.
    """

    client = get_chroma_client()

    return client.get_or_create_collection(
        name=COLLECTION_NAME
    )


# =========================================================
# Load Sports Facts
# =========================================================

def load_sports_facts():
    """
    Load curated sports facts from the JSON dataset.
    """

    if not os.path.exists(DATA_FILE):

        raise FileNotFoundError(
            f"Sports facts file not found: "
            f"{DATA_FILE}"
        )

    with open(
        DATA_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        facts = json.load(file)

    return facts


# =========================================================
# Populate ChromaDB
# =========================================================

def setup_and_populate_db():
    """
    Initialize ChromaDB and populate it with the curated
    sports knowledge dataset.

    Existing data is preserved when the collection already
    contains the same number of facts.
    """

    collection = get_collection()

    facts = load_sports_facts()

    existing_count = collection.count()

    # -----------------------------------------------------
    # Avoid duplicate insertion
    # -----------------------------------------------------

    if existing_count == len(facts):

        print(
            f"ChromaDB already populated with "
            f"{existing_count} sports facts."
        )

        return collection

    # -----------------------------------------------------
    # Dataset changed - rebuild collection
    # -----------------------------------------------------

    if existing_count > 0:

        client = get_chroma_client()

        client.delete_collection(
            name=COLLECTION_NAME
        )

        collection = (
            client.get_or_create_collection(
                name=COLLECTION_NAME
            )
        )

    documents = []

    metadatas = []

    ids = []

    for index, item in enumerate(
        facts
    ):

        sport = item["sport"]

        category = item.get(
            "category",
            "General"
        )

        fact = item["fact"]

        documents.append(
            fact
        )

        metadatas.append(
            {
                "sport": sport,
                "category": category
            }
        )

        ids.append(
            f"sports_fact_{index}"
        )

    # -----------------------------------------------------
    # Store Documents + Metadata + Embeddings
    # -----------------------------------------------------

    collection.add(
        documents=documents,
        metadatas=metadatas,
        ids=ids
    )

    print(
        f"Successfully stored "
        f"{len(documents)} sports facts "
        f"in ChromaDB."
    )

    return collection


# =========================================================
# Query ChromaDB
# =========================================================

def query_historic_facts(
    sport,
    query_text,
    n_results=5
):
    """
    Perform semantic similarity search for a selected sport.
    """

    collection = get_collection()

    sport_count = collection.count()

    if sport_count == 0:

        return []

    results = collection.query(
        query_texts=[
            query_text
        ],
        n_results=min(
            n_results,
            sport_count
        ),
        where={
            "sport": sport
        }
    )

    documents = results.get(
        "documents",
        []
    )

    if not documents:

        return []

    return documents[0]


# =========================================================
# Local Test
# =========================================================

if __name__ == "__main__":

    collection = setup_and_populate_db()

    print(
        "\nTesting ChromaDB retrieval...\n"
    )

    test_results = query_historic_facts(
        sport="Cricket",
        query_text=(
            "Cricket championships records "
            "history achievements"
        ),
        n_results=5
    )

    for index, fact in enumerate(
        test_results,
        start=1
    ):

        print(
            f"{index}. {fact}"
        )