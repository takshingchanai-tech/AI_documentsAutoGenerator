from abc import ABC, abstractmethod
from pathlib import Path


class DocumentGenerator(ABC):
    @abstractmethod
    def generate(self, content, output_path: Path) -> Path:
        """Generate a document and save it to output_path. Returns the saved path."""
        ...
