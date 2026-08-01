"""
PDF Document Engine
Deep core module encapsulating single-pass PDF loading, page transformations,
watermarking, compression, splitting, merging, safety assertions, and metadata policies.
"""

import os
import io
import logging
from typing import List, Dict, Any, Optional, Union
from pypdf import PdfReader, PdfWriter
from src.core.safety import (
    validate_pdf_input,
    validate_page_count,
    parse_page_ranges,
    normalize_path,
    MAX_PDF_PAGES
)

logger = logging.getLogger(__name__)


class MetadataPolicy:
    """Encapsulates metadata handling strategy for PDF operations."""
    PRESERVE = "preserve"
    STRIP = "strip"
    CUSTOM = "custom"

    def __init__(self, mode: str = PRESERVE, custom_metadata: Optional[Dict[str, str]] = None):
        self.mode = mode
        self.custom_metadata = custom_metadata or {}

    def apply(self, reader: PdfReader, writer: PdfWriter):
        if self.mode == self.STRIP:
            from datetime import datetime
            now = datetime.now().strftime('D:%Y%m%d%H%M%S')
            writer.add_metadata({
                '/Producer': 'PDFToolKit Engine',
                '/CreationDate': now,
                '/ModDate': now
            })
        elif self.mode == self.CUSTOM and self.custom_metadata:
            writer.add_metadata(self.custom_metadata)
        elif reader and reader.metadata:
            writer.add_metadata(reader.metadata)


