// Dashboard App - Acceso a Internet Fijo Colombia

let rawData = [];
let filteredData = [];
let charts = {};
let colombiaMap;
let geojsonLayer;
let markersLayer; // Capa para los marcadores circulares

// --- Coordenadas de Departamentos (Referencia para Marcadores) ---
const deptCoords = {
    "AMAZONAS": [ -1.0197, -71.9373],
    "ANTIOQUIA": [6.2442, -75.5812],
    "ARAUCA": [7.0847, -70.7454],
    "ATLÁNTICO": [10.9639, -74.7964],
    "BOGOTÁ D.C.": [4.7110, -74.0721],
    "BOLÍVAR": [10.3910, -75.4794],
    "BOYACÁ": [5.5353, -73.3678],
    "CALDAS": [5.0681, -75.5173],
    "CAQUETÁ": [1.6144, -75.6062],
    "CASANARE": [5.3377, -72.3959],
    "CAUCA": [2.4411, -76.6061],
    "CESAR": [10.4631, -73.2532],
    "CHOCÓ": [5.6919, -76.6583],
    "CÓRDOBA": [8.7479, -75.8814],
    "CUNDINAMARCA": [4.6097, -74.0817],
    "GUAINÍA": [3.8653, -67.9239],
    "GUAVIARE": [2.5656, -72.6410],
    "HUILA": [2.9273, -75.2819],
    "LA GUAJIRA": [11.5444, -72.9069],
    "MAGDALENA": [11.2408, -74.1990],
    "META": [4.1420, -73.6266],
    "NARIÑO": [1.2136, -77.2811],
    "NORTE DE SANTANDER": [7.8939, -72.5078],
    "PUTUMAYO": [1.1498, -76.6465],
    "QUINDÍO": [4.5339, -75.6811],
    "RISARALDA": [4.8133, -75.6961],
    "SAN ANDRÉS Y PROVIDENCIA": [12.5833, -81.7000],
    "SANTANDER": [7.1193, -73.1227],
    "SUCRE": [9.3047, -75.3978],
    "TOLIMA": [4.4389, -75.2322],
    "VALLE DEL CAUCA": [3.4516, -76.5320],
    "VAUPÉS": [1.2521, -70.2351],
    "VICHADA": [6.1883, -67.4847]
};

// --- Configuración de Colores ---
const chartColors = [
    '#3498db', '#2ecc71', '#e67e22', '#9b59b6', '#f1c40f', 
    '#e74c3c', '#1abc9c', '#34495e', '#d35400', '#27ae60'
];

// --- Inicialización ---
document.addEventListener('DOMContentLoaded', async () => {
    showLoading();
    try {
        await loadData();
        initFilters();
        initCharts();
        await initMap();
        updateDashboard();
        setupEventListeners();
    } catch (error) {
        console.error("Error inicializando el dashboard:", error);
        alert("Error cargando los datos. Asegúrate de que internet_data.json exista en dashboard/data/");
    } finally {
        hideLoading();
    }
});

// --- Carga de Datos ---
async function loadData() {
    const apiUrl = window.DASHBOARD_API_URL || 'http://localhost:8001/api/internet-data';

    try {
        const apiResponse = await fetch(apiUrl);
        if (apiResponse.ok) {
            rawData = await apiResponse.json();
            filteredData = [...rawData];
            console.log(`Datos cargados desde API: ${rawData.length} registros`);
            return;
        }
    } catch (apiError) {
        console.warn('API no disponible, usando fallback JSON local.', apiError);
    }

    const response = await fetch('data/internet_data.json');
    rawData = await response.json();
    filteredData = [...rawData];
    console.log(`Datos cargados desde JSON local: ${rawData.length} registros`);
}

// --- Filtros ---
function initFilters() {
    const years = [...new Set(rawData.map(d => d.AÑO))].sort((a, b) => b - a);
    const depts = [...new Set(rawData.map(d => d.DEPARTAMENTO))].sort();
    const techs = [...new Set(rawData.map(d => d.TECNOLOGIA))].sort();
    const companies = [...new Set(rawData.map(d => d.PROVEEDOR))].sort();

    populateSelect('filter-year', years);
    populateSelect('filter-dept', depts);
    populateSelect('filter-tech', techs);
    populateSelect('filter-company', companies);
}

