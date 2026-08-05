"""
PDF Compressor Module
Handles PDF compression using pypdf.
"""

from pypdf import PdfReader, PdfWriter
from PIL import Image as PILImage
import os
import io
import re
import uuid
import logging
from src.core.safety import (
    validate_pdf_input,
    validate_page_count,
    raise_if_encrypted,
    MAX_PDF_PAGES,
    MAX_IMAGE_PIXELS,
)

logger = logging.getLogger(__name__)


def _image_encoded_size(img):
    """
    Return the size of the image as it is stored in the PDF (the encoded
    stream byte length), or 0 when it cannot be determined.

    Comparing against the encoded size (instead of the decoded pixel data)
    makes the "skip if the replacement would be larger" guard meaningful.
    """
    try:
        obj = getattr(img, 'indirect_reference', None)
        if obj is None:
            return 0
        if hasattr(obj, 'get_object'):
            obj = obj.get_object()
        # pypdf stores the raw (still-encoded) stream bytes on the object;
        # its length is the /Length the PDF records for the stream.
        raw = getattr(obj, '_data', None)
        if raw is not None:
            return int(len(raw))
        length = obj.get('/Length') if hasattr(obj, 'get') else None
        while hasattr(length, 'get_object'):
            length = length.get_object()
        return int(length or 0)
    except Exception:
        return 0


def _iter_page_images(page):
    """
    Yield the decoded images of a page without letting one broken image abort
    the whole document.

    ``page.images`` decodes lazily, so a corrupt image can raise during
    iteration (inside ``next``) rather than inside the loop body, where the
    per-image try/except would catch it. Here a decode failure is logged and
    skipped instead. pypdf's image generator advances before decoding, so a
    failure either moves on to the next image or exhausts the generator — this
    never retries the same image, so it cannot loop forever.
    """
    if not hasattr(page, 'images'):
        return
    iterator = iter(page.images)
    while True:
        try:
            item = next(iterator)
        except StopIteration:
            return
        except Exception as e:
            logger.warning(f"Skipping a broken image: {e}")
            continue
        yield item


