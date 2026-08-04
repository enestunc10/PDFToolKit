"""
PDF Document Engine
Deep core module encapsulating single-pass PDF loading, page transformations,
watermarking, compression, splitting, merging, safety assertions, and metadata policies.
"""

import os
import io
import copy
import math
import uuid
import logging
from typing import List, Dict, Any, Optional, Union
from pypdf import PdfReader, PdfWriter, Transformation
from pypdf.generic import NameObject, NumberObject
from src.core.safety import (
    validate_pdf_input,
    validate_page_count,
    parse_page_ranges,
    normalize_path,
    MAX_PDF_PAGES,
    raise_if_encrypted
)

logger = logging.getLogger(__name__)


def _stage_split_part(writer, out_path):
    """Write a split part to a unique temporary sibling, returning the temp path."""
    temp_path = f"{out_path}.{uuid.uuid4().hex}.part"
    with open(temp_path, 'wb') as out_f:
        writer.write(out_f)
    return temp_path


def _validate_page_indices(page_indices, total_pages, label):
    """Validate a user-supplied page sequence without silently changing it."""
    if not isinstance(page_indices, (list, tuple)):
        raise ValueError(f"{label} must be a list of page indices.")

    validated_indices = []
    for page_index in page_indices:
        if isinstance(page_index, bool) or not isinstance(page_index, int):
            raise ValueError(f"{label} contains a non-integer page index.")
        if page_index < 0 or page_index >= total_pages:
            raise ValueError(f"{label} contains an out-of-range page index: {page_index}.")
        validated_indices.append(page_index)

    if len(validated_indices) != len(set(validated_indices)):
        raise ValueError(f"{label} contains duplicate page indices.")

    return validated_indices


def _rotation_about_center(angle_deg, cx, cy):
    """
    Transformation matrix that rotates content by ``angle_deg`` degrees
    (counter-clockwise, matching PDF /Rotate's positive convention for content
    rotation) about the point (cx, cy).
    """
    angle = math.radians(angle_deg)
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    return Transformation((
        cos_a, sin_a, -sin_a, cos_a,
        cx * (1 - cos_a) + cy * sin_a,
        cy * (1 - cos_a) - cx * sin_a,
    ))


def _page_geometry(page, reader=None, input_path=None, page_index=None):
    """
    Return ``(pw, ph, ll_x, ll_y)`` for a page (width, height, lower-left x/y),
    or ``None`` when the page size cannot be determined.

    Resolution order (each returns as soon as a valid size is found):
      1. pypdf ``page.mediabox``
      2. pypdf ``page.cropbox``
      3. raw /MediaBox (then /CropBox) array with the indirect's ``.pdf`` reader
         re-wired — this fixes the well-known pypdf "None.pdf" quirk where an
         indirect object exists in the file but carries ``pdf=None``, which is
         the source of ``'NoneType' object has no attribute 'get_object'``
      4. the renderer (pypdfium2) as a last resort
    """
    for box_name in ("mediabox", "cropbox"):
        try:
            mb = getattr(page, box_name)
            ll = mb.lower_left
            ur = mb.upper_right
            ll_x = float(ll[0])
            ll_y = float(ll[1])
            pw = abs(float(ur[0]) - ll_x)
            ph = abs(float(ur[1]) - ll_y)
            if pw > 0 and ph > 0:
                return pw, ph, ll_x, ll_y
        except Exception:
            continue

    # Raw /MediaBox (then /CropBox) with the indirect's reader re-wired.
    for key in ("/MediaBox", "/CropBox"):
        g = _raw_page_box(page, key, reader)
        if g is not None:
            return g

    # Renderer fallback: the page's real (unrotated) box from pdfium.
    if input_path and page_index is not None:
        try:
            import pypdfium2 as pdfium
            doc = pdfium.PdfDocument(input_path)
            try:
                if page_index >= len(doc):
                    return None
                pg = doc[page_index]
                try:
                    bbox = pg.get_bbox()
                    ll_x = float(bbox[0])
                    ll_y = float(bbox[1])
                    pw = float(bbox[2]) - ll_x
                    ph = float(bbox[3]) - ll_y
                    if pw > 0 and ph > 0:
                        return pw, ph, ll_x, ll_y
                    return None
                finally:
                    pg.close()
            finally:
                doc.close()
        except Exception as e:
            logger.warning(f"Could not determine page geometry via renderer: {e}")

    return None


