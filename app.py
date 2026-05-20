from flask import Flask, request, jsonify
import numpy as np

app = Flask(__name__)

MATERIALES = {
    "Cobre":         (5.8e7,  1.0,   1.0),
    "Plata":         (6.1e7,  1.0,   1.0),
    "Oro":           (4.1e7,  1.0,   1.0),
    "Aluminio":      (3.5e7,  1.0,   1.0),
    "Hierro":        (1.0e7,  1.0, 200.0),
    "Agua de mar":   (4.0,   80.0,   1.0),
    "Tierra húmeda": (0.01,  10.0,   1.0),
    "Tierra seca":   (0.001,  4.0,   1.0),
    "Vidrio":        (1e-12,  6.0,   1.0),
    "Aire":          (1e-15,  1.0,   1.0),
    "Teflon":        (1e-23,  2.1,   1.0),
    "Cuarzo":        (1e-17,  3.8,   1.0),
    "Madera seca":   (1e-10,  2.5,   1.0),
}

def calcular(frecuencias, sigma, epsilon_r, mu_r):
    e0 = 8.854187817e-12
    u0 = 4 * np.pi * 1e-7
    omega = 2 * np.pi * frecuencias
    eps = epsilon_r * e0
    mu  = mu_r * u0
    gamma = (
        1j * omega * np.sqrt(mu * eps)
        * np.sqrt(1 - 1j * sigma / (omega * eps + 1e-30))
    )
    alpha = np.real(gamma)
    beta  = np.imag(gamma)
    delta = np.where(alpha > 1e-20, 1.0 / alpha, np.full_like(alpha, np.nan))
    return alpha, beta, delta

