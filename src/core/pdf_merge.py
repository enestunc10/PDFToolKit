import logging
from src.core.document_engine import PDFDocumentEngine, MetadataPolicy

logger = logging.getLogger(__name__)


def merge_pdfs(file_list, output_path, strip_metadata=False):
    """
    Merges a list of PDF files into a single PDF via PDFDocumentEngine.
    """
    policy = MetadataPolicy(MetadataPolicy.STRIP if strip_metadata else MetadataPolicy.PRESERVE)
    return PDFDocumentEngine.merge(
        input_paths=file_list,
        output_path=output_path,
        metadata_policy=policy
    )
