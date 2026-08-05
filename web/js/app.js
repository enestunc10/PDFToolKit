/**
 * PDF ToolKit - Main Application Controller
 */

const App = {
  currentView: 'merge',
  // Per-dropzone last-drop timestamp map (keyed by dz.id) so protecting a drop
  // from immediately re-triggering the native picker does not swallow a click
  // on a DIFFERENT dropzone.
  lastDropTimeByZone: {},
  state: {
    mergeFiles: [],
    splitFile: null,
    editorFile: null,
    editorPages: [],
    img2pdfFiles: [],
    tableFile: null,
    compressFile: null,
    watermarkFile: null,
    metadataFile: null,
    _loadingInFlight: 0,
    _operationInProgress: false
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
        this.releaseDroppedFiles(this.state.mergeFiles);
        this.state.mergeFiles = [];
        this.renderMergeList();
        break;
      case 'split':
        this.releaseDroppedFiles(this.state.splitFile);
        this.state.splitFile = null;
        this.renderSelectedFileBox('split', null, 'selectSplitFile');
        document.getElementById('card-split-opts').style.display = 'none';
        break;
      case 'page_editor':
        this.releaseDroppedFiles(this.state.editorFile);
        this.state.editorFile = null;
        this.state.editorPages = [];
        this.renderSelectedFileBox('page_editor', null, 'selectPageEditorFile');
        document.getElementById('card-page_editor').style.display = 'none';
        break;
      case 'img2pdf':
        this.releaseDroppedFiles(this.state.img2pdfFiles);
        this.state.img2pdfFiles = [];
        this.renderImg2PdfList();
        break;
      case 'table':
        this.releaseDroppedFiles(this.state.tableFile);
        this.state.tableFile = null;
        this.renderSelectedFileBox('table', null, 'selectTableFile');
        document.getElementById('card-table-opts').style.display = 'none';
        break;
      case 'compress':
        this.releaseDroppedFiles(this.state.compressFile);
        this.state.compressFile = null;
        this.renderSelectedFileBox('compress', null, 'selectCompressFile');
        document.getElementById('card-compress-opts').style.display = 'none';
        break;
      case 'watermark':
        this.releaseDroppedFiles(this.state.watermarkFile);
        this.state.watermarkFile = null;
        this.renderSelectedFileBox('watermark', null, 'selectWatermarkFile');
        document.getElementById('card-watermark-opts').style.display = 'none';
        break;
      case 'metadata':
        this.releaseDroppedFiles(this.state.metadataFile);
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
  // Returns true when the file was accepted and its box rendered, false when
  // the file could not be read (getPdfInfo failed) — callers clear their state
  // and must not open the options card in that case.
  async renderSelectedFileBox(toolName, filePath, changeCallbackName, isCurrent = () => true) {
    const container = document.getElementById(`selected-file-${toolName}`);
    const dz = document.getElementById(`dz-${toolName}`);
    if (!container) return false;

    if (!filePath) {
      if (isCurrent()) {
        container.style.display = 'none';
        if (dz) dz.style.display = 'flex';
      }
      return true;
    }

    // Hide dropzone and show selected file box
    if (dz) dz.style.display = 'none';

    // Fetch PDF Metadata & Size
    const info = await API.getPdfInfo(filePath);
    // The async info fetch may have resolved AFTER a newer selection already
    // superseded this one; never write a stale file's data into the box.
    if (!isCurrent()) return false;

    // A corrupt/encrypted/unreadable file must NOT be left showing as
    // "selected": previously the error was swallowed and the box kept the
    // failed path while the options card opened underneath it.
    if (!info || info.success === false) {
      const errMsg = (info && info.error) ? info.error : I18N.t('pdf_unreadable', 'PDF dosyası okunamadı.');
      this.toast(errMsg, "error");
      container.style.display = 'none';
      if (dz) dz.style.display = 'flex';
      return false;
    }

    const fileName = filePath.split(/[\\/]/).pop();
    const safeFileName = this.escapeHTML(fileName);
    const sizeStr = (info && info.file_size) ? this.formatBytes(info.file_size) : '';
    const pagesLabel = (I18N.currentLang === 'en') ? 'Pages' : 'Sayfa';
    const pageStr = (info && info.page_count) ? `${info.page_count} ${pagesLabel}` : '';
    const metaStr = [sizeStr, pageStr].filter(Boolean).join(' • ');
    const changeBtnText = I18N.t('btn_change', 'Change');

    container.innerHTML = `
      <div class="file-info">
        <div class="file-icon">PDF</div>
        <div class="file-details">
          <h4>${safeFileName}</h4>
          <p>${this.escapeHTML(metaStr || filePath)}</p>
        </div>
      </div>
      <button class="btn btn-secondary btn-sm" onclick="App.${changeCallbackName}()">${changeBtnText}</button>
    `;

    container.style.display = 'flex';
    return true;
  },

  formatBytes(bytes) {
    if (typeof bytes !== 'number' || !isFinite(bytes) || bytes <= 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.min(Math.floor(Math.log(bytes) / Math.log(k)), sizes.length - 1);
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
        this.lastDropTimeByZone[dz.id] = Date.now();

        if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length > 0) {
          // Determine if this dropzone accepts multiple files
          const isMultiFile = (dz.id === 'dz-merge' || dz.id === 'dz-img2pdf');
          const maxFiles = isMultiFile ? e.dataTransfer.files.length : 1;
          // Files that lack a native path must be pushed to Python as base64
          // strings, so reject oversized files here BEFORE reading them into
          // memory — otherwise a huge file is fully materialized in JS and
          // transferred over the bridge only to be rejected downstream.
          const isImageDrop = (dz.id === 'dz-img2pdf');
          const maxFileBytes = isImageDrop ? 100 * 1024 * 1024 : 250 * 1024 * 1024;
          const filePaths = [];
          for (let i = 0; i < maxFiles; i++) {
            const f = e.dataTransfer.files[i];
            if (f.path) {
              filePaths.push(f.path);
            } else {
              if (f.size && f.size > maxFileBytes) {
                this.toast(`${f.name} (${this.formatBytes(f.size)}) ${I18N.t("drop_too_large", "çok büyük.")}`, "warning");
                continue;
              }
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
        if (Date.now() - (this.lastDropTimeByZone[dz.id] || 0) < 500) {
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
    // Natural-sort only on the first add (empty list): later adds must not
    // clobber the manual drag reorder the user has already applied.
    const wasEmpty = this.state.mergeFiles.length === 0;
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
    if (wasEmpty) this.naturalSortFiles(this.state.mergeFiles);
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
      const safeFileName = this.escapeHTML(file.split(/[\\/]/).pop());
      const safeFilePath = this.escapeHTML(file);
      const div = document.createElement('div');
      div.className = 'file-item';
      div.draggable = true;
      div.dataset.index = index;

      div.innerHTML = `
        <div class="file-info">
          <div class="drag-handle" title="Reorder">⋮⋮</div>
          <div class="file-icon">PDF</div>
          <div class="file-details">
            <h4>${safeFileName}</h4>
            <p>${safeFilePath}</p>
          </div>
        </div>
        <div class="file-item-actions">
          <button class="btn btn-danger btn-sm" onclick="App.removeMergeFile(${index})">${removeBtnText}</button>
        </div>
      `;

      div.addEventListener('dragstart', (e) => {
        this._draggedMergeIndex = index;
        e.dataTransfer.effectAllowed = 'move';
        try {
          e.dataTransfer.setData('text/plain', index.toString());
        } catch (err) {}
        div.classList.add('dragging');
      });

      div.addEventListener('dragend', () => {
        this._draggedMergeIndex = null;
        container.querySelectorAll('.file-item').forEach(c => {
          c.classList.remove('dragging', 'drag-over');
        });
      });

      div.addEventListener('dragover', (e) => {
        e.preventDefault();
        e.stopPropagation();
        e.dataTransfer.dropEffect = 'move';
        div.classList.add('drag-over');
      });

      div.addEventListener('dragenter', (e) => {
        e.preventDefault();
        div.classList.add('drag-over');
      });

      div.addEventListener('dragleave', () => {
        div.classList.remove('drag-over');
      });

      div.addEventListener('drop', (e) => {
        e.preventDefault();
        e.stopPropagation();
        div.classList.remove('drag-over');

        let fromIndex = this._draggedMergeIndex;
        if (fromIndex === null || fromIndex === undefined) {
          const rawIndex = e.dataTransfer.getData('text/plain');
          fromIndex = parseInt(rawIndex, 10);
        }

        const toIndex = index;
        if (!isNaN(fromIndex) && fromIndex >= 0 && fromIndex < this.state.mergeFiles.length && fromIndex !== toIndex) {
          const item = this.state.mergeFiles.splice(fromIndex, 1)[0];
          this.state.mergeFiles.splice(toIndex, 0, item);
          this.renderMergeList();
        }
      });

      container.appendChild(div);
    });
  },

  removeMergeFile(index) {
    const removed = this.state.mergeFiles.splice(index, 1)[0];
    this.releaseDroppedFiles(removed);
    this.renderMergeList();
  },

  async processMerge() {
    if (this.state._operationInProgress) return;
    if (this.state.mergeFiles.length < 2) {
      this.toast(I18N.t("merge_warning_min2", "Select at least 2 files to merge."), "warning");
      return;
    }

    // Clear only the view the merge started from: if the user navigated to
    // another tool while the merge was running, clearCurrentView() would wipe
    // that tool's selection instead.
    const originView = this.currentView;
    this.state._operationInProgress = true;
    try {
      const base = this.getBaseFileName(this.state.mergeFiles[0], "documents");
      const savePath = await API.selectSaveFile(`${base}_merged.pdf`, "pdf");
      if (!savePath) return;

      this.showLoading(I18N.t("processing", "Processing..."));
      const res = await API.mergePdfs(this.state.mergeFiles, savePath);

      if (res && res.success) {
        this.toast(I18N.t("success", "PDFs merged successfully!"), "success");
        if (this.currentView === originView) {
          this.clearCurrentView();
        }
      } else {
        this.toast(`${I18N.t('error', 'Error')}: ${res ? res.error : 'Bilinmeyen hata'}`, "error");
      }
    } finally {
      this.hideLoading();
      this.state._operationInProgress = false;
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
    const ok = await this.renderSelectedFileBox('split', path, 'selectSplitFile', () => this.state.splitFile === path);
    if (!ok) {
      this.state.splitFile = null;
      return;
    }
    // Stale-load guard: a "Temizle" during the async render has cleared the
    // selection; don't re-open the options card for a now-cleared file.
    if (this.state.splitFile === path) {
      document.getElementById('card-split-opts').style.display = 'block';
    }
  },

  toggleSplitMode() {
    const mode = document.getElementById('split-mode').value;
    document.getElementById('split-range-group').style.display = (mode === 'range') ? 'block' : 'none';
    document.getElementById('split-chunk-group').style.display = (mode === 'chunk') ? 'block' : 'none';
    document.getElementById('split-multi-range-group').style.display = (mode === 'multi_range') ? 'block' : 'none';
    document.getElementById('split-equal-group').style.display = (mode === 'equal_parts') ? 'block' : 'none';
  },

  async processSplit() {
    if (this.state._operationInProgress) return;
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
      const chunkVal = parseInt(paramStr, 10);
      if (!paramStr || isNaN(chunkVal) || chunkVal < 1) {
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
      const partsVal = parseInt(paramStr, 10);
      if (!paramStr || isNaN(partsVal) || partsVal < 2) {
        this.toast(I18N.t("split_equal_empty", "Please enter a valid number of parts."), "warning");
        return;
      }
    }

    this.state._operationInProgress = true;
    try {
      const outputDir = await API.selectFolder();
      if (!outputDir) return;

      this.showLoading(I18N.t("processing", "Processing..."));
      const res = await API.splitPdf(this.state.splitFile, outputDir, mode, paramStr);

      if (res && res.success) {
        this.toast(I18N.t("split_success", "PDF split successfully!"), "success");
      } else {
        this.toast(`${I18N.t('error', 'Error')}: ${res ? res.error : 'Bilinmeyen hata'}`, "error");
      }
    } finally {
      this.hideLoading();
      this.state._operationInProgress = false;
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

    this.state._loadingInFlight++;
    this.state.editorFile = path;

    // isCurrent guard: a stale load's render must neither overwrite nor hide
    // the box of a newer selection (see the stale-cleanup race).
    const ok = await this.renderSelectedFileBox('page_editor', path, 'selectPageEditorFile', () => this.state.editorFile === path);

    // Stale-load guard: this load's result must only apply if it still matches
    // the file the user currently selected for THIS view. A newer selection or
    // a "Temizle" set editorFile to something else (or null) and supersedes us.
    if (this.state.editorFile !== path) {
      this.state._loadingInFlight--;
      // Only a real clear must remove the file box; a superseding selection's
      // own load renders it, so a stale load must not hide it.
      if (this.state.editorFile === null) {
        this.renderSelectedFileBox('page_editor', null, 'selectPageEditorFile');
      }
      return;
    }

    // The file could not be read at all (getPdfInfo failed): renderSelectedFileBox
    // already reverted the box and toasted the error. Clear the selection so a
    // later "Save" cannot target a path that was never valid.
    if (!ok) {
      this.state._loadingInFlight--;
      this.state.editorFile = null;
      return;
    }

    this.showLoading(I18N.t("pe_loading", "Loading pages..."));
    let res;
    try {
      res = await API.renderPdfThumbnails(path);
    } finally {
      this.state._loadingInFlight--;
      if (this.state._loadingInFlight === 0) {
        this.hideLoading();
      }
    }
    if (this.state.editorFile !== path) {
      if (this.state.editorFile === null) {
        this.renderSelectedFileBox('page_editor', null, 'selectPageEditorFile');
      }
      return;
    }

    if (res && res.success) {
      this.state.editorPages = res.thumbnails.map(t => ({
        ...t,
        rotation: 0
      }));
      document.getElementById('card-page_editor').style.display = 'block';
      this.renderEditorThumbnails();
    } else {
      // Clear stale state so a subsequent "Save" cannot write old page orders
      // against the new (failed) file path. Mirror the "Temizle" (clear)
      // behaviour so the selected-file box, editor card, and editorFile stay
      // consistent: previously the box kept showing the failed path while the
      // card was hidden.
      this.state.editorPages = [];
      this.releaseDroppedFiles(this.state.editorFile);
      this.state.editorFile = null;
      this.renderSelectedFileBox('page_editor', null, 'selectPageEditorFile');
      document.getElementById('card-page_editor').style.display = 'none';
      this.toast(`${I18N.t('error', 'Error')}: ${res ? res.error : 'Bilinmeyen hata'}`, "error");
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
        ${page.error ? `<span class="thumb-badge-error" title="${this.escapeHTML(page.error)}">${this.escapeHTML(I18N.t("pe_thumb_error", "!"))}</span>` : ''}
        <img class="thumb-img" draggable="false" src="${page.data_url}" style="transform: rotate(${page.rotation}deg);" />
        <div class="thumb-actions">
          <button class="thumb-btn" onclick="App.rotatePage(${index}, -90)" title="Rotate Left">↺</button>
          <button class="thumb-btn" onclick="App.rotatePage(${index}, 90)" title="Rotate Right">↻</button>
          <button class="thumb-btn" onclick="App.deleteEditorPage(${index})" title="${this.escapeHTML(deleteWord)}">${this.escapeHTML(deleteWord)}</button>
        </div>
      `;

      card.addEventListener('dragstart', (e) => {
        this._draggedEditorIndex = index;
        e.dataTransfer.effectAllowed = 'move';
        try {
          e.dataTransfer.setData('text/plain', index.toString());
        } catch (err) {}
        card.classList.add('dragging');
      });

      card.addEventListener('dragend', () => {
        this._draggedEditorIndex = null;
        grid.querySelectorAll('.thumb-card').forEach(c => {
          c.classList.remove('dragging', 'drag-over');
        });
      });

      card.addEventListener('dragover', (e) => {
        e.preventDefault();
        e.stopPropagation();
        e.dataTransfer.dropEffect = 'move';
        card.classList.add('drag-over');
      });

      card.addEventListener('dragenter', (e) => {
        e.preventDefault();
        card.classList.add('drag-over');
      });

      card.addEventListener('dragleave', () => {
        card.classList.remove('drag-over');
      });

      card.addEventListener('drop', (e) => {
        e.preventDefault();
        e.stopPropagation();
        card.classList.remove('drag-over');

        let fromIndex = this._draggedEditorIndex;
        if (fromIndex === null || fromIndex === undefined) {
          const rawIndex = e.dataTransfer.getData('text/plain');
          fromIndex = parseInt(rawIndex, 10);
        }

        const toIndex = index;
        if (!isNaN(fromIndex) && fromIndex >= 0 && fromIndex < this.state.editorPages.length && fromIndex !== toIndex) {
          const item = this.state.editorPages.splice(fromIndex, 1)[0];
          this.state.editorPages.splice(toIndex, 0, item);
          this.renderEditorThumbnails();
        }
      });

      grid.appendChild(card);
    });
  },

  rotatePage(index, deg) {
    this.state.editorPages[index].rotation = ((this.state.editorPages[index].rotation + deg) % 360 + 360) % 360;
    this.renderEditorThumbnails();
  },

  deleteEditorPage(index) {
    this.state.editorPages.splice(index, 1);
    this.renderEditorThumbnails();
  },

  async saveEditedPages() {
    if (this.state._operationInProgress) return;
    if (!this.state.editorFile || this.state.editorPages.length === 0) {
      this.toast(I18N.t("pe_no_changes", "No pages to save."), "warning");
      return;
    }

    this.state._operationInProgress = true;
    try {
      const base = this.getBaseFileName(this.state.editorFile, "edited");
      const savePath = await API.selectSaveFile(`${base}_edited.pdf`, "pdf");
      if (!savePath) return;

      const pageOrders = this.state.editorPages.map(p => p.page_index);
      const pageRotations = {};
      this.state.editorPages.forEach((p, idx) => {
        if (p.rotation !== 0) {
          pageRotations[idx] = p.rotation;
        }
      });

      this.showLoading(I18N.t("processing", "Processing..."));
      const res = await API.reorderPdfPages(this.state.editorFile, pageOrders, pageRotations, savePath);

      if (res && res.success) {
        this.toast(I18N.t("pe_success", "Page layout saved successfully!"), "success");
      } else {
        this.toast(`${I18N.t('error', 'Error')}: ${res ? res.error : 'Bilinmeyen hata'}`, "error");
      }
    } finally {
      this.hideLoading();
      this.state._operationInProgress = false;
    }
  },

  async extractPdfPages(filePath, pageNumbers, savePath = "") {
    if (!filePath || !pageNumbers || pageNumbers.length === 0) return { success: false, error: "Invalid parameters" };
    if (!savePath) {
      const base = this.getBaseFileName(filePath, "pages");
      savePath = await API.selectSaveFile(`${base}_extracted.pdf`, "pdf");
      if (!savePath) return { success: false, error: "Save path not selected" };
    }
    this.showLoading(I18N.t("processing", "Processing..."));
    try {
      const res = await API.extractPdfPages(filePath, pageNumbers, savePath);
      return res;
    } finally {
      this.hideLoading();
    }
  },

  async deletePdfPages(filePath, pageNumbers, savePath = "") {
    if (!filePath || !pageNumbers || pageNumbers.length === 0) return { success: false, error: "Invalid parameters" };
    if (!savePath) {
      const base = this.getBaseFileName(filePath, "pages");
      savePath = await API.selectSaveFile(`${base}_deleted.pdf`, "pdf");
      if (!savePath) return { success: false, error: "Save path not selected" };
    }
    this.showLoading(I18N.t("processing", "Processing..."));
    try {
      const res = await API.deletePdfPages(filePath, pageNumbers, savePath);
      return res;
    } finally {
      this.hideLoading();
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
    // Natural-sort only on the first add; a later add must not undo the
    // user's manual drag reorder of this list.
    const wasEmpty = this.state.img2pdfFiles.length === 0;
    paths.forEach(p => {
      if (!p) return;
      const ext = p.toLowerCase();
      if ((ext.endsWith('.jpg') || ext.endsWith('.jpeg') || ext.endsWith('.png') || ext.endsWith('.webp')) && !this.state.img2pdfFiles.includes(p)) {
        this.state.img2pdfFiles.push(p);
      }
    });
    if (wasEmpty) this.naturalSortFiles(this.state.img2pdfFiles);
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
      const safeFileName = this.escapeHTML(file.split(/[\\/]/).pop());
      const safeFilePath = this.escapeHTML(file);
      const div = document.createElement('div');
      div.className = 'file-item';
      div.draggable = true;
      div.dataset.index = index;

      div.innerHTML = `
        <div class="file-info">
          <div class="drag-handle" title="Reorder">⋮⋮</div>
          <div class="file-icon">IMG</div>
          <div class="file-details">
            <h4>${safeFileName}</h4>
            <p>${safeFilePath}</p>
          </div>
        </div>
        <div class="file-item-actions">
          <button class="btn btn-danger btn-sm" onclick="App.removeImg2PdfFile(${index})">${removeBtnText}</button>
        </div>
      `;

      div.addEventListener('dragstart', (e) => {
        this._draggedImg2PdfIndex = index;
        e.dataTransfer.effectAllowed = 'move';
        try {
          e.dataTransfer.setData('text/plain', index.toString());
        } catch (err) {}
        div.classList.add('dragging');
      });

      div.addEventListener('dragend', () => {
        this._draggedImg2PdfIndex = null;
        container.querySelectorAll('.file-item').forEach(c => {
          c.classList.remove('dragging', 'drag-over');
        });
      });

      div.addEventListener('dragover', (e) => {
        e.preventDefault();
        e.stopPropagation();
        e.dataTransfer.dropEffect = 'move';
        div.classList.add('drag-over');
      });

      div.addEventListener('dragenter', (e) => {
        e.preventDefault();
        div.classList.add('drag-over');
      });

      div.addEventListener('dragleave', () => {
        div.classList.remove('drag-over');
      });

      div.addEventListener('drop', (e) => {
        e.preventDefault();
        e.stopPropagation();
        div.classList.remove('drag-over');

        let fromIndex = this._draggedImg2PdfIndex;
        if (fromIndex === null || fromIndex === undefined) {
          const rawIndex = e.dataTransfer.getData('text/plain');
          fromIndex = parseInt(rawIndex, 10);
        }

        const toIndex = index;
        if (!isNaN(fromIndex) && fromIndex >= 0 && fromIndex < this.state.img2pdfFiles.length && fromIndex !== toIndex) {
          const item = this.state.img2pdfFiles.splice(fromIndex, 1)[0];
          this.state.img2pdfFiles.splice(toIndex, 0, item);
          this.renderImg2PdfList();
        }
      });

      container.appendChild(div);
    });
  },

  removeImg2PdfFile(index) {
    const removed = this.state.img2pdfFiles.splice(index, 1)[0];
    this.releaseDroppedFiles(removed);
    this.renderImg2PdfList();
  },

  async processImg2Pdf() {
    if (this.state._operationInProgress) return;
    if (this.state.img2pdfFiles.length === 0) return;

    this.state._operationInProgress = true;
    try {
      const base = this.getBaseFileName(this.state.img2pdfFiles[0], "images");
      const savePath = await API.selectSaveFile(`${base}_converted.pdf`, "pdf");
      if (!savePath) return;

      this.showLoading(I18N.t("processing", "Processing..."));
      const res = await API.imagesToPdf(this.state.img2pdfFiles, savePath);

      if (res && res.success) {
        this.toast(I18N.t("img2pdf_success", "Images converted to PDF!"), "success");
        const consumed = this.state.img2pdfFiles;
        this.state.img2pdfFiles = [];
        this.releaseDroppedFiles(consumed);
        this.renderImg2PdfList();
      } else {
        this.toast(`${I18N.t('error', 'Error')}: ${res ? res.error : 'Bilinmeyen hata'}`, "error");
      }
    } finally {
      this.hideLoading();
      this.state._operationInProgress = false;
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
    const ok = await this.renderSelectedFileBox('table', path, 'selectTableFile', () => this.state.tableFile === path);
    if (!ok) {
      this.state.tableFile = null;
      return;
    }
    // Stale-load guard: a "Temizle" during the async render has cleared the
    // selection; don't re-open the options card for a now-cleared file.
    if (this.state.tableFile === path) {
      document.getElementById('card-table-opts').style.display = 'block';
    }
  },

  async processExtractTables() {
    if (this.state._operationInProgress) return;
    if (!this.state.tableFile) return;

    this.state._operationInProgress = true;
    try {
      const base = this.getBaseFileName(this.state.tableFile, "table");
      const savePath = await API.selectSaveFile(`${base}_tables.xlsx`, "excel");
      if (!savePath) return;

      const pages = document.getElementById('table-pages').value;

      this.showLoading(I18N.t("table_in_progress", "Extracting tables..."));
      const res = await API.extractTables(this.state.tableFile, savePath, pages);

      if (res && res.success) {
        this.toast(I18N.t("table_success", "Tables extracted successfully!"), "success");
      } else {
        this.toast(`${I18N.t('error', 'Error')}: ${res ? res.error : 'Bilinmeyen hata'}`, "error");
      }
    } finally {
      this.hideLoading();
      this.state._operationInProgress = false;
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
    const ok = await this.renderSelectedFileBox('compress', path, 'selectCompressFile', () => this.state.compressFile === path);
    if (!ok) {
      this.state.compressFile = null;
      return;
    }
    // Stale-load guard: a "Temizle" during the async render has cleared the
    // selection; don't re-open the options card for a now-cleared file.
    if (this.state.compressFile === path) {
      document.getElementById('card-compress-opts').style.display = 'block';
    }
  },

  async processCompress() {
    if (this.state._operationInProgress) return;
    if (!this.state.compressFile) return;

    this.state._operationInProgress = true;
    try {
      const base = this.getBaseFileName(this.state.compressFile, "compressed");
      const savePath = await API.selectSaveFile(`${base}_compressed.pdf`, "pdf");
      if (!savePath) return;

      const quality = document.getElementById('compress-quality').value;

      this.showLoading(I18N.t("compressing", "Compressing PDF..."));
      const res = await API.compressPdf(this.state.compressFile, savePath, quality);

      if (res && res.success) {
        const savings = (typeof res.savings_pct === 'number' && isFinite(res.savings_pct)) ? res.savings_pct : 0;
        if (savings < 0) {
          const grown = Math.abs(savings);
          this.toast(`${I18N.t('compress_grew', 'Compression increased the file size!')} ${grown.toFixed(1)}% ${I18N.t('bigger', 'bigger.')}`, "warning");
        } else {
          this.toast(`${I18N.t('compress_success', 'PDF Compressed!')} Savings: %${savings}`, "success");
        }
      } else {
        this.toast(`${I18N.t('error', 'Error')}: ${res ? res.error : 'Bilinmeyen hata'}`, "error");
      }
    } finally {
      this.hideLoading();
      this.state._operationInProgress = false;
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
    const ok = await this.renderSelectedFileBox('watermark', path, 'selectWatermarkFile', () => this.state.watermarkFile === path);
    if (!ok) {
      this.state.watermarkFile = null;
      return;
    }
    // Stale-load guard: a "Temizle" during the async render has cleared the
    // selection; don't re-open the options card for a now-cleared file.
    if (this.state.watermarkFile === path) {
      document.getElementById('card-watermark-opts').style.display = 'block';
    }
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
    if (this.state._operationInProgress) return;
    if (!this.state.watermarkFile) return;

    this.state._operationInProgress = true;
    try {
      const type = document.getElementById('wm-type').value;

      const base = this.getBaseFileName(this.state.watermarkFile, "watermarked");
      let res;
      if (type === 'image') {
        const imagePath = document.getElementById('wm-image-path').value || this.state.watermarkImagePath;
        if (!imagePath) {
          this.toast(I18N.t("wm_image_empty", "Lütfen bir filigran görseli seçin."), "warning");
          return;
        }
        const savePath = await API.selectSaveFile(`${base}_watermarked.pdf`, "pdf");
        if (!savePath) return;

        const opacityInput = parseFloat(document.getElementById('wm-opacity').value);
        const angleInput = parseInt(document.getElementById('wm-angle').value);
        const opacity = Number.isFinite(opacityInput) ? opacityInput : 0.3;
        const angle = Number.isNaN(angleInput) ? 0 : angleInput;

        this.showLoading(I18N.t("processing", "Processing..."));
        res = await API.addImageWatermark(this.state.watermarkFile, savePath, imagePath, opacity, angle);
      } else {
        const text = document.getElementById('wm-text').value;
        if (!text.trim()) {
          this.toast(I18N.t("wm_text_empty", "Lütfen filigran metni girin."), "warning");
          return;
        }
        const savePath = await API.selectSaveFile(`${base}_watermarked.pdf`, "pdf");
        if (!savePath) return;

        const opacityInput = parseFloat(document.getElementById('wm-opacity').value);
        const angleInput = parseInt(document.getElementById('wm-angle').value);
        const fontInput = parseInt(document.getElementById('wm-font-size').value);
        const opacity = Number.isFinite(opacityInput) ? opacityInput : 0.3;
        const angle = Number.isNaN(angleInput) ? 45 : angleInput;
        const fontSize = Number.isNaN(fontInput) ? 48 : fontInput;
        const color = document.getElementById('wm-color').value || "#888888";
        const mode = document.getElementById('wm-mode').value || "center";

        this.showLoading(I18N.t("processing", "Processing..."));
        res = await API.addTextWatermark(this.state.watermarkFile, savePath, text, fontSize, opacity, angle, color, mode);
      }

      if (res && res.success) {
        this.toast(I18N.t("wm_success", "Watermark applied successfully!"), "success");
        if (res.warnings && res.warnings.length > 0) {
          this.toast(res.warnings.join(" "), "warning");
        }
      } else {
        this.toast(`${I18N.t('error', 'Error')}: ${res ? res.error : 'Bilinmeyen hata'}`, "error");
      }
    } finally {
      this.hideLoading();
      this.state._operationInProgress = false;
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

    this.state._loadingInFlight++;
    this.state.metadataFile = path;

    // isCurrent guard: a stale load's render must neither overwrite nor hide
    // the box of a newer selection (see the stale-cleanup race).
    const ok = await this.renderSelectedFileBox('metadata', path, 'selectMetadataFile', () => this.state.metadataFile === path);

    // Stale-load guard scoped to the metadata view (independent from the page
    // editor's loads): a newer selection or a "Temizle" supersedes us.
    if (this.state.metadataFile !== path) {
      this.state._loadingInFlight--;
      if (this.state.metadataFile === null) {
        this.renderSelectedFileBox('metadata', null, 'selectMetadataFile');
      }
      return;
    }

    // The file could not be read at all (getPdfInfo failed): renderSelectedFileBox
    // already reverted the box and toasted the error. Clear the selection so a
    // later "Save" cannot target a path that was never valid.
    if (!ok) {
      this.state._loadingInFlight--;
      this.state.metadataFile = null;
      return;
    }

    this.showLoading(I18N.t("processing", "Processing..."));
    let res;
    try {
      res = await API.getMetadata(path);
    } finally {
      this.state._loadingInFlight--;
      if (this.state._loadingInFlight === 0) {
        this.hideLoading();
      }
    }
    if (this.state.metadataFile !== path) {
      if (this.state.metadataFile === null) {
        this.renderSelectedFileBox('metadata', null, 'selectMetadataFile');
      }
      return;
    }

    if (res && res.success) {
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
      // Clear stale state so a subsequent "Save Metadata" cannot write
      // old metadata to the new (failed) file path.
      this.state.metadataFile = null;
      document.getElementById('meta-title').value = '';
      document.getElementById('meta-author').value = '';
      document.getElementById('meta-subject').value = '';
      document.getElementById('meta-keywords').value = '';
      document.getElementById('meta-creator').value = '';
      document.getElementById('card-metadata-opts').style.display = 'none';
      // Also hide the file box: it still claims the failed file is selected,
      // leaving a false "selected file" UI and dead Save/Clear buttons.
      this.renderSelectedFileBox('metadata', null, 'selectMetadataFile');
      this.toast(`${I18N.t('error', 'Error')}: ${res ? res.error : 'Bilinmeyen hata'}`, "error");
    }
  },

  async processSaveMetadata() {
    if (this.state._operationInProgress) return;
    if (!this.state.metadataFile) return;

    this.state._operationInProgress = true;
    try {
      const base = this.getBaseFileName(this.state.metadataFile, "metadata");
      const savePath = await API.selectSaveFile(`${base}_metadata.pdf`, "pdf");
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

      if (res && res.success) {
        this.toast(I18N.t("meta_updated", "Metadata updated successfully!"), "success");
      } else {
        this.toast(`${I18N.t('error', 'Error')}: ${res ? res.error : 'Bilinmeyen hata'}`, "error");
      }
    } finally {
      this.hideLoading();
      this.state._operationInProgress = false;
    }
  },

  async processClearMetadata() {
    if (this.state._operationInProgress) return;
    if (!this.state.metadataFile) return;

    this.state._operationInProgress = true;
    try {
      const base = this.getBaseFileName(this.state.metadataFile, "metadata");
      const savePath = await API.selectSaveFile(`${base}_metadata_cleared.pdf`, "pdf");
      if (!savePath) return;

      this.showLoading(I18N.t("processing", "Processing..."));
      const res = await API.clearMetadata(this.state.metadataFile, savePath);

      if (res && res.success) {
        document.getElementById('meta-title').value = '';
        document.getElementById('meta-author').value = '';
        document.getElementById('meta-subject').value = '';
        document.getElementById('meta-keywords').value = '';
        document.getElementById('meta-creator').value = '';
        this.toast(I18N.t("meta_cleared", "Metadata cleared successfully!"), "success");
      } else {
        this.toast(`${I18N.t('error', 'Error')}: ${res ? res.error : 'Bilinmeyen hata'}`, "error");
      }
    } finally {
      this.hideLoading();
      this.state._operationInProgress = false;
    }
  },

  // ── UI Utilities ──
  releaseDroppedFiles(paths) {
    const list = Array.isArray(paths) ? paths : [paths];
    list.forEach(p => {
      if (p) API.releaseDroppedFile(p);
    });
  },

  naturalSortFiles(paths) {
    if (!Array.isArray(paths) || paths.length < 2) return paths;
    const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: 'base' });
    return paths.sort((a, b) => {
      const nameA = String(a).split(/[/\\]/).pop() || String(a);
      const nameB = String(b).split(/[/\\]/).pop() || String(b);
      return collator.compare(nameA, nameB);
    });
  },

  getBaseFileName(filePath, fallback = "document") {
    if (!filePath) return fallback;
    const pathStr = (typeof filePath === 'object' && filePath.path) ? filePath.path : String(filePath);
    const name = pathStr.split(/[/\\]/).pop();
    if (!name) return fallback;
    // Only the file's own name survives here: dropped files keep their original
    // name (the 8-hex uuid lives in the drop subdirectory, not in the filename),
    // so a real file like "a1b2c3d4_report.pdf" must NOT lose its prefix.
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
  },

  escapeHTML(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  }
};

// Initialize App when DOM ready
document.addEventListener('DOMContentLoaded', () => App.init());
