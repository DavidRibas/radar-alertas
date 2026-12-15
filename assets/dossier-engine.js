/**
 * RadarAlertas — Motor Compartido de Dossier Pericial y Generación PDF Personalizada (v2.6 Editorial Light)
 * Usado por index.html (muestras gratis + Plan PRO), analizar.html y descarga-kit.html.
 */
(function (global) {
    'use strict';

    function ensureDossierStyles() {
        if (typeof document === 'undefined' || document.getElementById('radar-dossier-editorial-styles')) return;
        const st = document.createElement('style');
        st.id = 'radar-dossier-editorial-styles';
        st.textContent = `
            .dossier-root { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; color: var(--ink, #0F172A); }
            .dossier-badges-bar { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; }
            .dossier-score-pill, .dossier-deadline-pill {
                display: inline-flex; align-items: center; gap: 5px;
                padding: 5px 10px; border-radius: 6px; font-size: 0.78rem; font-weight: 600;
                border: 1px solid var(--border, #E2E8F0);
                background: var(--surface-subtle, #F1F5F9); color: var(--ink, #0F172A);
            }
            .dossier-score-pill { background: var(--info-bg, #EFF6FF); border-color: #BFDBFE; color: var(--primary, #1D4ED8); }
            .dossier-regimen-pill {
                display: inline-flex; align-items: center; gap: 5px;
                padding: 5px 10px; border-radius: 6px; font-size: 0.78rem; font-weight: 700;
                border: 1px solid #CBD5E1; background: #F1F5F9; color: #0F172A;
            }
            .dossier-regimen-pill.reg-lo2025 { background: #FEF3C7; border-color: #F59E0B; color: #92400E; }
            .dossier-regimen-pill.reg-pre2025 { background: #EFF6FF; border-color: #93C5FD; color: #1E40AF; }
            .dossier-regimen-pill.reg-aeat { background: #F3E8FF; border-color: #C084FC; color: #6B21A8; }
            .dossier-inv-tabs { display: flex; gap: 8px; margin-bottom: 10px; flex-wrap: wrap; }
            .dossier-inv-tab {
                flex: 1 1 140px; padding: 8px 10px; border-radius: 7px; font-size: 0.8rem; font-weight: 700; cursor: pointer;
                background: var(--surface-subtle, #F8FAFC); color: var(--ink, #0F172A); border: 1px solid var(--border-strong, #CBD5E1);
            }
            .dossier-inv-tab.active { background: var(--info-bg, #EFF6FF); border-color: var(--primary, #1D4ED8); color: var(--primary, #1D4ED8); }
            .dossier-inv-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 8px; margin-bottom: 10px; }
            .dossier-inv-field { display: flex; flex-direction: column; gap: 3px; font-size: 0.74rem; font-weight: 600; color: var(--text-muted, #64748B); }
            .dossier-inv-field input {
                padding: 7px 9px; border-radius: 6px; border: 1px solid var(--border-strong, #CBD5E1);
                background: var(--surface, #FFFFFF); color: var(--ink, #0F172A); font-size: 0.84rem; font-weight: 600;
                font-variant-numeric: tabular-nums;
            }
            .dossier-inv-out {
                display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 8px; margin-bottom: 10px;
            }
            .dossier-bench-box { border-left: 3px solid #0284C7; }
            body.theme-dark .dossier-inv-field input { background: #0B1120; border-color: #334155; color: #F1F5F9; }
            body.theme-dark .dossier-inv-tab { background: #0B1120; border-color: #334155; color: #CBD5E1; }
            body.theme-dark .dossier-inv-tab.active { background: #1E3A8A; border-color: #60A5FA; color: #EFF6FF; }
            .dossier-code-bar {
                display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
                padding: 12px 14px; border-radius: 8px; margin-bottom: 14px;
                background: var(--surface-subtle, #F8FAFC); border: 1px solid var(--border, #E2E8F0);
            }
            .dossier-code-lbl { font-size: 0.72rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; color: var(--text-muted, #64748B); margin-bottom: 2px; }
            .dossier-code-main { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.96rem; font-weight: 700; color: var(--ink, #0F172A); }
            .dossier-copy-btn, .dossier-mini-copy {
                padding: 6px 11px; border-radius: 6px; font-size: 0.78rem; font-weight: 600; cursor: pointer;
                background: var(--surface, #FFFFFF); color: var(--ink, #0F172A);
                border: 1px solid var(--border-strong, #CBD5E1); transition: background 0.15s ease;
            }
            .dossier-copy-btn:hover, .dossier-mini-copy:hover { background: var(--surface-subtle, #F1F5F9); }
            .dossier-section {
                background: var(--surface, #FFFFFF); border: 1px solid var(--border, #E2E8F0);
                border-radius: 10px; padding: 16px; margin-bottom: 14px;
            }
            .dossier-section-audit {
                border-color: #BFDBFE; background: var(--surface, #FFFFFF);
                box-shadow: inset 3px 0 0 var(--primary, #1D4ED8);
            }
            .dossier-sec-title {
                font-size: 0.84rem; font-weight: 700; letter-spacing: -0.01em;
                color: var(--ink, #0F172A); margin-bottom: 10px;
                display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
            }
            .dossier-sec-meta {
                font-size: 0.72rem; font-weight: 600; padding: 3px 8px; border-radius: 999px;
                background: var(--info-bg, #EFF6FF); color: var(--primary, #1D4ED8);
            }
            .dossier-address { font-size: 0.95rem; font-weight: 600; color: var(--ink, #0F172A); margin-bottom: 10px; line-height: 1.45; }
            .dossier-kv-row {
                display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
                font-size: 0.84rem; color: var(--text-secondary, #475569); padding: 6px 0;
                border-top: 1px solid var(--border, #E2E8F0);
            }
            .dossier-code-sm {
                font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.82rem; font-weight: 600;
                padding: 3px 7px; border-radius: 5px; background: var(--surface-subtle, #F1F5F9); color: var(--ink, #0F172A);
            }
            .dossier-sit-badge {
                padding: 9px 12px; border-radius: 8px; font-size: 0.84rem; font-weight: 600;
                margin-bottom: 10px; border: 1px solid transparent; line-height: 1.4;
            }
            .dossier-sit-badge.sit-ok { background: var(--success-bg, #ECFDF5); color: var(--success-ink, #047857); border-color: #A7F3D0; }
            .dossier-sit-badge.sit-warn { background: var(--warning-bg, #FFFBEB); color: var(--warning-ink, #92400E); border-color: #FDE68A; }
            .dossier-sit-badge.sit-danger { background: var(--danger-bg, #FEF2F2); color: var(--danger-ink, #B91C1C); border-color: #FECACA; }
            .dossier-sit-badge.sit-neutral { background: var(--surface-subtle, #F1F5F9); color: var(--text-secondary, #475569); border-color: var(--border, #E2E8F0); }
            .dossier-kv-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 8px; }
            .dossier-kv-chip {
                background: var(--surface-subtle, #F8FAFC); border: 1px solid var(--border, #E2E8F0);
                border-radius: 7px; padding: 8px 10px; font-size: 0.81rem; color: var(--text-secondary, #475569);
                display: flex; flex-direction: column; gap: 2px;
            }
            .dossier-kv-chip strong { color: var(--ink, #0F172A); font-weight: 600; word-break: break-word; }
            .dossier-kv-chip strong a { color: var(--primary, #1D4ED8); text-decoration: none; }
            .dossier-metrics-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 10px; }
            .dossier-metric {
                background: var(--surface-subtle, #F8FAFC); border: 1px solid var(--border, #E2E8F0);
                border-radius: 8px; padding: 11px 12px; display: flex; flex-direction: column; gap: 3px;
                font-variant-numeric: tabular-nums;
            }
            .dossier-metric.dm-highlight { background: var(--info-bg, #EFF6FF); border-color: #BFDBFE; }
            .dm-lbl { font-size: 0.72rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.03em; color: var(--text-muted, #64748B); }
            .dm-val { font-size: 1.05rem; font-weight: 700; color: var(--ink, #0F172A); }
            .dm-val.dm-green { color: var(--success-ink, #047857); }
            .dm-val.dm-blue { color: var(--primary, #1D4ED8); }
            .dm-val.dm-gold { color: var(--primary, #1D4ED8); }
            .dm-sub { font-size: 0.74rem; color: var(--text-muted, #64748B); }
            .dossier-desc-text { font-size: 0.86rem; color: var(--text-secondary, #475569); line-height: 1.6; margin: 0; }
            .dossier-checklist { display: flex; flex-direction: column; gap: 7px; font-size: 0.84rem; color: var(--text-secondary, #475569); line-height: 1.5; }
            .dossier-checklist > div { padding: 8px 10px; border-radius: 7px; background: var(--surface-subtle, #F8FAFC); border: 1px solid var(--border, #E2E8F0); }
            .dossier-hallazgos-list { display: flex; flex-direction: column; gap: 8px; margin: 10px 0 12px; }
            .dossier-hallazgo-card {
                padding: 10px 12px; border-radius: 8px; border: 1px solid var(--border, #E2E8F0);
                background: var(--surface-subtle, #F8FAFC); border-left: 3px solid var(--primary, #1D4ED8);
            }
            .dossier-hallazgo-card.hl-ok { background: var(--success-bg, #ECFDF5); border-color: #A7F3D0; border-left-color: #047857; }
            .dossier-hallazgo-card.hl-warn { background: var(--warning-bg, #FFFBEB); border-color: #FDE68A; border-left-color: #B45309; }
            .dossier-hallazgo-card.hl-danger { background: var(--danger-bg, #FEF2F2); border-color: #FECACA; border-left-color: #B91C1C; }
            .dossier-hallazgo-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; margin-bottom: 4px; }
            .dossier-hallazgo-title { font-size: 0.82rem; font-weight: 700; color: var(--ink, #0F172A); }
            .dossier-hallazgo-src { font-size: 0.7rem; font-weight: 600; padding: 2px 7px; border-radius: 4px; background: rgba(15,23,42,0.06); color: var(--text-secondary, #475569); }
            .dossier-hallazgo-quote { font-size: 0.8rem; color: var(--text-secondary, #334155); line-height: 1.48; font-style: italic; margin: 0; }
            .dossier-docs-list { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
            .dossier-tools-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 8px; margin-bottom: 14px; }
            .dossier-tool-btn {
                display: inline-flex; align-items: center; justify-content: center; gap: 6px;
                padding: 9px 12px; border-radius: 8px; font-size: 0.82rem; font-weight: 600; text-decoration: none;
                background: var(--surface, #FFFFFF); color: var(--ink, #0F172A);
                border: 1px solid var(--border-strong, #CBD5E1); cursor: pointer; transition: all 0.15s ease;
                text-align: center;
            }
            .dossier-tool-btn:hover { background: var(--surface-subtle, #F1F5F9); border-color: var(--primary, #1D4ED8); color: var(--primary, #1D4ED8); }
            .dossier-tool-btn.dossier-doc-cargas { background: var(--info-bg, #EFF6FF); border-color: #93C5FD; color: var(--primary, #1D4ED8); }
            .dossier-tool-btn.dossier-tool-calc { background: var(--info-bg, #EFF6FF); border-color: #93C5FD; color: var(--primary, #1D4ED8); }
            .dossier-cta-stack { display: flex; flex-direction: column; gap: 9px; margin-top: 14px; }
            .dossier-btn-primary {
                display: flex; align-items: center; justify-content: center; gap: 8px;
                padding: 12px 16px; border-radius: 8px; font-size: 0.9rem; font-weight: 600; text-decoration: none;
                background: var(--primary, #1D4ED8); color: #FFFFFF !important; border: 1px solid var(--primary, #1D4ED8);
            }
            .dossier-btn-primary:hover { background: var(--primary-hover, #1E40AF); }
            .dossier-btn-pdf, .dossier-btn-guide {
                display: flex; align-items: center; justify-content: center; gap: 8px;
                padding: 10px 14px; border-radius: 8px; font-size: 0.86rem; font-weight: 600; text-decoration: none;
                background: var(--surface, #FFFFFF); color: var(--ink, #0F172A);
                border: 1px solid var(--border-strong, #CBD5E1); cursor: pointer;
            }
            .dossier-btn-pdf:hover, .dossier-btn-guide:hover { background: var(--surface-subtle, #F1F5F9); }
            .fee-checker-intro { font-size: 0.84rem; color: var(--text-secondary, #475569); margin-bottom: 10px; }
            .fee-options-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 8px; margin-bottom: 10px; }
            .fee-opt-btn {
                padding: 8px 10px; border-radius: 7px; font-size: 0.8rem; font-weight: 600; cursor: pointer;
                background: var(--surface-subtle, #F8FAFC); color: var(--ink, #0F172A); border: 1px solid var(--border-strong, #CBD5E1);
            }
            .fee-opt-btn.active { background: var(--info-bg, #EFF6FF); border-color: var(--primary, #1D4ED8); color: var(--primary, #1D4ED8); }
            .fee-result-box { padding: 10px 12px; border-radius: 8px; font-size: 0.83rem; line-height: 1.5; border: 1px solid var(--border, #E2E8F0); background: var(--surface-subtle, #F8FAFC); color: var(--ink, #0F172A); }
            .fee-result-box.fee-res-free { background: var(--success-bg, #ECFDF5); border-color: #A7F3D0; color: var(--success-ink, #047857); }
            .fee-result-box.fee-res-half { background: var(--warning-bg, #FFFBEB); border-color: #FDE68A; color: var(--warning-ink, #92400E); }
            .pw-dossier-box { background: var(--surface-subtle, #F8FAFC); border: 1px solid var(--border, #E2E8F0); border-radius: 10px; padding: 14px; }
            .pw-dossier-hdr { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 0.83rem; font-weight: 700; color: var(--ink, #0F172A); margin-bottom: 10px; }
            .pw-score-pill { font-size: 0.74rem; padding: 3px 8px; border-radius: 999px; background: var(--info-bg, #EFF6FF); color: var(--primary, #1D4ED8); font-weight: 600; }
            .pw-row { display: flex; align-items: flex-start; gap: 10px; padding: 8px 0; border-top: 1px solid var(--border, #E2E8F0); }
            .pw-text { display: flex; flex-direction: column; gap: 2px; font-size: 0.83rem; color: var(--ink, #0F172A); }
            .pw-masked { font-size: 0.76rem; color: var(--text-muted, #64748B); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
            body.theme-dark .dossier-section { background: #131B2E; border-color: #26324A; }
            body.theme-dark .dossier-code-bar,
            body.theme-dark .dossier-kv-chip,
            body.theme-dark .dossier-metric,
            body.theme-dark .dossier-checklist > div,
            body.theme-dark .dossier-hallazgo-card,
            body.theme-dark .pw-dossier-box { background: #0B1120; border-color: #26324A; }
            body.theme-dark .dossier-tool-btn,
            body.theme-dark .dossier-btn-pdf,
            body.theme-dark .dossier-btn-guide,
            body.theme-dark .dossier-copy-btn,
            body.theme-dark .dossier-mini-copy { background: #131B2E; border-color: #334155; color: #F1F5F9; }
            body.theme-dark .dossier-hallazgo-quote { color: #CBD5E1; }
            body.theme-dark .dossier-hallazgo-src { background: rgba(255,255,255,0.08); color: #CBD5E1; }
        `;
        document.head.appendChild(st);
    }

    function escapeHtml(val) {
        if (val === null || val === undefined) return '';
        return String(val)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function cleanPdfText(val) {
        if (val === null || val === undefined) return '';
        // Mantener únicamente ASCII + Latin-1 español soportado nativamente por jsPDF Helvetica
        return String(val)
            .replace(/[•·–—]/g, '-')
            .replace(/[€]/g, 'EUR')
            .replace(/[“”«»]/g, '"')
            .replace(/[‘’]/g, "'")
            .replace(/[^\x20-\x7E\xA0-\xFF]/g, '')
            .replace(/\s+/g, ' ')
            .trim();
    }

    function depositoLabel(d, ascii) {
        const tas = Number((d && d.tasacionNum) || 0);
        const dep = Number((d && d.depositoNum) || 0);
        if (tas > 0 && dep > 0) {
            const pct = Math.round((dep / tas) * 100);
            if (pct >= 1 && pct <= 50) {
                return ascii ? ('Deposito BOE (' + pct + '% - Reembolsable)') : ('Depósito BOE (' + pct + '% · Reembolsable)');
            }
        }
        return ascii ? 'Deposito BOE (Reembolsable)' : 'Depósito BOE (Reembolsable)';
    }

    function fmtNumES(n) {
        const num = Math.round(Number(n) || 0);
        return String(num).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
    }

    function inferirRegimenFallback(item, d) {
        if (item && item.regimenLegal && item.regimenLegal.codigo) return item.regimenLegal;
        if (d && d.regimenLegal && d.regimenLegal.codigo) return d.regimenLegal;
        const sid = String((item && (item.expedienteReal || item.id)) || '').toUpperCase();
        const tipo = (item && item.tipo) === 'vehiculo' ? 'vehiculo' : 'inmueble';
        if (sid.indexOf('SUB-AT-') !== -1) {
            return { codigo: 'ADMINISTRATIVA_AEAT', etiqueta: 'Subasta AEAT · 5% Pública (RGR)', pujaSecreta: false, depositoPct: 5, diasPagoRemate: 15, prorrogable: false, confianza: 'ALTA', resumenReglas: 'Subasta administrativa AEAT: depósito 5% y 15 días hábiles para ingreso del remate.' };
        }
        if (sid.indexOf('SUB-NV-') !== -1 || sid.indexOf('SUB-NE-') !== -1) {
            return { codigo: 'NOTARIAL', etiqueta: 'Subasta Notarial · 5%', pujaSecreta: false, depositoPct: 5, diasPagoRemate: 20, prorrogable: true, confianza: 'ALTA', resumenReglas: 'Venta extrajudicial ante Notario (Ley del Notariado): depósito 5%.' };
        }
        const tas = Number((d && d.tasacionNum) || 0);
        const dep = Number((d && d.depositoNum) || 0);
        const ratio = (tas > 0 && dep > 0) ? (dep / tas) : 0;
        if (tipo === 'inmueble' && ratio >= 0.175) {
            return { codigo: 'LO_1_2025', etiqueta: 'Puja Secreta · 20% (LO 1/2025)', pujaSecreta: true, depositoPct: 20, diasPagoRemate: 20, prorrogable: false, confianza: 'ALTA', resumenReglas: 'Régimen LO 1/2025: pujas secretas (a ciegas), depósito 20%, cierre improrrogable y 20 días hábiles para pagar el remate.' };
        }
        if (tipo === 'vehiculo' && ratio >= 0.085) {
            return { codigo: 'LO_1_2025', etiqueta: 'Puja Secreta · 10% (LO 1/2025)', pujaSecreta: true, depositoPct: 10, diasPagoRemate: 10, prorrogable: false, confianza: 'ALTA', resumenReglas: 'Régimen LO 1/2025 (vehículos): depósito 10%, pujas secretas, cierre improrrogable y 10 días hábiles.' };
        }
        if (ratio > 0.01 && ratio <= 0.065) {
            return { codigo: 'PRE_2025', etiqueta: 'Puja Pública · 5% (Pre-2025)', pujaSecreta: false, depositoPct: 5, diasPagoRemate: tipo === 'vehiculo' ? 10 : 40, prorrogable: true, confianza: 'ALTA', resumenReglas: 'Régimen LEC anterior: depósito 5%, puja más alta visible en directo, prórroga hasta 24h y ' + (tipo === 'vehiculo' ? '10' : '40') + ' días hábiles.' };
        }
        return null;
    }

    function obtenerBenchmarksCierre() {
        if (!global.__RADAR_BENCHMARKS_PROMISE) {
            global.__RADAR_BENCHMARKS_PROMISE = fetch('/data/benchmarks_cierre.json', { cache: 'default' })
                .then(function (r) { return r.ok ? r.json() : null; })
                .catch(function () { return null; });
        }
        return global.__RADAR_BENCHMARKS_PROMISE;
    }

    function calcularPujaInversaJS(params) {
        const modo = params.modo || 'flip';
        const t = Math.max(0, Number(params.tasaItp) || 0.08);
        const vrc = Math.max(0, Number(params.vrc) || 0);
        const ocultos = Math.max(0, Number(params.costesOcultos) || 0);
        let presupuesto = 0;
        if (modo === 'alquiler') {
            const r = Math.max(0.01, (Number(params.yieldObj) || 7) / 100);
            const alq = Math.max(0, Number(params.alquilerMes) || 0);
            presupuesto = (alq * 12 * 0.82) / r;
        } else {
            const vm = Math.max(0, Number(params.valorMercado) || 0);
            const margen = Math.max(0, (Number(params.margenObj) || 20) / 100);
            const gastosVenta = 0.04;
            presupuesto = vm * Math.max(0, 1 - margen - gastosVenta);
        }
        const pujaA = presupuesto - ocultos - (vrc * t);
        const pujaB = (presupuesto - ocultos) / (1 + t);
        const pujaMax = (vrc > 0 && pujaA <= vrc) ? Math.max(0, pujaA) : Math.max(0, pujaB);
        const baseItp = pujaMax > 0 ? Math.max(pujaMax, vrc) : vrc;
        const itpReal = baseItp * t;
        const costeTotal = pujaMax + itpReal + ocultos;
        return {
            pujaMax: Math.round(pujaMax),
            baseItp: Math.round(baseItp),
            itpReal: Math.round(itpReal),
            costeTotal: Math.round(costeTotal),
            alertaVrc: (vrc > 0 && pujaMax > 0 && vrc > pujaMax)
        };
    }

    function evaluarSemaforo670JS(puja, valorSubasta, esVivHab) {
        const val = Number(valorSubasta) || 0;
        const p = Number(puja) || 0;
        if (val <= 0 || p <= 0) {
            return { cls: 'sit-neutral', txt: 'Ajusta el valor de mercado o alquiler para ver tu tramo legal Art. 670 LEC.' };
        }
        const pct = Math.round((p / val) * 1000) / 10;
        if (pct >= 70) {
            return { cls: 'sit-ok', txt: '🟢 Art. 670.1 LEC (' + pct + '% del valor subasta): Aprobación directa del remate sin margen de mejora del ejecutado.' };
        }
        if (pct >= 50) {
            const extra = esVivHab ? ' (Vivienda habitual: el ejecutante puede adjudicársela al 70% o 60% según deuda).' : '';
            return { cls: 'sit-warn', txt: '🟡 Art. 670.4 LEC (' + pct + '% del valor subasta): Tramo 50%–70%. El ejecutado dispone de 10 días hábiles para presentar tercero que mejore la postura' + extra };
        }
        return { cls: 'sit-danger', txt: '🔴 Art. 670.4 LEC (' + pct + '% del valor subasta): Bajo el 50%. Alto riesgo de no aprobación salvo que cubra deuda + costas o decida el LAJ.' };
    }

    function copiarTextoConFeedback(texto, btnEl) {
        if (!texto) return;
        try {
            if (navigator.clipboard && navigator.clipboard.writeText) {
                navigator.clipboard.writeText(texto).catch(function () {});
            } else {
                const ta = document.createElement('textarea');
                ta.value = texto;
                document.body.appendChild(ta);
                ta.select();
                document.execCommand('copy');
                document.body.removeChild(ta);
            }
        } catch (e) {}
        if (btnEl) {
            const orig = btnEl.textContent;
            btnEl.textContent = '✅ Copiado';
            setTimeout(function () {
                btnEl.textContent = orig;
            }, 1800);
        }
    }

    function renderDossierHTML(item, opts) {
        ensureDossierStyles();
        opts = opts || {};
        const d = item.dossier || {};
        const tipo = item.tipo || 'inmueble';
        const code = item.expedienteReal || item.id || 'BOE';
        const enlaceOficial = item.enlaceBoeReal || d.urlBoe || d.urlPdfOficial || d.urlBdns || 'https://subastas.boe.es';
        const scoreBadge = d.scoreBadge || '';
        const fechaFin = d.fechaFin || d.fechaPublicacion || '';

        let headerBadges = '';
        if (tipo === 'empleo') {
            if (d.numPlazas > 0) {
                headerBadges += `<span class="dossier-score-pill">👥 ${escapeHtml(d.numPlazas)} Plazas Fijas · Acceso Libre</span>`;
            } else {
                headerBadges += `<span class="dossier-score-pill">💼 Convocatoria Acceso Libre BOE</span>`;
            }
            if (d.fechaLimiteExacta) {
                headerBadges += `<span class="dossier-deadline-pill">⏰ Cierre Exacto: ${escapeHtml(d.fechaLimiteExacta)} (${escapeHtml(d.plazoDiasHabiles || 20)} d. háb.)</span>`;
            } else if (fechaFin) {
                headerBadges += `<span class="dossier-deadline-pill">⏰ Publicado: ${escapeHtml(fechaFin)}</span>`;
            }
        } else {
            if (scoreBadge) {
                headerBadges += `<span class="dossier-score-pill">${escapeHtml(scoreBadge)}</span>`;
            }
            const regTop = (tipo === 'inmueble' || tipo === 'vehiculo') ? inferirRegimenFallback(item, d) : null;
            if (regTop && regTop.etiqueta) {
                const regCls = regTop.codigo === 'LO_1_2025' ? 'reg-lo2025' : (regTop.codigo === 'PRE_2025' ? 'reg-pre2025' : (regTop.codigo === 'ADMINISTRATIVA_AEAT' ? 'reg-aeat' : ''));
                const regIcon = regTop.codigo === 'LO_1_2025' ? '🔒 ' : (regTop.codigo === 'PRE_2025' ? '🔓 ' : '🏛️ ');
                headerBadges += `<span class="dossier-regimen-pill ${regCls}">${regIcon}${escapeHtml(regTop.etiqueta)}</span>`;
            }
            if (fechaFin) {
                const lblFecha = tipo === 'licitacion' ? 'Publicado' : 'Cierre / Plazo';
                headerBadges += `<span class="dossier-deadline-pill">⏰ ${lblFecha}: ${escapeHtml(fechaFin)}</span>`;
            }
        }

        let bodyHtml = '';

        if (tipo === 'inmueble') {
            const refCat = d.referenciaCatastral || 'No consta en edicto';
            const tieneCatastro = !!(d.urlCatastro && refCat && !refCat.toLowerCase().includes('no consta'));
            const situacion = d.situacionPosesoria || '⚪ No especificada en edicto (consultar juzgado)';
            let sitClass = 'sit-neutral';
            if (situacion.includes('🟢')) sitClass = 'sit-ok';
            else if (situacion.includes('🟡')) sitClass = 'sit-warn';
            else if (situacion.includes('🔴')) sitClass = 'sit-danger';

            const alquilerStr = d.alquilerEstimadoMes > 0
                ? `${fmtNumES(d.alquilerEstimadoMes)} €/mes (${d.roiAlquiler || 0}% bruto)`
                : 'Según testigos zona';

            const derechoTxt = d.derechoBadge || item.derechoBadge || '📋 Verificar Derecho en Edicto';
            const derechoEsRiesgo = ['indiviso', 'nuda_propiedad', 'usufructo'].includes(d.derechoTipo || item.derechoTipo || '');
            const idufirTxt = d.idufir && d.idufir !== 'No consta' ? d.idufir : '';
            const aud = d.auditoriaPdf || null;
            const audSemClass = aud ? (aud.semaforo === 'rojo' ? 'sit-danger' : (aud.semaforo === 'verde' ? 'sit-ok' : 'sit-warn')) : '';
            const audDocs = (aud && Array.isArray(aud.documentos)) ? aud.documentos : [];
            const audHallazgos = (aud && Array.isArray(aud.hallazgosPdf)) ? aud.hallazgosPdf : [];
            const audMetaTxt = aud && aud.pdfsAnalizados > 0
                ? `${aud.pdfsAnalizados} PDF${aud.pdfsAnalizados > 1 ? 's' : ''} leídos${aud.paginasAnalizadas ? ` · ${aud.paginasAnalizadas} págs.` : ''}`
                : 'Lectura BOE en vivo';

            const audHtml = aud ? `
                <div class="dossier-section dossier-section-audit">
                    <div class="dossier-sec-title">
                        <span>Auditoría de Edictos y Certificación de Cargas (PDF)</span>
                        <span class="dossier-sec-meta">${escapeHtml(audMetaTxt)}</span>
                    </div>
                    <div class="dossier-sit-badge ${audSemClass}">${escapeHtml(aud.semaforoLabel || '')}</div>
                    ${aud.cargasResumen ? `<p class="dossier-desc-text" style="margin-bottom:10px; font-weight:500;">${escapeHtml(aud.cargasResumen)}</p>` : ''}
                    ${audHallazgos.length ? `
                    <div style="font-size:0.74rem; font-weight:700; text-transform:uppercase; letter-spacing:0.04em; color:var(--text-muted,#64748B); margin-top:6px;">Extractos literales detectados en los PDFs del Juzgado</div>
                    <div class="dossier-hallazgos-list">
                        ${audHallazgos.map(h => {
                            const hCls = h.nivel === 'ok' ? 'hl-ok' : (h.nivel === 'danger' ? 'hl-danger' : (h.nivel === 'warn' ? 'hl-warn' : ''));
                            return `
                                <div class="dossier-hallazgo-card ${hCls}">
                                    <div class="dossier-hallazgo-top">
                                        <span class="dossier-hallazgo-title">${escapeHtml(h.titulo || 'Hallazgo documental')}</span>
                                        <span class="dossier-hallazgo-src">${escapeHtml(h.fuente || 'PDF Oficial')}</span>
                                    </div>
                                    <p class="dossier-hallazgo-quote">«${escapeHtml(h.extracto || '')}»</p>
                                </div>
                            `;
                        }).join('')}
                    </div>` : ''}
                    ${Array.isArray(aud.alertas) && aud.alertas.length ? `
                    <div class="dossier-checklist" style="margin-bottom:12px;">
                        ${aud.alertas.map(al => `<div>${escapeHtml(al)}</div>`).join('')}
                    </div>` : ''}
                    ${aud.juzgado && aud.juzgado.nombre ? `
                    <div class="dossier-kv-grid" style="margin-bottom:12px;">
                        <div class="dossier-kv-chip"><span>Juzgado / Autoridad Gestora</span> <strong>${escapeHtml(aud.juzgado.nombre)}</strong></div>
                        ${aud.juzgado.telefono ? `<div class="dossier-kv-chip"><span>Teléfono oficial</span> <strong><a href="tel:${escapeHtml(aud.juzgado.telefono)}">${escapeHtml(aud.juzgado.telefono)}</a></strong></div>` : ''}
                        ${aud.juzgado.email ? `<div class="dossier-kv-chip"><span>Email Juzgado</span> <strong>${escapeHtml(aud.juzgado.email)}</strong></div>` : ''}
                        ${aud.juzgado.direccion ? `<div class="dossier-kv-chip"><span>Sede</span> <strong>${escapeHtml(aud.juzgado.direccion)}</strong></div>` : ''}
                    </div>` : ''}
                    <div style="font-size:0.74rem; font-weight:700; text-transform:uppercase; letter-spacing:0.04em; color:var(--text-muted,#64748B); margin-bottom:6px;">Documentos oficiales adjuntos y Registro</div>
                    <div class="dossier-docs-list">
                        ${audDocs.length ? audDocs.map(doc => {
                            const isCargas = doc.tipo === 'cargas';
                            const pagStr = doc.paginas > 0 ? ` (${doc.paginas} págs.)` : '';
                            return `<a href="${escapeHtml(doc.url)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn ${isCargas ? 'dossier-doc-cargas' : ''}" style="flex:1 1 200px;">${escapeHtml(doc.titulo || 'Documento PDF')}${pagStr} ↗</a>`;
                        }).join('') : (aud.urlPdfAnuncio ? `<a href="${escapeHtml(aud.urlPdfAnuncio)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn dossier-doc-cargas" style="flex:1 1 200px;">Abrir PDF Oficial Edicto BOE (${escapeHtml(aud.anuncioBoe || 'PDF')}) ↗</a>` : '')}
                        <a href="${escapeHtml(aud.urlRegistradores || 'https://sede.registradores.org/site/invitado/propiedad/busqueda')}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn" style="flex:1 1 200px;">Pedir Nota Simple Oficial (~9 €) ↗</a>
                    </div>
                </div>` : '';

            bodyHtml = `
                <div class="dossier-section">
                    <div class="dossier-sec-title">
                        <span>📍 Ubicación Exacta, Catastro Oficial e IDUFIR</span>
                        ${d.catastro && d.catastro.superficieM2 ? `<span class="dossier-sec-meta">Catastro Verificado · ${escapeHtml(Math.round(d.catastro.superficieM2))} m²</span>` : ''}
                    </div>
                    <div class="dossier-address">${escapeHtml((d.catastro && d.catastro.direccionCatastral) || d.direccion || item.ubicacion)}</div>
                    ${d.catastro && (d.catastro.superficieM2 || d.catastro.anioConstruccion || d.catastro.usoPrincipal) ? `
                    <div class="dossier-kv-grid" style="margin-bottom:10px;">
                        ${d.catastro.superficieM2 ? `<div class="dossier-kv-chip"><span>Superficie Catastral:</span> <strong>${escapeHtml(Math.round(d.catastro.superficieM2))} m²${d.costesOcultosEst && d.costesOcultosEst.eurM2Salida ? ' (' + fmtNumES(d.costesOcultosEst.eurM2Salida) + ' €/m² salida)' : ''}</strong></div>` : ''}
                        ${d.catastro.anioConstruccion ? `<div class="dossier-kv-chip"><span>Año Construcción:</span> <strong>${escapeHtml(d.catastro.anioConstruccion)}${d.costesOcultosEst && d.costesOcultosEst.antiguedadAnios ? ' (' + d.costesOcultosEst.antiguedadAnios + ' años)' : ''}</strong></div>` : ''}
                        ${d.catastro.usoPrincipal ? `<div class="dossier-kv-chip"><span>Uso Catastral:</span> <strong>${escapeHtml(d.catastro.usoPrincipal)}</strong></div>` : ''}
                        ${d.catastro.claseLabel ? `<div class="dossier-kv-chip"><span>Clase de Suelo:</span> <strong>${escapeHtml(d.catastro.claseLabel)}${d.catastro.coeficiente ? ' · Coef. ' + d.catastro.coeficiente + '%' : ''}</strong></div>` : ''}
                    </div>` : ''}
                    <div class="dossier-kv-row">
                        <span>Ref. Catastral:</span>
                        <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap; justify-content:flex-end;">
                            <code class="dossier-code-sm">${escapeHtml(refCat)}</code>
                            ${tieneCatastro ? `<button type="button" class="dossier-mini-copy" data-copy="${escapeHtml(refCat)}">📋 Copiar</button>` : ''}
                        </div>
                    </div>
                    ${idufirTxt ? `
                    <div class="dossier-kv-row" style="margin-top:6px;">
                        <span>IDUFIR / CRU (Registro):</span>
                        <div style="display:flex; align-items:center; gap:6px;">
                            <code class="dossier-code-sm">${escapeHtml(idufirTxt)}</code>
                            <button type="button" class="dossier-mini-copy" data-copy="${escapeHtml(idufirTxt)}">📋 Copiar</button>
                        </div>
                    </div>` : ''}
                </div>

                <div class="dossier-section">
                    <div class="dossier-sec-title">🕵️ Auditoría Jurídica: Régimen Legal, Derecho y Ocupación</div>
                    ${(function () {
                        const reg = inferirRegimenFallback(item, d);
                        if (!reg) return '';
                        const clsR = reg.codigo === 'LO_1_2025' ? 'sit-warn' : 'sit-neutral';
                        return `
                            <div class="dossier-sit-badge ${clsR}" style="margin-bottom:8px;">
                                <strong>${reg.codigo === 'LO_1_2025' ? '🔒 ' : (reg.codigo === 'PRE_2025' ? '🔓 ' : '🏛️ ')}${escapeHtml(reg.etiqueta)}</strong>
                                <div style="font-weight:400; font-size:0.79rem; margin-top:3px;">${escapeHtml(reg.resumenReglas || '')}</div>
                            </div>
                        `;
                    })()}
                    <div class="dossier-sit-badge ${derechoEsRiesgo ? 'sit-danger' : 'sit-ok'}" style="margin-bottom:8px;">${escapeHtml(derechoTxt)}</div>
                    <div class="dossier-sit-badge ${sitClass}">${escapeHtml(situacion)}</div>
                    ${d.riesgoPosesorioEst ? `
                    <div class="dossier-kv-grid" style="margin-bottom:8px;">
                        <div class="dossier-kv-chip"><span>Plazo est. posesión (Art. 675):</span> <strong>${escapeHtml(d.riesgoPosesorioEst.mesesMin)}–${escapeHtml(d.riesgoPosesorioEst.mesesMax)} meses</strong></div>
                        <div class="dossier-kv-chip"><span>Coste espera + legal est.:</span> <strong>~${fmtNumES(d.riesgoPosesorioEst.costeTotalEsperaEst)} € (Legal ~${fmtNumES(d.riesgoPosesorioEst.costeLegalEst)} €)</strong></div>
                    </div>` : ''}
                    ${d.avmEst && d.avmEst.disponible ? `
                    <div class="dossier-kv-grid" style="margin-bottom:8px;">
                        <div class="dossier-kv-chip"><span>Valoración AVM orientativa (${escapeHtml(d.avmEst.confianza || 'EST')}):</span> <strong>${fmtNumES(d.avmEst.valorMin)} € – ${fmtNumES(d.avmEst.valorMax)} € (Central: ${fmtNumES(d.avmEst.valorCentral)} €)</strong></div>
                        <div class="dossier-kv-chip"><span>Base AVM:</span> <strong>${escapeHtml(d.avmEst.fuente || '')}</strong></div>
                    </div>` : ''}
                    <div class="dossier-kv-grid">
                        <div class="dossier-kv-chip"><span>Vivienda habitual:</span> <strong>${escapeHtml(d.viviendaHabitual || 'No consta')}</strong></div>
                        <div class="dossier-kv-chip"><span>Visitable:</span> <strong>${escapeHtml(d.visitable || 'No consta')}</strong></div>
                        <div class="dossier-kv-chip"><span>Tramos puja:</span> <strong>${escapeHtml(d.tramosPujas || 'Consultar BOE')}</strong></div>
                        <div class="dossier-kv-chip"><span>Reclamado:</span> <strong>${escapeHtml(d.cantidadReclamada || 'Consultar BOE')}</strong></div>
                        <div class="dossier-kv-chip"><span>Superficie:</span> <strong>${escapeHtml(d.superficieM2 || 'Ver edicto')}</strong></div>
                        <div class="dossier-kv-chip"><span>Cargas post.:</span> <strong style="color:var(--success-ink,#047857);">0 € (Art. 674 LEC)</strong></div>
                    </div>
                </div>

                ${audHtml}

                <div class="dossier-section">
                    <div class="dossier-sec-title">💶 Radiografía Financiera y Puja Máxima Rentable</div>
                    <div class="dossier-metrics-grid">
                        <div class="dossier-metric">
                            <span class="dm-lbl">Tasación Oficial</span>
                            <strong class="dm-val">${escapeHtml(d.tasacionFmt || item.precioMercado)}</strong>
                        </div>
                        <div class="dossier-metric">
                            <span class="dm-lbl">Salida BOE (${escapeHtml(item.ahorro || '')})</span>
                            <strong class="dm-val dm-green">${escapeHtml(d.salidaFmt || item.precioBoe)}</strong>
                        </div>
                        <div class="dossier-metric">
                            <span class="dm-lbl">${escapeHtml(depositoLabel(d, false))}</span>
                            <strong class="dm-val dm-blue">${escapeHtml(d.depositoFmt || 'Ver BOE')}</strong>
                        </div>
                        <div class="dossier-metric">
                            <span class="dm-lbl">ITP Est. + Registro</span>
                            <strong class="dm-val">${escapeHtml(d.itpEstimadoFmt || 'Según CCAA')} + 450 €</strong>
                            <span class="dm-sub">Notaría: 0 € • ${escapeHtml(d.ccaaLabel || '')}</span>
                        </div>
                        <div class="dossier-metric dm-highlight">
                            <span class="dm-lbl">🎯 Puja Máxima Rentable</span>
                            <strong class="dm-val dm-gold">${escapeHtml(d.pujaMaximaFmt || item.precioBoe)}</strong>
                            <span class="dm-sub">Tope con impuestos y margen</span>
                        </div>
                        <div class="dossier-metric">
                            <span class="dm-lbl">🏠 Alquiler Est. / ROI</span>
                            <strong class="dm-val dm-green">${escapeHtml(alquilerStr)}</strong>
                            <span class="dm-sub">Margen salida: +${escapeHtml(d.margenNetoSalidaFmt || '—')}</span>
                        </div>
                    </div>
                </div>

                <div class="dossier-section dossier-inv-calc" data-inv-calc data-tasacion="${Number(d.tasacionNum || 0)}" data-itp="${Number(d.itpPct || 0.08)}" data-vivhab="${String(d.viviendaHabitual || '').toLowerCase() === 'sí' ? '1' : '0'}">
                    <div class="dossier-sec-title">
                        <span>🎯 Calculadora Inversa de Puja Máxima + Semáforo Art. 670 LEC</span>
                        <span class="dossier-sec-meta">${escapeHtml(d.ccaaLabel || 'ITP CCAA')}</span>
                    </div>
                    <div class="dossier-inv-tabs">
                        <button type="button" class="dossier-inv-tab active" data-inv-mode="flip">🔄 Modo Flipping (Reventa)</button>
                        <button type="button" class="dossier-inv-tab" data-inv-mode="alquiler">🏠 Modo Alquiler (Yield Neto)</button>
                    </div>
                    <div class="dossier-inv-grid">
                        <label class="dossier-inv-field" data-inv-wrap="flip">
                            <span>Valor venta real (€)</span>
                            <input type="number" min="0" step="1000" data-inv-in="valorMercado" value="${Math.round(Number(d.tasacionNum || 0))}" />
                        </label>
                        <label class="dossier-inv-field" data-inv-wrap="flip">
                            <span>Margen neto objetivo (%)</span>
                            <input type="number" min="5" max="60" step="1" data-inv-in="margenObj" value="20" />
                        </label>
                        <label class="dossier-inv-field" data-inv-wrap="alquiler" style="display:none;">
                            <span>Alquiler mensual est. (€)</span>
                            <input type="number" min="0" step="50" data-inv-in="alquilerMes" value="${Math.round(Number(d.alquilerEstimadoMes || 750))}" />
                        </label>
                        <label class="dossier-inv-field" data-inv-wrap="alquiler" style="display:none;">
                            <span>Rentabilidad neta obj. (%)</span>
                            <input type="number" min="2" max="20" step="0.5" data-inv-in="yieldObj" value="7" />
                        </label>
                        <label class="dossier-inv-field">
                            <span>Valor Ref. Catastral VRC (€, opc.)</span>
                            <input type="number" min="0" step="1000" data-inv-in="vrc" value="0" placeholder="0 = sin VRC" />
                        </label>
                        <label class="dossier-inv-field">
                            <span>Reforma + Cargas + Afecciones (€)</span>
                            <input type="number" min="0" step="500" data-inv-in="costesOcultos" value="${Math.round(Number((d.costesOcultosEst && d.costesOcultosEst.totalAfeccionesEst) || 4500))}" />
                        </label>
                    </div>
                    ${d.costesOcultosEst ? `
                    <div class="dossier-kv-grid" style="margin-bottom:10px;">
                        <div class="dossier-kv-chip"><span>IBI pendiente (afección 4 años, Art. 78 LGT):</span> <strong>~${fmtNumES(d.costesOcultosEst.ibi4AniosEst)} € (${fmtNumES(d.costesOcultosEst.ibiAnualEst)} €/año)</strong></div>
                        <div class="dossier-kv-chip"><span>Comunidad (afección 42 meses, Art. 9.1.e LPH):</span> <strong>~${fmtNumES(d.costesOcultosEst.comunidad42mEst)} €${d.costesOcultosEst.comunidadMesEst ? ' (' + fmtNumES(d.costesOcultosEst.comunidadMesEst) + ' €/mes)' : ' (sin comunidad)'}</strong></div>
                        <div class="dossier-kv-chip"><span>Registro + Cancelación Cargas (Art. 674):</span> <strong>~${fmtNumES(d.costesOcultosEst.registroCancelacionEst)} € · Notaría 0 €</strong></div>
                        <div class="dossier-kv-chip"><span>Total Afecciones Est. (pre-cargado):</span> <strong>${fmtNumES(d.costesOcultosEst.totalAfeccionesEst)} € · <a href="https://www1.sedecatastro.gob.es/Accesos/SECAccValorReferencia.aspx" target="_blank" rel="noopener noreferrer">Consultar VRC ↗</a></strong></div>
                    </div>` : ''}
                    <div class="dossier-inv-out">
                        <div class="dossier-metric dm-highlight">
                            <span class="dm-lbl">Puja Máxima Rentable</span>
                            <strong class="dm-val dm-blue" data-inv-out="pujaMax">—</strong>
                            <span class="dm-sub">Tope para no perder margen</span>
                        </div>
                        <div class="dossier-metric">
                            <span class="dm-lbl">ITP Real (Ley 11/2021)</span>
                            <strong class="dm-val" data-inv-out="itpReal">—</strong>
                            <span class="dm-sub" data-inv-out="baseItp">Base: máx(puja, VRC)</span>
                        </div>
                        <div class="dossier-metric">
                            <span class="dm-lbl">Desembolso Total Est.</span>
                            <strong class="dm-val" data-inv-out="costeTotal">—</strong>
                            <span class="dm-sub">Puja + ITP + Reforma/Gastos</span>
                        </div>
                    </div>
                    <div class="dossier-sit-badge sit-warn" data-inv-vrc-alert style="display:none; margin-bottom:8px;"></div>
                    <div class="dossier-sit-badge sit-neutral" data-inv-670 style="margin-bottom:0;"></div>
                </div>

                <div class="dossier-section dossier-bench-box" data-bench-box data-prov="${escapeHtml(item.provincia || '')}" data-cp="${escapeHtml(d.codigoPostal || '')}" data-subtipo="${escapeHtml(d.subtipo || item.subtipo || 'vivienda')}">
                    <div class="dossier-sec-title">
                        <span>📊 Observatorio Histórico de Cierres BOE</span>
                        <span class="dossier-sec-meta" data-bench-scope>Cargando cierres reales...</span>
                    </div>
                    <div data-bench-body class="dossier-desc-text">Consultando precios reales de adjudicación...</div>
                </div>

                ${d.descripcion ? `
                <div class="dossier-section">
                    <div class="dossier-sec-title">📝 Descripción Oficial del Bien (Edicto BOE)</div>
                    <p class="dossier-desc-text">${escapeHtml(d.descripcion)}</p>
                </div>` : ''}

                <div class="dossier-section" data-watch-box data-sid="${escapeHtml(code)}" data-tit="${escapeHtml(item.titulo || '')}" data-cierre="${escapeHtml(item.cierreIso || d.cierreIso || '')}">
                    <div class="dossier-sec-title">
                        <span>🔔 Vigilar cierre de esta subasta (aviso 24h antes)</span>
                        <span class="dossier-sec-meta">Gratis · Email</span>
                    </div>
                    <div style="display:flex; gap:8px; flex-wrap:wrap;">
                        <input type="email" data-watch-email placeholder="tu@email.com" style="flex:1 1 180px; padding:8px 10px; border-radius:7px; border:1px solid var(--border-strong,#CBD5E1); font-size:0.83rem; background:var(--surface,#fff); color:var(--ink,#0F172A);" />
                        <button type="button" data-watch-btn class="dossier-tool-btn" style="background:var(--primary,#1D4ED8); color:#fff; border-color:var(--primary,#1D4ED8);">Activar aviso 24h →</button>
                    </div>
                    <div data-watch-msg style="font-size:0.78rem; margin-top:6px; font-weight:600;"></div>
                </div>

                <div class="dossier-section" data-b2b-box data-sid="${escapeHtml(code)}" data-prov="${escapeHtml(item.provincia || '')}" data-val="${Number(d.tasacionNum || 0)}">
                    <div class="dossier-sec-title">
                        <span>🤝 ¿Necesitas apoyo profesional antes de pujar?</span>
                        <span class="dossier-sec-meta">Sin compromiso</span>
                    </div>
                    <div style="display:flex; gap:7px; flex-wrap:wrap; margin-bottom:8px;">
                        <button type="button" class="dossier-inv-tab active" data-b2b-serv="abogado">⚖️ Abogado Subastas</button>
                        <button type="button" class="dossier-inv-tab" data-b2b-serv="financiacion">🏦 Financiación / Broker</button>
                        <button type="button" class="dossier-inv-tab" data-b2b-serv="posesion">🔑 Gestión Posesión</button>
                        <button type="button" class="dossier-inv-tab" data-b2b-serv="puja_asistida">🤝 Puja Asistida Llave en Mano</button>
                    </div>
                    <div style="display:flex; gap:8px; flex-wrap:wrap;">
                        <input type="email" data-b2b-email placeholder="tu@email.com" style="flex:1 1 160px; padding:8px 10px; border-radius:7px; border:1px solid var(--border-strong,#CBD5E1); font-size:0.82rem; background:var(--surface,#fff); color:var(--ink,#0F172A);" />
                        <input type="tel" data-b2b-tel placeholder="Teléfono (opcional)" style="flex:1 1 120px; padding:8px 10px; border-radius:7px; border:1px solid var(--border-strong,#CBD5E1); font-size:0.82rem; background:var(--surface,#fff); color:var(--ink,#0F172A);" />
                        <button type="button" data-b2b-btn class="dossier-tool-btn">Solicitar presupuesto →</button>
                    </div>
                    <div data-b2b-msg style="font-size:0.78rem; margin-top:6px; font-weight:600;"></div>
                </div>

                <div class="dossier-section" data-campo-box data-sid="${escapeHtml(code)}">
                    <div class="dossier-sec-title">
                        <span>👁️ Radar de Campo Colaborativo (Notas de Visita)</span>
                        <span class="dossier-sec-meta">+1 crédito gratis al aportar</span>
                    </div>
                    <div data-campo-list class="dossier-desc-text" style="margin-bottom:8px;">Consultando reportes de otros inversores...</div>
                    <div style="display:flex; gap:7px; flex-wrap:wrap; margin-bottom:6px;">
                        <input type="email" data-campo-email placeholder="tu@email.com (para recibir +1 crédito gratis)" style="flex:1 1 180px; padding:7px 9px; border-radius:7px; border:1px solid var(--border-strong,#CBD5E1); font-size:0.81rem; background:var(--surface,#fff); color:var(--ink,#0F172A);" />
                        <input type="text" data-campo-txt placeholder="¿Has visto la fachada/portal? Ej: edificio reformado, buzón con nombre..." style="flex:2 1 220px; padding:7px 9px; border-radius:7px; border:1px solid var(--border-strong,#CBD5E1); font-size:0.81rem; background:var(--surface,#fff); color:var(--ink,#0F172A);" />
                        <button type="button" data-campo-btn class="dossier-tool-btn">Aportar nota (+1 gratis)</button>
                    </div>
                    <div data-campo-msg style="font-size:0.78rem; font-weight:600;"></div>
                </div>

                <div class="dossier-tools-grid">
                    ${d.urlMaps ? `<a href="${escapeHtml(d.urlMaps)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn">🗺️ Ver Calle en Street View / Maps ↗</a>` : ''}
                    ${tieneCatastro ? `<a href="${escapeHtml(d.urlCatastro)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn">📐 Ficha Oficial en Catastro ↗</a>` : ''}
                    ${d.urlIdealista ? `<a href="${escapeHtml(d.urlIdealista)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn">📊 Comparar Pisos en Idealista ↗</a>` : ''}
                    ${d.urlCalendar ? `<a href="${escapeHtml(d.urlCalendar)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn">⏰ Guardar Alarma en Calendar ↗</a>` : ''}
                    ${opts.showCalcButton ? `<button type="button" class="dossier-tool-btn dossier-tool-calc" data-action="load-calc">🧮 Cargar en Calculadora LEC</button>` : ''}
                </div>
            `;
        } else if (tipo === 'vehiculo') {
            bodyHtml = `
                <div class="dossier-section">
                    <div class="dossier-sec-title">🚗 Identificación Oficial y Depósito Judicial</div>
                    <div class="dossier-kv-grid">
                        <div class="dossier-kv-chip"><span>Marca / Modelo:</span> <strong>${escapeHtml((d.marca || '') + ' ' + (d.modelo || '')).trim() || escapeHtml(item.titulo)}</strong></div>
                        <div class="dossier-kv-chip"><span>Matrícula:</span> <strong>${escapeHtml(d.matricula || 'No consta')}</strong></div>
                        <div class="dossier-kv-chip"><span>Bastidor (VIN):</span> <strong>${escapeHtml(d.bastidor || 'No consta')}</strong></div>
                        <div class="dossier-kv-chip"><span>Matriculación:</span> <strong>${escapeHtml(d.fechaMatriculacion || 'No consta')}</strong></div>
                        <div class="dossier-kv-chip"><span>Provincia:</span> <strong>${escapeHtml(d.provincia || item.provincia)}</strong></div>
                        <div class="dossier-kv-chip"><span>Visitable:</span> <strong>${escapeHtml(d.visitable || 'Consultar')}</strong></div>
                    </div>
                    <div class="dossier-kv-row" style="margin-top:8px;">
                        <span>Ubicación / Depósito:</span>
                        <strong>${escapeHtml(d.depositoLugar || 'Depósito Judicial')}</strong>
                    </div>
                    <div class="dossier-kv-row">
                        <span>Cargas / Precintos:</span>
                        <strong style="color:var(--success-ink,#047857);">${escapeHtml(d.cargas || 'Cancelación por Mandamiento Judicial')}</strong>
                    </div>
                </div>

                <div class="dossier-section">
                    <div class="dossier-sec-title">💶 Radiografía Financiera y Techo de Puja</div>
                    <div class="dossier-metrics-grid">
                        <div class="dossier-metric">
                            <span class="dm-lbl">Tasación Oficial</span>
                            <strong class="dm-val">${escapeHtml(d.tasacionFmt || item.precioMercado)}</strong>
                        </div>
                        <div class="dossier-metric">
                            <span class="dm-lbl">Salida BOE (${escapeHtml(item.ahorro || '')})</span>
                            <strong class="dm-val dm-green">${escapeHtml(d.salidaFmt || item.precioBoe)}</strong>
                        </div>
                        <div class="dossier-metric">
                            <span class="dm-lbl">${escapeHtml(depositoLabel(d, false))}</span>
                            <strong class="dm-val dm-blue">${escapeHtml(d.depositoFmt || 'Ver BOE')}</strong>
                        </div>
                        <div class="dossier-metric dm-highlight">
                            <span class="dm-lbl">🎯 Puja Máxima Recomendada</span>
                            <strong class="dm-val dm-gold">${escapeHtml(d.pujaMaximaFmt || item.precioBoe)}</strong>
                            <span class="dm-sub">Descuenta ITP 4%, DGT e ITV</span>
                        </div>
                    </div>
                </div>

                ${d.descripcion ? `
                <div class="dossier-section">
                    <div class="dossier-sec-title">📝 Descripción Oficial del Lote (BOE)</div>
                    <p class="dossier-desc-text">${escapeHtml(d.descripcion)}</p>
                </div>` : ''}

                <div class="dossier-tools-grid">
                    ${d.fichaVehiculoFiscal ? `<a href="${escapeHtml(d.fichaVehiculoFiscal.urlInformeDgt)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn dossier-doc-cargas">📋 Informe Oficial DGT (8,67 €) ↗</a>` : ''}
                    ${d.urlCochesNet ? `<a href="${escapeHtml(d.urlCochesNet)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn">📊 Comparar Precios en Coches.net ↗</a>` : ''}
                    ${d.urlMaps ? `<a href="${escapeHtml(d.urlMaps)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn">🗺️ Ver Depósito en Google Maps ↗</a>` : ''}
                    ${d.urlCalendar ? `<a href="${escapeHtml(d.urlCalendar)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn">⏰ Alarma de Cierre en Calendar ↗</a>` : ''}
                </div>
            `;
        } else if (tipo === 'empleo') {
            const tasaGen = d.tasaGeneralFmt || 'Consultar bases';
            const tasaRed = d.tasaReducidaFmt || '50% bonificación';
            const plazasTxt = d.plazasResumen || 'Plazas Acceso Libre';
            const grupoTxt = d.grupoOficial || 'Consultar bases';
            const titTxt = d.titulacionRequerida || 'Ver titulación en resolución BOE';
            const salTxt = d.salarioDetalle || ((item.precioBoe || '+1.850 €/mes') + ' · 14 pagas');
            const sisTxt = d.sistemaSelectivo || 'Oposición / Concurso-Oposición';
            const limTxt = d.fechaLimiteExacta || '20 días hábiles';
            const diasHab = d.plazoDiasHabiles || 20;

            bodyHtml = `
                <div class="dossier-section">
                    <div class="dossier-sec-title">📊 Radiografía de la Convocatoria (Acceso Libre)</div>
                    <div class="dossier-metrics-grid">
                        <div class="dossier-metric">
                            <span class="dm-lbl">👥 Plazas Convocadas</span>
                            <strong class="dm-val dm-green">${escapeHtml(plazasTxt)}</strong>
                            <span class="dm-sub">Sin necesidad de ser funcionario</span>
                        </div>
                        <div class="dossier-metric dm-highlight">
                            <span class="dm-lbl">⏰ Fecha Límite Exacta</span>
                            <strong class="dm-val dm-gold">${escapeHtml(limTxt)}</strong>
                            <span class="dm-sub">${escapeHtml(diasHab)} días hábiles (sin festivos ni findes)</span>
                        </div>
                        <div class="dossier-metric">
                            <span class="dm-lbl">🎓 Grupo y Titulación</span>
                            <strong class="dm-val">${escapeHtml(grupoTxt)}</strong>
                            <span class="dm-sub">${escapeHtml(titTxt)}</span>
                        </div>
                        <div class="dossier-metric">
                            <span class="dm-lbl">💼 Salario Orientativo</span>
                            <strong class="dm-val dm-green">${escapeHtml(salTxt)}</strong>
                            <span class="dm-sub">14 pagas oficiales anuales</span>
                        </div>
                        <div class="dossier-metric">
                            <span class="dm-lbl">📝 Sistema Selectivo</span>
                            <strong class="dm-val">${escapeHtml(sisTxt)}</strong>
                            <span class="dm-sub">Publicado BOE: ${escapeHtml(d.fechaPublicacion || 'Reciente')}</span>
                        </div>
                        <div class="dossier-metric">
                            <span class="dm-lbl">💶 Tasa Modelo 790</span>
                            <strong class="dm-val dm-blue">${escapeHtml(tasaGen)}</strong>
                            <span class="dm-sub">0,00 € si cumples exención abajo ↓</span>
                        </div>
                    </div>
                </div>

                <div class="dossier-section empleo-fee-checker">
                    <div class="dossier-sec-title">💶 Comprobador Rápido de Tasa 0,00 € (Modelo 790)</div>
                    <div class="fee-checker-intro">Selecciona tu situación actual para saber al instante cuánto pagas de tasa y qué justificante adjuntar en IPS:</div>
                    <div class="fee-options-grid">
                        <button type="button" class="fee-opt-btn active" data-fee-mode="general">⚪ Turno General (${escapeHtml(tasaGen)})</button>
                        <button type="button" class="fee-opt-btn" data-fee-mode="paro">🟢 En paro &gt; 1 mes (0,00 €)</button>
                        <button type="button" class="fee-opt-btn" data-fee-mode="exento">🟢 Discap. ≥ 33% / F.N. Esp. (0,00 €)</button>
                        <button type="button" class="fee-opt-btn" data-fee-mode="reducida">🟡 Fam. Numerosa Gral. (${escapeHtml(tasaRed)})</button>
                    </div>
                    <div class="fee-result-box fee-res-std" data-fee-result>
                        <strong>Tasa estándar: ${escapeHtml(tasaGen)}</strong> — Se abona online con tarjeta o cuenta bancaria directamente al presentar la instancia en el Portal IPS (Modelo 790). Pulsa una opción verde si cumples exención para ahorrártela.
                    </div>
                </div>

                <div class="dossier-section" style="background: var(--success-bg, #ECFDF5); border: 1px solid #A7F3D0;">
                    <div class="dossier-sec-title" style="color: var(--success-ink, #047857); margin-bottom: 6px;">Avisos gratis cuando salgan nuevas plazas de tu nivel</div>
                    <p class="dossier-desc-text" style="margin-bottom: 10px;">Te avisamos al móvil en cuanto se abran nuevas plazas de Acceso Libre (ESO, FP, Bachiller o Grado) antes de que cierre el plazo.</p>
                    <div style="display: flex; gap: 8px; flex-wrap: wrap;">
                        <a href="https://t.me/+JoX17328N-VkMWVk" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn" style="flex: 1; min-width: 150px;">Canal Telegram Gratis ↗</a>
                        <a href="https://whatsapp.com/channel/0029Vb99ohpB4hdUuVdOHt2Q" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn" style="flex: 1; min-width: 150px;">Canal WhatsApp Gratis ↗</a>
                    </div>
                </div>

                <div class="dossier-section">
                    <div class="dossier-sec-title">🏛️ Organismo Convocante, Perfiles y Resolución</div>
                    <div class="dossier-address">${escapeHtml(d.organismo || item.ubicacion)}</div>
                    ${d.perfilesResumen ? `<div class="dossier-sit-badge sit-ok" style="margin-top:8px;">🎯 Perfiles / Especialidades detectadas: ${escapeHtml(d.perfilesResumen)}</div>` : ''}
                    <p class="dossier-desc-text" style="margin-top:6px;">${escapeHtml(d.descripcionCompleta || item.titulo)}</p>
                </div>

                <div class="dossier-section">
                    <div class="dossier-sec-title">✅ Hoja de Ruta de Inscripción (Sin Intermediarios)</div>
                    <div class="dossier-checklist">
                        <div>1️⃣ <strong>Verifica tu titulación y guarda alarma:</strong> Requisito base <em>${escapeHtml(titTxt)}</em>. Fecha tope oficial: <strong>${escapeHtml(limTxt)}</strong>.</div>
                        <div>2️⃣ <strong>Accede al Portal Oficial IPS con Cl@ve:</strong> Entra en <code>ips.redsara.es</code>, busca <strong>${escapeHtml(d.organismo || 'el organismo')}</strong> y selecciona esta convocatoria.</div>
                        <div>3️⃣ <strong>Aplica tu exención en Modelo 790:</strong> Si te corresponde <strong>0,00 €</strong> (paro &gt; 1 mes, discapacidad ≥ 33% o familia numerosa), marca la casilla de exención y adjunta el justificante PDF.</div>
                    </div>
                </div>

                <div class="dossier-tools-grid">
                    ${d.urlSedeInscripcion ? `<a href="${escapeHtml(d.urlSedeInscripcion)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn dossier-tool-calc">📝 Inscribirse Online en Portal IPS (Cl@ve) ↗</a>` : ''}
                    ${d.urlCalendar ? `<a href="${escapeHtml(d.urlCalendar)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn">⏰ Alarma 48h Antes del Cierre ↗</a>` : ''}
                    ${d.urlHtmlBoe ? `<a href="${escapeHtml(d.urlHtmlBoe)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn">📖 Leer Resolución Web (Móvil) ↗</a>` : ''}
                </div>
            `;
        } else if (tipo === 'licitacion') {
            bodyHtml = `
                <div class="dossier-section">
                    <div class="dossier-sec-title">🏛️ Órgano de Contratación y Objeto del Pliego</div>
                    <div class="dossier-address">${escapeHtml(d.organismo || item.ubicacion)}</div>
                    <p class="dossier-desc-text" style="margin-top:8px;">${escapeHtml(d.descripcionCompleta || item.titulo)}</p>
                </div>
                <div class="dossier-section">
                    <div class="dossier-sec-title">✅ Pasos para Licitar (Empresas y Autónomos)</div>
                    <div class="dossier-checklist">
                        <div>1️⃣ <strong>Descarga el Pliego (PCAP / PPT):</strong> Localiza el expediente <code>${escapeHtml(code)}</code> en la Plataforma de Contratación.</div>
                        <div>2️⃣ <strong>Revisa solvencia y plazo:</strong> Verifica criterios de valoración (precio / memoria técnica) y fecha límite de oferta.</div>
                        <div>3️⃣ <strong>Presentación electrónica:</strong> Envía oferta firmada con Certificado Digital de empresa o representante.</div>
                    </div>
                </div>
                <div class="dossier-tools-grid">
                    ${d.urlHtmlBoe ? `<a href="${escapeHtml(d.urlHtmlBoe)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn">📖 Leer Anuncio Web BOE ↗</a>` : ''}
                    ${d.urlPlataformaContratacion ? `<a href="${escapeHtml(d.urlPlataformaContratacion)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn">🏛️ Plataforma Contratación Estado ↗</a>` : ''}
                    ${d.urlCalendar ? `<a href="${escapeHtml(d.urlCalendar)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn">⏰ Alarma Plazo en Calendar ↗</a>` : ''}
                </div>
            `;
        } else {
            // ayuda / subvencion BDNS
            const tieneSede = d.sedeElectronica && d.sedeElectronica.startsWith('http') && d.sedeElectronica !== enlaceOficial;
            const tieneBases = d.urlBases && d.urlBases.startsWith('http');
            bodyHtml = `
                <div class="dossier-section">
                    <div class="dossier-sec-title">💶 Ficha Oficial de Subvención (BDNS)</div>
                    <div class="dossier-address">${escapeHtml(d.organismo || item.ubicacion)}</div>
                    <div class="dossier-kv-grid" style="margin-top:8px;">
                        <div class="dossier-kv-chip"><span>Partida Total:</span> <strong style="color:#34d399;">${escapeHtml(d.presupuestoFormato || item.precioBoe)}</strong></div>
                        <div class="dossier-kv-chip"><span>Modalidad:</span> <strong>${d.esFondoPerdido !== false ? 'Fondo Perdido (Sin devolución)' : 'Subvención Pública'}</strong></div>
                        <div class="dossier-kv-chip"><span>Beneficiarios:</span> <strong>${escapeHtml(d.beneficiarios || 'Consultar bases')}</strong></div>
                        <div class="dossier-kv-chip"><span>Plazo Solicitud:</span> <strong>${escapeHtml(d.fechaFin || 'Según convocatoria')}</strong></div>
                    </div>
                    <p class="dossier-desc-text" style="margin-top:10px;">${escapeHtml(d.descripcionCompleta || item.titulo)}</p>
                </div>
                <div class="dossier-tools-grid">
                    ${tieneSede ? `<a href="${escapeHtml(d.sedeElectronica)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn">🖥️ Sede Electrónica de Solicitud ↗</a>` : ''}
                    ${tieneBases ? `<a href="${escapeHtml(d.urlBases)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn">📜 Ver Bases Reguladoras ↗</a>` : ''}
                    ${d.urlCalendar ? `<a href="${escapeHtml(d.urlCalendar)}" target="_blank" rel="noopener noreferrer" class="dossier-tool-btn">⏰ Recordatorio de Plazo Calendar ↗</a>` : ''}
                </div>
            `;
        }

        const primaryLabel = tipo === 'ayuda'
            ? `🏛️ Abrir Convocatoria Exacta en BDNS (${code})`
            : (tipo === 'empleo' || tipo === 'licitacion')
                ? `🏛️ Abrir PDF Oficial del BOE (${code})`
                : `🏛️ Abrir Expediente Exacto en el BOE (${code})`;

        const pdfLabel = tipo === 'empleo'
            ? '📄 Descargar Ficha PDF de Inscripción Personalizada'
            : '📄 Descargar Dossier PDF Personalizado de ESTE Expediente';
        const mostrarGuiaSubastas = (tipo === 'inmueble' || tipo === 'vehiculo');

        return `
            <div class="dossier-root">
                ${headerBadges ? `<div class="dossier-badges-bar">${headerBadges}</div>` : ''}

                <div class="dossier-code-bar">
                    <div>
                        <div class="dossier-code-lbl">Código Oficial de Expediente</div>
                        <code class="dossier-code-main" id="freeItemCode">${escapeHtml(code)}</code>
                    </div>
                    <button type="button" class="dossier-copy-btn" id="btnCopyExp" data-copy="${escapeHtml(code)}">📋 Copiar</button>
                </div>

                ${bodyHtml}

                <div class="dossier-cta-stack">
                    <a id="freeItemDirectLink" href="${escapeHtml(enlaceOficial)}" target="_blank" rel="noopener noreferrer" class="dossier-btn-primary">
                        <span>${escapeHtml(primaryLabel)}</span>
                        <span>↗</span>
                    </a>
                    <button type="button" class="dossier-btn-pdf" data-action="download-pdf">
                        ${pdfLabel}
                    </button>
                    ${mostrarGuiaSubastas ? `
                    <a href="/assets/Guia_Subastas_Judiciales_RadarAlertas.pdf" download="Guia_Pujar_Clave_RadarAlertas.pdf" class="dossier-btn-guide">
                        📘 Descargar Guía Paso a Paso Cl@ve + Devolución Fianza 5% (PDF)
                    </a>` : ''}
                </div>
            </div>
        `;
    }

    function construirSemaforoGratuitoJS(item) {
        const d = (item && item.dossier) || {};
        const reg = (item && item.regimenLegal) || d.regimenLegal || inferirRegimenFallback(item, d);
        const sit = String(d.situacionPosesoria || '').toLowerCase();
        const der = String(d.derechoTipo || (item && item.derechoTipo) || '').toLowerCase();
        const alertas = [];
        let nivel = 'BAJO';

        if (der === 'indiviso' || der === 'nuda_propiedad' || der === 'usufructo') {
            alertas.push('Derecho limitado (' + der.replace('_', ' ') + ')');
            nivel = 'ALTO';
        }
        if (sit.indexOf('arrendad') !== -1 || sit.indexOf('inquilino') !== -1 || sit.indexOf('okupa') !== -1) {
            alertas.push('Riesgo posesorio alto (inquilino/ocupación)');
            nivel = 'ALTO';
        } else if (sit.indexOf('ocupad') !== -1 && sit.indexOf('libre') === -1 && sit.indexOf('desocupad') === -1) {
            alertas.push('Inmueble ocupado (Art. 675 LEC)');
            if (nivel !== 'ALTO') nivel = 'MEDIO';
        } else if (sit.indexOf('no especificad') !== -1 || sit.indexOf('no consta') !== -1) {
            alertas.push('Situación posesoria sin detallar en ficha');
            if (nivel === 'BAJO') nivel = 'MEDIO';
        }
        if (reg && reg.codigo === 'LO_1_2025') {
            alertas.push('LO 1/2025: depósito ' + (reg.depositoPct || 20) + '% y puja secreta');
            if (nivel === 'BAJO') nivel = 'MEDIO';
        }
        if (!alertas.length) {
            alertas.push('Sin alertas críticas preliminares (verificar Nota Simple)');
        }

        const cls = nivel === 'ALTO' ? 'sit-danger' : (nivel === 'MEDIO' ? 'sit-warn' : 'sit-ok');
        const titulo = nivel === 'ALTO'
            ? ('🔴 Semáforo Riesgo ALTO (' + alertas.length + ' alertas detectadas)')
            : (nivel === 'MEDIO'
                ? ('🟡 Semáforo Riesgo MEDIO (' + alertas.length + ' punto' + (alertas.length > 1 ? 's' : '') + ' a auditar)')
                : '🟢 Semáforo Riesgo Preliminar BAJO');
        return { nivel: nivel, cls: cls, titulo: titulo, alertas: alertas, reg: reg };
    }

    function renderPaywallPreviewHTML(item) {
        ensureDossierStyles();
        const d = item.dossier || {};
        const tipo = item.tipo || 'inmueble';
        const scoreLine = d.scoreBadge ? `<div class="pw-score-pill">${escapeHtml(d.scoreBadge)}</div>` : '';
        const sem = (tipo === 'inmueble' || tipo === 'vehiculo') ? construirSemaforoGratuitoJS(item) : null;
        const cat = d.catastro || null;
        const oc = d.costesOcultosEst || null;

        let semHtml = '';
        if (sem) {
            const pills = [];
            if (sem.reg && sem.reg.etiquetaCorta) pills.push((sem.reg.codigo === 'LO_1_2025' ? '🔒 ' : '⚖️ ') + sem.reg.etiquetaCorta);
            if (cat && cat.superficieM2) pills.push('📐 ' + Math.round(cat.superficieM2) + ' m²' + (cat.anioConstruccion ? ' · Año ' + cat.anioConstruccion : ''));
            if (oc && oc.totalAfeccionesEst) pills.push('💶 Afecciones est. ~' + fmtNumES(oc.totalAfeccionesEst) + ' €');
            semHtml = `
                <div class="dossier-sit-badge ${sem.cls}" style="margin-bottom:10px;">
                    <div style="font-weight:700; margin-bottom:4px;">${escapeHtml(sem.titulo)}</div>
                    <div style="font-size:0.78rem; font-weight:500;">${sem.alertas.map(escapeHtml).join(' · ')}</div>
                    ${pills.length ? `<div style="display:flex; flex-wrap:wrap; gap:6px; margin-top:7px;">${pills.map(p => `<span style="font-size:0.72rem; font-weight:700; padding:2px 8px; border-radius:999px; background:rgba(255,255,255,0.72); color:#0F172A; border:1px solid rgba(15,23,42,0.12);">${escapeHtml(p)}</span>`).join('')}</div>` : ''}
                </div>
            `;
        }

        let rows = [];
        if (tipo === 'inmueble') {
            rows = [
                { icon: '📍', label: 'Dirección exacta + Google Street View', masked: 'C/ ████████████, ' + (d.localidad || 'España') },
                { icon: '📐', label: 'Referencia Catastral + Ficha Oficial', masked: '███████VK46████0001██' },
                { icon: '🕵️', label: 'Auditoría de Ocupación y Visitas', masked: 'Libre / Ocupada · Art. 675 LEC' },
                { icon: '🎯', label: 'Puja Máxima Rentable + Alquiler / ROI %', masked: 'Calculado con ITP ' + (d.ccaaLabel ? d.ccaaLabel.split('(')[1]?.replace(')', '') || 'CCAA' : 'CCAA') },
                { icon: '📄', label: 'Dossier PDF de ESTE Expediente + Enlace BOE', masked: 'SUB-JA-████-██████ + Alarma Calendar' }
            ];
        } else if (tipo === 'vehiculo') {
            rows = [
                { icon: '🚗', label: 'Matrícula, Bastidor y Depósito Judicial', masked: '████-███ · ' + (d.provincia || 'España') },
                { icon: '📊', label: 'Comparador Real Coches.net + Margen Reventa', masked: 'Testigos reales de mercado' },
                { icon: '🎯', label: 'Puja Máxima Recomendada (con ITP + DGT)', masked: 'Tope rentable calculado' },
                { icon: '📄', label: 'Dossier PDF de ESTE Vehículo + Enlace BOE', masked: 'SUB-██-████-██████ + Alarma Calendar' }
            ];
        } else if (tipo === 'empleo') {
            const plzMask = d.numPlazas > 0 ? (d.numPlazas + ' plazas fijas · ') : '';
            rows = [
                { icon: '👥', label: 'Plazas Exactas, Perfiles y Titulación Requerida', masked: plzMask + (d.grupoOficial || 'Acceso Libre') + ' · Especialidades completas' },
                { icon: '⏰', label: 'Fecha Límite EXACTA Calculada + Alarma 48h', masked: 'Plazo exacto en días hábiles + Google Calendar' },
                { icon: '💶', label: 'Comprobador Tasa Modelo 790 (¿Te sale a 0,00 €?)', masked: 'Exención paro > 1 mes / discapacidad / familia numerosa' },
                { icon: '📝', label: 'Código BOE + Enlace Directo IPS + Ficha PDF', masked: 'BOE-A-2026-█████ · Listo para tramitar con Cl@ve' }
            ];
        } else if (tipo === 'licitacion') {
            rows = [
                { icon: '📑', label: 'Expediente BOE + Pliego Oficial Completo', masked: 'BOE-B-2026-█████' },
                { icon: '🏛️', label: 'Acceso Plataforma de Contratación del Estado', masked: 'Enlace directo + Checklist licitación' },
                { icon: '📄', label: 'Ficha PDF Personalizada + Alarma Calendar', masked: 'Descarga inmediata al confirmar' }
            ];
        } else {
            rows = [
                { icon: '💶', label: 'Código BDNS + Sede Electrónica de Solicitud', masked: 'BDNS-██████ · ' + (d.presupuestoFormato || 'Fondo Perdido') },
                { icon: '📜', label: 'Bases Reguladoras + Beneficiarios + Plazo', masked: 'Auditado y listo para tramitar' },
                { icon: '📄', label: 'Ficha PDF Personalizada + Alarma Calendar', masked: 'Descarga inmediata al confirmar' }
            ];
        }

        return `
            ${semHtml}
            <div class="pw-dossier-box">
                <div class="pw-dossier-hdr">
                    <span>🔍 Qué desbloqueas en el Dossier de ESTE expediente:</span>
                    ${scoreLine}
                </div>
                ${rows.map(function (r) {
                    return `
                        <div class="pw-row">
                            <span class="pw-icon">${r.icon}</span>
                            <div class="pw-text">
                                <strong>${escapeHtml(r.label)}</strong>
                                <span class="pw-masked">🔒 ${escapeHtml(r.masked)}</span>
                            </div>
                        </div>
                    `;
                }).join('')}
            </div>
        `;
    }

    function descargarDossierPDF(item) {
        if (!item) return;
        if (!global.jspdf || !global.jspdf.jsPDF) {
            alert('Cargando el generador de PDF... inténtalo de nuevo en un segundo.');
            return;
        }
        try {
            const { jsPDF } = global.jspdf;
            const doc = new jsPDF({ format: 'a4', unit: 'mm' });
            const d = item.dossier || {};
            const tipo = item.tipo || 'inmueble';
            const code = item.expedienteReal || item.id || 'EXPEDIENTE';
            const fechaHoy = new Date().toLocaleDateString('es-ES', { day: '2-digit', month: '2-digit', year: 'numeric' });
            const enlaceOficial = item.enlaceBoeReal || d.urlBoe || d.urlPdfOficial || d.urlBdns || 'https://subastas.boe.es';

            // 1. Cabecera Oficial Navy
            doc.setFillColor(15, 23, 42);
            doc.rect(0, 0, 210, 30, 'F');
            doc.setFillColor(16, 185, 129);
            doc.rect(0, 30, 210, 1.8, 'F');

            doc.setTextColor(255, 255, 255);
            doc.setFont('helvetica', 'bold');
            doc.setFontSize(15);
            doc.text('RADARALERTAS - DOSSIER PERICIAL OFICIAL', 14, 13);

            doc.setFont('helvetica', 'normal');
            doc.setFontSize(8.5);
            doc.setTextColor(148, 163, 184);
            const pdfSub = tipo === 'empleo'
                ? 'FICHA OFICIAL DE INSCRIPCION EN EMPLEO PUBLICO (ACCESO LIBRE - BOE / IPS)'
                : 'AUDITORIA AUTOMATIZADA DE DATOS PUBLICOS (BOE / CATASTRO / DGT / BDNS)';
            doc.text(pdfSub, 14, 21);

            doc.setTextColor(56, 189, 248);
            doc.setFont('helvetica', 'bold');
            doc.setFontSize(10);
            doc.text(cleanPdfText(code), 196, 13, { align: 'right' });
            doc.setTextColor(203, 213, 225);
            doc.setFont('helvetica', 'normal');
            doc.setFontSize(8.5);
            doc.text('Emitido: ' + fechaHoy, 196, 21, { align: 'right' });

            let y = 41;

            // 2. Título del Expediente
            doc.setTextColor(15, 23, 42);
            doc.setFont('helvetica', 'bold');
            doc.setFontSize(13);
            const titleLines = doc.splitTextToSize(cleanPdfText(item.titulo || 'Expediente Oficial'), 182);
            doc.text(titleLines, 14, y);
            y += titleLines.length * 6 + 2;

            doc.setFont('helvetica', 'normal');
            doc.setFontSize(9.5);
            doc.setTextColor(71, 85, 105);
            const subLine = cleanPdfText((item.tag || 'EXPEDIENTE OFICIAL') + ' | ' + (item.ubicacion || '') + (d.scoreBadge ? ' | ' + d.scoreBadge : ''));
            doc.text(doc.splitTextToSize(subLine, 182), 14, y);
            y += 9;

            function drawSectionHeader(title) {
                if (y > 250) { doc.addPage(); y = 20; }
                doc.setFillColor(241, 245, 249);
                doc.rect(14, y - 4.5, 182, 7.5, 'F');
                doc.setTextColor(15, 23, 42);
                doc.setFont('helvetica', 'bold');
                doc.setFontSize(10);
                doc.text(cleanPdfText(title), 17, y + 0.5);
                y += 8;
            }

            function drawKVRows(pairs) {
                pairs.forEach(function (pair) {
                    if (y > 268) { doc.addPage(); y = 20; }
                    doc.setFont('helvetica', 'bold');
                    doc.setFontSize(8.8);
                    doc.setTextColor(71, 85, 105);
                    doc.text(cleanPdfText(pair[0]) + ':', 16, y);

                    doc.setFont('helvetica', pair[2] ? 'bold' : 'normal');
                    if (pair[3]) {
                        doc.setTextColor(pair[3][0], pair[3][1], pair[3][2]);
                    } else {
                        doc.setTextColor(15, 23, 42);
                    }
                    const valLines = doc.splitTextToSize(cleanPdfText(pair[1] || 'No consta'), 120);
                    doc.text(valLines, 74, y);
                    y += Math.max(6, valLines.length * 4.8 + 1.5);
                });
                y += 3;
            }

            if (tipo === 'inmueble') {
                const regPdf = inferirRegimenFallback(item, d);
                const catPdf = d.catastro || null;
                const ocPdf = d.costesOcultosEst || null;
                drawSectionHeader('1. IDENTIFICACION, REGIMEN LEGAL, CATASTRO Y OCUPACION');
                const idRows = [
                    ['Expediente Oficial BOE', code, true, [37, 99, 235]],
                    ['Regimen Legal Subasta', regPdf ? (regPdf.etiqueta + ' - ' + (regPdf.resumenReglas || '')) : 'Consultar condiciones BOE', true, regPdf && regPdf.codigo === 'LO_1_2025' ? [180, 83, 9] : [37, 99, 235]],
                    ['Direccion Completa', (catPdf && catPdf.direccionCatastral) || d.direccion || item.ubicacion, true],
                    ['Referencia Catastral', d.referenciaCatastral || 'No consta en edicto', true]
                ];
                if (catPdf && (catPdf.superficieM2 || catPdf.anioConstruccion || catPdf.usoPrincipal)) {
                    idRows.push([
                        'Datos Oficiales Catastro',
                        (catPdf.superficieM2 ? Math.round(catPdf.superficieM2) + ' m2' : 'm2 N/D') +
                        (catPdf.anioConstruccion ? ' | Ano ' + catPdf.anioConstruccion : '') +
                        (catPdf.usoPrincipal ? ' | Uso: ' + catPdf.usoPrincipal : '') +
                        (catPdf.claseLabel ? ' (' + catPdf.claseLabel + ')' : ''),
                        true
                    ]);
                }
                idRows.push(
                    ['IDUFIR / CRU Registro', d.idufir || 'No consta'],
                    ['Derecho Subastado', d.derechoBadge || item.derechoBadge || 'Verificar en edicto', true],
                    ['Vivienda Habitual', d.viviendaHabitual || 'No consta'],
                    ['Situacion Posesoria', d.situacionPosesoria || 'Consultar juzgado', true],
                    ['Visitable', d.visitable || 'No consta'],
                    ['Fecha de Conclusion', d.fechaFin || 'Consultar en sede BOE', true],
                    ['Cantidad Reclamada', d.cantidadReclamada || 'Consultar en BOE'],
                    ['Tramos entre Pujas', d.tramosPujas || 'Consultar en BOE']
                );
                drawKVRows(idRows);

                drawSectionHeader('2. RADIOGRAFIA FINANCIERA, COSTE OCULTO TOTAL Y PUJA MAXIMA');
                const finRows = [
                    ['Valor Oficial / Tasacion', d.tasacionFmt || item.precioMercado, true],
                    ['Precio de Salida BOE', (d.salidaFmt || item.precioBoe) + ' (' + (item.ahorro || '') + ')' + (ocPdf && ocPdf.eurM2Salida ? ' [' + fmtNumES(ocPdf.eurM2Salida) + ' EUR/m2]' : ''), true, [5, 150, 105]],
                    [depositoLabel(d, true), d.depositoFmt || 'Consultar en BOE', true, [37, 99, 235]],
                    ['Impuesto ITP (Ley 11/2021)', (d.itpEstimadoFmt || 'Segun CCAA') + ' - ' + (d.ccaaLabel || '') + ' (Base = max(Puja, VRC))'],
                    ['Registro y Notaria', 'Registro est. 450 EUR | Notaria: 0 EUR (Decreto Judicial)']
                ];
                if (ocPdf) {
                    finRows.push(
                        ['Afeccion IBI (4 anos LGT)', '~' + fmtNumES(ocPdf.ibi4AniosEst) + ' EUR (' + fmtNumES(ocPdf.ibiAnualEst) + ' EUR/ano est.)'],
                        ['Afeccion Comunidad (42m LPH)', '~' + fmtNumES(ocPdf.comunidad42mEst) + ' EUR (ano en curso + 3 anteriores)'],
                        ['Total Afecciones Ocultas Est.', fmtNumES(ocPdf.totalAfeccionesEst) + ' EUR (IBI + Comunidad + Registro)', true, [180, 83, 9]]
                    );
                }
                finRows.push(
                    ['PUJA MAXIMA RENTABLE', (d.pujaMaximaFmt || item.precioBoe) + ' (Tope recomendado con impuestos y margen)', true, [180, 83, 9]],
                    ['Alquiler Est. / ROI Bruto', d.alquilerEstimadoMes > 0 ? (fmtNumES(d.alquilerEstimadoMes) + ' EUR/mes (' + (d.roiAlquiler || 0) + '% anual bruto)') : 'Segun mercado local', true, [5, 150, 105]]
                );
                drawKVRows(finRows);

                if (d.auditoriaPdf) {
                    const aud = d.auditoriaPdf;
                    drawSectionHeader('3. AUDITORIA DE EDICTOS, CERTIFICACION DE CARGAS Y JUZGADO');
                    const audRows = [
                        ['Semaforo Documental', aud.semaforoLabel || 'Revisar', true],
                        ['Resumen de Cargas PDF', aud.cargasResumen || 'Verificar Nota Simple'],
                        ['PDFs Analizados', (aud.pdfsAnalizados || 0) + ' documento(s) oficial(es) (' + (aud.paginasAnalizadas || 0) + ' pags.)']
                    ];
                    if (aud.juzgado && aud.juzgado.nombre) {
                        audRows.push(['Juzgado / Organo', aud.juzgado.nombre, true]);
                    }
                    if (aud.juzgado && aud.juzgado.telefono) {
                        audRows.push(['Telefono Juzgado', aud.juzgado.telefono]);
                    }
                    drawKVRows(audRows);

                    if (Array.isArray(aud.hallazgosPdf) && aud.hallazgosPdf.length) {
                        doc.setFont('helvetica', 'bold');
                        doc.setFontSize(8.4);
                        doc.setTextColor(15, 23, 42);
                        doc.text('Extractos literales extraidos de los PDFs oficiales:', 16, y);
                        y += 5;
                        aud.hallazgosPdf.forEach(function (h) {
                            if (y > 266) { doc.addPage(); y = 20; }
                            doc.setFont('helvetica', 'bold');
                            doc.setFontSize(8.2);
                            doc.setTextColor(30, 41, 59);
                            doc.text(cleanPdfText('- [' + (h.fuente || 'PDF') + '] ' + (h.titulo || '')), 16, y);
                            y += 4.3;
                            doc.setFont('helvetica', 'normal');
                            doc.setFontSize(8.0);
                            doc.setTextColor(71, 85, 105);
                            const qLines = doc.splitTextToSize(cleanPdfText('"' + (h.extracto || '') + '"'), 176);
                            doc.text(qLines, 18, y);
                            y += qLines.length * 4.1 + 2.5;
                        });
                        y += 2;
                    }
                }

                if (d.descripcion) {
                    drawSectionHeader((d.auditoriaPdf ? '4.' : '3.') + ' DESCRIPCION OFICIAL DEL EDICTO');
                    doc.setFont('helvetica', 'normal');
                    doc.setFontSize(8.5);
                    doc.setTextColor(51, 65, 85);
                    const dLines = doc.splitTextToSize(cleanPdfText(d.descripcion), 178);
                    doc.text(dLines, 16, y);
                    y += dLines.length * 4.5 + 5;
                }
            } else if (tipo === 'vehiculo') {
                drawSectionHeader('1. IDENTIFICACION OFICIAL DEL VEHICULO Y DEPOSITO');
                drawKVRows([
                    ['Expediente Oficial BOE', code, true, [37, 99, 235]],
                    ['Marca y Modelo', ((d.marca || '') + ' ' + (d.modelo || '')).trim() || item.titulo, true],
                    ['Matricula', d.matricula || 'No consta', true],
                    ['Numero de Bastidor (VIN)', d.bastidor || 'No consta'],
                    ['Fecha Matriculacion', d.fechaMatriculacion || 'No consta'],
                    ['Provincia / Deposito', (d.provincia || '') + ' - ' + (d.depositoLugar || 'Deposito Judicial')],
                    ['Visitable', d.visitable || 'Consultar'],
                    ['Cargas y Precintos', d.cargas || 'Cancelacion por Mandamiento Judicial (DGT)'],
                    ['Fecha de Conclusion', d.fechaFin || 'Consultar en BOE', true]
                ]);

                drawSectionHeader('2. ANALISIS ECONOMICO Y TECHO DE PUJA');
                drawKVRows([
                    ['Valor de Tasacion', d.tasacionFmt || item.precioMercado, true],
                    ['Precio de Salida BOE', (d.salidaFmt || item.precioBoe) + ' (' + (item.ahorro || '') + ')', true, [5, 150, 105]],
                    [depositoLabel(d, true), d.depositoFmt || 'Consultar en BOE', true, [37, 99, 235]],
                    ['PUJA MAXIMA RECOMENDADA', (d.pujaMaximaFmt || item.precioBoe) + ' (Descuenta ITP 4%, DGT 56 EUR e ITV)', true, [180, 83, 9]],
                    ['Margen Reventa Estimado', d.margenReventaFmt ? '+' + d.margenReventaFmt : 'Segun estado mecanico', true, [5, 150, 105]]
                ]);

                if (d.descripcion) {
                    drawSectionHeader('3. DESCRIPCION OFICIAL DEL LOTE');
                    doc.setFont('helvetica', 'normal');
                    doc.setFontSize(8.5);
                    doc.setTextColor(51, 65, 85);
                    const vLines = doc.splitTextToSize(cleanPdfText(d.descripcion), 178);
                    doc.text(vLines, 16, y);
                    y += vLines.length * 4.5 + 5;
                }
            } else if (tipo === 'empleo') {
                drawSectionHeader('1. RADIOGRAFIA DE LA CONVOCATORIA (ACCESO LIBRE BOE)');
                drawKVRows([
                    ['Codigo Oficial BOE', code, true, [37, 99, 235]],
                    ['Organismo Convocante', d.organismo || item.ubicacion, true],
                    ['Plazas Convocadas', d.plazasResumen || 'Plazas de Acceso Libre', true, [5, 150, 105]],
                    ['Grupo Oficial', d.grupoOficial || 'Consultar bases oficiales', true],
                    ['Titulacion Requerida', d.titulacionRequerida || 'Consultar resolucion BOE'],
                    ['Salario Orientativo', d.salarioDetalle || (item.precioBoe + ' (14 pagas)'), true, [5, 150, 105]],
                    ['Sistema Selectivo', d.sistemaSelectivo || 'Oposicion / Concurso-Oposicion'],
                    ['Fecha Publicacion BOE', d.fechaPublicacion || 'Reciente'],
                    ['FECHA LIMITE EXACTA', (d.fechaLimiteExacta || '20 dias habiles') + ' (' + (d.plazoDiasHabiles || 20) + ' dias habiles sin festivos ni fines de semana)', true, [180, 83, 9]]
                ]);

                drawSectionHeader('2. TASA MODELO 790 Y EXENCIONES LEGALES (0,00 EUR)');
                drawKVRows([
                    ['Tasa Turno General', d.tasaGeneralFmt || 'Consultar bases', true, [37, 99, 235]],
                    ['Familia Numerosa General', (d.tasaReducidaFmt || '50% bonificacion') + ' (reduccion legal del 50%)'],
                    ['EXENCION TOTAL (0,00 EUR)', 'GRATIS (0,00 EUR) para demandantes de empleo > 1 mes con rentas < SMI, discapacidad >= 33%, familia numerosa especial o victimas de terrorismo/violencia de genero.', true, [5, 150, 105]]
                ]);

                if (d.perfilesResumen) {
                    drawSectionHeader('3. PERFILES / ESPECIALIDADES DETECTADAS');
                    doc.setFont('helvetica', 'normal');
                    doc.setFontSize(8.6);
                    doc.setTextColor(30, 41, 59);
                    const pLines = doc.splitTextToSize(cleanPdfText(d.perfilesResumen), 178);
                    doc.text(pLines, 16, y);
                    y += pLines.length * 4.5 + 5;
                }

                drawSectionHeader((d.perfilesResumen ? '4.' : '3.') + ' RESOLUCION OFICIAL Y HOJA DE RUTA IPS (CL@VE)');
                doc.setFont('helvetica', 'normal');
                doc.setFontSize(8.5);
                doc.setTextColor(51, 65, 85);
                const eLines = doc.splitTextToSize(cleanPdfText(d.descripcionCompleta || item.titulo), 178);
                doc.text(eLines, 16, y);
                y += eLines.length * 4.4 + 4;

                const pasosEmp = [
                    '1. Revisa la titulacion (' + (d.titulacionRequerida || 'bases BOE') + ') y guarda tu recordatorio antes del ' + (d.fechaLimiteExacta || 'fin de plazo') + '.',
                    '2. Accede con Cl@ve PIN o Certificado Digital al Portal Oficial IPS (ips.redsara.es/IPSC/secure/buscarConvocatorias).',
                    '3. Selecciona el organismo "' + (d.organismo || 'convocante') + '" y cumplimenta el formulario oficial Modelo 790.',
                    '4. Si cumples exencion (paro > 1 mes, discapacidad >= 33% o familia numerosa), marca la casilla 0,00 EUR y adjunta tu certificado oficial (SEPE / Discapacidad / Titulo Familia Numerosa) antes de firmar y descargar el justificante.'
                ];
                doc.setFont('helvetica', 'normal');
                doc.setFontSize(8.3);
                doc.setTextColor(30, 41, 59);
                pasosEmp.forEach(function (p) {
                    if (y > 268) { doc.addPage(); y = 20; }
                    const pl = doc.splitTextToSize(cleanPdfText(p), 178);
                    doc.text(pl, 16, y);
                    y += pl.length * 4.3 + 1.5;
                });
                y += 3;
            } else {
                drawSectionHeader('1. DATOS OFICIALES DE LA CONVOCATORIA / EXPEDIENTE');
                const rowsGen = [
                    ['Codigo Oficial', code, true, [37, 99, 235]],
                    ['Organismo Publico', d.organismo || item.ubicacion, true],
                    ['Fecha / Plazo', d.fechaFin || d.fechaPublicacion || 'Plazo abierto']
                ];
                if (tipo === 'ayuda') {
                    rowsGen.push(['Presupuesto Total', d.presupuestoFormato || item.precioBoe, true, [5, 150, 105]]);
                    rowsGen.push(['Beneficiarios', d.beneficiarios || 'Consultar bases oficiales']);
                }
                if (d.plazoInfo) {
                    rowsGen.push(['Regla de Plazo', d.plazoInfo]);
                }
                drawKVRows(rowsGen);

                drawSectionHeader('2. OBJETO Y DETALLE OFICIAL COMPLETO');
                doc.setFont('helvetica', 'normal');
                doc.setFontSize(8.8);
                doc.setTextColor(51, 65, 85);
                const gLines = doc.splitTextToSize(cleanPdfText(d.descripcionCompleta || item.titulo), 178);
                doc.text(gLines, 16, y);
                y += gLines.length * 4.8 + 6;
            }

            // Bloque Jurídico / Hoja de Ruta
            if (tipo === 'inmueble' || tipo === 'vehiculo') {
                drawSectionHeader('ESCUDO JURIDICO Y PASOS PARA PUJAR CON CL@VE');
                const pasos = [
                    '1. Art. 674 LEC: El Decreto de Adjudicacion cancela cargas y embargos posteriores al gravamen ejecutado.',
                    '2. Art. 652 LEC: La fianza del 5% se ingresa en la cuenta oficial AEAT/Juzgado y se devuelve integra si no ganas.',
                    '3. Accede con Cl@ve PIN o Certificado Digital a subastas.boe.es buscando el codigo ' + code + '.',
                    '4. Comprueba antes de pujar la certificacion de cargas y situacion posesoria en el edicto oficial.',
                    '5. Fija tu puja maxima dentro del techo rentable indicado arriba y nunca superes tu margen de seguridad.'
                ];
                doc.setFont('helvetica', 'normal');
                doc.setFontSize(8.4);
                doc.setTextColor(30, 41, 59);
                pasos.forEach(function (p) {
                    if (y > 268) { doc.addPage(); y = 20; }
                    const pl = doc.splitTextToSize(cleanPdfText(p), 178);
                    doc.text(pl, 16, y);
                    y += pl.length * 4.3 + 1.5;
                });
                y += 3;
            }

            // Bloque Enlaces Oficiales Directos
            drawSectionHeader('ENLACES DIRECTOS VERIFICADOS');
            const enlaces = [['Sede Oficial del Expediente', enlaceOficial]];
            if (d.urlMaps) enlaces.push(['Google Maps / Street View', d.urlMaps]);
            if (d.urlCatastro) enlaces.push(['Sede Electronica del Catastro', d.urlCatastro]);
            if (d.urlIdealista) enlaces.push(['Comparador Mercado Idealista', d.urlIdealista]);
            if (d.urlCochesNet) enlaces.push(['Comparador Mercado Coches.net', d.urlCochesNet]);
            if (d.urlHtmlBoe && d.urlHtmlBoe !== enlaceOficial) enlaces.push(['Texto Web Oficial BOE', d.urlHtmlBoe]);
            if (d.urlSedeInscripcion) enlaces.push(['Portal Inscripcion IPS', d.urlSedeInscripcion]);
            if (d.urlPlataformaContratacion) enlaces.push(['Plataforma Contratacion Estado', d.urlPlataformaContratacion]);
            if (d.sedeElectronica && d.sedeElectronica !== enlaceOficial) enlaces.push(['Sede Electronica Solicitud', d.sedeElectronica]);

            enlaces.forEach(function (lk) {
                if (y > 272) { doc.addPage(); y = 20; }
                doc.setFont('helvetica', 'bold');
                doc.setFontSize(8.2);
                doc.setTextColor(15, 23, 42);
                doc.text(cleanPdfText(lk[0]) + ':', 16, y);
                doc.setFont('helvetica', 'normal');
                doc.setTextColor(37, 99, 235);
                const shortUrl = lk[1].length > 82 ? lk[1].slice(0, 79) + '...' : lk[1];
                doc.textWithLink(shortUrl, 64, y, { url: lk[1] });
                y += 5.5;
            });

            // Pie de página en todas las páginas
            const totalPages = doc.internal.getNumberOfPages();
            for (let i = 1; i <= totalPages; i++) {
                doc.setPage(i);
                doc.setDrawColor(226, 232, 240);
                doc.line(14, 282, 196, 282);
                doc.setFont('helvetica', 'normal');
                doc.setFontSize(7.5);
                doc.setTextColor(100, 116, 139);
                doc.text('RadarAlertas.com | Dossier informativo generado sobre datos abiertos oficiales (BOE/Catastro/DGT/BDNS)', 14, 287);
                doc.text('Pag. ' + i + '/' + totalPages, 196, 287, { align: 'right' });
            }

            const safeCode = String(code).replace(/[^A-Za-z0-9\-_]/g, '_');
            doc.save('Dossier_RadarAlertas_' + safeCode + '.pdf');

            try {
                const trackUrl = 'https://radar-alertas-bot.onrender.com/api/visita?ref=dossier_pdf_' + encodeURIComponent(tipo) + '&p=' + encodeURIComponent(global.location.pathname);
                fetch(trackUrl, { method: 'GET', mode: 'cors', cache: 'no-cache', keepalive: true }).catch(function () {});
            } catch (e) {}
        } catch (err) {
            console.error('Error generando Dossier PDF:', err);
            alert('No se pudo generar el PDF en este momento. Inténtalo de nuevo.');
        }
    }

    function bindDossierEvents(containerEl, item, callbacks) {
        if (!containerEl || !item) return;
        callbacks = callbacks || {};
        containerEl.querySelectorAll('[data-copy]').forEach(function (btn) {
            btn.addEventListener('click', function () {
                copiarTextoConFeedback(btn.getAttribute('data-copy'), btn);
            });
        });
        const pdfBtn = containerEl.querySelector('[data-action="download-pdf"]');
        if (pdfBtn) {
            pdfBtn.addEventListener('click', function () {
                descargarDossierPDF(item);
            });
        }
        const calcBtn = containerEl.querySelector('[data-action="load-calc"]');
        if (calcBtn && typeof callbacks.onLoadCalculator === 'function') {
            calcBtn.addEventListener('click', function () {
                callbacks.onLoadCalculator(item);
            });
        }

        // Calculadora Inversa de Puja Máxima + Semáforo Art. 670 LEC (Sprint 2)
        const invBox = containerEl.querySelector('[data-inv-calc]');
        if (invBox) {
            let modoInv = 'flip';
            const tasBase = Number(invBox.getAttribute('data-tasacion') || 0);
            const tasaItp = Number(invBox.getAttribute('data-itp') || 0.08);
            const esVivHab = invBox.getAttribute('data-vivhab') === '1';
            const tabsInv = invBox.querySelectorAll('[data-inv-mode]');
            const inputsInv = invBox.querySelectorAll('[data-inv-in]');
            const outPuja = invBox.querySelector('[data-inv-out="pujaMax"]');
            const outItp = invBox.querySelector('[data-inv-out="itpReal"]');
            const outBaseItp = invBox.querySelector('[data-inv-out="baseItp"]');
            const outCoste = invBox.querySelector('[data-inv-out="costeTotal"]');
            const vrcAlertEl = invBox.querySelector('[data-inv-vrc-alert]');
            const sem670El = invBox.querySelector('[data-inv-670]');

            const getVal = function (k) {
                const el = invBox.querySelector('[data-inv-in="' + k + '"]');
                return el ? (Number(el.value) || 0) : 0;
            };

            const recalcularInv = function () {
                const res = calcularPujaInversaJS({
                    modo: modoInv,
                    valorMercado: getVal('valorMercado'),
                    margenObj: getVal('margenObj'),
                    alquilerMes: getVal('alquilerMes'),
                    yieldObj: getVal('yieldObj'),
                    vrc: getVal('vrc'),
                    costesOcultos: getVal('costesOcultos'),
                    tasaItp: tasaItp
                });
                if (outPuja) outPuja.textContent = fmtNumES(res.pujaMax) + ' €';
                if (outItp) outItp.textContent = fmtNumES(res.itpReal) + ' € (' + (Math.round(tasaItp * 1000) / 10) + '%)';
                if (outBaseItp) outBaseItp.textContent = 'Base ITP: ' + fmtNumES(res.baseItp) + ' €';
                if (outCoste) outCoste.textContent = fmtNumES(res.costeTotal) + ' €';
                if (vrcAlertEl) {
                    if (res.alertaVrc) {
                        vrcAlertEl.style.display = 'block';
                        vrcAlertEl.textContent = '⚠️ Alerta Fiscal Ley 11/2021: el VRC (' + fmtNumES(getVal('vrc')) + ' €) supera tu puja máxima (' + fmtNumES(res.pujaMax) + ' €). Hacienda liquidará el ITP sobre el VRC.';
                    } else {
                        vrcAlertEl.style.display = 'none';
                    }
                }
                if (sem670El) {
                    const sem = evaluarSemaforo670JS(res.pujaMax, tasBase, esVivHab);
                    sem670El.classList.remove('sit-ok', 'sit-warn', 'sit-danger', 'sit-neutral');
                    sem670El.classList.add(sem.cls);
                    sem670El.textContent = sem.txt;
                }
            };

            tabsInv.forEach(function (tBtn) {
                tBtn.addEventListener('click', function () {
                    modoInv = tBtn.getAttribute('data-inv-mode') || 'flip';
                    tabsInv.forEach(function (b) { b.classList.remove('active'); });
                    tBtn.classList.add('active');
                    invBox.querySelectorAll('[data-inv-wrap]').forEach(function (w) {
                        w.style.display = (w.getAttribute('data-inv-wrap') === modoInv) ? 'flex' : 'none';
                    });
                    recalcularInv();
                });
            });
            inputsInv.forEach(function (inp) {
                inp.addEventListener('input', recalcularInv);
            });
            recalcularInv();
        }

        // Observatorio Histórico de Cierres BOE (benchmarks_cierre.json en Vercel CDN)
        const benchBox = containerEl.querySelector('[data-bench-box]');
        if (benchBox) {
            const prov = String(benchBox.getAttribute('data-prov') || '').toLowerCase();
            const cp = String(benchBox.getAttribute('data-cp') || '').replace(/\D/g, '');
            const sub = String(benchBox.getAttribute('data-subtipo') || 'vivienda').toLowerCase();
            const scopeEl = benchBox.querySelector('[data-bench-scope]');
            const bodyEl = benchBox.querySelector('[data-bench-body]');

            obtenerBenchmarksCierre().then(function (data) {
                if (!data || !bodyEl) {
                    if (scopeEl) scopeEl.textContent = 'En recopilación';
                    if (bodyEl) bodyEl.textContent = 'El Observatorio de Cierres BOE se actualiza diariamente con cada subasta concluida.';
                    return;
                }
                const cp3 = cp.length >= 3 ? cp.slice(0, 3) : '';
                let stat = null;
                let scopeLbl = '';
                if (cp3 && data.por_cp3 && data.por_cp3[cp3 + '|' + sub] && data.por_cp3[cp3 + '|' + sub].n >= 3) {
                    stat = data.por_cp3[cp3 + '|' + sub];
                    scopeLbl = 'Zona CP ' + cp3 + 'xx · ' + sub;
                } else if (prov && data.por_provincia && data.por_provincia[prov + '|' + sub] && data.por_provincia[prov + '|' + sub].n >= 2) {
                    stat = data.por_provincia[prov + '|' + sub];
                    scopeLbl = prov.toUpperCase() + ' · ' + sub;
                } else if (prov && data.por_provincia && data.por_provincia[prov + '|all'] && data.por_provincia[prov + '|all'].n >= 1) {
                    stat = data.por_provincia[prov + '|all'];
                    scopeLbl = 'Provincia ' + prov.toUpperCase();
                } else if (data.global && data.global[sub]) {
                    stat = data.global[sub];
                    scopeLbl = 'España · ' + sub;
                } else if (data.global && data.global.vivienda) {
                    stat = data.global.vivienda;
                    scopeLbl = 'España · vivienda';
                }

                if (!stat) {
                    if (scopeEl) scopeEl.textContent = 'Sin muestra aún';
                    bodyEl.textContent = 'Aún no hay cierres registrados para esta tipología. Se acumulan automáticamente cada día.';
                    return;
                }

                if (scopeEl) scopeEl.textContent = scopeLbl + ' (' + stat.n + ' cierres reales)';
                const medStr = stat.mediana_pct_adjudicacion !== null && stat.mediana_pct_adjudicacion !== undefined
                    ? (stat.mediana_pct_adjudicacion + '% valor subasta')
                    : 'Sin pujas válidas';
                const rangoStr = (stat.min_pct !== null && stat.max_pct !== null)
                    ? (stat.min_pct + '% – ' + stat.max_pct + '%')
                    : '—';
                bodyEl.innerHTML = `
                    <div class="dossier-metrics-grid" style="margin-bottom:8px;">
                        <div class="dossier-metric dm-highlight">
                            <span class="dm-lbl">Mediana Adjudicación</span>
                            <strong class="dm-val dm-blue">${escapeHtml(medStr)}</strong>
                            <span class="dm-sub">Sobre valor de subasta BOE</span>
                        </div>
                        <div class="dossier-metric">
                            <span class="dm-lbl">Subastas Desiertas</span>
                            <strong class="dm-val">${escapeHtml(stat.pct_desiertas)}%</strong>
                            <span class="dm-sub">Sin ningún postor</span>
                        </div>
                        <div class="dossier-metric">
                            <span class="dm-lbl">Rango Real Observado</span>
                            <strong class="dm-val">${escapeHtml(rangoStr)}</strong>
                            <span class="dm-sub">Total observatorio: ${escapeHtml(data.total_cierres_registrados || stat.n)} cierres</span>
                        </div>
                    </div>
                    <div style="font-size:0.75rem; color:var(--text-muted,#64748B);">Datos públicos verificados en <code>subastas.boe.es</code> al cierre de cada expediente. Muestra en crecimiento continuo diario.</div>
                `;
            });
        }

        // Watchlist: aviso 24h antes del cierre
        const watchBox = containerEl.querySelector('[data-watch-box]');
        if (watchBox) {
            const wInp = watchBox.querySelector('[data-watch-email]');
            const wBtn = watchBox.querySelector('[data-watch-btn]');
            const wMsg = watchBox.querySelector('[data-watch-msg]');
            try {
                const em = localStorage.getItem('radar_user_email') || localStorage.getItem('radar_pro_email') || '';
                if (wInp && em && !wInp.value) wInp.value = em;
            } catch (e) {}
            if (wBtn) {
                wBtn.addEventListener('click', function () {
                    const email = (wInp && wInp.value || '').trim().toLowerCase();
                    if (!email || email.indexOf('@') === -1) {
                        if (wMsg) { wMsg.style.color = '#B91C1C'; wMsg.textContent = 'Introduce un email válido.'; }
                        return;
                    }
                    wBtn.disabled = true;
                    fetch('https://radar-alertas-bot.onrender.com/api/watchlist', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            email: email,
                            id_subasta: watchBox.getAttribute('data-sid') || '',
                            titulo: watchBox.getAttribute('data-tit') || '',
                            cierre_iso: watchBox.getAttribute('data-cierre') || ''
                        })
                    }).then(function (r) { return r.json(); }).then(function (d) {
                        if (d && d.ok) {
                            try { localStorage.setItem('radar_user_email', email); } catch (e) {}
                            if (wMsg) { wMsg.style.color = '#047857'; wMsg.textContent = '✅ Expediente en vigilancia. Te avisaremos por email 24h antes del cierre.'; }
                        } else if (wMsg) {
                            wMsg.style.color = '#B91C1C'; wMsg.textContent = (d && d.error) || 'No se pudo activar el aviso.';
                        }
                    }).catch(function () {
                        if (wMsg) { wMsg.style.color = '#B91C1C'; wMsg.textContent = 'Error de conexión.'; }
                    }).finally(function () { wBtn.disabled = false; });
                });
            }
        }

        // Captación B2B contextual (Abogado / Financiación / Posesión)
        const b2bBox = containerEl.querySelector('[data-b2b-box]');
        if (b2bBox) {
            let servSel = 'abogado';
            const sBtns = b2bBox.querySelectorAll('[data-b2b-serv]');
            const bEmail = b2bBox.querySelector('[data-b2b-email]');
            const bTel = b2bBox.querySelector('[data-b2b-tel]');
            const bBtn = b2bBox.querySelector('[data-b2b-btn]');
            const bMsg = b2bBox.querySelector('[data-b2b-msg]');
            try {
                const em = localStorage.getItem('radar_user_email') || localStorage.getItem('radar_pro_email') || '';
                if (bEmail && em && !bEmail.value) bEmail.value = em;
            } catch (e) {}
            sBtns.forEach(function (sb) {
                sb.addEventListener('click', function () {
                    servSel = sb.getAttribute('data-b2b-serv') || 'abogado';
                    sBtns.forEach(function (x) { x.classList.remove('active'); });
                    sb.classList.add('active');
                });
            });
            if (bBtn) {
                bBtn.addEventListener('click', function () {
                    const email = (bEmail && bEmail.value || '').trim().toLowerCase();
                    if (!email || email.indexOf('@') === -1) {
                        if (bMsg) { bMsg.style.color = '#B91C1C'; bMsg.textContent = 'Introduce un email válido.'; }
                        return;
                    }
                    bBtn.disabled = true;
                    fetch('https://radar-alertas-bot.onrender.com/api/lead-b2b', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            email: email,
                            telefono: (bTel && bTel.value || '').trim(),
                            servicio: servSel,
                            id_subasta: b2bBox.getAttribute('data-sid') || '',
                            provincia: b2bBox.getAttribute('data-prov') || '',
                            valor_subasta: Number(b2bBox.getAttribute('data-val') || 0)
                        })
                    }).then(function (r) { return r.json(); }).then(function (d) {
                        if (d && d.ok) {
                            if (bMsg) { bMsg.style.color = '#047857'; bMsg.textContent = '✅ Solicitud recibida. Un especialista revisará el expediente y te contactará.'; }
                        } else if (bMsg) {
                            bMsg.style.color = '#B91C1C'; bMsg.textContent = (d && d.error) || 'No se pudo enviar.';
                        }
                    }).catch(function () {
                        if (bMsg) { bMsg.style.color = '#B91C1C'; bMsg.textContent = 'Error de conexión.'; }
                    }).finally(function () { bBtn.disabled = false; });
                });
            }
        }

        // Radar de Campo Colaborativo (+1 crédito gratis al aportar reporte)
        const campoBox = containerEl.querySelector('[data-campo-box]');
        if (campoBox) {
            const sidC = campoBox.getAttribute('data-sid') || '';
            const cList = campoBox.querySelector('[data-campo-list]');
            const cEmail = campoBox.querySelector('[data-campo-email]');
            const cTxt = campoBox.querySelector('[data-campo-txt]');
            const cBtn = campoBox.querySelector('[data-campo-btn]');
            const cMsg = campoBox.querySelector('[data-campo-msg]');
            try {
                const em = localStorage.getItem('radar_user_email') || localStorage.getItem('radar_pro_email') || '';
                if (cEmail && em && !cEmail.value) cEmail.value = em;
            } catch (e) {}
            const cargarNotas = function () {
                fetch('https://radar-alertas-bot.onrender.com/api/radar-campo?id=' + encodeURIComponent(sidC))
                    .then(function (r) { return r.json(); })
                    .then(function (d) {
                        const arr = (d && d.notas) || [];
                        if (!arr.length) {
                            if (cList) cList.textContent = 'Sin reportes de visita todavía. Sé el primero en aportar una nota de campo y gana +1 desbloqueo gratis.';
                            return;
                        }
                        if (cList) {
                            cList.innerHTML = arr.map(function (n) {
                                return '<div style="padding:7px 9px;border-radius:7px;background:var(--surface-subtle,#F8FAFC);border:1px solid var(--border,#E2E8F0);margin-bottom:6px;font-size:0.81rem;">👁️ ' + escapeHtml(n.comentario) + '</div>';
                            }).join('');
                        }
                    }).catch(function () {
                        if (cList) cList.textContent = 'Aporta una nota de campo si visitas la fachada (+1 crédito gratis).';
                    });
            };
            cargarNotas();
            if (cBtn) {
                cBtn.addEventListener('click', function () {
                    const email = (cEmail && cEmail.value || '').trim().toLowerCase();
                    const txt = (cTxt && cTxt.value || '').trim();
                    if (!email || txt.length < 12) {
                        if (cMsg) { cMsg.style.color = '#B91C1C'; cMsg.textContent = 'Indica un email válido y un comentario de al menos 12 caracteres.'; }
                        return;
                    }
                    cBtn.disabled = true;
                    fetch('https://radar-alertas-bot.onrender.com/api/radar-campo', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ id_subasta: sidC, email: email, comentario: txt })
                    }).then(function (r) { return r.json(); }).then(function (d) {
                        if (d && d.ok) {
                            if (cTxt) cTxt.value = '';
                            if (cMsg) { cMsg.style.color = '#047857'; cMsg.textContent = d.credito_ganado ? '🎉 ¡Nota publicada! Te hemos abonado +1 desbloqueo gratis en tu email.' : '✅ Nota registrada.'; }
                            cargarNotas();
                        } else if (cMsg) {
                            cMsg.style.color = '#B91C1C'; cMsg.textContent = (d && d.error) || 'No se pudo guardar.';
                        }
                    }).catch(function () {
                        if (cMsg) { cMsg.style.color = '#B91C1C'; cMsg.textContent = 'Error de conexión.'; }
                    }).finally(function () { cBtn.disabled = false; });
                });
            }
        }

        // Comprobador interactivo de Tasa Modelo 790 (Empleo Público)
        const feeBtns = containerEl.querySelectorAll('[data-fee-mode]');
        const feeResult = containerEl.querySelector('[data-fee-result]');
        if (feeBtns.length && feeResult) {
            const d = item.dossier || {};
            const tasaGen = d.tasaGeneralFmt || 'Consultar bases';
            const tasaRed = d.tasaReducidaFmt || '50% bonificación';
            const ahorroTxt = (d.tasaGeneralNum > 0) ? (' (Ahorras ' + tasaGen + ')') : '';

            feeBtns.forEach(function (btn) {
                btn.addEventListener('click', function () {
                    feeBtns.forEach(function (b) { b.classList.remove('active'); });
                    btn.classList.add('active');
                    const mode = btn.getAttribute('data-fee-mode');
                    feeResult.classList.remove('fee-res-std', 'fee-res-free', 'fee-res-half');

                    if (mode === 'paro') {
                        feeResult.classList.add('fee-res-free');
                        feeResult.innerHTML = '<strong>✅ TU TASA ES 0,00 € · EXENTO AL 100%' + escapeHtml(ahorroTxt) + '</strong> — Requisito: figurar como demandante de empleo al menos 1 mes antes de la convocatoria sin rechazar ofertas y rentas inferiores al SMI. Adjunta en IPS el <em>Informe de periodo ininterrumpido de demanda (SEPE)</em>.';
                    } else if (mode === 'exento') {
                        feeResult.classList.add('fee-res-free');
                        feeResult.innerHTML = '<strong>✅ TU TASA ES 0,00 € · EXENTO AL 100%' + escapeHtml(ahorroTxt) + '</strong> — Aplicable a personas con discapacidad ≥ 33%, Familia Numerosa Categoría Especial o víctimas de terrorismo/violencia de género. Marca la casilla de exención en Modelo 790 dentro de IPS.';
                    } else if (mode === 'reducida') {
                        feeResult.classList.add('fee-res-half');
                        feeResult.innerHTML = '<strong>🟡 TU TASA REDUCIDA ES ' + escapeHtml(tasaRed) + ' (-50% BONIFICACIÓN)</strong> — Aplicable a Familia Numerosa de Categoría General. Presenta o autoriza la consulta de tu Título de Familia Numerosa vigente al rellenar el Modelo 790 en IPS.';
                    } else {
                        feeResult.classList.add('fee-res-std');
                        feeResult.innerHTML = '<strong>Tasa estándar: ' + escapeHtml(tasaGen) + '</strong> — Se abona online con tarjeta o cuenta bancaria directamente al presentar la instancia en el Portal IPS (Modelo 790). Pulsa una opción verde si cumples exención para ahorrártela.';
                    }
                });
            });
        }
    }

    global.RadarDossier = {
        escapeHtml: escapeHtml,
        renderDossierHTML: renderDossierHTML,
        renderPaywallPreviewHTML: renderPaywallPreviewHTML,
        descargarDossierPDF: descargarDossierPDF,
        bindDossierEvents: bindDossierEvents,
        copiarTextoConFeedback: copiarTextoConFeedback,
        calcularPujaInversaJS: calcularPujaInversaJS,
        evaluarSemaforo670JS: evaluarSemaforo670JS
    };
})(window);