HTML = r"""
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Análisis Electromagnético</title>
<script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Share+Tech+Mono&display=swap" rel="stylesheet">
<style>
:root {
    --bg:     #040810;
    --panel:  #080f1e;
    --border: #0d2a4a;
    --cyan:   #00e5ff;
    --orange: #ff6d00;
    --green:  #39ff14;
    --purple: #b57bee;
    --text:   #b0c4de;
}
* { margin:0; padding:0; box-sizing:border-box; }
body { background:var(--bg); color:var(--text); font-family:'Share Tech Mono',monospace; }
.wrapper { max-width:1450px; margin:auto; padding:25px; }

/* ── HEADER ── */
header { text-align:center; margin-bottom:30px; display:flex; align-items:center; justify-content:center; }
.header-text { flex:1; text-align:center; padding:0 15px; }
header h1 { font-family:'Orbitron'; color:var(--cyan); font-size:34px; margin-bottom:8px; }
header h2 { font-family:'Orbitron'; color:white; font-size:17px; margin-bottom:6px; }
header h3 { font-family:'Orbitron'; color:#7ab8d4; font-size:13px; font-weight:400; letter-spacing:1px; }

/* ── TABS ── */
.tabs { display:flex; gap:4px; margin-bottom:20px; border-bottom:1px solid var(--border); }
.tab {
    padding:10px 22px; background:transparent;
    border:1px solid transparent; border-bottom:none;
    color:#5a7a9a; font-family:'Orbitron'; font-size:12px;
    cursor:pointer; transition:.2s; border-radius:4px 4px 0 0;
}
.tab:hover { color:var(--cyan); border-color:var(--border); }
.tab.active { color:var(--cyan); border-color:var(--border); background:var(--panel); }
.tab-content { display:none; }
.tab-content.active { display:block; }

/* ── LAYOUT GENERAL ── */
.layout { display:grid; grid-template-columns:320px 1fr; gap:20px; }
.panel { background:var(--panel); border:1px solid var(--border); padding:20px; border-radius:5px; }
.field { margin-bottom:15px; }
.field label { display:block; margin-bottom:6px; color:#5a7a9a; font-size:13px; }
.field input,
.field select {
    width:100%; padding:10px; background:#0a1628;
    border:1px solid var(--border); color:var(--cyan);
    font-family:'Share Tech Mono',monospace; font-size:16px;
}
.freq-row { display:flex; gap:10px; }
.freq-row input  { flex:2; }
.freq-row select { flex:1; }
button {
    width:100%; padding:12px; background:transparent;
    border:1px solid var(--cyan); color:var(--cyan);
    font-family:'Orbitron'; cursor:pointer; transition:.3s; margin-top:10px;
}
button:hover { background:var(--cyan); color:black; }

/* ── CARDS RESULTADO ── */
.res-box  { background:var(--panel); border:1px solid var(--border); padding:20px; border-radius:5px; margin-bottom:20px; }
.res-grid { display:grid; grid-template-columns:1fr 1fr; gap:18px; }
.res-card { background:#020b18; border:1px solid var(--border); border-radius:5px; padding:22px; }
.res-card-title { text-align:center; color:#7a9ab8; margin-bottom:10px; font-size:14px; }
.res-valor { text-align:center; font-size:20px; font-weight:bold; }

/* ── GRAFICAS ── */
.grafica-card { background:var(--panel); border:1px solid var(--border); border-radius:5px; margin-bottom:20px; }
.grafica-header { text-align:center; padding:12px; border-bottom:1px solid var(--border); color:#7a9ab8; }
.plot-area { padding:10px; }

/* ── SLIDER ── */
input[type=range] {
    -webkit-appearance:none; width:100%; height:6px;
    background:var(--border); border-radius:3px; outline:none;
    border:none; padding:0;
}
input[type=range]::-webkit-slider-thumb {
    -webkit-appearance:none; width:16px; height:16px;
    border-radius:50%; background:var(--cyan); cursor:pointer;
}

/* ── TABLA PROF ── */
.prof-table { width:100%; border-collapse:collapse; margin-top:12px; font-size:13px; }
.prof-table th { color:#5a7a9a; text-align:left; padding:6px 8px; border-bottom:1px solid var(--border); }
.prof-table td { padding:6px 8px; border-bottom:1px solid #0a1a2e; }
.prof-table td:last-child { color:var(--orange); text-align:right; }

/* ── INFO BOX ── */
.info-box {
    background:#020b18; border:1px solid var(--border);
    border-radius:5px; padding:14px; margin-top:14px;
    font-size:12px; line-height:1.7; color:#7a9ab8;
}
.info-box strong { color:var(--cyan); }

@media(max-width:900px) { .layout { grid-template-columns:1fr; } }
</style>
</head>
<body>
<div class="wrapper">

  <!-- HEADER -->
  <header>
    <div class="header-text">
      <h1>UNIVERSIDAD TECNICA DE AMBATO</h1>
      <h3>FACULTAD DE INGENIERIA EN SISTEMAS, ELECTRONICA E INDUSTRIAL</h3>
      <h2>INGENIERIA EN TELECOMUNICACIONES</h2>
    </div>
  </header>

  <!-- TABS -->
  <div class="tabs">
    <div class="tab active" onclick="switchTab('graficas')">Gráficas</div>
    <div class="tab"        onclick="switchTab('profundidad')">Análisis de Profundidad</div>
  </div>

  <!-- ══════════════════════════════════════════
       TAB 1 — GRÁFICAS (original)
  ══════════════════════════════════════════ -->
  <div id="tab-graficas" class="tab-content active">
    <div class="layout">

      <aside class="panel">
        <div class="field">
          <label>Material</label>
          <select id="sel-mat">
            <optgroup label="Conductores">
              <option value="Cobre">Cobre</option>
              <option value="Plata">Plata</option>
              <option value="Oro">Oro</option>
              <option value="Aluminio">Aluminio</option>
              <option value="Hierro">Hierro</option>
            </optgroup>
            <optgroup label="Materiales Conductivos">
              <option value="Agua de mar">Agua de mar</option>
              <option value="Tierra húmeda">Tierra húmeda</option>
              <option value="Tierra seca">Tierra seca</option>
            </optgroup>
            <optgroup label="Dieléctricos">
              <option value="Vidrio">Vidrio</option>
              <option value="Aire">Aire</option>
              <option value="Teflon">Teflon</option>
              <option value="Cuarzo">Cuarzo</option>
              <option value="Madera seca">Madera seca</option>
            </optgroup>
          </select>
        </div>
        <div class="field">
          <label>Frecuencia mínima</label>
          <div class="freq-row">
            <input type="number" id="f_min" value="1">
            <select id="unidad_min">
              <option value="1">Hz</option>
              <option value="1000">KHz</option>
              <option value="1000000" selected>MHz</option>
              <option value="1000000000">GHz</option>
            </select>
          </div>
        </div>
        <div class="field">
          <label>Frecuencia máxima</label>
          <div class="freq-row">
            <input type="number" id="f_max" value="10">
            <select id="unidad_max">
              <option value="1">Hz</option>
              <option value="1000">KHz</option>
              <option value="1000000">MHz</option>
              <option value="1000000000" selected>GHz</option>
            </select>
          </div>
        </div>
        <div class="field">
          <label>Puntos</label>
          <input type="number" id="n_pts" value="400">
        </div>
        <button id="btn-calc">CALCULAR</button>
      </aside>

      <section>
        <div class="res-box">
          <div class="res-grid">
            <div class="res-card">
              <div class="res-card-title">α — Constante de Atenuación</div>
              <div class="res-valor" style="color:var(--cyan)"   id="res-alpha">-</div>
            </div>
            <div class="res-card">
              <div class="res-card-title">β — Constante de Fase</div>
              <div class="res-valor" style="color:var(--orange)" id="res-beta">-</div>
            </div>
            <div class="res-card">
              <div class="res-card-title">δ — Profundidad de Penetración</div>
              <div class="res-valor" style="color:var(--green)"  id="res-delta">-</div>
            </div>
            <div class="res-card">
              <div class="res-card-title">γ — Constante de Propagación</div>
              <div class="res-valor" style="color:var(--purple)" id="res-gamma">-</div>
            </div>
          </div>
        </div>
        <div class="grafica-card">
          <div class="grafica-header">α — Constante de Atenuación</div>
          <div class="plot-area"><div id="g-alpha"></div></div>
        </div>
        <div class="grafica-card">
          <div class="grafica-header">β — Constante de Fase</div>
          <div class="plot-area"><div id="g-beta"></div></div>
        </div>
        <div class="grafica-card">
          <div class="grafica-header">δ — Profundidad de Penetración</div>
          <div class="plot-area"><div id="g-delta"></div></div>
        </div>
      </section>
    </div>
  </div>

  <!-- ══════════════════════════════════════════
       TAB 2 — ANÁLISIS DE PROFUNDIDAD
  ══════════════════════════════════════════ -->
  <div id="tab-profundidad" class="tab-content">
    <div class="layout">

      <!-- PANEL IZQUIERDO -->
      <aside class="panel">
        <div style="font-family:'Orbitron';color:var(--cyan);font-size:14px;margin-bottom:16px;">
          Análisis: Profundidad de Penetración
        </div>

        <div class="field">
          <label>Conductor 1:</label>
          <select id="p-mat1">
            <option value="Cobre" selected>Cobre</option>
            <option value="Plata">Plata</option>
            <option value="Oro">Oro</option>
            <option value="Aluminio">Aluminio</option>
            <option value="Hierro">Hierro</option>
            <option value="Agua de mar">Agua de mar</option>
            <option value="Tierra húmeda">Tierra húmeda</option>
            <option value="Tierra seca">Tierra seca</option>
            <option value="Vidrio">Vidrio</option>
            <option value="Aire">Aire</option>
            <option value="Teflon">Teflon</option>
            <option value="Cuarzo">Cuarzo</option>
            <option value="Madera seca">Madera seca</option>
          </select>
        </div>

        <div class="field">
          <label>Conductor 2:</label>
          <select id="p-mat2">
            <option value="Cobre">Cobre</option>
            <option value="Plata">Plata</option>
            <option value="Oro">Oro</option>
            <option value="Aluminio" selected>Aluminio</option>
            <option value="Hierro">Hierro</option>
            <option value="Agua de mar">Agua de mar</option>
            <option value="Tierra húmeda">Tierra húmeda</option>
            <option value="Tierra seca">Tierra seca</option>
            <option value="Vidrio">Vidrio</option>
            <option value="Aire">Aire</option>
            <option value="Teflon">Teflon</option>
            <option value="Cuarzo">Cuarzo</option>
            <option value="Madera seca">Madera seca</option>
          </select>
        </div>

        <div class="field">
          <label>Conductor 3:</label>
          <select id="p-mat3">
            <option value="Cobre">Cobre</option>
            <option value="Plata" selected>Plata</option>
            <option value="Oro">Oro</option>
            <option value="Aluminio">Aluminio</option>
            <option value="Hierro">Hierro</option>
            <option value="Agua de mar">Agua de mar</option>
            <option value="Tierra húmeda">Tierra húmeda</option>
            <option value="Tierra seca">Tierra seca</option>
            <option value="Vidrio">Vidrio</option>
            <option value="Aire">Aire</option>
            <option value="Teflon">Teflon</option>
            <option value="Cuarzo">Cuarzo</option>
            <option value="Madera seca">Madera seca</option>
          </select>
        </div>

        <div class="field">
          <label>Frecuencia (log10): <span id="slider-label" style="color:var(--cyan)">1 MHz</span></label>
          <input type="range" id="p-slider" min="1" max="9" step="0.01" value="6"
                 oninput="updateSliderLabel(this.value)">
        </div>

        <div class="field">
          <label>Unidad de frecuencia</label>
          <select id="p-unidad">
            <option value="1">Hz</option>
            <option value="1000">KHz</option>
            <option value="1000000" selected>MHz</option>
            <option value="1000000000">GHz</option>
          </select>
        </div>

        <button id="btn-prof">Mostrar Análisis</button>
        <button id="btn-export" style="border-color:var(--orange);color:var(--orange);margin-top:8px;">Exportar</button>

        <div class="info-box" id="prof-resumen" style="display:none"></div>

        <table class="prof-table" id="prof-tabla" style="display:none">
          <thead>
            <tr>
              <th>Material</th>
              <th style="text-align:right">Profundidad (m)</th>
            </tr>
          </thead>
          <tbody id="prof-tbody"></tbody>
        </table>
      </aside>

      <!-- GRÁFICAS DERECHA -->
      <section>
        <div class="grafica-card">
          <div class="grafica-header" id="g-p1-title">Conductor 1</div>
          <div class="plot-area"><div id="g-p1"></div></div>
        </div>
        <div class="grafica-card">
          <div class="grafica-header" id="g-p2-title">Conductor 2</div>
          <div class="plot-area"><div id="g-p2"></div></div>
        </div>
        <div class="grafica-card">
          <div class="grafica-header" id="g-p3-title">Conductor 3</div>
          <div class="plot-area"><div id="g-p3"></div></div>
        </div>
      </section>
    </div>
  </div>

</div><!-- /wrapper -->

<script>
/* ── TABS ── */
function switchTab(name) {
    document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.tab').forEach(el => el.classList.remove('active'));
    document.getElementById('tab-' + name).classList.add('active');
    event.target.classList.add('active');
}

/* ── PLOTLY CONFIG ── */
const CFG = {
    responsive: true, displayModeBar: true, scrollZoom: true, displaylogo: false,
    modeBarButtonsToRemove: ['toImage','sendDataToCloud','editInChartStudio','lasso2d','select2d']
};

const LAYOUT_BASE = {
    paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: '#080f1e',
    font: { color:'#7a9ab8', family:"'Share Tech Mono',monospace" },
    xaxis: {
        type:'log', title:{ text:'Frecuencia (Hz)', font:{ color:'#5a8aaa', size:12 } },
        gridcolor:'#0d2a4a', zerolinecolor:'#0d2a4a', tickcolor:'#0d2a4a', linecolor:'#0d2a4a'
    },
    yaxis: {
        type:'log', gridcolor:'#0d2a4a', zerolinecolor:'#0d2a4a',
        tickcolor:'#0d2a4a', linecolor:'#0d2a4a'
    },
    dragmode:'pan', hovermode:'x unified',
    hoverlabel:{ bgcolor:'#080f1e', bordercolor:'#0d2a4a',
        font:{ color:'#00e5ff', family:"'Share Tech Mono',monospace", size:13 } },
    modebar:{ bgcolor:'rgba(4,8,16,0.8)', color:'#5a7a9a', activecolor:'#00e5ff' },
    margin:{ t:20, b:50, l:60, r:20 }
};

function fmt(v) {
    if (v == null || isNaN(v) || !isFinite(v)) return "∞";
    return Number(v).toFixed(4);
}

function plotLine(id, x, y, color, yLabel) {
    const layout = JSON.parse(JSON.stringify(LAYOUT_BASE));
    layout.yaxis.title = { text: yLabel || '', font:{ color:'#5a8aaa', size:12 } };
    Plotly.newPlot(id, [{
        x, y, type:'scatter', mode:'lines',
        line:{ color, width:2 },
        hovertemplate:'<b>f:</b> %{x:.4e} Hz<br><b>valor:</b> %{y:.4e}<extra></extra>'
    }], layout, CFG);
}

/* ─── TAB 1: GRÁFICAS ─── */
document.getElementById('btn-calc').addEventListener('click', async () => {
    const fmin = parseFloat(document.getElementById('f_min').value)
               * parseFloat(document.getElementById('unidad_min').value);
    const fmax = parseFloat(document.getElementById('f_max').value)
               * parseFloat(document.getElementById('unidad_max').value);
    const payload = {
        material: document.getElementById('sel-mat').value,
        f_min: fmin, f_max: fmax,
        n_pts: parseInt(document.getElementById('n_pts').value)
    };
    const res = await fetch('/calcular', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify(payload)
    });
    const d = await res.json();
    plotLine('g-alpha', d.f, d.alpha, '#00e5ff', 'α (Np/m)');
    plotLine('g-beta',  d.f, d.beta,  '#ff6d00', 'β (rad/m)');
    plotLine('g-delta', d.f, d.delta, '#39ff14', 'δ (m)');
    const mid = Math.floor(d.f.length / 2);
    const a = d.alpha[mid], b = d.beta[mid], del = d.delta[mid];
    document.getElementById('res-alpha').textContent = fmt(a);
    document.getElementById('res-beta').textContent  = fmt(b);
    document.getElementById('res-delta').textContent = fmt(del);
    document.getElementById('res-gamma').textContent = fmt(a) + " + j" + fmt(b);
});

/* ─── TAB 2: PROFUNDIDAD ─── */
function updateSliderLabel(val) {
    const freq = Math.pow(10, parseFloat(val));
    const unidad = parseInt(document.getElementById('p-unidad').value);
    const labels = {1:'Hz', 1000:'KHz', 1000000:'MHz', 1000000000:'GHz'};
    const display = (freq / unidad).toFixed(2);
    document.getElementById('slider-label').textContent = display + ' ' + labels[unidad];
}

document.getElementById('btn-prof').addEventListener('click', async () => {
    const mats = [
        document.getElementById('p-mat1').value,
        document.getElementById('p-mat2').value,
        document.getElementById('p-mat3').value
    ];
    const freqLog = parseFloat(document.getElementById('p-slider').value);
    const freqHz  = Math.pow(10, freqLog);

    const res = await fetch('/profundidad', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({ materiales: mats, frecuencia: freqHz })
    });
    const d = await res.json();

    const colores = ['#ff9800', '#ff9800', '#ff9800'];
    const yLabels = ['Profundidad (m)', 'Profundidad (m)', 'Profundidad (m)'];

    mats.forEach((mat, i) => {
        const layoutP = JSON.parse(JSON.stringify(LAYOUT_BASE));
        layoutP.yaxis = {
            ...layoutP.yaxis,
            type: 'linear',
            title:{ text:'Profundidad (m)', font:{ color:'#5a8aaa', size:12 } }
        };
        layoutP.title = { text: mat, font:{ color:'#b0c4de', size:14 }, x:0.5 };

        document.getElementById('g-p' + (i+1) + '-title').textContent = mat;

        Plotly.newPlot('g-p' + (i+1), [{
            x: d.frecuencias,
            y: d.deltas[i],
            type:'scatter', mode:'lines',
            line:{ color: colores[i], width:2 },
            hovertemplate:'<b>f:</b> %{x:.4e} Hz<br><b>δ:</b> %{y:.4e} m<extra></extra>'
        }], layoutP, CFG);
    });

    /* tabla y resumen */
    const tbody = document.getElementById('prof-tbody');
    tbody.innerHTML = '';
    let mayor = { mat:'', val:-Infinity };
    let menor = { mat:'', val:Infinity };

    d.delta_f.forEach((val, i) => {
        const tr = document.createElement('tr');
        tr.innerHTML = `<td>${mats[i]}</td><td>${val != null ? val.toFixed(5) : '∞'}</td>`;
        tbody.appendChild(tr);
        if (val != null && val > mayor.val) { mayor.val = val; mayor.mat = mats[i]; }
        if (val != null && val < menor.val) { menor.val = val; menor.mat = mats[i]; }
    });

    document.getElementById('prof-tabla').style.display   = 'table';
    const resumen = document.getElementById('prof-resumen');
    resumen.style.display = 'block';
    resumen.innerHTML =
        `<strong>Análisis listo.</strong> Mayor profundidad media: ` +
        `<strong>${mayor.mat}</strong> (${mayor.val.toFixed(5)} m) — ` +
        `Menor: <strong>${menor.mat}</strong> (${menor.val.toFixed(5)} m)`;
});

/* Exportar CSV */
document.getElementById('btn-export').addEventListener('click', () => {
    const tbody = document.getElementById('prof-tbody');
    if (!tbody.children.length) { alert('Primero ejecuta el análisis.'); return; }
    let csv = 'Material,Profundidad (m)\n';
    for (const tr of tbody.children) {
        const cols = tr.querySelectorAll('td');
        csv += cols[0].textContent + ',' + cols[1].textContent + '\n';
    }
    const a = document.createElement('a');
    a.href = 'data:text/csv;charset=utf-8,' + encodeURIComponent(csv);
    a.download = 'profundidad_penetracion.csv';
    a.click();
});
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return HTML

@app.route("/calcular", methods=["POST"])
def calcular_ruta():
    d      = request.get_json()
    nombre = d["material"]
    sigma, epsilon_r, mu_r = MATERIALES[nombre]
    f_min  = float(d.get("f_min", 1e3))
    f_max  = float(d.get("f_max", 1e10))
    n_pts  = int(d.get("n_pts", 400))
    frecuencias = np.logspace(np.log10(f_min), np.log10(f_max), n_pts)
    alpha, beta, delta = calcular(frecuencias, sigma, epsilon_r, mu_r)
    def limpia(arr):
        return [None if (np.isnan(v) or np.isinf(v) or v <= 0) else round(float(v), 4) for v in arr]
    return jsonify({"f": frecuencias.tolist(), "alpha": limpia(alpha), "beta": limpia(beta), "delta": limpia(delta)})

@app.route("/profundidad", methods=["POST"])
def profundidad_ruta():
    d         = request.get_json()
    materiales = d["materiales"]
    freq_punto = float(d["frecuencia"])

    n_pts = 400
    f_min, f_max = 1.0, 1e9
    frecuencias = np.logspace(np.log10(f_min), np.log10(f_max), n_pts)

    deltas_curvas = []
    deltas_en_f   = []

    for nombre in materiales:
        sigma, epsilon_r, mu_r = MATERIALES[nombre]
        _, _, delta = calcular(frecuencias, sigma, epsilon_r, mu_r)
        curva = [None if (np.isnan(v) or np.isinf(v) or v <= 0) else round(float(v), 6) for v in delta]
        deltas_curvas.append(curva)

        # delta en la frecuencia del slider
        arr_f = np.array([freq_punto])
        _, _, d_f = calcular(arr_f, sigma, epsilon_r, mu_r)
        val = float(d_f[0])
        deltas_en_f.append(None if (np.isnan(val) or np.isinf(val) or val <= 0) else round(val, 6))

    return jsonify({
        "frecuencias": frecuencias.tolist(),
        "deltas":      deltas_curvas,
        "delta_f":     deltas_en_f
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)