/* Interactive Leonardo Model-to-Drawing Overlay Compare Lab */
(() => {
  const STATIC_BASE = "../../_static/leonardo_compare";
  const IMG_BASE = "../../_images";

  function mountLeonardoCompareLab() {
    const root = document.getElementById("leonardoCompareLab");
    if (!root) return;

    root.innerHTML = `
      <div class="lc-lab">
        <div class="lc-controls">
          <div class="lc-group">
            <span class="lc-lbl">Filter:</span>
            <button type="button" class="lc-btn cyan active" data-filter="all">All (60)</button>
            <button type="button" class="lc-btn cyan" data-filter="pilot">Calibrated Pilot (12)</button>
            <button type="button" class="lc-btn cyan" data-filter="platonic">Platonic (10)</button>
            <button type="button" class="lc-btn cyan" data-filter="archimedean">Archimedean (12)</button>
            <button type="button" class="lc-btn cyan" data-filter="solidum">Solidum</button>
            <button type="button" class="lc-btn cyan" data-filter="vacuum">Vacuum</button>
          </div>

          <div class="lc-group">
            <span class="lc-lbl">Witness:</span>
            <button type="button" class="lc-btn active" data-witness="1498">1498 Watercolor</button>
            <button type="button" class="lc-btn" data-witness="1509">1509 Woodcut</button>
            <button type="button" class="lc-btn" data-witness="1498_vs_1509">1498 vs 1509</button>
          </div>

          <div class="lc-group">
            <span class="lc-lbl">Mode:</span>
            <button type="button" class="lc-btn active" data-global-mode="wipe">&#8644; Swipe</button>
            <button type="button" class="lc-btn" data-global-mode="onion">&#9673; Onion Skin</button>
            <button type="button" class="lc-btn" data-global-mode="flip">&#8645; Flip</button>
            <button type="button" class="lc-btn" data-global-mode="split">&#9636; Side-by-Side</button>
          </div>

          <div class="lc-group">
            <span class="lc-lbl">Vector Layers:</span>
            <button type="button" class="lc-btn cyan active" data-layer-toggle="front-edges">Front Edges</button>
            <button type="button" class="lc-btn cyan" data-layer-toggle="back-edges">Back Edges</button>
            <button type="button" class="lc-btn cyan active" data-layer-toggle="faces">Faces</button>
          </div>

          <div class="lc-group" id="lcSliderWrap">
            <div class="lc-slider-wrap">
              <span id="lcSliderLabel">Swipe %</span>
              <input id="lcGlobalSlider" type="range" min="0" max="100" value="55" />
              <span id="lcSliderVal">55%</span>
            </div>
          </div>

          <div class="lc-group" id="lcBlendWrap" style="display:none;">
            <span class="lc-lbl">Blend:</span>
            <button type="button" class="lc-btn active" data-blend="normal">Normal</button>
            <button type="button" class="lc-btn" data-blend="difference">Difference</button>
            <button type="button" class="lc-btn" data-blend="multiply">Multiply</button>
          </div>

          <div class="lc-group" id="lcFlipWrap" style="display:none;">
            <button type="button" class="lc-btn" id="lcFlipAllBtn">Toggle Overlay [Space]</button>
            <button type="button" class="lc-btn cyan" id="lcAutoFlipBtn">Auto-Flip Off</button>
          </div>
        </div>

        <div class="lc-grid" id="lcCardsGrid">
          <div style="padding:24px;text-align:center;color:#94a3b8;">Loading Leonardo polyhedra pose manifest from <code>poses.json</code>...</div>
        </div>
      </div>

      <div class="lc-lightbox" id="lcLightbox">
        <div class="lc-lb-hdr">
          <strong id="lcLbTitle">Full-Resolution Plate Inspection</strong>
          <button type="button" class="lc-btn" id="lcLbClose">&#10005; Close [Esc]</button>
        </div>
        <div class="lc-lb-grid">
          <div class="lc-lb-pane"><img id="lcLbLeft" alt="Manuscript Witness" /><span class="lc-badge lc-badge-left" id="lcLbLeftLbl">1498 Watercolor</span></div>
          <div class="lc-lb-pane">
            <img id="lcLbRight" alt="Registered Overlay Witness" />
            <div class="lc-overlay-host" id="lcLbOverlay"></div>
            <span class="lc-badge lc-badge-left" id="lcLbRightLbl">Vector Model Overlay</span>
          </div>
        </div>
      </div>
    `;

    let allPlates = [];
    let activeFilter = "all";
    let witnessMode = "1498";
    let globalMode = "wipe";
    let sliderVal = 55;
    let onionBlend = "normal";
    let flipShowOverlay = true;
    let autoFlipTimer = null;
    const activeLayers = {
      "front-edges": true,
      "back-edges": false,
      faces: true,
    };
    const svgCache = new Map();

    const grid = document.getElementById("lcCardsGrid");
    const slider = document.getElementById("lcGlobalSlider");
    const sliderValEl = document.getElementById("lcSliderVal");
    const sliderLabel = document.getElementById("lcSliderLabel");
    const sliderWrap = document.getElementById("lcSliderWrap");
    const blendWrap = document.getElementById("lcBlendWrap");
    const flipWrap = document.getElementById("lcFlipWrap");

    function getUrls(p) {
      const msUrl = `${IMG_BASE}/${p.ms_file}`;
      const woodUrl = `${IMG_BASE}/${p.woodcut_file}`;
      const ovUrl = `${STATIC_BASE}/${p.overlay_svg}`;
      const platePageUrl = `../de_divina_proportione/${p.unit}/en.html`;
      return { msUrl, woodUrl, ovUrl, platePageUrl };
    }

    function applyLayerVisibility(svgEl) {
      if (!svgEl) return;
      ["front-edges", "back-edges", "faces", "vertices"].forEach(layerName => {
        const g = svgEl.querySelector(`[data-layer="${layerName}"]`);
        if (g) {
          const on = layerName === "vertices" ? activeLayers["front-edges"] : Boolean(activeLayers[layerName]);
          g.style.display = on ? "" : "none";
        }
      });
    }

    async function injectOverlaySvg(hostEl, ovUrl) {
      if (!hostEl) return;
      try {
        let svgText = svgCache.get(ovUrl);
        if (!svgText) {
          const resp = await fetch(ovUrl);
          if (!resp.ok) return;
          svgText = await resp.text();
          svgCache.set(ovUrl, svgText);
        }
        const doc = new DOMParser().parseFromString(svgText, "image/svg+xml");
        const svgEl = doc.documentElement;
        if (!svgEl || svgEl.nodeName.toLowerCase() !== "svg") return;
        svgEl.setAttribute("preserveAspectRatio", "xMidYMid meet");
        applyLayerVisibility(svgEl);
        hostEl.innerHTML = "";
        hostEl.appendChild(document.importNode(svgEl, true));
      } catch (_err) {
        // Ignore network/offline missing asset
      }
    }

    function refreshAllOverlayLayers() {
      document.querySelectorAll(".lc-overlay-host svg").forEach(applyLayerVisibility);
    }

    function renderStageHtml(card, p, mode) {
      const { msUrl, woodUrl, ovUrl } = getUrls(p);
      const w = p.width_px || 1290;
      const h = p.height_px || 1820;

      const baseImg = witnessMode === "1509" ? woodUrl : msUrl;
      const baseLbl = witnessMode === "1509" ? "1509 Venice Woodcut" : "1498 Milan Watercolor (Ms. l.e. 210)";
      const overImg = witnessMode === "1498_vs_1509" ? woodUrl : baseImg;
      const overLbl = witnessMode === "1498_vs_1509" ? "1509 Venice Woodcut + Model" : `${baseLbl} + 3D Vector Model`;

      card.dataset.baseImg = baseImg;
      card.dataset.overImg = overImg;
      card.dataset.baseLbl = baseLbl;
      card.dataset.overLbl = overLbl;
      card.dataset.ovUrl = ovUrl;
      card.dataset.mode = mode;

      const stage = card.querySelector(".lc-stage");
      stage.style.aspectRatio = `${w} / ${h}`;

      if (mode === "wipe") {
        stage.className = "lc-stage lc-stage-wipe";
        stage.innerHTML = `
          <img class="lc-img-base" src="${overImg}" alt="${p.title_en} Overlay" />
          <div class="lc-overlay-host" data-ov-host="1"></div>
          <div class="lc-clip" style="clip-path: polygon(0 0, ${sliderVal}% 0, ${sliderVal}% 100%, 0 100%);">
            <img src="${baseImg}" alt="${p.title_en} Drawing" />
          </div>
          <div class="lc-wipe-divider" style="left:${sliderVal}%;"><div class="lc-wipe-handle">&#8644;</div></div>
          <span class="lc-badge lc-badge-left">${baseLbl}</span>
          <span class="lc-badge lc-badge-right">${overLbl}</span>
        `;
      } else if (mode === "onion") {
        stage.className = `lc-stage lc-stage-onion blend-${onionBlend}`;
        stage.innerHTML = `
          <img class="lc-img-base" src="${baseImg}" alt="${p.title_en} Drawing" />
          <div class="lc-overlay-layer" style="opacity:${sliderVal / 100};">
            ${witnessMode === "1498_vs_1509" ? `<img src="${overImg}" alt="${p.title_en} Woodcut" />` : ""}
            <div class="lc-overlay-host" data-ov-host="1"></div>
          </div>
          <span class="lc-badge lc-badge-left">${baseLbl}</span>
          <span class="lc-badge lc-badge-right">Overlay: ${sliderVal}% (${onionBlend})</span>
        `;
      } else if (mode === "flip") {
        const showOv = card.dataset.flipOverlay ? card.dataset.flipOverlay === "1" : flipShowOverlay;
        stage.className = "lc-stage lc-stage-flip";
        stage.innerHTML = `
          <img class="lc-img-base" src="${baseImg}" style="opacity:${showOv && witnessMode === "1498_vs_1509" ? 0 : 1};" alt="${p.title_en} Drawing" />
          <div class="lc-overlay-layer" style="opacity:${showOv ? 1 : 0};">
            ${witnessMode === "1498_vs_1509" ? `<img src="${overImg}" alt="${p.title_en} Woodcut" />` : ""}
            <div class="lc-overlay-host" data-ov-host="1"></div>
          </div>
          <span class="lc-badge lc-badge-top">Click Image or Press [Space] to Flip</span>
          <span class="lc-badge lc-badge-left">${showOv ? overLbl : baseLbl}</span>
        `;
      } else {
        stage.className = "lc-stage lc-stage-split";
        stage.innerHTML = `
          <div class="lc-split-pane">
            <img src="${baseImg}" alt="${p.title_en} Drawing" />
            <span class="lc-badge lc-badge-left">${baseLbl}</span>
          </div>
          <div class="lc-split-pane">
            <img src="${overImg}" alt="${p.title_en} Overlay" />
            <div class="lc-overlay-host" data-ov-host="1"></div>
            <span class="lc-badge lc-badge-left">${overLbl}</span>
          </div>
        `;
      }

      stage.querySelectorAll("[data-ov-host]").forEach(host => {
        injectOverlaySvg(host, ovUrl);
      });
    }

    function wireStagePointer(card, p) {
      const stage = card.querySelector(".lc-stage");
      const mode = card.dataset.mode;
      if (mode === "wipe") {
        let down = false;
        const move = clientX => {
          const rect = stage.getBoundingClientRect();
          const pct = Math.max(0, Math.min(100, ((clientX - rect.left) / Math.max(1, rect.width)) * 100));
          const clip = stage.querySelector(".lc-clip");
          const div = stage.querySelector(".lc-wipe-divider");
          if (clip) clip.style.clipPath = `polygon(0 0, ${pct}% 0, ${pct}% 100%, 0 100%)`;
          if (div) div.style.left = `${pct}%`;
        };
        stage.onpointerdown = e => {
          down = true;
          stage.setPointerCapture(e.pointerId);
          move(e.clientX);
        };
        stage.onpointermove = e => { if (down) move(e.clientX); };
        stage.onpointerup = () => { down = false; };
        stage.onclick = null;
      } else if (mode === "flip") {
        stage.onpointerdown = null;
        stage.onclick = () => {
          const cur = card.dataset.flipOverlay ? card.dataset.flipOverlay === "1" : flipShowOverlay;
          card.dataset.flipOverlay = cur ? "0" : "1";
          renderStageHtml(card, p, "flip");
          wireStagePointer(card, p);
        };
      } else if (mode === "split") {
        stage.onpointerdown = null;
        stage.querySelectorAll(".lc-split-pane").forEach(pane => {
          pane.onclick = () => {
            document.getElementById("lcLbTitle").textContent = `Plate ${String(p.plate_num).padStart(2, "0")} (${p.ms_roman}) — ${p.title_en}`;
            document.getElementById("lcLbLeft").src = card.dataset.baseImg;
            document.getElementById("lcLbRight").src = card.dataset.overImg;
            document.getElementById("lcLbLeftLbl").textContent = card.dataset.baseLbl;
            document.getElementById("lcLbRightLbl").textContent = card.dataset.overLbl;
            injectOverlaySvg(document.getElementById("lcLbOverlay"), card.dataset.ovUrl);
            document.getElementById("lcLightbox").classList.add("open");
          };
        });
      } else {
        stage.onpointerdown = null;
        stage.onclick = null;
      }
    }

    function wireCardEvents(card, p) {
      card.querySelectorAll("[data-card-mode]").forEach(btn => {
        btn.addEventListener("click", () => {
          card.querySelectorAll("[data-card-mode]").forEach(b => b.classList.remove("active"));
          btn.classList.add("active");
          renderStageHtml(card, p, btn.dataset.cardMode);
          wireStagePointer(card, p);
        });
      });
      wireStagePointer(card, p);
    }

    function filterPlates(plates) {
      return plates.filter(p => {
        if (activeFilter === "pilot") return Boolean(p.is_pilot);
        if (activeFilter === "platonic") return p.category === "platonic";
        if (activeFilter === "archimedean") return p.category === "archimedean";
        if (activeFilter === "solidum") return p.mode === "solidum";
        if (activeFilter === "vacuum") return p.mode === "vacuum";
        return true;
      });
    }

    function renderGrid() {
      const filtered = filterPlates(allPlates);
      grid.innerHTML = "";
      filtered.forEach(p => {
        const c = p.camera || {};
        const m = p.metrics || {};
        const { platePageUrl } = getUrls(p);
        const isCal = p.status === "calibrated";
        const card = document.createElement("article");
        card.className = `lc-card${p.is_pilot ? " is-pilot" : ""}`;
        card.id = `plate-${String(p.plate_num).padStart(2, "0")}`;
        card.innerHTML = `
          <div class="lc-card-hdr">
            <div>
              <h3 class="lc-card-title">
                Plate ${String(p.plate_num).padStart(2, "0")} (${p.ms_roman}) &mdash; ${p.title_en}
                <span class="lc-pill ${isCal ? "calibrated" : ""}">${isCal ? "Calibrated" : "Baseline"}</span>
              </h3>
              <div class="lc-card-meta">
                <em>${p.title_latin}</em> &middot; yaw ${Number(c.yaw_deg).toFixed(1)}&deg; / pitch ${Number(c.pitch_deg).toFixed(1)}&deg; / roll ${Number(c.roll_deg).toFixed(1)}&deg;
                &middot; Chamfer ${Number(m.chamfer_px || 0).toFixed(1)} px (${(Number(m.edge_overlap || 0) * 100).toFixed(0)}%)
              </div>
            </div>
            <div class="lc-card-actions">
              <button type="button" class="lc-btn ${globalMode === "wipe" ? "active" : ""}" data-card-mode="wipe">Swipe</button>
              <button type="button" class="lc-btn ${globalMode === "onion" ? "active" : ""}" data-card-mode="onion">Onion</button>
              <button type="button" class="lc-btn ${globalMode === "flip" ? "active" : ""}" data-card-mode="flip">Flip</button>
              <button type="button" class="lc-btn ${globalMode === "split" ? "active" : ""}" data-card-mode="split">Side</button>
            </div>
          </div>
          <div class="lc-stage"></div>
          <div class="lc-card-foot">
            <span>Ms. l.e. 210 f. ${p.ms_folio} &middot; 1509 f. ${p.folio}</span>
            <a href="${platePageUrl}">Open Codex Plate &rarr;</a>
          </div>
        `;
        grid.appendChild(card);
        card._plate = p;
        renderStageHtml(card, p, globalMode);
        wireCardEvents(card, p);
      });
    }

    function syncGlobalToolbar() {
      sliderWrap.style.display = (globalMode === "wipe" || globalMode === "onion") ? "flex" : "none";
      blendWrap.style.display = globalMode === "onion" ? "flex" : "none";
      flipWrap.style.display = globalMode === "flip" ? "flex" : "none";
      sliderLabel.textContent = globalMode === "onion" ? "Overlay %" : "Swipe %";
    }

    root.querySelectorAll("[data-filter]").forEach(btn => {
      btn.addEventListener("click", () => {
        root.querySelectorAll("[data-filter]").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        activeFilter = btn.dataset.filter;
        renderGrid();
      });
    });

    root.querySelectorAll("[data-witness]").forEach(btn => {
      btn.addEventListener("click", () => {
        root.querySelectorAll("[data-witness]").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        witnessMode = btn.dataset.witness;
        renderGrid();
      });
    });

    root.querySelectorAll("[data-global-mode]").forEach(btn => {
      btn.addEventListener("click", () => {
        root.querySelectorAll("[data-global-mode]").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        globalMode = btn.dataset.globalMode;
        syncGlobalToolbar();
        renderGrid();
      });
    });

    root.querySelectorAll("[data-layer-toggle]").forEach(btn => {
      btn.addEventListener("click", () => {
        const layerName = btn.dataset.layerToggle;
        activeLayers[layerName] = !activeLayers[layerName];
        btn.classList.toggle("active", activeLayers[layerName]);
        refreshAllOverlayLayers();
      });
    });

    slider.addEventListener("input", e => {
      sliderVal = parseInt(e.target.value, 10);
      sliderValEl.textContent = `${sliderVal}%`;
      document.querySelectorAll(".lc-card").forEach(card => {
        const mode = card.dataset.mode;
        const stage = card.querySelector(".lc-stage");
        if (mode === "wipe") {
          const clip = stage.querySelector(".lc-clip");
          const div = stage.querySelector(".lc-wipe-divider");
          if (clip) clip.style.clipPath = `polygon(0 0, ${sliderVal}% 0, ${sliderVal}% 100%, 0 100%)`;
          if (div) div.style.left = `${sliderVal}%`;
        } else if (mode === "onion") {
          const ov = stage.querySelector(".lc-overlay-layer");
          const badge = stage.querySelector(".lc-badge-right");
          if (ov) ov.style.opacity = String(sliderVal / 100);
          if (badge) badge.textContent = `Overlay: ${sliderVal}% (${onionBlend})`;
        }
      });
    });

    root.querySelectorAll("[data-blend]").forEach(btn => {
      btn.addEventListener("click", () => {
        root.querySelectorAll("[data-blend]").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        onionBlend = btn.dataset.blend;
        document.querySelectorAll(".lc-card").forEach(card => {
          if (card.dataset.mode === "onion") renderStageHtml(card, card._plate, "onion");
        });
      });
    });

    function toggleAllFlip() {
      flipShowOverlay = !flipShowOverlay;
      document.querySelectorAll(".lc-card").forEach(card => {
        if (card.dataset.mode === "flip") {
          delete card.dataset.flipOverlay;
          renderStageHtml(card, card._plate, "flip");
          wireStagePointer(card, card._plate);
        }
      });
    }

    document.getElementById("lcFlipAllBtn").addEventListener("click", toggleAllFlip);
    document.getElementById("lcAutoFlipBtn").addEventListener("click", e => {
      if (autoFlipTimer) {
        clearInterval(autoFlipTimer);
        autoFlipTimer = null;
        e.target.textContent = "Auto-Flip Off";
        e.target.classList.remove("active");
      } else {
        autoFlipTimer = setInterval(toggleAllFlip, 1150);
        e.target.textContent = "Auto-Flip On";
        e.target.classList.add("active");
      }
    });

    document.getElementById("lcLbClose").addEventListener("click", () => {
      document.getElementById("lcLightbox").classList.remove("open");
    });
    document.getElementById("lcLightbox").addEventListener("click", e => {
      if (e.target.id === "lcLightbox") e.target.classList.remove("open");
    });

    window.addEventListener("keydown", e => {
      if (e.key === "Escape") {
        document.getElementById("lcLightbox").classList.remove("open");
      } else if (e.code === "Space" && globalMode === "flip") {
        e.preventDefault();
        toggleAllFlip();
      }
    });

    fetch(`${STATIC_BASE}/poses.json?_ts=${Date.now()}`, { cache: "no-store" })
      .then(r => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then(data => {
        allPlates = Array.isArray(data && data.plates) ? data.plates : [];
        syncGlobalToolbar();
        renderGrid();
      })
      .catch(err => {
        grid.innerHTML = `<div style="padding:24px;color:#fca5a5;">Failed to load poses.json: ${String(err)}</div>`;
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountLeonardoCompareLab);
  } else {
    mountLeonardoCompareLab();
  }
})();
