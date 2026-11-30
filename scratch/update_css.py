css_snippet = """
/* ==========================================================================
   Climate Background Layer Styles
   ========================================================================== */

.climate-subnav-bar {
  position: absolute;
  top: 60px;
  left: 20px;
  z-index: 450;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  pointer-events: auto;
  max-width: calc(100vw - 40px);
}

.climate-options-group {
  display: flex;
  flex-shrink: 0;
  gap: 4px;
  background: rgba(255, 255, 255, 0.96);
  padding: 4px 6px;
  border-radius: var(--radius-full);
  box-shadow: var(--shadow-md);
  border: 1px solid var(--hairline);
  white-space: nowrap;
  max-width: 100%;
  overflow-x: auto;
  scrollbar-width: thin;
}

.climate-opt-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 12px;
  border-radius: var(--radius-full);
  border: 1px solid transparent;
  background: transparent;
  font-family: var(--font-sans);
  font-size: 11.5px;
  font-weight: 600;
  color: var(--charcoal);
  cursor: pointer;
  transition: all 0.15s ease;
  white-space: nowrap;
}

.climate-opt-btn:hover {
  background: var(--surface-bone);
  color: var(--ink);
}

.climate-opt-btn.active {
  background: #0f766e;
  color: #ffffff;
  border-color: #0d9488;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.15);
}

.climate-opt-btn .opt-num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.08);
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 700;
}

.climate-opt-btn.active .opt-num {
  background: rgba(255, 255, 255, 0.25);
  color: #ffffff;
}

#climate-legend-container {
  position: absolute;
  bottom: 20px;
  right: 14px;
  z-index: 500;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 10px;
  pointer-events: auto;
  max-height: calc(100vh - 160px);
  overflow-y: auto;
  scrollbar-width: thin;
}

#climate-legend-card .legend-body {
  max-height: calc(100vh - 280px);
  overflow-y: auto;
  scrollbar-width: thin;
}

.legend-scale-climate {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin: 6px 0 8px 0;
}

.climate-legend-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 11px;
  color: var(--ink);
}

.climate-swatch {
  width: 16px;
  height: 10px;
  border-radius: 2px;
  border: 1px solid rgba(0, 0, 0, 0.15);
  flex-shrink: 0;
}

.climate-swatch.swatch-fit-hatch {
  background: repeating-linear-gradient(45deg,
      #f8fafc,
      #f8fafc 3px,
      #475569 3px,
      #475569 5px);
  border: 1px solid #334155;
}

.climate-swatch.swatch-coastal-dotted {
  background: #ffffff;
  border: 1.5px dashed #0284c7;
}

/* Plain-language explanation modal */
.climate-info-modal-backdrop {
  display: none;
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  background: rgba(15, 23, 42, 0.6);
  backdrop-filter: blur(4px);
  z-index: 2000;
  align-items: center;
  justify-content: center;
  padding: 20px;
}

.climate-info-modal-content {
  background: #ffffff;
  border-radius: var(--radius-lg, 12px);
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.2);
  max-width: 620px;
  width: 100%;
  max-height: 85vh;
  overflow-y: auto;
  padding: 24px;
  border: 1px solid var(--hairline);
}

.climate-info-modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #e2e8f0;
  padding-bottom: 12px;
  margin-bottom: 16px;
}

.climate-info-modal-header h3 {
  font-family: 'Bricolage Grotesque', sans-serif;
  font-size: 18px;
  color: #0f172a;
  margin: 0;
}

.climate-info-modal-close {
  background: none;
  border: none;
  font-size: 24px;
  line-height: 1;
  color: #64748b;
  cursor: pointer;
  padding: 0 4px;
}

.climate-info-modal-close:hover {
  color: #0f172a;
}

.climate-info-modal-body h4 {
  font-size: 13px;
  color: #0f766e;
  margin: 14px 0 4px 0;
  font-weight: 700;
}

.climate-info-modal-body p {
  font-size: 12px;
  color: #334155;
  line-height: 1.5;
  margin: 0 0 10px 0;
}

@media (max-width: 900px) {
  .climate-subnav-bar {
    position: relative;
    z-index: 450;
    margin: 6px 10px;
    max-width: calc(100vw - 20px);
  }
}
"""

style_path = r'C:\Users\rajch\Desktop\SEM 7\Dissertation\DASHBOARD\style.css'
with open(style_path, 'r', encoding='utf-8') as f:
    orig = f.read()

if '.climate-subnav-bar' not in orig:
    with open(style_path, 'a', encoding='utf-8') as f:
        f.write("\n" + css_snippet.strip() + "\n")
    print("Successfully appended climate styles to style.css")
else:
    print("Climate styles already present in style.css")