class PDFDocumentEngine:
    """
    Deep Module for PDF Document Operations.
    Hides file I/O, pypdf reader/writer boilerplate, page manipulation,
    and metadata policies behind a minimal interface.
    """

    @staticmethod
    def transform(
        input_path: str,
        output_path: str,
        edits: Optional[Dict[str, Any]] = None,
        watermark_config: Optional[Dict[str, Any]] = None,
        compression_config: Optional[Dict[str, Any]] = None,
        metadata_policy: Optional[MetadataPolicy] = None
    ) -> bool:
        """
        Single-pass transformation pipeline for a single PDF.
        Handles page rotation, deletion, reordering, extraction, watermarking,
        and compression in one execution step.
        """
        clean_input = validate_pdf_input(input_path)
        clean_output = normalize_path(output_path)

        if os.path.normpath(os.path.abspath(clean_input)).lower() == os.path.normpath(os.path.abspath(clean_output)).lower():
            raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz. Lütfen farklı bir isim veya konum seçin.")

        if metadata_policy is None:
            metadata_policy = MetadataPolicy(MetadataPolicy.PRESERVE)

        edits = edits or {}
        rotations = edits.get('rotations', {})
        deletions = set(edits.get('deletions', []))
        new_order = edits.get('new_order', None)
        pages_to_extract = edits.get('extractions', None)

        with open(clean_input, 'rb') as f:
            reader = PdfReader(f)
            total_pages = len(reader.pages)
            validate_page_count(total_pages, MAX_PDF_PAGES)

            writer = PdfWriter()

            # Determine sequence of page indices
            if pages_to_extract is not None:
                page_sequence = [p for p in pages_to_extract if 0 <= p < total_pages]
            elif new_order is not None:
                page_sequence = [p for p in new_order if 0 <= p < total_pages]
            else:
                page_sequence = list(range(total_pages))

            # Filter deleted pages
            filtered_sequence = [p for p in page_sequence if p not in deletions]
            if len(filtered_sequence) == 0:
                raise ValueError("Bir PDF dosyasındaki tüm sayfalar silinemez. En az bir sayfa kalmalıdır.")

            # Process pages
            for page_num in filtered_sequence:
                page = reader.pages[page_num]

                # Rotation
                if page_num in rotations or str(page_num) in rotations:
                    angle = rotations.get(page_num, rotations.get(str(page_num), 0))
                    if angle:
                        page.rotate(int(angle))

                writer.add_page(page)

            # Apply watermark if requested
            if watermark_config:
                from src.core.pdf_watermark import create_watermark_pdf
                from pypdf import Transformation

                for page in writer.pages:
                    media_box = page.mediabox
                    ll_x = float(media_box.lower_left[0])
                    ll_y = float(media_box.lower_left[1])
                    ur_x = float(media_box.upper_right[0])
                    ur_y = float(media_box.upper_right[1])
                    pw = abs(ur_x - ll_x)
                    ph = abs(ur_y - ll_y)

                    wm_bytes = create_watermark_pdf(
                        pw, ph,
                        text=watermark_config.get('text'),
                        image_path=watermark_config.get('image_path'),
                        opacity=watermark_config.get('opacity', 0.3),
                        rotation=watermark_config.get('rotation', 45),
                        font_size=watermark_config.get('font_size', 50),
                        color=watermark_config.get('color', '#888888'),
                        mode=watermark_config.get('mode', 'center')
                    )
                    wm_reader = PdfReader(io.BytesIO(wm_bytes))
                    wm_page = wm_reader.pages[0]
                    if ll_x != 0 or ll_y != 0:
                        wm_page.add_transformation(Transformation().translate(ll_x, ll_y))
                    page.merge_page(wm_page)

            # Apply metadata policy
            metadata_policy.apply(reader, writer)

            # Write output
            with open(clean_output, 'wb') as out_file:
                writer.write(out_file)

        # Post-transformation compression if configured
        if compression_config:
            from src.core.pdf_compressor import compress_pdf, compress_pdf_rasterize
            is_rasterize = compression_config.get('rasterize', False)
            quality = compression_config.get('quality', 65)
            grayscale = compression_config.get('grayscale', False)

            temp_output = clean_output + ".tmp"
            try:
                if is_rasterize:
                    dpi = compression_config.get('dpi', 150)
                    compress_pdf_rasterize(clean_output, temp_output, dpi=dpi, quality=quality, grayscale=grayscale)
                else:
                    compress_pdf(clean_output, temp_output, quality=quality, grayscale=grayscale)

                if os.path.exists(temp_output):
                    os.replace(temp_output, clean_output)
            except Exception as e:
                logger.warning(f"Engine compression post-processing failed, preserving transformed file: {e}")
                if os.path.exists(temp_output):
                    os.remove(temp_output)

        return True

    @staticmethod
    def merge(
        input_paths: List[str],
        output_path: str,
        metadata_policy: Optional[MetadataPolicy] = None
    ) -> bool:
        """
        Merge multiple PDFs into a single document.
        """
        if not input_paths:
            raise ValueError("Birleştirilecek dosya listesi boş.")

        clean_output = normalize_path(output_path)
        clean_inputs = [validate_pdf_input(p) for p in input_paths]

        for p in clean_inputs:
            if os.path.normpath(os.path.abspath(p)).lower() == os.path.normpath(os.path.abspath(clean_output)).lower():
                raise ValueError("Çıktı dosyası ile kaynak dosyalardan biri aynı olamaz.")

        if metadata_policy is None:
            metadata_policy = MetadataPolicy(MetadataPolicy.PRESERVE)

        total_pages = 0
        readers = []
        try:
            for path in clean_inputs:
                f = open(path, 'rb')
                r = PdfReader(f)
                readers.append((f, r))
                total_pages += len(r.pages)

            validate_page_count(total_pages, MAX_PDF_PAGES, label="Merged PDF")

            writer = PdfWriter()
            for _, r in readers:
                for page in r.pages:
                    writer.add_page(page)

            # Apply metadata policy using the first reader as source
            first_reader = readers[0][1] if readers else None
            metadata_policy.apply(first_reader, writer)

            with open(clean_output, 'wb') as out_file:
                writer.write(out_file)

            return True
        finally:
            for f, _ in readers:
                try:
                    f.close()
                except Exception:
                    pass

    @staticmethod
    def split(
        input_path: str,
        output_dir: str,
        mode: str = "range",
        range_expression: str = "",
        metadata_policy: Optional[MetadataPolicy] = None
    ) -> List[str]:
        """
        Split a PDF file into single or range documents.
        Returns list of generated file paths.
        """
        clean_input = validate_pdf_input(input_path)
        clean_dir = normalize_path(output_dir)
        base_name = os.path.splitext(os.path.basename(clean_input))[0]

        if metadata_policy is None:
            metadata_policy = MetadataPolicy(MetadataPolicy.PRESERVE)

        output_files = []

        with open(clean_input, 'rb') as f:
            reader = PdfReader(f)
            total_pages = len(reader.pages)
            validate_page_count(total_pages, MAX_PDF_PAGES)

            if mode == "range":
                pages = parse_page_ranges(range_expression, total_pages)
                if not pages:
                    raise ValueError("Geçersiz veya boş sayfa aralığı girdiniz.")

                writer = PdfWriter()
                for p in pages:
                    writer.add_page(reader.pages[p])

                metadata_policy.apply(reader, writer)
                out_path = os.path.join(clean_dir, f"{base_name}_split.pdf")
                if os.path.normpath(os.path.abspath(out_path)).lower() == os.path.normpath(os.path.abspath(clean_input)).lower():
                    raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz.")

                with open(out_path, 'wb') as out_f:
                    writer.write(out_f)
                output_files.append(out_path)

            elif mode == "all":
                for i in range(total_pages):
                    writer = PdfWriter()
                    writer.add_page(reader.pages[i])
                    metadata_policy.apply(reader, writer)

                    out_path = os.path.join(clean_dir, f"{base_name}_page_{i+1}.pdf")
                    if os.path.normpath(os.path.abspath(out_path)).lower() == os.path.normpath(os.path.abspath(clean_input)).lower():
                        raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz.")

                    with open(out_path, 'wb') as out_f:
                        writer.write(out_f)
                    output_files.append(out_path)

            elif mode == "chunk":
                try:
                    chunk_size = max(1, int(range_expression.strip()))
                except ValueError:
                    chunk_size = 5

                part_num = 1
                for start_idx in range(0, total_pages, chunk_size):
                    end_idx = min(start_idx + chunk_size, total_pages)
                    writer = PdfWriter()
                    for p in range(start_idx, end_idx):
                        writer.add_page(reader.pages[p])

                    metadata_policy.apply(reader, writer)
                    out_path = os.path.join(clean_dir, f"{base_name}_parca_{part_num}_sayfa_{start_idx+1}-{end_idx}.pdf")
                    if os.path.normpath(os.path.abspath(out_path)).lower() == os.path.normpath(os.path.abspath(clean_input)).lower():
                        raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz.")

                    with open(out_path, 'wb') as out_f:
                        writer.write(out_f)
                    output_files.append(out_path)
                    part_num += 1

            elif mode == "multi_range":
                range_groups = [r.strip() for r in range_expression.split(';') if r.strip()]
                if not range_groups:
                    raise ValueError("Geçersiz veya boş çoklu aralık girdiniz. Örn: '1-3; 5-8; 10-12'")

                for grp_idx, grp_str in enumerate(range_groups):
                    pages = parse_page_ranges(grp_str, total_pages)
                    if not pages:
                        continue

                    writer = PdfWriter()
                    for p in pages:
                        writer.add_page(reader.pages[p])

                    metadata_policy.apply(reader, writer)
                    out_path = os.path.join(clean_dir, f"{base_name}_grup_{grp_idx+1}.pdf")
                    if os.path.normpath(os.path.abspath(out_path)).lower() == os.path.normpath(os.path.abspath(clean_input)).lower():
                        raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz.")

                    with open(out_path, 'wb') as out_f:
                        writer.write(out_f)
                    output_files.append(out_path)

            elif mode == "equal_parts":
                import math
                try:
                    num_parts = max(1, min(total_pages, int(range_expression.strip())))
                except ValueError:
                    num_parts = 2

                pages_per_part = math.ceil(total_pages / num_parts)
                part_num = 1
                for start_idx in range(0, total_pages, pages_per_part):
                    end_idx = min(start_idx + pages_per_part, total_pages)
                    writer = PdfWriter()
                    for p in range(start_idx, end_idx):
                        writer.add_page(reader.pages[p])

                    metadata_policy.apply(reader, writer)
                    out_path = os.path.join(clean_dir, f"{base_name}_esit_parca_{part_num}.pdf")
                    if os.path.normpath(os.path.abspath(out_path)).lower() == os.path.normpath(os.path.abspath(clean_input)).lower():
                        raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz.")

                    with open(out_path, 'wb') as out_f:
                        writer.write(out_f)
                    output_files.append(out_path)
                    part_num += 1

        return output_files