def _raw_page_box(page, key, reader=None):
    """
    Resolve a page's /MediaBox or /CropBox as a raw 4-element array, re-wiring
    the indirect object's ``.pdf`` reader handle when it was left unlinked (the
    pypdf "None.pdf" quirk). Returns ``(pw, ph, ll_x, ll_y)`` or ``None``.
    """
    try:
        from pypdf.generic import ArrayObject, IndirectObject
        raw = page.get(key)
        if raw is None:
            return None
        if isinstance(raw, IndirectObject) and getattr(raw, 'pdf', None) is None and reader is not None:
            raw.pdf = reader
        obj = raw.get_object()
        if isinstance(obj, ArrayObject) and len(obj) == 4:
            coords = [float(v) for v in obj]
            ll_x, ll_y = coords[0], coords[1]
            pw = abs(coords[2] - ll_x)
            ph = abs(coords[3] - ll_y)
            if pw > 0 and ph > 0:
                return pw, ph, ll_x, ll_y
    except Exception:
        pass
    return None


def _sanitize_page_resources(page, reader_pdf=None):
    """
    Sanitize and repair malformed PDF page resources, annotations, and indirect object references.
    Prevents pypdf's merge_page from throwing AttributeError ('NoneType' object has no attribute 'get_object')
    or TypeError when processing PDFs with corrupted or missing resource structures.
    """
    from pypdf.generic import DictionaryObject, NullObject, IndirectObject, NameObject, ArrayObject

    def _fix_indirect(obj):
        if isinstance(obj, IndirectObject) and getattr(obj, 'pdf', None) is None and reader_pdf is not None:
            obj.pdf = reader_pdf

    # 1. Sanitize /Resources
    try:
        if NameObject('/Resources') not in page:
            page[NameObject('/Resources')] = DictionaryObject()
        else:
            res_val = page.raw_get(NameObject('/Resources'))
            _fix_indirect(res_val)
            try:
                res_obj = page[NameObject('/Resources')].get_object()
            except Exception:
                res_obj = None

            if res_obj is None or isinstance(res_obj, NullObject) or not isinstance(res_obj, DictionaryObject):
                page[NameObject('/Resources')] = DictionaryObject()
            else:
                for sub_key in ('/ExtGState', '/ColorSpace', '/Pattern', '/Shading', '/XObject', '/Font', '/Properties'):
                    nk = NameObject(sub_key)
                    if nk in res_obj:
                        sub_val = res_obj.raw_get(nk)
                        _fix_indirect(sub_val)
                        try:
                            resolved = res_obj[nk].get_object()
                        except Exception:
                            resolved = None
                        if resolved is None or isinstance(resolved, NullObject) or not isinstance(resolved, DictionaryObject):
                            res_obj[nk] = DictionaryObject()

                proc_k = NameObject('/ProcSet')
                if proc_k in res_obj:
                    proc_val = res_obj.raw_get(proc_k)
                    _fix_indirect(proc_val)
                    try:
                        resolved_proc = res_obj[proc_k].get_object()
                    except Exception:
                        resolved_proc = None
                    if resolved_proc is None or isinstance(resolved_proc, NullObject) or not isinstance(resolved_proc, ArrayObject):
                        res_obj[proc_k] = ArrayObject()
    except Exception:
        page[NameObject('/Resources')] = DictionaryObject()

    # 2. Sanitize /Annots
    try:
        annots_k = NameObject('/Annots')
        if annots_k in page:
            ann_val = page.raw_get(annots_k)
            _fix_indirect(ann_val)
            try:
                ann_obj = page[annots_k].get_object()
            except Exception:
                ann_obj = None
            if ann_obj is None or isinstance(ann_obj, NullObject) or not isinstance(ann_obj, ArrayObject):
                page[annots_k] = ArrayObject()
            else:
                clean_annots = ArrayObject()
                for item in ann_obj:
                    _fix_indirect(item)
                    try:
                        item_obj = item.get_object() if hasattr(item, 'get_object') else item
                        if item_obj is not None and not isinstance(item_obj, NullObject):
                            clean_annots.append(item)
                    except Exception:
                        pass
                page[annots_k] = clean_annots
    except Exception:
        page[NameObject('/Annots')] = ArrayObject()


