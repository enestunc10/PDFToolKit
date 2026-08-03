/**
 * PyWebView Bridge API JS Wrapper (Bulletproof Safe Version)
 */

const API = {
  async isReady() {
    if (window.pywebview && window.pywebview.api) {
      return true;
    }
    return new Promise((resolve) => {
      const check = () => {
        if (window.pywebview && window.pywebview.api) {
          resolve(true);
          return true;
        }
        return false;
      };

      if (check()) return;

      const onReady = () => {
        if (check()) resolve(true);
      };
      window.addEventListener('pywebviewready', onReady);

      let counter = 0;
      const interval = setInterval(() => {
        counter++;
        if (check()) {
          clearInterval(interval);
          window.removeEventListener('pywebviewready', onReady);
        } else if (counter > 50) {
          clearInterval(interval);
          window.removeEventListener('pywebviewready', onReady);
          resolve(false);
        }
      }, 100);
    });
  },

  async selectFiles(fileTypes = "pdf") {
    await this.isReady();
    try {
      if (window.pywebview?.api?.select_files) {
        const result = await window.pywebview.api.select_files(fileTypes);
        return Array.isArray(result) ? result : [];
      }
    } catch (e) {
      console.error("selectFiles error:", e);
    }
    return [];
  },

  async selectSaveFile(defaultName = "output.pdf", fileTypes = "pdf") {
    await this.isReady();
    try {
      if (window.pywebview?.api?.select_save_file) {
        return await window.pywebview.api.select_save_file(defaultName, fileTypes);
      }
    } catch (e) {
      console.error("selectSaveFile error:", e);
    }
    return null;
  },

  async selectFolder() {
    await this.isReady();
    try {
      if (window.pywebview?.api?.select_folder) {
        return await window.pywebview.api.select_folder();
      }
    } catch (e) {
      console.error("selectFolder error:", e);
    }
    return null;
  },

  async saveDroppedFile(filename, dataUrl) {
    await this.isReady();
    try {
      if (window.pywebview?.api?.save_dropped_file) {
        return await window.pywebview.api.save_dropped_file(filename, dataUrl);
      }
    } catch (e) {
      console.error("saveDroppedFile error:", e);
    }
    return { success: false, error: "PyWebView API not available" };
  },

  async saveTextFile(filePath, content) {
    await this.isReady();
    try {
      if (window.pywebview?.api?.save_text_file) {
        return await window.pywebview.api.save_text_file(filePath, content);
      }
    } catch (e) {
      console.error("saveTextFile error:", e);
    }
    return { success: false, error: "PyWebView API not available" };
  },

  async getPdfInfo(filePath) {
    await this.isReady();
    try {
      if (window.pywebview?.api?.get_pdf_info) {
        return await window.pywebview.api.get_pdf_info(filePath);
      }
    } catch (e) {
      console.error("getPdfInfo error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async renderPdfThumbnails(filePath, maxPages = 500, scale = 0.5) {
    await this.isReady();
    try {
      if (window.pywebview?.api?.render_pdf_thumbnails) {
        return await window.pywebview.api.render_pdf_thumbnails(filePath, maxPages, scale);
      }
    } catch (e) {
      console.error("renderPdfThumbnails error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async mergePdfs(filePaths, outputPath) {
    await this.isReady();
    try {
      if (window.pywebview?.api?.merge_pdfs) {
        return await window.pywebview.api.merge_pdfs(filePaths, outputPath);
      }
    } catch (e) {
      console.error("mergePdfs error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async splitPdf(filePath, outputDir, mode = "range", rangeStr = "") {
    await this.isReady();
    try {
      if (window.pywebview?.api?.split_pdf) {
        return await window.pywebview.api.split_pdf(filePath, outputDir, mode, rangeStr);
      }
    } catch (e) {
      console.error("splitPdf error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async reorderPdfPages(filePath, pageOrders, pageRotations = {}, outputPath = "") {
    await this.isReady();
    try {
      if (window.pywebview?.api?.reorder_pdf_pages) {
        return await window.pywebview.api.reorder_pdf_pages(filePath, pageOrders, pageRotations, outputPath);
      }
    } catch (e) {
      console.error("reorderPdfPages error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async extractPdfPages(filePath, pageNumbers, outputPath) {
    await this.isReady();
    try {
      if (window.pywebview?.api?.extract_pdf_pages) {
        return await window.pywebview.api.extract_pdf_pages(filePath, pageNumbers, outputPath);
      }
    } catch (e) {
      console.error("extractPdfPages error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async deletePdfPages(filePath, pageNumbers, outputPath) {
    await this.isReady();
    try {
      if (window.pywebview?.api?.delete_pdf_pages) {
        return await window.pywebview.api.delete_pdf_pages(filePath, pageNumbers, outputPath);
      }
    } catch (e) {
      console.error("deletePdfPages error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async compressPdf(filePath, outputPath, qualityLevel = "medium") {
    await this.isReady();
    try {
      if (window.pywebview?.api?.compress_pdf) {
        return await window.pywebview.api.compress_pdf(filePath, outputPath, qualityLevel);
      }
    } catch (e) {
      console.error("compressPdf error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async addTextWatermark(filePath, outputPath, text, fontSize = 48, opacity = 0.3, angle = 45, color = "#888888", mode = "center") {
    await this.isReady();
    try {
      if (window.pywebview?.api?.add_text_watermark) {
        return await window.pywebview.api.add_text_watermark(filePath, outputPath, text, fontSize, opacity, angle, color, mode);
      }
    } catch (e) {
      console.error("addTextWatermark error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async addImageWatermark(filePath, outputPath, imagePath, opacity = 0.3, angle = 0) {
    await this.isReady();
    try {
      if (window.pywebview?.api?.add_image_watermark) {
        return await window.pywebview.api.add_image_watermark(filePath, outputPath, imagePath, opacity, angle);
      }
    } catch (e) {
      console.error("addImageWatermark error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async extractTables(filePath, outputPath, pagesStr = "all") {
    await this.isReady();
    try {
      if (window.pywebview?.api?.extract_tables) {
        return await window.pywebview.api.extract_tables(filePath, outputPath, pagesStr);
      }
    } catch (e) {
      console.error("extractTables error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async summarizePdf(filePath, sentenceCount = 5, language = "turkish") {
    await this.isReady();
    try {
      if (window.pywebview?.api?.summarize_pdf) {
        return await window.pywebview.api.summarize_pdf(filePath, sentenceCount, language);
      }
    } catch (e) {
      console.error("summarizePdf error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async imagesToPdf(imagePaths, outputPath, pageSize = 'A4') {
    const ready = await this.isReady();
    if (!ready) return { success: false, error: "API not ready" };
    try {
      if (window.pywebview?.api?.images_to_pdf) {
        const sizeArg = typeof pageSize === 'boolean' ? (pageSize ? 'A4' : 'Fit to Image') : pageSize;
        return await window.pywebview.api.images_to_pdf(imagePaths, outputPath, sizeArg);
      }
    } catch (e) {
      console.error("imagesToPdf error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async getMetadata(filePath) {
    await this.isReady();
    try {
      if (window.pywebview?.api?.get_metadata) {
        return await window.pywebview.api.get_metadata(filePath);
      }
    } catch (e) {
      console.error("getMetadata error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async updateMetadata(filePath, metadata, outputPath) {
    await this.isReady();
    try {
      if (window.pywebview?.api?.update_metadata) {
        return await window.pywebview.api.update_metadata(filePath, metadata, outputPath);
      }
    } catch (e) {
      console.error("updateMetadata error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async clearMetadata(filePath, outputPath) {
    await this.isReady();
    try {
      if (window.pywebview?.api?.clear_metadata) {
        return await window.pywebview.api.clear_metadata(filePath, outputPath);
      }
    } catch (e) {
      console.error("clearMetadata error:", e);
    }
    return { success: false, error: "API not ready" };
  },

  async getTranslations(lang = "tr") {
    await this.isReady();
    try {
      if (window.pywebview?.api?.get_translations) {
        return await window.pywebview.api.get_translations(lang);
      }
    } catch (e) {
      console.error("getTranslations error:", e);
    }
    return {};
  }
};