def compress_pdf(input_path, output_path, quality=65, max_resolution=1500, grayscale=False, strip_metadata=False):
    """
    Compress PDF by reducing image qualities, resizing large images, and optionally converting to grayscale.
    
    Args:
        input_path (str): Path to input PDF
        output_path (str): Path to output PDF
        quality (int): Image compression quality (1-100)
        max_resolution (int): Maximum width or height of images. Images exceeding this will be downsampled.
        grayscale (bool): If True, converts images to grayscale to significantly reduce file size.
        strip_metadata (bool): If True, removes sensitive metadata and sets minimal info.
        
    Returns:
        bool: True if successful
    """
    # --- Input validation ---
    input_path = validate_pdf_input(input_path)
    # validate_pdf_input returns a normalized but possibly RELATIVE path;
    # normalize to an absolute path so the input==output guard below cannot be
    # bypassed by passing a relative input and an absolute output to the same file.
    input_path = os.path.normpath(os.path.abspath(input_path))
    output_path = os.path.normpath(os.path.abspath(output_path))
    if input_path.lower() == output_path.lower():
        raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz. Lütfen farklı bir isim veya konum seçin.")
    try:
        quality = max(1, min(100, int(quality if quality is not None else 65)))
    except (ValueError, TypeError):
        quality = 65

    try:
        max_resolution = max(72, int(max_resolution if max_resolution is not None else 1500))
    except (ValueError, TypeError):
        max_resolution = 1500

    try:
        with open(input_path, 'rb') as f:
            reader = PdfReader(f)
            raise_if_encrypted(reader, label="PDF")
            validate_page_count(len(reader.pages), MAX_PDF_PAGES)
            writer = PdfWriter()
            
            for page in reader.pages:
                writer.add_page(page)
                
            processed_images = set()
            
            for page in writer.pages:
                # 1. Compress and process Image Objects using Pillow
                if hasattr(page, 'images'):
                    for img in _iter_page_images(page):
                        try:
                            # Skip if already processed (duplicate detection)
                            img_id = None
                            if hasattr(img, 'indirect_reference') and img.indirect_reference:
                                img_id = getattr(img.indirect_reference, 'idnum', None)
                            
                            if img_id is not None:
                                if img_id in processed_images:
                                    continue
                                processed_images.add(img_id)

                            # Decompression-bomb guard: inspect the image's declared
                            # dimensions BEFORE decoding its pixel data, so oversized
                            # images are skipped instead of decoded at full size.
                            try:
                                _img_ref = img.indirect_reference
                                _img_obj = _img_ref.get_object() if _img_ref is not None else None
                                img_w = int(_img_obj.get('/Width') or 0) if _img_obj is not None else 0
                                img_h = int(_img_obj.get('/Height') or 0) if _img_obj is not None else 0
                            except Exception:
                                img_w = img_h = 0
                            if img_w > 0 and img_h > 0 and img_w * img_h > MAX_IMAGE_PIXELS:
                                logger.info(
                                    f"Skipping oversized image ({img_w}x{img_h} px, "
                                    f"limit {MAX_IMAGE_PIXELS} px)"
                                )
                                continue

                            new_img = img.image
                            original_size = _image_encoded_size(img)

                            if grayscale:
                                if new_img.mode in ('RGBA', 'P', 'LA'):
                                    rgba_img = new_img.convert('RGBA')
                                    background = PILImage.new('RGB', rgba_img.size, (255, 255, 255))
                                    background.paste(rgba_img, mask=rgba_img.split()[-1])
                                    new_img = background
                                new_img = new_img.convert('L')
                            else:
                                # Ensure image is in a compressed-friendly format (RGB or L)
                                if new_img.mode in ('RGBA', 'P', 'LA'):
                                    rgba_img = new_img.convert('RGBA')
                                    background = PILImage.new('RGB', rgba_img.size, (255, 255, 255))
                                    background.paste(rgba_img, mask=rgba_img.split()[-1])
                                    new_img = background
                                elif new_img.mode not in ('RGB', 'L'):
                                    new_img = new_img.convert('RGB')
                            
                            # Resize (downsample) if image is larger than max_resolution
                            orig_w, orig_h = new_img.size
                            if orig_w <= 0 or orig_h <= 0:
                                continue
                            if orig_w > max_resolution or orig_h > max_resolution:
                                ratio = min(max_resolution / orig_w, max_resolution / orig_h)
                                new_w = int(orig_w * ratio)
                                new_h = int(orig_h * ratio)
                                # Use high-quality LANCZOS filter for downsampling
                                new_img = new_img.resize((new_w, new_h), PILImage.Resampling.LANCZOS)
                            
                            # Check size before replacing to guarantee we don't increase size
                            if original_size > 0:
                                buf = io.BytesIO()
                                if new_img.mode in ("CMYK", "RGB", "L"):
                                    new_img.save(buf, format="JPEG", quality=quality)
                                else:
                                    new_img.save(buf, format="PNG")
                                
                                compressed_size = len(buf.getvalue())
                                if compressed_size >= original_size:
                                    # Skip replacing if compressed image is larger
                                    logger.info(f"Skipping image compression: compressed size ({compressed_size} B) is larger/equal to original ({original_size} B)")
                                    continue
                            else:
                                # Encoded size is unknown, so the replacement could
                                # silently increase the file; leave the image untouched.
                                logger.info("Skipping image compression: original encoded size is unknown")
                                continue
                            
                            # Replace image in PDF with lower quality JPEG encoding
                            img.replace(new_img, quality=quality)
                        except Exception as e:
                            logger.warning(f"Skipping an image compression due to error: {e}")
    
                # 2. Compress Content Streams
                try:
                    page.compress_content_streams()
                except Exception as e:
                    logger.warning(f"Content stream compression skipped: {e}")
            
            # Preserve or strip metadata
            if strip_metadata:
                from datetime import datetime
                now = datetime.now().strftime('D:%Y%m%d%H%M%S')
                writer.add_metadata({
                    '/Producer': 'PDFToolKit',
                    '/CreationDate': now,
                    '/ModDate': now
                })
            elif reader.metadata:
                writer.add_metadata(reader.metadata)
                
            # Write to output atomically: stage to a temp sibling and replace
            # on success so a failed write never truncates a pre-existing file
            # at the user-chosen output path.
            staged_output = f"{output_path}.{uuid.uuid4().hex[:8]}.part.pdf"
            try:
                with open(staged_output, 'wb') as output_file:
                    writer.write(output_file)
                os.replace(staged_output, output_path)
            except Exception:
                try:
                    if os.path.exists(staged_output):
                        os.remove(staged_output)
                except OSError:
                    pass
                raise

        return True
        
    except Exception as e:
        logger.error(f"Compression error: {e}", exc_info=True)
        raise Exception(f"Sıkıştırma hatası: {str(e)}") from e