function populateSelect(id, items) {
    const select = document.getElementById(id);
    items.forEach(item => {
        const option = document.createElement('option');
        option.value = item;
        option.textContent = item;
        select.appendChild(option);
    });
}

// --- Lógica de Filtrado ---
function applyFilters() {
    const year = document.getElementById('filter-year').value;
    const dept = document.getElementById('filter-dept').value;
    const tech = document.getElementById('filter-tech').value;
    const company = document.getElementById('filter-company').value;

    filteredData = rawData.filter(d => {
        return (year === 'all' || d.AÑO.toString() === year) &&
               (dept === 'all' || d.DEPARTAMENTO === dept) &&
               (tech === 'all' || d.TECNOLOGIA === tech) &&
               (company === 'all' || d.PROVEEDOR === company);
    });

    updateDashboard();
}

// --- Actualización de UI ---
function updateDashboard() {
    updateKPIs();
    updateTimelineChart();
    updateTechChart();
    updateSegmentChart();
    updateCompanyChart();
    updateMap();
}

function updateKPIs() {
    const totalAccesos = filteredData.reduce((sum, d) => sum + d.num_accesos, 0);
    const avgSpeed = filteredData.length > 0 
        ? filteredData.reduce((sum, d) => sum + d.vel_downstream_mbps, 0) / filteredData.length 
        : 0;
    
    const fiberAccesos = filteredData
        .filter(d => d.TECNOLOGIA.includes('FIBER') || d.TECNOLOGIA.includes('FIBRA'))
        .reduce((sum, d) => sum + d.num_accesos, 0);
    const fiberPct = totalAccesos > 0 ? (fiberAccesos / totalAccesos) * 100 : 0;

    // Crecimiento (comparando último periodo vs anterior en la data filtrada)
    const periods = [...new Set(filteredData.map(d => d.PERIODO_LABEL))].sort();
    let growth = 0;
    if (periods.length >= 2) {
        const last = filteredData.filter(d => d.PERIODO_LABEL === periods[periods.length - 1]).reduce((sum, d) => sum + d.num_accesos, 0);
        const prev = filteredData.filter(d => d.PERIODO_LABEL === periods[periods.length - 2]).reduce((sum, d) => sum + d.num_accesos, 0);
        growth = prev > 0 ? ((last - prev) / prev) * 100 : 0;
    }

    document.getElementById('kpi-total-accesos').textContent = totalAccesos.toLocaleString();
    document.getElementById('kpi-avg-speed').textContent = `${avgSpeed.toFixed(1)} Mbps`;
    document.getElementById('kpi-fiber-pct').textContent = `${fiberPct.toFixed(1)}%`;
    document.getElementById('kpi-growth').textContent = `${growth >= 0 ? '+' : ''}${growth.toFixed(1)}%`;
    document.getElementById('kpi-growth').style.color = growth >= 0 ? 'var(--secondary-color)' : 'var(--accent-color)';
}

// --- Gráficas (Chart.js) ---
function initCharts() {
    // Timeline Chart
    charts.timeline = new Chart(document.getElementById('timeline-chart'), {
        type: 'line',
        data: { labels: [], datasets: [{ label: 'Accesos', data: [], borderColor: '#3498db', fill: false }] },
        options: { responsive: true, plugins: { legend: { display: false } } }
    });

    // Tech Chart
    charts.tech = new Chart(document.getElementById('tech-chart'), {
        type: 'bar',
        data: { labels: [], datasets: [{ label: 'Accesos', data: [], backgroundColor: chartColors }] },
        options: { indexAxis: 'y', responsive: true, plugins: { legend: { display: false } } }
    });

    // Segment Chart
    charts.segment = new Chart(document.getElementById('segment-chart'), {
        type: 'doughnut',
        data: { labels: [], datasets: [{ data: [], backgroundColor: chartColors }] },
        options: { responsive: true }
    });

    // Company Chart
    charts.company = new Chart(document.getElementById('company-chart'), {
        type: 'bar',
        data: { labels: [], datasets: [{ label: 'Accesos', data: [], backgroundColor: '#2ecc71' }] },
        options: { responsive: true, plugins: { legend: { display: false } } }
    });
}