def _repair_page_resources(page, reader_pdf=None):
    """
    Deeper repair than _sanitize_page_resources, used by the watermark retry path.

    Drops ONLY the broken/dangling entries inside the page's resource
    sub-dictionaries (e.g. a /Font entry pointing at an unresolvable object)
    instead of wiping the whole /Resources, so the original fonts and images on
    the page survive when pypdf's merge_page chokes on a malformed entry.
    """
    from pypdf.generic import DictionaryObject, NullObject, NameObject, IndirectObject

    try:
        resources = page[NameObject('/Resources')].get_object()
    except Exception:
        resources = None
    if not isinstance(resources, DictionaryObject):
        page[NameObject('/Resources')] = DictionaryObject()
        return

    for sub_key in ('/ExtGState', '/ColorSpace', '/Pattern', '/Shading', '/XObject', '/Font', '/Properties'):
        nk = NameObject(sub_key)
        try:
            sub = resources.raw_get(nk).get_object()
        except Exception:
            continue
        if not isinstance(sub, DictionaryObject):
            continue

        clean = DictionaryObject()
        for entry_key, entry_val in sub.items():
            # Wire reader references first so valid entries resolve and are kept;
            # only genuinely unresolvable entries are dropped.
            if isinstance(entry_val, IndirectObject) and getattr(entry_val, 'pdf', None) is None and reader_pdf is not None:
                entry_val.pdf = reader_pdf
            try:
                resolved = entry_val.get_object()
            except Exception:
                resolved = None
            if resolved is None or isinstance(resolved, NullObject):
                continue
            clean[entry_key] = entry_val
        resources[nk] = clean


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
        metadata_policy: Optional[MetadataPolicy] = None,
        warnings: Optional[List[str]] = None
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
        deletion_page_indices = edits.get('deletions', [])
        new_order = edits.get('new_order', None)
        pages_to_extract = edits.get('extractions', None)

        active_modes = []
        if pages_to_extract is not None:
            active_modes.append("extractions")
        if new_order is not None:
            active_modes.append("new_order")
        if deletion_page_indices:
            active_modes.append("deletions")
        if len(active_modes) > 1:
            raise ValueError(
                "Aynı anda yalnızca bir sayfa seçim modu kullanılabilir "
                f"(extractions, new_order, deletions). Alınan: {', '.join(active_modes)}"
            )

        with open(clean_input, 'rb') as f:
            reader = PdfReader(f)
            raise_if_encrypted(reader, label="PDF")
            total_pages = len(reader.pages)
            validate_page_count(total_pages, MAX_PDF_PAGES)
            deletions = set(_validate_page_indices(
                deletion_page_indices, total_pages, "Deletion list"
            ))

            writer = PdfWriter()

            # Determine sequence of page indices
            if pages_to_extract is not None:
                filtered_sequence = _validate_page_indices(
                    pages_to_extract, total_pages, "Extraction list"
                )
            elif new_order is not None:
                filtered_sequence = _validate_page_indices(
                    new_order, total_pages, "Page order"
                )
            else:
                filtered_sequence = [p for p in range(total_pages) if p not in deletions]

            if len(filtered_sequence) == 0:
                if pages_to_extract is not None:
                    raise ValueError("Çıkarma için en az bir sayfa seçilmelidir.")
                if new_order is not None:
                    raise ValueError("Yeni sayfa sırası en az bir sayfa içermelidir.")
                raise ValueError("Bir PDF dosyasındaki tüm sayfalar silinemez. En az bir sayfa kalmalıdır.")

            # Reuse a single watermark PDF for pages of the same size instead of
            # re-rendering it (ReportLab + image decode) once per page.
            watermark_cache = {}

            # Process pages
            for out_idx, page_num in enumerate(filtered_sequence):
                page = writer.add_page(copy.copy(reader.pages[page_num]))

                # Normalize a malformed SOURCE /Rotate (e.g. 45, 360, or -90) to
                # the nearest valid 0/90/180/270 value even on pages that are NOT
                # selected for rotation, so no invalid value leaks into the output.
                # The raw stored value must be normalized whenever it is not a
                # canonical 0/90/180/270: page.rotate() adds the delta to the RAW
                # stored /Rotate, so an out-of-range source (>= 360 or negative)
                # would otherwise survive into the output as e.g. 450 or 630.
                raw_rotation = int(page.rotation or 0)
                current_rotation = raw_rotation % 360
                if current_rotation % 90 != 0 or current_rotation != raw_rotation:
                    snapped = ((current_rotation + 45) // 90) * 90 % 360
                    page[NameObject('/Rotate')] = NumberObject(snapped)
                    current_rotation = snapped

                # Rotation — keyed strictly by out_idx (position in the output sequence).
                # We do NOT fall back to page_num because when pages are deleted or
                # reordered, out_idx != page_num and the fallback causes rotations
                # to be applied to unintended pages (see Bug 1.1 fix).
                angle = rotations.get(out_idx, rotations.get(str(out_idx), 0))
                if angle:
                    angle = int(angle)
                    # current_rotation is already a valid multiple of 90 here.
                    snapped = ((current_rotation + 45) // 90) * 90 % 360
                    target_rotation = ((snapped + angle) % 360 + 360) % 360
                    # Snap the requested angle's landing point too: PDF /Rotate must be
                    # 0/90/180/270, so arbitrary input like 45 must not produce an
                    # invalid value in the output.
                    target_rotation = ((target_rotation + 45) // 90) * 90 % 360
                    if snapped != current_rotation:
                        # Normalize the stored value first: page.rotate() adds the
                        # delta to the RAW stored /Rotate, so without this a malformed
                        # source (e.g. 45) would survive into the output as e.g. 135.
                        page[NameObject('/Rotate')] = NumberObject(snapped)
                    # Signed delta (not mod-360): page.rotate() adds it to the stored
                    # value, so a mod-360 delta like 270 would produce /Rotate 360.
                    delta = target_rotation - snapped
                    if delta:
                        page.rotate(delta)

                # Apply watermark if requested
                if watermark_config:
                    from src.core.pdf_watermark import create_watermark_pdf

                    _sanitize_page_resources(page, reader_pdf=reader)

                    # Read dimensions robustly: a broken/dangling /MediaBox
                    # would otherwise raise a raw pypdf AttributeError here and
                    # abort the entire watermark. If pypdf cannot read the box,
                    # fall back to the page's real size from the renderer
                    # (pdfium) so the watermark is centered on the actual page
                    # rather than being skipped or guessed at a wrong size.
                    geom = _page_geometry(
                        page,
                        reader=reader,
                        input_path=clean_input,
                        page_index=page_num,
                    )
                    if geom is None:
                        msg = (
                            f"Filigran {out_idx + 1}. sayfa için atlandı: sayfa "
                            f"boyutları belirlenemedi."
                        )
                        logger.warning(msg)
                        if warnings is not None:
                            warnings.append(msg)
                        continue
                    pw, ph, ll_x, ll_y = geom

                    wm_bytes = watermark_cache.get((round(pw, 2), round(ph, 2)))
                    if wm_bytes is None:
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
                        watermark_cache[(round(pw, 2), round(ph, 2))] = wm_bytes
                    wm_reader = PdfReader(io.BytesIO(wm_bytes))
                    wm_page = wm_reader.pages[0]
                    # Counter-rotate by the page's own /Rotate so the watermark stays
                    # upright on pages whose orientation is expressed via /Rotate
                    # (e.g. scanner/PowerPoint landscape pages). Otherwise the text
                    # and tile grid appear rotated by /Rotate when displayed.
                    page_rotation = int(page.rotation or 0) % 360
                    if page_rotation:
                        wm_page.add_transformation(
                            _rotation_about_center(page_rotation, pw / 2.0, ph / 2.0)
                        )
                    if ll_x != 0 or ll_y != 0:
                        wm_page.add_transformation(Transformation().translate(ll_x, ll_y))
                    try:
                        page.merge_page(wm_page)
                    except Exception as e:
                        logger.warning(
                            "Filigran birleştirilirken sayfa kaynaklarında hata oluştu (%s); "
                            "bozuk kaynak girdileri temizlenip tekrar deneniyor", e
                        )
                        # Repair the page's resources instead of wiping them: only the
                        # broken/dangling entries are dropped so the original content
                        # (fonts, images) is preserved. If the retry also fails, abort
                        # rather than silently emitting a page whose /Resources were
                        # emptied (blank/garbled page that "succeeds").
                        _repair_page_resources(page, reader_pdf=reader)
                        try:
                            page.merge_page(wm_page)
                        except Exception as e2:
                            raise RuntimeError(
                                "Filigran sayfaya birleştirilemedi: sayfa kaynakları "
                                "onarılamayacak kadar bozuk."
                            ) from e2

            # Apply the metadata policy before writing. Without this, every
            # transform operation (rotate/reorder/delete/extract/watermark)
            # silently discarded the source document info (Title/Author/...):
            # the writer only carried pypdf's default /Producer.
            metadata_policy.apply(reader, writer)

            # keeps a .pdf extension (compress_pdf/compress_pdf_rasterize
            # re-validate the input extension). The user-chosen output path is
            # only touched on success: if the transform fails, a pre-existing
            # file at clean_output is never overwritten or destroyed.
            staged_output = f"{clean_output}.{uuid.uuid4().hex[:8]}.part.pdf"
            try:
                with open(staged_output, 'wb') as out_file:
                    writer.write(out_file)
            except Exception:
                try:
                    if os.path.exists(staged_output):
                        os.remove(staged_output)
                except OSError:
                    pass
                raise

        # Post-transformation compression if configured
        if compression_config:
            from src.core.pdf_compressor import compress_pdf, compress_pdf_rasterize
            is_rasterize = compression_config.get('rasterize', False)
            quality = compression_config.get('quality', 65)
            grayscale = compression_config.get('grayscale', False)

            temp_output = f"{clean_output}.{uuid.uuid4().hex[:8]}.tmp"
            try:
                if is_rasterize:
                    dpi = compression_config.get('dpi', 150)
                    ok = compress_pdf_rasterize(staged_output, temp_output, dpi=dpi, quality=quality, grayscale=grayscale)
                else:
                    ok = compress_pdf(staged_output, temp_output, quality=quality, grayscale=grayscale)

                # Defensive: a compression step must either raise or produce an
                # output file. Treat a missing output as a failure instead of
                # silently returning success with no file at clean_output.
                if not ok or not os.path.exists(temp_output):
                    raise RuntimeError("Sıkıştırma adımı çıktı dosyası üretemedi.")

                os.replace(temp_output, clean_output)
                # The staged transform is consumed by compression; drop it so
                # a successful operation leaves no stray temp sibling.
                try:
                    if os.path.exists(staged_output):
                        os.remove(staged_output)
                except OSError:
                    pass
            except Exception as e:
                # The transformation itself succeeded, but the requested
                # compression step failed. Report this instead of silently
                # returning True. The staged transform and the partial
                # compression output are removed so no artifact is left at
                # (or around) the user's chosen output path; a pre-existing
                # file at clean_output is left untouched.
                for stale_path in (staged_output, temp_output):
                    try:
                        if os.path.exists(stale_path):
                            os.remove(stale_path)
                    except OSError:
                        pass
                raise RuntimeError(
                    f"PDF dönüşümü tamamlandı ancak sıkıştırma adımı başarısız oldu: {e}"
                ) from e
        else:
            try:
                os.replace(staged_output, clean_output)
            except Exception:
                try:
                    if os.path.exists(staged_output):
                        os.remove(staged_output)
                except OSError:
                    pass
                raise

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
        import contextlib
        with contextlib.ExitStack() as stack:
            for path in clean_inputs:
                f = stack.enter_context(open(path, 'rb'))
                r = PdfReader(f)
                raise_if_encrypted(r, label="PDF")
                readers.append(r)
                total_pages += len(r.pages)

            validate_page_count(total_pages, MAX_PDF_PAGES, label="Merged PDF")

            writer = PdfWriter()
            for r in readers:
                for page in r.pages:
                    writer.add_page(page)

            # Apply metadata policy using the first reader as source
            first_reader = readers[0] if readers else None
            metadata_policy.apply(first_reader, writer)

            # Stage the merge output to a unique temporary sibling and only
            # move it to the user-chosen path on success, so a failed merge
            # never truncates/overwrites a pre-existing file at clean_output.
            staged_output = f"{clean_output}.{uuid.uuid4().hex[:8]}.part.pdf"
            try:
                with open(staged_output, 'wb') as out_file:
                    writer.write(out_file)
                os.replace(staged_output, clean_output)
            except Exception:
                try:
                    if os.path.exists(staged_output):
                        os.remove(staged_output)
                except OSError:
                    pass
                raise

        return True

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
        # normalize_path("") collapses to "." (the CWD), so a blank/whitespace
        # output_dir must be rejected rather than silently writing split parts
        # into the current working directory.
        if not clean_dir or os.path.normpath(clean_dir) == os.curdir:
            raise ValueError(
                "Çıktı dizini boş. Bölünen dosyaların kaydedileceği bir klasör seçin."
            )
        os.makedirs(clean_dir, exist_ok=True)
        base_name = os.path.splitext(os.path.basename(clean_input))[0]

        if metadata_policy is None:
            metadata_policy = MetadataPolicy(MetadataPolicy.PRESERVE)

        output_files = []
        staged_parts = []
        placed_outputs = []

        try:
            with open(clean_input, 'rb') as f:
                reader = PdfReader(f)
                raise_if_encrypted(reader, label="PDF")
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

                    staged_parts.append((_stage_split_part(writer, out_path), out_path))
                    output_files.append(out_path)

                elif mode == "all":
                    for i in range(total_pages):
                        writer = PdfWriter()
                        writer.add_page(reader.pages[i])
                        metadata_policy.apply(reader, writer)

                        out_path = os.path.join(clean_dir, f"{base_name}_page_{i+1}.pdf")
                        if os.path.normpath(os.path.abspath(out_path)).lower() == os.path.normpath(os.path.abspath(clean_input)).lower():
                            raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz.")

                        staged_parts.append((_stage_split_part(writer, out_path), out_path))
                        output_files.append(out_path)

                elif mode == "chunk":
                    try:
                        chunk_size = int(str(range_expression or "").strip())
                    except (ValueError, TypeError, AttributeError):
                        raise ValueError(
                            f"Geçersiz chunk boyutu: '{range_expression}'. "
                            "Lütfen pozitif bir tam sayı girin (örn. 5)."
                        )
                    if chunk_size < 1:
                        raise ValueError(
                            f"Chunk boyutu en az 1 olmalıdır (girilen: {chunk_size})."
                        )

                    part_num = 1
                    for start_idx in range(0, total_pages, chunk_size):
                        end_idx = min(start_idx + chunk_size, total_pages)
                        writer = PdfWriter()
                        for p in range(start_idx, end_idx):
                            writer.add_page(reader.pages[p])

                        metadata_policy.apply(reader, writer)
                        out_path = os.path.join(clean_dir, f"{base_name}_part_{part_num}_page_{start_idx+1}-{end_idx}.pdf")
                        if os.path.normpath(os.path.abspath(out_path)).lower() == os.path.normpath(os.path.abspath(clean_input)).lower():
                            raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz.")

                        staged_parts.append((_stage_split_part(writer, out_path), out_path))
                        output_files.append(out_path)
                        part_num += 1

                elif mode == "multi_range":
                    range_groups = [r.strip() for r in str(range_expression or "").split(';') if r.strip()]
                    if not range_groups:
                        raise ValueError("Geçersiz veya boş çoklu aralık girdiniz. Örn: '1-3; 5-8; 10-12'")

                    page_groups = []
                    for grp_idx, grp_str in enumerate(range_groups, start=1):
                        pages = parse_page_ranges(grp_str, total_pages)
                        if not pages:
                            raise ValueError(f"Invalid page range in group {grp_idx}: {grp_str}.")
                        page_groups.append((grp_idx, pages))

                    for grp_idx, pages in page_groups:
                        writer = PdfWriter()
                        for p in pages:
                            writer.add_page(reader.pages[p])

                        metadata_policy.apply(reader, writer)
                        out_path = os.path.join(clean_dir, f"{base_name}_group_{grp_idx}.pdf")
                        if os.path.normpath(os.path.abspath(out_path)).lower() == os.path.normpath(os.path.abspath(clean_input)).lower():
                            raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz.")

                        staged_parts.append((_stage_split_part(writer, out_path), out_path))
                        output_files.append(out_path)

                elif mode == "equal_parts":
                    try:
                        num_parts = int(str(range_expression or "").strip())
                    except (ValueError, TypeError, AttributeError):
                        raise ValueError(
                            f"Geçersiz parça sayısı: '{range_expression}'. "
                            "Lütfen pozitif bir tam sayı girin (örn. 4)."
                        )
                    if num_parts < 1:
                        raise ValueError(
                            f"Parça sayısı en az 1 olmalıdır (girilen: {num_parts})."
                        )
                    if num_parts > total_pages:
                        raise ValueError(
                            f"Parça sayısı ({num_parts}), toplam sayfa sayısından ({total_pages}) "
                            "fazla olamaz."
                        )

                    base_size, extra_parts = divmod(total_pages, num_parts)
                    start_idx = 0
                    for part_num in range(1, num_parts + 1):
                        end_idx = start_idx + base_size + (1 if part_num <= extra_parts else 0)
                        writer = PdfWriter()
                        for p in range(start_idx, end_idx):
                            writer.add_page(reader.pages[p])

                        metadata_policy.apply(reader, writer)
                        out_path = os.path.join(clean_dir, f"{base_name}_part_{part_num}.pdf")
                        if os.path.normpath(os.path.abspath(out_path)).lower() == os.path.normpath(os.path.abspath(clean_input)).lower():
                            raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz.")

                        staged_parts.append((_stage_split_part(writer, out_path), out_path))
                        output_files.append(out_path)
                        start_idx = end_idx

                else:
                    raise ValueError(
                        f"Bilinmeyen bölme modu: '{mode}'. Geçerli modlar: "
                        "'range', 'all', 'chunk', 'multi_range', 'equal_parts'."
                    )

            for temp_path, final_path in staged_parts:
                os.replace(temp_path, final_path)
                placed_outputs.append(final_path)

        except Exception:
            for temp_path, _ in staged_parts:
                try:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                except OSError:
                    pass
            # Remove parts already committed to their final names so a failure
            # partway through the commit loop cannot leave a half-finished set
            # of split files behind: the split is all-or-nothing.
            for final_path in placed_outputs:
                try:
                    if os.path.exists(final_path):
                        os.remove(final_path)
                except OSError:
                    pass
            raise

        return output_files