def compress_pdf_rasterize(input_path, output_path, dpi=150, quality=60, grayscale=False, strip_metadata=False):
    """
    Compress PDF by rendering pages as images (rasterizing/flattening)
    and compiling them back into a PDF using Pillow.
    
    Args:
        input_path (str): Path to input PDF
        output_path (str): Path to output PDF
        dpi (int): Rendering resolution (default 150)
        quality (int): JPEG quality (1-100)
        grayscale (bool): If True, converts pages to black & white
        strip_metadata (bool): If True, removes sensitive metadata and sets minimal info.
        
    Returns:
        bool: True if successful
    """
    input_path = validate_pdf_input(input_path)
    input_path = os.path.normpath(os.path.abspath(input_path))
    output_path = os.path.normpath(os.path.abspath(output_path))
    if input_path.lower() == output_path.lower():
        raise ValueError("Çıktı dosyası ile kaynak dosya aynı olamaz. Lütfen farklı bir isim veya konum seçin.")
    try:
        dpi = max(50, min(300, int(dpi if dpi is not None else 150)))
    except (ValueError, TypeError):
        dpi = 150

    try:
        quality = max(1, min(100, int(quality if quality is not None else 60)))
    except (ValueError, TypeError):
        quality = 60
    
    try:
        import pypdfium2 as pdfium

        try:
            doc = pdfium.PdfDocument(input_path)
        except Exception as e:
            # Strip quoted segments: the message may embed the file path, and a
            # path/filename containing a password-looking token (e.g. a corrupt
            # "my_password_doc.pdf") must not be diagnosed as encrypted.
            low = re.sub(r"'[^']*'", "", str(e)).lower()
            if "password" in low or "encrypted" in low or "decrypt" in low or "pdf_crypt" in low:
                raise ValueError("Şifreli (parola korumalı) PDF dosyaları desteklenmiyor. Lütfen şifresi olmayan bir PDF dosyası kullanın.")
            raise
        writer = PdfWriter()
        try:
            validate_page_count(len(doc), MAX_PDF_PAGES, label="PDF (Rasterize)")
            for i in range(len(doc)):
                page = doc.get_page(i)
                try:
                    # scale = DPI / 72 (PDF points are 1/72 of an inch)
                    scale = dpi / 72.0
                    # Cap rendered pixels BEFORE rendering (mirrors the thumbnail
                    # renderer in app_api.render_pdf_thumbnails): a huge /MediaBox
                    # at a high DPI would otherwise allocate a massive bitmap.
                    page_w, page_h = page.get_size()
                    max_pixels = 80_000_000
                    total_pixels = float(page_w * page_h) * (scale * scale)
                    if total_pixels > max_pixels:
                        scale = scale * (max_pixels / total_pixels) ** 0.5
                    bitmap = page.render(scale=scale)
                    pil_img = bitmap.to_pil()
                    
                    if grayscale:
                        pil_img = pil_img.convert('L')
                    else:
                        pil_img = pil_img.convert('RGB')
                        
                    w_px, h_px = pil_img.size
                    if w_px <= 0 or h_px <= 0:
                        continue
                        
                    # Prevent DecompressionBomb / memory exhaustion on giant pages
                    total_pixels = w_px * h_px
                    max_pixels = 80_000_000
                    if total_pixels > max_pixels:
                        ratio = (max_pixels / total_pixels) ** 0.5
                        new_w = max(1, int(w_px * ratio))
                        new_h = max(1, int(h_px * ratio))
                        pil_img = pil_img.resize((new_w, new_h), PILImage.Resampling.LANCZOS)

                    # Save single page to in-memory PDF stream
                    page_pdf_buf = io.BytesIO()
                    pil_img.save(
                        page_pdf_buf,
                        format="PDF",
                        resolution=float(dpi),
                        quality=quality
                    )
                    page_pdf_buf.seek(0)

                    # Append page to the main writer
                    page_reader = PdfReader(page_pdf_buf)
                    writer.add_page(page_reader.pages[0])
                finally:
                    page.close()
        finally:
            doc.close()
        
        if len(writer.pages) > 0:
            staged_output = f"{output_path}.{uuid.uuid4().hex[:8]}.part.pdf"
            try:
                with open(staged_output, 'wb') as output_file:
                    writer.write(output_file)
                os.replace(staged_output, output_path)
            except Exception:
                try:
                    if os.path.exists(staged_output):
                        os.remove(staged_output)
                except OSError:
                    pass
                raise
            
            # Post-process metadata for consistency
            try:
                import tempfile
                import shutil
                from datetime import datetime
                
                metadata_to_write = None
                if not strip_metadata:
                    with open(input_path, 'rb') as f_orig:
                        r_orig = PdfReader(f_orig)
                        if r_orig.metadata:
                            metadata_to_write = dict(r_orig.metadata)
                
                if metadata_to_write is None:
                    now = datetime.now().strftime('D:%Y%m%d%H%M%S')
                    metadata_to_write = {
                        '/Producer': 'PDFToolKit',
                        '/CreationDate': now,
                        '/ModDate': now
                    }
                
                with tempfile.TemporaryDirectory() as temp_dir:
                    temp_file = os.path.join(temp_dir, "temp.pdf")
                    with open(output_path, 'rb') as f_out:
                        r_out = PdfReader(f_out)
                        w_out = PdfWriter()
                        for p in r_out.pages:
                            w_out.add_page(p)
                        w_out.add_metadata(metadata_to_write)
                        with open(temp_file, 'wb') as f_temp:
                            w_out.write(f_temp)
                    # File handle f_out is now closed before move on Windows
                    shutil.move(temp_file, output_path)
            except Exception as ex:
                logger.warning(f"Metadata post-processing skipped in rasterize: {ex}")
                
            return True
        # Zero rasterized pages means the whole input failed to render. That is
        # an error, not an empty success: raise so callers never observe a
        # "successful" rasterize that produced no output file.
        raise ValueError(
            "Görselleştirilerek sıkıştırma çıktı üretemedi: hiçbir sayfa işlenemedi."
        )
    except Exception as e:
        logger.error(f"Rasterization compression error: {e}", exc_info=True)
        raise Exception(f"Görselleştirerek sıkıştırma hatası: {str(e)}") from e



def get_file_size(path):
    """Get file size in readable format."""
    if not os.path.exists(path):
        return "0 B"
    
    size = os.path.getsize(path)
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} TB"