function updateTimelineChart() {
    const dataByPeriod = aggregateBy(filteredData, 'PERIODO_LABEL', 'num_accesos');
    const sortedPeriods = Object.keys(dataByPeriod).sort();
    
    charts.timeline.data.labels = sortedPeriods;
    charts.timeline.data.datasets[0].data = sortedPeriods.map(p => dataByPeriod[p]);
    charts.timeline.update();
}

function updateTechChart() {
    const dataByTech = aggregateBy(filteredData, 'TECNOLOGIA', 'num_accesos');
    const sortedTechs = Object.entries(dataByTech).sort((a, b) => b[1] - a[1]).slice(0, 8);
    
    charts.tech.data.labels = sortedTechs.map(t => t[0]);
    charts.tech.data.datasets[0].data = sortedTechs.map(t => t[1]);
    charts.tech.update();
}

function updateSegmentChart() {
    const dataBySegment = aggregateBy(filteredData, 'SEGMENTO', 'num_accesos');
    
    charts.segment.data.labels = Object.keys(dataBySegment);
    charts.segment.data.datasets[0].data = Object.values(dataBySegment);
    charts.segment.update();
}

function updateCompanyChart() {
    const dataByCompany = aggregateBy(filteredData, 'PROVEEDOR', 'num_accesos');
    const topCompanies = Object.entries(dataByCompany).sort((a, b) => b[1] - a[1]).slice(0, 5);
    
    charts.company.data.labels = topCompanies.map(c => c[0]);
    charts.company.data.datasets[0].data = topCompanies.map(c => c[1]);
    charts.company.update();
}

// --- Mapa (Leaflet) ---
async function initMap() {
    colombiaMap = L.map('colombia-map').setView([4.5709, -74.2973], 5);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap'
    }).addTo(colombiaMap);

    // Inicializar capa de marcadores
    markersLayer = L.layerGroup().addTo(colombiaMap);

    try {
        const response = await fetch('https://raw.githubusercontent.com/gmarulanda/colombia-geojson/master/colombia.geo.json');
        const geoData = await response.json();
        
        geojsonLayer = L.geoJson(geoData, {
            style: mapStyle,
            onEachFeature: onEachFeature
        }).addTo(colombiaMap);
    } catch (e) {
        console.warn("GeoJSON no disponible, usando modo simplificado");
    }

    // Agregar leyenda
    const legend = L.control({position: 'bottomright'});
    legend.onAdd = function (map) {
        const div = L.DomUtil.create('div', 'info legend');
        const grades = [0, 10000, 50000, 100000, 200000, 500000, 1000000];
        const labels = [];
        
        div.innerHTML = '<strong>Accesos</strong><br>';
        for (let i = 0; i < grades.length; i++) {
            div.innerHTML +=
                '<i style="background:' + getColor(grades[i] + 1) + '"></i> ' +
                grades[i].toLocaleString() + (grades[i + 1] ? '&ndash;' + grades[i + 1].toLocaleString() + '<br>' : '+');
        }
        return div;
    };
    legend.addTo(colombiaMap);
}

function mapStyle(feature) {
    const deptName = feature.properties.NOMBRE_DPT || feature.properties.name;
    const total = filteredData
        .filter(d => d.DEPARTAMENTO.includes(deptName.toUpperCase()))
        .reduce((sum, d) => sum + d.num_accesos, 0);
    
    return {
        fillColor: getColor(total),
        weight: 1,
        opacity: 1,
        color: 'white',
        fillOpacity: 0.6
    };
}

function getColor(d) {
    return d > 1000000 ? '#084594' :
           d > 500000  ? '#2171b5' :
           d > 200000  ? '#4292c6' :
           d > 100000  ? '#6baed6' :
           d > 50000   ? '#9ecae1' :
           d > 10000   ? '#c6dbef' :
                         '#eff3ff';
}

function onEachFeature(feature, layer) {
    layer.on({
        mouseover: highlightFeature,
        mouseout: resetHighlight,
        click: filterByMap
    });
}

function highlightFeature(e) {
    const layer = e.target;
    layer.setStyle({
        weight: 5,
        color: '#666',
        dashArray: '',
        fillOpacity: 0.7
    });
    layer.bringToFront();
}

