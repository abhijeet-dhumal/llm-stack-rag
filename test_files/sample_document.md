# Sample Document for RAG Testing

## Introduction
This is a test document to demonstrate file upload capabilities with Docling Serve.

## Features
- **Advanced Document Processing**: Docling can handle multiple formats
- **OCR Support**: Extract text from scanned images  
- **Layout Understanding**: Preserves document structure

## Installation
```bash
pip install docling
```

## Usage Example
```python
from docling import DocumentConverter

converter = DocumentConverter()
result = converter.convert("document.pdf")
print(result.markdown)
```

## Conclusion
This demonstrates how file uploads work with our RAG system.
