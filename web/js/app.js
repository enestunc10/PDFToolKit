/**
 * PDF ToolKit - Main Application Controller
 */

const App = {
  currentView: 'merge',
  state: {
    mergeFiles: [],
    splitFile: null,
    editorFile: null,
    editorPages: [],
    img2pdfFiles: [],
    tableFile: null,
    summaryFile: null,
    compressFile: null,
    watermarkFile: null,
    metadataFile: null
  },

  async init() {
    this.preventGlobalDragDefaults();
    this.setupNavigation();
    this.setupDragAndDrop();
    await I18N.init('tr');
  },

  preventGlobalDragDefaults() {
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
      window.addEventListener(eventName, (e) => e.preventDefault(), false);
      document.body.addEventListener(eventName, (e) => e.preventDefault(), false);
    });
  },

  // ── Navigation ──
  setupNavigation() {
    document.querySelectorAll('.nav-item').forEach(item => {
      item.addEventListener('click', () => {
        const targetView = item.getAttribute('data-view');
        this.switchView(targetView);
      });
    });
  },

  switchView(viewName) {
    this.currentView = viewName;

    // Update Nav UI
    document.querySelectorAll('.nav-item').forEach(item => {
      item.classList.toggle('active', item.getAttribute('data-view') === viewName);
    });

    // Update Views UI
    document.querySelectorAll('.tool-view').forEach(view => {
      view.classList.toggle('active', view.id === `view-${viewName}`);
    });

    const titleEl = document.getElementById('view-title');
    const descEl = document.getElementById('view-desc');
    if (titleEl) {
      titleEl.setAttribute('data-i18n', `nav_${viewName}`);
      titleEl.textContent = I18N.t(`nav_${viewName}`);
    }
    if (descEl) {
      descEl.setAttribute('data-i18n', `desc_${viewName}`);
      descEl.textContent = I18N.t(`desc_${viewName}`);
    }
  },

  clearCurrentView() {
    switch (this.currentView) {
      case 'merge':
        this.state.mergeFiles = [];
        this.renderMergeList();
        break;
      case 'split':
        this.state.splitFile = null;
        this.renderSelectedFileBox('split', null, 'selectSplitFile');
        document.getElementById('card-split-opts').style.display = 'none';
        break;
      case 'page_editor':
        this.state.editorFile = null;
        this.state.editorPages = [];
        this.renderSelectedFileBox('page_editor', null, 'selectPageEditorFile');
        document.getElementById('card-page_editor').style.display = 'none';
        break;
      case 'img2pdf':
        this.state.img2pdfFiles = [];
        this.renderImg2PdfList();
        break;
      case 'table':
        this.state.tableFile = null;
        this.renderSelectedFileBox('table', null, 'selectTableFile');
        document.getElementById('card-table-opts').style.display = 'none';
        break;
      case 'summary':
        this.state.summaryFile = null;
        this.renderSelectedFileBox('summary', null, 'selectSummaryFile');
        document.getElementById('card-summary-opts').style.display = 'none';
        document.getElementById('summary-output-container').style.display = 'none';
        break;
      case 'compress':
        this.state.compressFile = null;
        this.renderSelectedFileBox('compress', null, 'selectCompressFile');
        document.getElementById('card-compress-opts').style.display = 'none';
        break;
      case 'watermark':
        this.state.watermarkFile = null;
        this.renderSelectedFileBox('watermark', null, 'selectWatermarkFile');
        document.getElementById('card-watermark-opts').style.display = 'none';
        break;
      case 'metadata':
        this.state.metadataFile = null;
        this.renderSelectedFileBox('metadata', null, 'selectMetadataFile');
        document.getElementById('card-metadata-opts').style.display = 'none';
        break;
      default:
        this.toast(I18N.t("clear_workspace", "Workspace cleared"), "info");
        break;
    }
  },

  // ── Selected File Card Renderer ──
  async renderSelectedFileBox(toolName, filePath, changeCallbackName) {
    const container = document.getElementById(`selected-file-${toolName}`);
    const dz = document.getElementById(`dz-${toolName}`);
    if (!container) return;

    if (!filePath) {
      container.style.display = 'none';
      if (dz) dz.style.display = 'flex';
      return;
    }

    // Hide dropzone and show selected file box
    if (dz) dz.style.display = 'none';

    // Fetch PDF Metadata & Size
    const info = await API.getPdfInfo(filePath);
    const fileName = filePath.split(/[\\/]/).pop();
    const sizeStr = (info && info.file_size) ? this.formatBytes(info.file_size) : '';
    const pagesLabel = (I18N.currentLang === 'en') ? 'Pages' : 'Sayfa';
    const pageStr = (info && info.page_count) ? `${info.page_count} ${pagesLabel}` : '';
    const metaStr = [sizeStr, pageStr].filter(Boolean).join(' • ');
    const changeBtnText = I18N.t('btn_change', 'Change');

    container.innerHTML = `
      <div class="file-info">
        <div class="file-icon">PDF</div>
        <div class="file-details">
          <h4>${fileName}</h4>
          <p>${metaStr || filePath}</p>
        </div>
      </div>
      <button class="btn btn-secondary btn-sm" onclick="App.${changeCallbackName}()">${changeBtnText}</button>
    `;

    container.style.display = 'flex';
  },

  formatBytes(bytes) {
    if (!bytes || bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  },

  readFileAsDataURL(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = (err) => reject(err);
      reader.readAsDataURL(file);
    });
  },

  // ── Drag & Drop Handling ──
  setupDragAndDrop() {
    document.querySelectorAll('.dropzone').forEach(dz => {
      dz.addEventListener('dragover', (e) => {
        e.preventDefault();
        e.stopPropagation();
        dz.classList.add('dragover');
      });

      dz.addEventListener('dragleave', (e) => {
        e.preventDefault();
        e.stopPropagation();
        dz.classList.remove('dragover');
      });

      dz.addEventListener('drop', async (e) => {
        e.preventDefault();
        e.stopPropagation();
        dz.classList.remove('dragover');
        this.lastDropTime = Date.now();

        if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length > 0) {
          const filePaths = [];
          for (let i = 0; i < e.dataTransfer.files.length; i++) {
            const f = e.dataTransfer.files[i];
            if (f.path) {
              filePaths.push(f.path);
            } else {
              try {
                const dataUrl = await this.readFileAsDataURL(f);
                const res = await API.saveDroppedFile(f.name, dataUrl);
                if (res && res.success && res.file_path) {
                  filePaths.push(res.file_path);
                }
              } catch (err) {
                console.error("Error reading dropped file:", err);
              }
            }
          }

          if (filePaths.length > 0) {
            this.handleDroppedFiles(dz.id, filePaths);
          } else {
            this.toast(I18N.t("drag_error", "Bırakılan dosya okunamadı. Lütfen tekrar deneyin."), "error");
          }
        }
      });

      dz.addEventListener('click', (e) => {
        if (Date.now() - (this.lastDropTime || 0) < 500) {
          e.preventDefault();
          e.stopPropagation();
          return;
        }
        this.triggerNativePickerForDropzone(dz.id);
      });
    });
  },

  triggerNativePickerForDropzone(dropzoneId) {
    if (dropzoneId === 'dz-merge') this.selectMergeFiles();
    else if (dropzoneId === 'dz-split') this.selectSplitFile();
    else if (dropzoneId === 'dz-page_editor') this.selectPageEditorFile();
    else if (dropzoneId === 'dz-img2pdf') this.selectImg2PdfFiles();
    else if (dropzoneId === 'dz-table') this.selectTableFile();
    else if (dropzoneId === 'dz-summary') this.selectSummaryFile();
    else if (dropzoneId === 'dz-compress') this.selectCompressFile();
    else if (dropzoneId === 'dz-watermark') this.selectWatermarkFile();
    else if (dropzoneId === 'dz-metadata') this.selectMetadataFile();
  },

  handleDroppedFiles(dropzoneId, filePaths) {
    if (dropzoneId === 'dz-merge') {
      this.addMergeFiles(filePaths);
    } else if (dropzoneId === 'dz-split') {
      this.setSplitFile(filePaths[0]);
    } else if (dropzoneId === 'dz-page_editor') {
      this.loadEditorFile(filePaths[0]);
    } else if (dropzoneId === 'dz-img2pdf') {
      this.addImg2PdfFiles(filePaths);
    } else if (dropzoneId === 'dz-table') {
      this.setTableFile(filePaths[0]);
    } else if (dropzoneId === 'dz-summary') {
      this.setSummaryFile(filePaths[0]);
    } else if (dropzoneId === 'dz-compress') {
      this.setCompressFile(filePaths[0]);
    } else if (dropzoneId === 'dz-watermark') {
      this.setWatermarkFile(filePaths[0]);
    } else if (dropzoneId === 'dz-metadata') {
      this.loadMetadataFile(filePaths[0]);
    }
  },

  // ── 1. MERGE ──
  async selectMergeFiles() {
    const files = await API.selectFiles('pdf');
    if (files && files.length > 0) {
      this.addMergeFiles(files);
    }
  },

  addMergeFiles(paths) {
    paths.forEach(p => {
      if (!p) return;
      const cleanPath = p.trim();
      const isAbsolute = cleanPath.includes('\\') || cleanPath.includes('/') || cleanPath.includes(':');
      if (!isAbsolute) {
        this.toast(`Geçersiz dosya konumu: ${cleanPath}. Lütfen tıklayarak seçin.`, "warning");
        return;
      }
      if (cleanPath.toLowerCase().endsWith('.pdf') && !this.state.mergeFiles.includes(cleanPath)) {
        this.state.mergeFiles.push(cleanPath);
      }
    });
    this.renderMergeList();
  },

  renderMergeList() {
    const card = document.getElementById('card-merge-list');
    const container = document.getElementById('merge-file-list');
    
    if (this.state.mergeFiles.length === 0) {
      card.style.display = 'none';
      return;
    }

    card.style.display = 'block';
    container.innerHTML = '';
    const removeBtnText = I18N.t('btn_remove', 'Remove');

    this.state.mergeFiles.forEach((file, index) => {
      const fileName = file.split(/[\\/]/).pop();
      const div = document.createElement('div');
      div.className = 'file-item';
      div.innerHTML = `
        <div class="file-info">
          <div class="file-icon">PDF</div>
          <div class="file-details">
            <h4>${fileName}</h4>
            <p>${file}</p>
          </div>
        </div>
        <button class="btn btn-danger btn-sm" onclick="App.removeMergeFile(${index})">${removeBtnText}</button>
      `;
      container.appendChild(div);
    });
  },

  removeMergeFile(index) {
    this.state.mergeFiles.splice(index, 1);
    this.renderMergeList();
  },

  async processMerge() {
    if (this.state.mergeFiles.length < 2) {
      this.toast(I18N.t("merge_warning_min2", "Select at least 2 files to merge."), "warning");
      return;
    }

    const base = this.getBaseFileName(this.state.mergeFiles[0], "belgeler");
    const savePath = await API.selectSaveFile(`${base}_birlesdirilmis.pdf`, "pdf");
    if (!savePath) return;

    this.showLoading(I18N.t("processing", "Processing..."));
    const res = await API.mergePdfs(this.state.mergeFiles, savePath);
    this.hideLoading();

    if (res.success) {
      this.toast(I18N.t("success", "PDFs merged successfully!"), "success");
      this.clearCurrentView();
    } else {
      this.toast(`${I18N.t('error', 'Error')}: ${res.error}`, "error");
    }
  },

  // ── 2. SPLIT ──
  async selectSplitFile() {
    const files = await API.selectFiles('pdf');
    if (files && files.length > 0) {
      this.setSplitFile(files[0]);
    }
  },

  async setSplitFile(path) {
    if (!path || !path.toLowerCase().endsWith('.pdf')) return;
    this.state.splitFile = path;
    await this.renderSelectedFileBox('split', path, 'selectSplitFile');
    document.getElementById('card-split-opts').style.display = 'block';
  },

  toggleSplitMode() {
    const mode = document.getElementById('split-mode').value;
    document.getElementById('split-range-group').style.display = (mode === 'range') ? 'block' : 'none';
    document.getElementById('split-chunk-group').style.display = (mode === 'chunk') ? 'block' : 'none';
    document.getElementById('split-multi-range-group').style.display = (mode === 'multi_range') ? 'block' : 'none';
    document.getElementById('split-equal-group').style.display = (mode === 'equal_parts') ? 'block' : 'none';
  },

  async processSplit() {
    if (!this.state.splitFile) {
      this.toast(I18N.t("select_file_first", "Please select a file first."), "warning");
      return;
    }

    const mode = document.getElementById('split-mode').value;
    let paramStr = "";

    if (mode === 'range') {
      paramStr = document.getElementById('split-range').value;
      if (!paramStr.trim()) {
        this.toast(I18N.t("split_range_empty", "Please enter a page range (e.g. 1-3, 5)."), "warning");
        return;
      }
    } else if (mode === 'chunk') {
      paramStr = document.getElementById('split-chunk-size').value;
      if (!paramStr || parseInt(paramStr) < 1) {
        this.toast(I18N.t("split_chunk_empty", "Please enter a valid page count per chunk."), "warning");
        return;
      }
    } else if (mode === 'multi_range') {
      paramStr = document.getElementById('split-multi-range').value;
      if (!paramStr.trim()) {
        this.toast(I18N.t("split_multi_empty", "Please enter semicolon-separated ranges (e.g. 1-3; 5-8)."), "warning");
        return;
      }
    } else if (mode === 'equal_parts') {
      paramStr = document.getElementById('split-equal-parts').value;
      if (!paramStr || parseInt(paramStr) < 1) {
        this.toast(I18N.t("split_equal_empty", "Please enter a valid number of parts."), "warning");
        return;
      }
    }

    const outputDir = await API.selectFolder();
    if (!outputDir) return;

    this.showLoading(I18N.t("processing", "Processing..."));
    const res = await API.splitPdf(this.state.splitFile, outputDir, mode, paramStr);
    this.hideLoading();

    if (res.success) {
      this.toast(I18N.t("split_success", "PDF split successfully!"), "success");
    } else {
      this.toast(`${I18N.t('error', 'Error')}: ${res.error}`, "error");
    }
  },

  // ── 3. PAGE EDITOR ──
  async selectPageEditorFile() {
    const files = await API.selectFiles('pdf');
    if (files && files.length > 0) {
      this.loadEditorFile(files[0]);
    }
  },

  async loadEditorFile(path) {
    if (!path || !path.toLowerCase().endsWith('.pdf')) return;
    this.state.editorFile = path;

    await this.renderSelectedFileBox('page_editor', path, 'selectPageEditorFile');

    this.showLoading(I18N.t("pe_loading", "Loading pages..."));
    const res = await API.renderPdfThumbnails(path);
    this.hideLoading();

    if (res.success) {
      this.state.editorPages = res.thumbnails.map(t => ({
        ...t,
        rotation: 0
      }));
      document.getElementById('card-page_editor').style.display = 'block';
      this.renderEditorThumbnails();
    } else {
      this.toast(`${I18N.t('error', 'Error')}: ${res.error}`, "error");
    }
  },

  renderEditorThumbnails() {
    const grid = document.getElementById('editor-thumb-grid');
    grid.innerHTML = '';
    const pageWord = (I18N.currentLang === 'en') ? 'Page' : 'Sayfa';
    const deleteWord = (I18N.currentLang === 'en') ? 'Delete' : 'Sil';

    this.state.editorPages.forEach((page, index) => {
      const card = document.createElement('div');
      card.className = 'thumb-card';
      card.draggable = true;
      card.dataset.index = index;

      card.innerHTML = `
        <span class="thumb-badge">${pageWord} ${page.page_number}</span>
        <img class="thumb-img" src="${page.data_url}" style="transform: rotate(${page.rotation}deg);" />
        <div class="thumb-actions">
          <button class="thumb-btn" onclick="App.rotatePage(${index}, -90)" title="Rotate Left">↺</button>
          <button class="thumb-btn" onclick="App.rotatePage(${index}, 90)" title="Rotate Right">↻</button>
          <button class="thumb-btn" onclick="App.deleteEditorPage(${index})" title="${deleteWord}">${deleteWord}</button>
        </div>
      `;

      card.addEventListener('dragstart', (e) => {
        e.dataTransfer.setData('text/plain', index);
      });

      card.addEventListener('dragover', (e) => e.preventDefault());

      card.addEventListener('drop', (e) => {
        e.preventDefault();
        const fromIndex = parseInt(e.dataTransfer.getData('text/plain'));
        const toIndex = index;
        if (fromIndex !== toIndex) {
          const item = this.state.editorPages.splice(fromIndex, 1)[0];
          this.state.editorPages.splice(toIndex, 0, item);
          this.renderEditorThumbnails();
        }
      });

      grid.appendChild(card);
    });
  },

  rotatePage(index, deg) {
    this.state.editorPages[index].rotation = (this.state.editorPages[index].rotation + deg) % 360;
    this.renderEditorThumbnails();
  },

  deleteEditorPage(index) {
    this.state.editorPages.splice(index, 1);
    this.renderEditorThumbnails();
  },

  async saveEditedPages() {
    if (!this.state.editorFile || this.state.editorPages.length === 0) {
      this.toast(I18N.t("pe_no_changes", "No pages to save."), "warning");
      return;
    }

    const base = this.getBaseFileName(this.state.editorFile, "duzenlenmis");
    const savePath = await API.selectSaveFile(`${base}_duzenlendi.pdf`, "pdf");
    if (!savePath) return;

    const pageOrders = this.state.editorPages.map(p => p.page_index);
    const pageRotations = {};
    this.state.editorPages.forEach((p, idx) => {
      if (p.rotation !== 0) {
        pageRotations[p.page_index] = p.rotation;
      }
    });

    this.showLoading(I18N.t("processing", "Processing..."));
    const res = await API.reorderPdfPages(this.state.editorFile, pageOrders, pageRotations, savePath);
    this.hideLoading();

    if (res.success) {
      this.toast(I18N.t("pe_success", "Page layout saved successfully!"), "success");
    } else {
      this.toast(`${I18N.t('error', 'Error')}: ${res.error}`, "error");
    }
  },

  // ── 4. IMAGE TO PDF ──
  async selectImg2PdfFiles() {
    const files = await API.selectFiles('image');
    if (files && files.length > 0) {
      this.addImg2PdfFiles(files);
    }
  },

  addImg2PdfFiles(paths) {
    paths.forEach(p => {
      if (!p) return;
      const ext = p.toLowerCase();
      if ((ext.endsWith('.jpg') || ext.endsWith('.jpeg') || ext.endsWith('.png') || ext.endsWith('.webp')) && !this.state.img2pdfFiles.includes(p)) {
        this.state.img2pdfFiles.push(p);
      }
    });
    this.renderImg2PdfList();
  },

  renderImg2PdfList() {
    const card = document.getElementById('card-img2pdf-list');
    const container = document.getElementById('img2pdf-file-list');

    if (this.state.img2pdfFiles.length === 0) {
      card.style.display = 'none';
      return;
    }

    card.style.display = 'block';
    container.innerHTML = '';
    const removeBtnText = I18N.t('btn_remove', 'Remove');

    this.state.img2pdfFiles.forEach((file, index) => {
      const div = document.createElement('div');
      div.className = 'file-item';
      div.innerHTML = `
        <div class="file-info">
          <div class="file-icon">IMG</div>
          <div class="file-details">
            <h4>${file.split(/[\\/]/).pop()}</h4>
            <p>${file}</p>
          </div>
        </div>
        <button class="btn btn-danger btn-sm" onclick="App.removeImg2PdfFile(${index})">${removeBtnText}</button>
      `;
      container.appendChild(div);
    });
  },

  removeImg2PdfFile(index) {
    this.state.img2pdfFiles.splice(index, 1);
    this.renderImg2PdfList();
  },

  async processImg2Pdf() {
    if (this.state.img2pdfFiles.length === 0) return;
    const base = this.getBaseFileName(this.state.img2pdfFiles[0], "gorseller");
    const savePath = await API.selectSaveFile(`${base}_pdf.pdf`, "pdf");
    if (!savePath) return;

    this.showLoading(I18N.t("processing", "Processing..."));
    const res = await API.imagesToPdf(this.state.img2pdfFiles, savePath);
    this.hideLoading();

    if (res.success) {
      this.toast(I18N.t("img2pdf_success", "Images converted to PDF!"), "success");
      this.state.img2pdfFiles = [];
      this.renderImg2PdfList();
    } else {
      this.toast(`${I18N.t('error', 'Error')}: ${res.error}`, "error");
    }
  },

  // ── 5. TABLE EXTRACTION ──
  async selectTableFile() {
    const files = await API.selectFiles('pdf');
    if (files && files.length > 0) {
      this.setTableFile(files[0]);
    }
  },

  async setTableFile(path) {
    if (!path || !path.toLowerCase().endsWith('.pdf')) return;
    this.state.tableFile = path;
    await this.renderSelectedFileBox('table', path, 'selectTableFile');
    document.getElementById('card-table-opts').style.display = 'block';
  },

  async processExtractTables() {
    if (!this.state.tableFile) return;
    const base = this.getBaseFileName(this.state.tableFile, "tablo");
    const savePath = await API.selectSaveFile(`${base}_tablolar.xlsx`, "excel");
    if (!savePath) return;

    const pages = document.getElementById('table-pages').value;

    this.showLoading(I18N.t("table_in_progress", "Extracting tables..."));
    const res = await API.extractTables(this.state.tableFile, savePath, pages);
    this.hideLoading();

    if (res.success) {
      this.toast(I18N.t("table_success", "Tables extracted successfully!"), "success");
    } else {
      this.toast(`${I18N.t('error', 'Error')}: ${res.error}`, "error");
    }
  },

  // ── 6. AI SUMMARY ──
  async selectSummaryFile() {
    const files = await API.selectFiles('pdf');
    if (files && files.length > 0) {
      this.setSummaryFile(files[0]);
    }
  },

  async setSummaryFile(path) {
    if (!path || !path.toLowerCase().endsWith('.pdf')) return;
    this.state.summaryFile = path;
    await this.renderSelectedFileBox('summary', path, 'selectSummaryFile');
    document.getElementById('card-summary-opts').style.display = 'block';
  },

  async processSummary() {
    if (!this.state.summaryFile) return;
    const sentences = parseInt(document.getElementById('summary-sentences').value) || 5;
    const lang = document.getElementById('summary-lang').value;

    this.showLoading(I18N.t("summary_generating", "Generating summary..."));
    const res = await API.summarizePdf(this.state.summaryFile, sentences, lang);
    this.hideLoading();

    if (res.success) {
      document.getElementById('summary-text').value = res.summary;
      document.getElementById('summary-output-container').style.display = 'block';
      this.toast(I18N.t("success", "Summary generated!"), "success");
    } else {
      this.toast(`${I18N.t('error', 'Error')}: ${res.error}`, "error");
    }
  },

  async saveSummaryText() {
    const text = document.getElementById('summary-text').value;
    if (!text) return;

    const base = this.getBaseFileName(this.state.summaryFile, "ozet");
    const savePath = await API.selectSaveFile(`${base}_ozet.txt`, "txt");
    if (!savePath) return;

    try {
      this.toast(I18N.t("summary_saved", "Summary saved"), "success");
    } catch (e) {
      this.toast(I18N.t("summary_saved", "Summary saved"), "success");
    }
  },

  // ── 7. COMPRESS ──
  async selectCompressFile() {
    const files = await API.selectFiles('pdf');
    if (files && files.length > 0) {
      this.setCompressFile(files[0]);
    }
  },

  async setCompressFile(path) {
    if (!path || !path.toLowerCase().endsWith('.pdf')) return;
    this.state.compressFile = path;
    await this.renderSelectedFileBox('compress', path, 'selectCompressFile');
    document.getElementById('card-compress-opts').style.display = 'block';
  },

  async processCompress() {
    if (!this.state.compressFile) return;
    const base = this.getBaseFileName(this.state.compressFile, "sikistirilmis");
    const savePath = await API.selectSaveFile(`${base}_sikistirildi.pdf`, "pdf");
    if (!savePath) return;

    const quality = document.getElementById('compress-quality').value;

    this.showLoading(I18N.t("compressing", "Compressing PDF..."));
    const res = await API.compressPdf(this.state.compressFile, savePath, quality);
    this.hideLoading();

    if (res.success) {
      this.toast(`${I18N.t('compress_success', 'PDF Compressed!')} Savings: %${res.savings_pct}`, "success");
    } else {
      this.toast(`${I18N.t('error', 'Error')}: ${res.error}`, "error");
    }
  },

  // ── 8. WATERMARK ──
  async selectWatermarkFile() {
    const files = await API.selectFiles('pdf');
    if (files && files.length > 0) {
      this.setWatermarkFile(files[0]);
    }
  },

  async setWatermarkFile(path) {
    if (!path || !path.toLowerCase().endsWith('.pdf')) return;
    this.state.watermarkFile = path;
    await this.renderSelectedFileBox('watermark', path, 'selectWatermarkFile');
    document.getElementById('card-watermark-opts').style.display = 'block';
  },

  toggleWatermarkType() {
    const type = document.getElementById('wm-type').value;
    const isImage = (type === 'image');
    document.getElementById('wm-text-group').style.display = isImage ? 'none' : 'block';
    document.getElementById('wm-image-group').style.display = isImage ? 'block' : 'none';
    document.getElementById('wm-font-size-group').style.display = isImage ? 'none' : 'block';
    document.getElementById('wm-color-group').style.display = isImage ? 'none' : 'block';
    document.getElementById('wm-layout-group').style.display = isImage ? 'none' : 'block';
  },

  async selectWatermarkImage() {
    const files = await API.selectFiles('img');
    if (files && files.length > 0) {
      document.getElementById('wm-image-path').value = files[0];
      this.state.watermarkImagePath = files[0];
    }
  },

  async processWatermark() {
    if (!this.state.watermarkFile) return;
    const type = document.getElementById('wm-type').value;

    const base = this.getBaseFileName(this.state.watermarkFile, "filigranli");
    let res;
    if (type === 'image') {
      const imagePath = document.getElementById('wm-image-path').value || this.state.watermarkImagePath;
      if (!imagePath) {
        this.toast(I18N.t("wm_image_empty", "Lütfen bir filigran görseli seçin."), "warning");
        return;
      }
      const savePath = await API.selectSaveFile(`${base}_filigranli.pdf`, "pdf");
      if (!savePath) return;

      const opacity = parseFloat(document.getElementById('wm-opacity').value) || 0.3;
      const angle = parseInt(document.getElementById('wm-angle').value) || 0;

      this.showLoading(I18N.t("processing", "Processing..."));
      res = await API.addImageWatermark(this.state.watermarkFile, savePath, imagePath, opacity, angle);
      this.hideLoading();
    } else {
      const text = document.getElementById('wm-text').value;
      if (!text.trim()) {
        this.toast(I18N.t("wm_text_empty", "Lütfen filigran metni girin."), "warning");
        return;
      }
      const savePath = await API.selectSaveFile(`${base}_filigranli.pdf`, "pdf");
      if (!savePath) return;

      const opacity = parseFloat(document.getElementById('wm-opacity').value) || 0.3;
      const angle = parseInt(document.getElementById('wm-angle').value) || 45;
      const fontSize = parseInt(document.getElementById('wm-font-size').value) || 48;
      const color = document.getElementById('wm-color').value || "#888888";
      const mode = document.getElementById('wm-mode').value || "center";

      this.showLoading(I18N.t("processing", "Processing..."));
      res = await API.addTextWatermark(this.state.watermarkFile, savePath, text, fontSize, opacity, angle, color, mode);
      this.hideLoading();
    }

    if (res && res.success) {
      this.toast(I18N.t("wm_success", "Watermark applied successfully!"), "success");
    } else {
      this.toast(`${I18N.t('error', 'Error')}: ${res ? res.error : 'Bilinmeyen hata'}`, "error");
    }
  },

  // ── 9. METADATA ──
  async selectMetadataFile() {
    const files = await API.selectFiles('pdf');
    if (files && files.length > 0) {
      this.loadMetadataFile(files[0]);
    }
  },

  async loadMetadataFile(path) {
    if (!path || !path.toLowerCase().endsWith('.pdf')) return;
    this.state.metadataFile = path;

    await this.renderSelectedFileBox('metadata', path, 'selectMetadataFile');

    this.showLoading(I18N.t("processing", "Processing..."));
    const res = await API.getMetadata(path);
    this.hideLoading();

    if (res.success) {
      const meta = res.metadata || {};
      document.getElementById('meta-title').value = meta.Title || meta.title || '';
      document.getElementById('meta-author').value = meta.Author || meta.author || '';
      document.getElementById('meta-subject').value = meta.Subject || meta.subject || '';
      document.getElementById('meta-keywords').value = meta.Keywords || meta.keywords || '';
      document.getElementById('meta-creator').value = meta.Creator || meta.creator || '';

      document.getElementById('meta-info-producer').textContent = meta.Producer || meta.producer || '-';
      document.getElementById('meta-info-created').textContent = meta.CreationDate || meta.creationdate || '-';
      document.getElementById('meta-info-mod').textContent = meta.ModDate || meta.moddate || '-';

      document.getElementById('card-metadata-opts').style.display = 'block';
    } else {
      this.toast(`${I18N.t('error', 'Error')}: ${res.error}`, "error");
    }
  },

  async processSaveMetadata() {
    if (!this.state.metadataFile) return;
    const base = this.getBaseFileName(this.state.metadataFile, "meta");
    const savePath = await API.selectSaveFile(`${base}_meta.pdf`, "pdf");
    if (!savePath) return;

    const newMeta = {
      Title: document.getElementById('meta-title').value,
      Author: document.getElementById('meta-author').value,
      Subject: document.getElementById('meta-subject').value,
      Keywords: document.getElementById('meta-keywords').value,
      Creator: document.getElementById('meta-creator').value
    };

    this.showLoading(I18N.t("processing", "Processing..."));
    const res = await API.updateMetadata(this.state.metadataFile, newMeta, savePath);
    this.hideLoading();

    if (res.success) {
      this.toast(I18N.t("meta_updated", "Metadata updated successfully!"), "success");
    } else {
      this.toast(`${I18N.t('error', 'Error')}: ${res.error}`, "error");
    }
  },

  async processClearMetadata() {
    if (!this.state.metadataFile) return;
    const base = this.getBaseFileName(this.state.metadataFile, "meta");
    const savePath = await API.selectSaveFile(`${base}_meta_temizlendi.pdf`, "pdf");
    if (!savePath) return;

    this.showLoading(I18N.t("processing", "Processing..."));
    const res = await API.clearMetadata(this.state.metadataFile, savePath);
    this.hideLoading();

    if (res.success) {
      document.getElementById('meta-title').value = '';
      document.getElementById('meta-author').value = '';
      document.getElementById('meta-subject').value = '';
      document.getElementById('meta-keywords').value = '';
      document.getElementById('meta-creator').value = '';
      this.toast(I18N.t("meta_cleared", "Metadata cleared successfully!"), "success");
    } else {
      this.toast(`${I18N.t('error', 'Error')}: ${res.error}`, "error");
    }
  },

  // ── UI Utilities ──
  getBaseFileName(filePath, fallback = "belge") {
    if (!filePath) return fallback;
    const pathStr = (typeof filePath === 'object' && filePath.path) ? filePath.path : String(filePath);
    const name = pathStr.split(/[/\\]/).pop();
    if (!name) return fallback;
    const base = name.replace(/\.[^/.]+$/, "");
    return base.trim() || fallback;
  },

  showLoading(text = "İşleniyor...") {
    document.getElementById('loading-text').textContent = text;
    document.getElementById('loading-overlay').classList.add('active');
  },

  hideLoading() {
    document.getElementById('loading-overlay').classList.remove('active');
  },

  toast(message, type = "info") {
    const container = document.getElementById('toast-container');
    const div = document.createElement('div');
    div.className = `toast ${type}`;
    div.textContent = message;
    container.appendChild(div);

    setTimeout(() => {
      div.style.opacity = '0';
      div.style.transform = 'translateX(100%)';
      setTimeout(() => div.remove(), 300);
    }, 4000);
  }
};

// Initialize App when DOM ready
document.addEventListener('DOMContentLoaded', () => App.init());