function resetHighlight(e) {
    geojsonLayer.resetStyle(e.target);
}

function filterByMap(e) {
    const deptName = e.target.feature.properties.NOMBRE_DPT || e.target.feature.properties.name;
    document.getElementById('filter-dept').value = deptName.toUpperCase();
    applyFilters();
}

function updateMap() {
    // 1. Actualizar estilos del GeoJSON (Choropleth)
    if (geojsonLayer) {
        geojsonLayer.eachLayer(layer => {
            geojsonLayer.resetStyle(layer);
        });
    }

    // 2. Limpiar marcadores anteriores
    if (markersLayer) {
        markersLayer.clearLayers();
    }

    // 3. Agrupar datos por departamento para los marcadores
    const deptData = filteredData.reduce((acc, d) => {
        const dept = d.DEPARTAMENTO;
        if (!acc[dept]) {
            acc[dept] = {
                total: 0,
                techs: {},
                companies: {}
            };
        }
        acc[dept].total += d.num_accesos;
        acc[dept].techs[d.TECNOLOGIA] = (acc[dept].techs[d.TECNOLOGIA] || 0) + d.num_accesos;
        acc[dept].companies[d.PROVEEDOR] = (acc[dept].companies[d.PROVEEDOR] || 0) + d.num_accesos;
        return acc;
    }, {});

    // 4. Dibujar marcadores circulares
    Object.entries(deptData).forEach(([dept, data]) => {
        const coords = deptCoords[dept];
        if (coords) {
            // Calcular radio basado en accesos (escala logarítmica o raíz cuadrada para mejor visualización)
            const radius = Math.sqrt(data.total) / 100 + 5; 
            
            // Obtener tecnología dominante
            const topTech = Object.entries(data.techs).sort((a, b) => b[1] - a[1])[0][0];
            
            const marker = L.circleMarker(coords, {
                radius: Math.min(radius, 40), // Limitar tamaño máximo
                fillColor: getColor(data.total),
                color: "#fff",
                weight: 1,
                opacity: 1,
                fillOpacity: 0.8
            });

            // Popup con información detallada
            marker.bindPopup(`
                <div class="map-popup">
                    <h4>${dept}</h4>
                    <hr>
                    <p><b>Total Accesos:</b> ${data.total.toLocaleString()}</p>
                    <p><b>Tecnología Principal:</b> ${topTech}</p>
                    <p><b>Empresa Líder:</b> ${Object.entries(data.companies).sort((a, b) => b[1] - a[1])[0][0]}</p>
                </div>
            `);

            // Tooltip al hacer hover
            marker.bindTooltip(`${dept}: ${data.total.toLocaleString()} accesos`);

            marker.addTo(markersLayer);
        }
    });
}

// --- Helpers ---
function aggregateBy(data, key, measure) {
    return data.reduce((acc, d) => {
        const val = d[key];
        acc[val] = (acc[val] || 0) + d[measure];
        return acc;
    }, {});
}

function setupEventListeners() {
    ['filter-year', 'filter-dept', 'filter-tech', 'filter-company'].forEach(id => {
        document.getElementById(id).addEventListener('change', applyFilters);
    });

    document.getElementById('reset-filters').addEventListener('click', () => {
        ['filter-year', 'filter-dept', 'filter-tech', 'filter-company'].forEach(id => {
            document.getElementById(id).value = 'all';
        });
        applyFilters();
    });

    document.getElementById('dark-mode-toggle').addEventListener('click', () => {
        document.body.classList.toggle('dark-mode');
        const icon = document.querySelector('#dark-mode-toggle i');
        icon.classList.toggle('fa-moon');
        icon.classList.toggle('fa-sun');
    });
}

function showLoading() {
    const loader = document.createElement('div');
    loader.id = 'loader';
    loader.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(255,255,255,0.8);display:flex;justify-content:center;align-items:center;z-index:9999;';
    loader.innerHTML = '<i class="fas fa-spinner fa-spin fa-3x" style="color:var(--primary-color)"></i>';
    document.body.appendChild(loader);
}

function hideLoading() {
    const loader = document.getElementById('loader');
    if (loader) loader.remove();
}
