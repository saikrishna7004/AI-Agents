from pathlib import Path
from typing import List, Any, Callable
from langchain_community.document_loaders import PyMuPDFLoader, TextLoader, CSVLoader, Docx2txtLoader
from langchain_community.document_loaders.excel import UnstructuredExcelLoader
from langchain_community.document_loaders import JSONLoader


def load_all_documents(data_dir: str) -> List[Any]:
    data_path = Path(data_dir).resolve()
    print(f"[DEBUG] Data path: {data_path}")

    loader_map: list[tuple[str, Callable[[str], Any]]] = [
        ("**/*.pdf", PyMuPDFLoader),
        ("**/*.txt", TextLoader),
        ("**/*.csv", CSVLoader),
        ("**/*.xlsx", UnstructuredExcelLoader),
        ("**/*.docx", Docx2txtLoader),
        ("**/*.json", JSONLoader),
    ]

    documents = []

    for pattern, Loader in loader_map:
        for file_path in data_path.glob(pattern):
            try:
                loader = Loader(str(file_path))
                loaded = loader.load()
                documents.extend(loaded)
            except Exception as e:
                print(f"[ERROR] Failed to load {file_path}: {e}")

    print(f"[DEBUG] Total loaded documents: {len(documents)}")
    return documents


if __name__ == "__main__":
    docs = load_all_documents("data")
    print(f"Loaded {len(docs)} documents.")
    print("Example document:", docs[0] if docs else None)