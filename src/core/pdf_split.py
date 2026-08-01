import logging
from src.core.document_engine import PDFDocumentEngine, MetadataPolicy

logger = logging.getLogger(__name__)


def split_pdf(input_path, mode, output_param, strip_metadata=False):
    """
    Splits a PDF file via PDFDocumentEngine.
    """
    parts = output_param.split('|', 1)
    if len(parts) != 2:
        raise ValueError("output_param '|' ayırıcısı içermelidir (örn. 'output_dir|range').")

    output_dir, range_str = parts
    policy = MetadataPolicy(MetadataPolicy.STRIP if strip_metadata else MetadataPolicy.PRESERVE)

    generated = PDFDocumentEngine.split(
        input_path=input_path,
        output_dir=output_dir,
        mode=mode,
        range_expression=range_str,
        metadata_policy=policy
    )
    return len(generated) > 0
