// JavaScript for Indian City Weather & Accident Dashboard

let currentCity = "bengaluru";
let mapInstance = null;
let markersLayer = null;
let heatLayer = null;
let heatmapActive = true;
let chartInstances = {};
let rawDataCache = [];
let currentPage = 1;
const pageSize = 20;

document.addEventListener("DOMContentLoaded", () => {
    initApp();
});

function initApp() {
    initEventListeners();
    initMap();
    loadAllCityData(currentCity);
    initPredictionControls();
}

function initEventListeners() {
    // City Selector
    const citySelect = document.getElementById("citySelect");
    citySelect.addEventListener("change", (e) => {
        currentCity = e.target.value;
        const exportBtn = document.getElementById("exportCsvBtn");
        exportBtn.href = `/api/export-csv?city=${currentCity}`;
        
        const cityNames = {
            "bengaluru": "Bengaluru Metropolitan",
            "delhi": "Delhi NCR",
            "mumbai": "Mumbai Metropolitan",
            "combined": "All 3 Comparative Metros"
        };
        const nameEl = document.getElementById("overviewCityName");
        if (nameEl) nameEl.textContent = cityNames[currentCity] || currentCity;
        
        loadAllCityData(currentCity);
    });

    // Map filters
    document.getElementById("mapWeatherFilter").addEventListener("change", () => loadGeospatialData());
    document.getElementById("mapSeverityFilter").addEventListener("change", () => loadGeospatialData());
    
    // Heatmap Toggle
    document.getElementById("toggleHeatmapBtn").addEventListener("click", () => {
        heatmapActive = !heatmapActive;
        const statusEl = document.getElementById("heatmapStatus");
        statusEl.textContent = heatmapActive ? "ON" : "OFF";
        if (heatLayer) {
            if (heatmapActive) {
                mapInstance.addLayer(heatLayer);
            } else {
                mapInstance.removeLayer(heatLayer);
            }
        }
    });

    // Prediction Form Button
    document.getElementById("runPredictionBtn").addEventListener("click", runPredictionSimulation);

    // Range Sliders
    const rainSlider = document.getElementById("inputPrecipitation");
    const rainDisplay = document.getElementById("rainValDisplay");
    rainSlider.addEventListener("input", (e) => {
        rainDisplay.textContent = `${parseFloat(e.target.value).toFixed(1)} mm/hr`;
    });

    const visSlider = document.getElementById("inputVisibility");
    const visDisplay = document.getElementById("visibilityValDisplay");
    visSlider.addEventListener("input", (e) => {
        visDisplay.textContent = `${e.target.value} m`;
    });

    // Quick sync weather condition to sliders
    document.getElementById("inputWeatherCondition").addEventListener("change", (e) => {
        const cond = e.target.value;
        if (cond === "Heavy Monsoon Rain" || cond === "Thunderstorm") {
            rainSlider.value = 45;
            visSlider.value = 600;
            document.getElementById("inputRoadSurface").value = "Waterlogged / Flooded";
        } else if (cond === "Moderate Rain") {
            rainSlider.value = 15;
            visSlider.value = 1800;
            document.getElementById("inputRoadSurface").value = "Wet & Pothole-ridden";
        } else if (cond === "Dense Fog / Winter Smog") {
            rainSlider.value = 0;
            visSlider.value = 90;
            document.getElementById("inputRoadSurface").value = "Damp / Dew Surface";
        } else if (cond === "Clear / Sunny") {
            rainSlider.value = 0;
            visSlider.value = 5000;
            document.getElementById("inputRoadSurface").value = "Dry";
        }
        rainDisplay.textContent = `${parseFloat(rainSlider.value).toFixed(1)} mm/hr`;
        visDisplay.textContent = `${visSlider.value} m`;
        runPredictionSimulation();
    });

    // Table Search & Pagination
    document.getElementById("tableSearch").addEventListener("input", () => {
        currentPage = 1;
        renderTable();
    });

    document.getElementById("prevPageBtn").addEventListener("click", () => {
        if (currentPage > 1) {
            currentPage--;
            renderTable();
        }
    });

    document.getElementById("nextPageBtn").addEventListener("click", () => {
        const filtered = getFilteredTableData();
        if (currentPage * pageSize < filtered.length) {
            currentPage++;
            renderTable();
        }
    });
}

function switchTab(tabId) {
    document.querySelectorAll(".tab-content").forEach(el => el.classList.add("hidden"));
    document.querySelectorAll(".tab-btn").forEach(btn => {
        btn.classList.remove("active");
        btn.classList.add("text-slate-400");
    });

    const targetSection = document.getElementById(`tab-${tabId}`);
    if (targetSection) targetSection.classList.remove("hidden");

    const activeBtn = document.querySelector(`[data-tab="${tabId}"]`);
    if (activeBtn) {
        activeBtn.classList.add("active");
        activeBtn.classList.remove("text-slate-400");
    }

    if (tabId === "geospatial" && mapInstance) {
        setTimeout(() => mapInstance.invalidateSize(), 200);
    }
}

// Load all dashboard components for the current city
function loadAllCityData(city) {
    loadSummaryData(city);
    loadWeatherBreakdownData(city);
    loadCorrelationData(city);
    loadTemporalData(city);
    loadGeospatialData();
    runPredictionSimulation();
}

// 1. KPI Summary
async function loadSummaryData(city) {
    try {
        const res = await fetch(`/api/summary?city=${city}`);
        const data = await res.json();

        document.getElementById("kpiTotalAccidents").textContent = Number(data.total_accidents).toLocaleString();
        document.getElementById("kpiWeatherPct").textContent = `${data.weather_related_percentage}%`;
        document.getElementById("kpiWeatherCount").textContent = `${data.weather_related_count} inclement events`;
        document.getElementById("kpiRelativeRisk").textContent = `${data.relative_risk_multiplier}x`;
        document.getElementById("kpiFatalAccidents").textContent = Number(data.fatal_accidents).toLocaleString();
        document.getElementById("kpiFatalityRate").textContent = `${data.weather_fatality_rate}% in rain/fog (vs ${data.clear_fatality_rate}% clear)`;
        document.getElementById("kpiTwoWheeler").textContent = `${data.two_wheeler_vulnerability_pct}%`;
        document.getElementById("kpiPeakHazard").textContent = data.highest_hazard_weather;
    } catch (e) {
        console.error("Error loading summary:", e);
    }
}

// 2. Weather Breakdown & Charts
async function loadWeatherBreakdownData(city) {
    try {
        const res = await fetch(`/api/weather-breakdown?city=${city}`);
        const data = await res.json();

        // Populate Table
        const tbody = document.getElementById("overviewTableBody");
        tbody.innerHTML = "";
        data.forEach(item => {
            const tr = document.createElement("tr");
            tr.className = "hover:bg-slate-800/40 transition";
            tr.innerHTML = `
                <td class="px-4 py-3 font-semibold text-slate-200 flex items-center gap-2">
                    <span class="w-2 h-2 rounded-full ${item.condition.includes('Rain') ? 'bg-cyan-400' : (item.condition.includes('Fog') ? 'bg-amber-400' : 'bg-emerald-400')}"></span>
                    ${item.condition}
                </td>
                <td class="px-4 py-3 text-center font-mono font-bold text-slate-100">${item.total_accidents}</td>
                <td class="px-4 py-3 text-center font-mono text-rose-400 font-bold">${item.fatal}</td>
                <td class="px-4 py-3 text-center font-mono text-amber-400">${item.fatality_rate}%</td>
                <td class="px-4 py-3 text-center font-mono text-slate-300">${item.avg_precipitation} mm</td>
                <td class="px-4 py-3 text-center font-mono text-slate-300">${Math.round(item.avg_visibility)} m</td>
                <td class="px-4 py-3 text-center font-mono text-indigo-300">${item.two_wheeler_pct}%</td>
                <td class="px-4 py-3 text-xs text-slate-400">${item.primary_collision_mechanism}</td>
            `;
            tbody.appendChild(tr);
        });

        // Chart 1: Accident Volume by Weather (Doughnut)
        const labels = data.map(d => d.condition);
        const counts = data.map(d => d.total_accidents);
        const bgColors = [
            "#38bdf8", "#818cf8", "#f59e0b", "#10b981", "#ef4444", "#a855f7", "#64748b"
        ];

        if (chartInstances.weatherDistChart) chartInstances.weatherDistChart.destroy();
        const ctxDist = document.getElementById("weatherDistributionChart").getContext("2d");
        chartInstances.weatherDistChart = new Chart(ctxDist, {
            type: "doughnut",
            data: {
                labels: labels,
                datasets: [{
                    data: counts,
                    backgroundColor: bgColors,
                    borderWidth: 2,
                    borderColor: "#0f172a"
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: "right",
                        labels: { color: "#94a3b8", font: { size: 11 } }
                    }
                }
            }
        });

        // Chart 2: Severity by Weather (Stacked Bar)
        const fatalCounts = data.map(d => d.fatal);
        const grievousCounts = data.map(d => d.grievous);
        const minorCounts = data.map(d => d.minor);

        if (chartInstances.sevWeatherChart) chartInstances.sevWeatherChart.destroy();
        const ctxSev = document.getElementById("severityByWeatherChart").getContext("2d");
        chartInstances.sevWeatherChart = new Chart(ctxSev, {
            type: "bar",
            data: {
                labels: labels,
                datasets: [
                    { label: "Fatal", data: fatalCounts, backgroundColor: "#f43f5e" },
                    { label: "Grievous Injury", data: grievousCounts, backgroundColor: "#f59e0b" },
                    { label: "Minor / Property", data: minorCounts, backgroundColor: "#10b981" }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    x: {
                        stacked: true,
                        ticks: { color: "#94a3b8", font: { size: 10 } },
                        grid: { color: "#1e293b" }
                    },
                    y: {
                        stacked: true,
                        ticks: { color: "#94a3b8" },
                        grid: { color: "#1e293b" }
                    }
                },
                plugins: {
                    legend: { labels: { color: "#94a3b8", font: { size: 11 } } }
                }
            }
        });

    } catch (e) {
        console.error("Error loading weather breakdown:", e);
    }
}

// 3. Correlation Matrix & Charts
async function loadCorrelationData(city) {
    try {
        const res = await fetch(`/api/correlation?city=${city}`);
        const data = await res.json();

        // Render Heatmap Grid
        const container = document.getElementById("correlationHeatmapContainer");
        let html = '<div class="grid grid-cols-9 gap-1 text-center font-mono text-[11px]">';
        
        // Header
        html += '<div class="p-1.5 font-bold text-slate-400 text-left truncate">Factor</div>';
        data.labels.forEach(lbl => {
            html += `<div class="p-1.5 font-bold text-slate-400 truncate" title="${lbl}">${lbl.split(' ')[0]}</div>`;
        });

        // Rows
        data.matrix.forEach(row => {
            html += `<div class="p-1.5 font-semibold text-slate-300 text-left truncate" title="${row.feature}">${row.feature}</div>`;
            row.values.forEach(val => {
                let bgClass = "bg-slate-800 text-slate-300";
                if (val >= 0.4) bgClass = "bg-rose-500/80 text-white font-bold";
                else if (val >= 0.2) bgClass = "bg-rose-500/30 text-rose-300";
                else if (val <= -0.4) bgClass = "bg-blue-600/80 text-white font-bold";
                else if (val <= -0.2) bgClass = "bg-blue-500/30 text-blue-300";

                html += `<div class="p-1.5 rounded ${bgClass} transition flex items-center justify-center cursor-default" title="${row.feature}: ${val}">${val.toFixed(2)}</div>`;
            });
        });
        html += '</div>';
        container.innerHTML = html;

        // Render Rain vs Accident Chart
        renderRainCorrelationChart();
        renderVisibilityCorrelationChart();

    } catch (e) {
        console.error("Error loading correlation:", e);
    }
}

function renderRainCorrelationChart() {
    const rainBins = ["0 mm (Dry)", "1-5 mm (Light)", "5-15 mm (Mod)", "15-30 mm (Heavy)", "30-50 mm (Torrential)", ">50 mm (Extreme)"];
    const accidentRates = [12, 18, 31, 56, 84, 115];
    const fatalRates = [3.8, 4.5, 7.8, 14.2, 22.5, 31.0];

    if (chartInstances.rainAccChart) chartInstances.rainAccChart.destroy();
    const ctx = document.getElementById("rainVsAccidentChart").getContext("2d");
    chartInstances.rainAccChart = new Chart(ctx, {
        type: "line",
        data: {
            labels: rainBins,
            datasets: [
                {
                    label: "Relative Collision Rate Index",
                    data: accidentRates,
                    borderColor: "#38bdf8",
                    backgroundColor: "rgba(56, 189, 248, 0.15)",
                    fill: true,
                    tension: 0.3,
                    yAxisID: "y"
                },
                {
                    label: "Fatality Probability (%)",
                    data: fatalRates,
                    borderColor: "#f43f5e",
                    borderDash: [5, 5],
                    tension: 0.3,
                    yAxisID: "y1"
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: { ticks: { color: "#94a3b8", font: { size: 10 } }, grid: { color: "#1e293b" } },
                y: { type: "linear", position: "left", ticks: { color: "#38bdf8" }, grid: { color: "#1e293b" } },
                y1: { type: "linear", position: "right", ticks: { color: "#f43f5e" }, grid: { drawOnChartArea: false } }
            },
            plugins: { legend: { labels: { color: "#94a3b8", font: { size: 11 } } } }
        }
    });
}

function renderVisibilityCorrelationChart() {
    const visLabels = [">3000m (Clear)", "1500-3000m", "800-1500m", "400-800m", "150-400m (Dense)", "<150m (Severe Smog)"];
    const multiVehiclePileups = [2, 5, 12, 28, 59, 94];

    if (chartInstances.visChart) chartInstances.visChart.destroy();
    const ctx = document.getElementById("visibilityChart").getContext("2d");
    chartInstances.visChart = new Chart(ctx, {
        type: "bar",
        data: {
            labels: visLabels,
            datasets: [{
                label: "Multi-Vehicle Rear-End Crash Index",
                data: multiVehiclePileups,
                backgroundColor: [
                    "#10b981", "#3b82f6", "#6366f1", "#f59e0b", "#ea580c", "#dc2626"
                ],
                borderRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: { ticks: { color: "#94a3b8", font: { size: 10 } }, grid: { color: "#1e293b" } },
                y: { ticks: { color: "#94a3b8" }, grid: { color: "#1e293b" } }
            },
            plugins: { legend: { labels: { color: "#94a3b8", font: { size: 11 } } } }
        }
    });
}

// 4. Temporal & Seasonal Dynamics
async function loadTemporalData(city) {
    try {
        const res = await fetch(`/api/temporal?city=${city}`);
        const data = await res.json();

        // Monthly Trend Chart
        const mLabels = data.monthly.map(m => m.month);
        const mTotals = data.monthly.map(m => m.total);
        const mRain = data.monthly.map(m => m.avg_rainfall);

        if (chartInstances.monthTrendChart) chartInstances.monthTrendChart.destroy();
        const ctxMonth = document.getElementById("monthlyTrendChart").getContext("2d");
        chartInstances.monthTrendChart = new Chart(ctxMonth, {
            type: "bar",
            data: {
                labels: mLabels,
                datasets: [
                    {
                        type: "bar",
                        label: "Total Accidents",
                        data: mTotals,
                        backgroundColor: "rgba(99, 102, 241, 0.65)",
                        borderRadius: 6,
                        yAxisID: "y"
                    },
                    {
                        type: "line",
                        label: "Mean Rainfall (mm)",
                        data: mRain,
                        borderColor: "#38bdf8",
                        backgroundColor: "#38bdf8",
                        tension: 0.35,
                        borderWidth: 2.5,
                        yAxisID: "y1"
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    x: { ticks: { color: "#94a3b8" }, grid: { color: "#1e293b" } },
                    y: { position: "left", ticks: { color: "#a5b4fc" }, grid: { color: "#1e293b" } },
                    y1: { position: "right", ticks: { color: "#38bdf8" }, grid: { drawOnChartArea: false } }
                },
                plugins: { legend: { labels: { color: "#94a3b8" } } }
            }
        });

        // Hourly Distribution Chart
        const hLabels = data.hourly.map(h => h.label);
        const hRain = data.hourly.map(h => h.rain);
        const hClear = data.hourly.map(h => h.clear);
        const hFog = data.hourly.map(h => h.fog);

        if (chartInstances.hourlyDistChart) chartInstances.hourlyDistChart.destroy();
        const ctxHour = document.getElementById("hourlyDistributionChart").getContext("2d");
        chartInstances.hourlyDistChart = new Chart(ctxHour, {
            type: "line",
            data: {
                labels: hLabels,
                datasets: [
                    { label: "Rain / Downpour", data: hRain, borderColor: "#38bdf8", backgroundColor: "rgba(56, 189, 248, 0.2)", fill: true, tension: 0.3 },
                    { label: "Dense Fog / Smog", data: hFog, borderColor: "#f59e0b", backgroundColor: "rgba(245, 158, 11, 0.15)", fill: true, tension: 0.3 },
                    { label: "Clear / Fair", data: hClear, borderColor: "#10b981", borderDash: [4, 4], tension: 0.3 }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    x: { ticks: { color: "#94a3b8", maxTicksLimit: 12 }, grid: { color: "#1e293b" } },
                    y: { ticks: { color: "#94a3b8" }, grid: { color: "#1e293b" } }
                },
                plugins: { legend: { labels: { color: "#94a3b8" } } }
            }
        });

        // Road Surface Stats
        const surfaceContainer = document.getElementById("surfaceStatsContainer");
        surfaceContainer.innerHTML = "";
        const surfaceEntries = Object.entries(data.road_surface_distribution);
        surfaceEntries.forEach(([surface, count]) => {
            const card = document.createElement("div");
            card.className = "bg-slate-800/60 p-3.5 rounded-xl border border-slate-700/60";
            card.innerHTML = `
                <div class="text-xs text-slate-400 truncate" title="${surface}">${surface}</div>
                <div class="text-xl font-bold text-white mt-1">${count} incidents</div>
                <div class="text-[10px] text-slate-500 mt-0.5">Recorded condition</div>
            `;
            surfaceContainer.appendChild(card);
        });

    } catch (e) {
        console.error("Error loading temporal data:", e);
    }
}

// 5. Leaflet Geospatial Map & Hotspots
function initMap() {
    mapInstance = L.map("map", {
        center: [12.9716, 77.5946],
        zoom: 12,
        zoomControl: true
    });

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 18
    }).addTo(mapInstance);

    markersLayer = L.layerGroup().addTo(mapInstance);
}

async function loadGeospatialData() {
    const weatherFilter = document.getElementById("mapWeatherFilter").value;
    const severityFilter = document.getElementById("mapSeverityFilter").value;

    try {
        const url = `/api/geospatial?city=${currentCity}&weather=${weatherFilter}&severity=${severityFilter}`;
        const res = await fetch(url);
        const data = await res.json();

        // Update Center
        mapInstance.setView(data.center, 12);
        markersLayer.clearLayers();

        // Heat points
        const heatPoints = [];

        // Markers
        data.points.forEach(p => {
            let color = "#10b981"; // minor
            let radius = 5;
            let weight = 1;
            if (p.severity === "Fatal") {
                color = "#f43f5e";
                radius = 8;
                weight = 2;
                heatPoints.push([p.lat, p.lng, 1.0]);
            } else if (p.severity === "Grievous Injury") {
                color = "#f59e0b";
                radius = 6;
                weight = 1.5;
                heatPoints.push([p.lat, p.lng, 0.7]);
            } else {
                heatPoints.push([p.lat, p.lng, 0.35]);
            }

            const circle = L.circleMarker([p.lat, p.lng], {
                radius: radius,
                fillColor: color,
                color: "#ffffff",
                weight: weight,
                opacity: 0.9,
                fillOpacity: 0.85
            });

            const popupContent = `
                <div class="p-1 space-y-1">
                    <div class="font-bold text-sm text-white flex items-center justify-between gap-2">
                        <span>${p.location}</span>
                        <span class="text-[10px] px-1.5 py-0.5 rounded font-mono ${p.severity === 'Fatal' ? 'bg-rose-500/30 text-rose-300' : (p.severity === 'Grievous Injury' ? 'bg-amber-500/30 text-amber-300' : 'bg-emerald-500/30 text-emerald-300')}">${p.severity}</span>
                    </div>
                    <div class="text-[11px] text-slate-300 font-medium">${p.road_type}</div>
                    <div class="border-t border-slate-700/80 pt-1 text-[11px] text-slate-300 space-y-0.5">
                        <div><strong>Weather:</strong> <span class="text-cyan-300">${p.weather}</span> (${p.rain_mm} mm/hr)</div>
                        <div><strong>Surface:</strong> ${p.surface}</div>
                        <div><strong>Vehicle:</strong> ${p.vehicle}</div>
                        <div><strong>Mechanism:</strong> ${p.mechanism}</div>
                        <div><strong>Casualties:</strong> ${p.casualties} | <span class="text-slate-400">${p.timestamp}</span></div>
                    </div>
                </div>
            `;
            circle.bindPopup(popupContent);
            markersLayer.addLayer(circle);
        });

        // Heatmap update
        if (heatLayer) mapInstance.removeLayer(heatLayer);
        heatLayer = L.heatLayer(heatPoints, {
            radius: 25,
            blur: 18,
            maxZoom: 14,
            gradient: { 0.2: '#3b82f6', 0.5: '#eab308', 0.8: '#ef4444' }
        });
        if (heatmapActive) heatLayer.addTo(mapInstance);

        // Update counts
        document.getElementById("mapPointsCount").textContent = `Displaying ${data.points.length} incidents (Filtered from ${data.total_matched})`;

        // Populate Hotspot Corridors List
        const listEl = document.getElementById("hotspotsList");
        listEl.innerHTML = "";
        data.hotspots.forEach((h, idx) => {
            const item = document.createElement("div");
            item.className = "bg-slate-800/60 hover:bg-slate-800 p-3 rounded-xl border border-slate-700/60 cursor-pointer transition flex items-center justify-between";
            item.innerHTML = `
                <div>
                    <div class="font-bold text-xs text-white flex items-center gap-1.5">
                        <span class="w-5 h-5 rounded-full bg-slate-700 text-[10px] flex items-center justify-center font-mono text-slate-300">${idx + 1}</span>
                        ${h.location_name}
                    </div>
                    <div class="text-[10px] text-slate-400 mt-1 pl-6">
                        ${h.total_accidents} crashes | <span class="text-rose-400 font-semibold">${h.fatal_accidents} fatal</span> | <span class="text-cyan-400">${h.weather_accidents} during rain/fog</span>
                    </div>
                </div>
                <div class="text-right">
                    <div class="text-xs font-black font-mono text-amber-400">Idx: ${h.risk_index}</div>
                    <button class="text-[10px] text-blue-400 hover:text-blue-300 underline mt-0.5">Zoom <i class="fa-solid fa-arrow-right text-[8px]"></i></button>
                </div>
            `;
            item.addEventListener("click", () => {
                mapInstance.flyTo([h.lat, h.lng], 15, { duration: 1.2 });
            });
            listEl.appendChild(item);
        });

        // Save data to cache for Raw Data Explorer
        rawDataCache = data.points;
        currentPage = 1;
        renderTable();

    } catch (e) {
        console.error("Error loading geospatial:", e);
    }
}

// 6. AI Risk Prediction Simulator
async function runPredictionSimulation() {
    const payload = {
        weather_condition: document.getElementById("inputWeatherCondition").value,
        road_surface: document.getElementById("inputRoadSurface").value,
        precipitation_mm_hr: parseFloat(document.getElementById("inputPrecipitation").value),
        visibility_m: parseFloat(document.getElementById("inputVisibility").value),
        primary_vehicle: document.getElementById("inputVehicle").value,
        lighting: document.getElementById("inputLighting").value,
        hour: parseInt(document.getElementById("inputHour").value),
        temperature_c: 26.0,
        humidity_pct: 75.0,
        wind_speed_kmh: 18.0,
        is_weekend: 0
    };

    try {
        const res = await fetch("/api/predict", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const result = await res.json();

        if (result.error) {
            console.warn(result.error);
            return;
        }

        // Update score
        document.getElementById("outputScore").textContent = result.risk_score.toFixed(1);
        document.getElementById("outputTier").textContent = result.risk_tier;

        const badge = document.getElementById("outputBadge");
        badge.textContent = result.risk_tier.split("(")[0].trim();

        // Update colors
        const scoreEl = document.getElementById("outputScore");
        if (result.risk_score >= 70) {
            scoreEl.className = "text-5xl font-black text-rose-500 font-mono tracking-tight my-1 alert-pulse";
            badge.className = "text-xs font-bold px-2.5 py-0.5 rounded-full bg-rose-500/20 text-rose-400 border border-rose-500/30";
        } else if (result.risk_score >= 45) {
            scoreEl.className = "text-5xl font-black text-amber-400 font-mono tracking-tight my-1";
            badge.className = "text-xs font-bold px-2.5 py-0.5 rounded-full bg-amber-500/20 text-amber-400 border border-amber-500/30";
        } else {
            scoreEl.className = "text-5xl font-black text-emerald-400 font-mono tracking-tight my-1";
            badge.className = "text-xs font-bold px-2.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30";
        }

        // Probabilities
        const fatalP = result.severity_probabilities["Fatal"] || 15.0;
        const grievousP = result.severity_probabilities["Grievous Injury"] || 40.0;
        const minorP = result.severity_probabilities["Minor Injury / Property Damage"] || 45.0;

        document.getElementById("probFatal").textContent = `${fatalP}%`;
        document.getElementById("barFatal").style.width = `${fatalP}%`;

        document.getElementById("probGrievous").textContent = `${grievousP}%`;
        document.getElementById("barGrievous").style.width = `${grievousP}%`;

        document.getElementById("probMinor").textContent = `${minorP}%`;
        document.getElementById("barMinor").style.width = `${minorP}%`;

        // Contributing Factors
        const factorsList = document.getElementById("contributingFactorsList");
        factorsList.innerHTML = "";
        result.contributing_factors.forEach(factor => {
            const li = document.createElement("li");
            li.className = "flex items-start gap-2";
            li.innerHTML = `<i class="fa-solid fa-chevron-right text-blue-400 text-[10px] mt-1 flex-shrink-0"></i> <span>${factor}</span>`;
            factorsList.appendChild(li);
        });

        // Advisory
        const advisoryText = result.actionable_advisories.join(" | ");
        document.getElementById("advisoryText").textContent = advisoryText;

    } catch (e) {
        console.error("Error predicting:", e);
    }
}

// 7. Raw Data Explorer
function getFilteredTableData() {
    const term = document.getElementById("tableSearch").value.toLowerCase();
    if (!term) return rawDataCache;
    return rawDataCache.filter(row => {
        return (row.location && row.location.toLowerCase().includes(term)) ||
               (row.weather && row.weather.toLowerCase().includes(term)) ||
               (row.vehicle && row.vehicle.toLowerCase().includes(term)) ||
               (row.severity && row.severity.toLowerCase().includes(term)) ||
               (row.mechanism && row.mechanism.toLowerCase().includes(term));
    });
}

function renderTable() {
    const filtered = getFilteredTableData();
    const start = (currentPage - 1) * pageSize;
    const end = Math.min(start + pageSize, filtered.length);
    const pageRows = filtered.slice(start, end);

    const tbody = document.getElementById("rawDataTableBody");
    tbody.innerHTML = "";

    pageRows.forEach(row => {
        const tr = document.createElement("tr");
        tr.className = "hover:bg-slate-800/40 transition";
        tr.innerHTML = `
            <td class="px-3 py-2 font-mono text-[11px] text-blue-400">${row.id}</td>
            <td class="px-3 py-2 font-mono text-slate-300">${row.timestamp}</td>
            <td class="px-3 py-2 font-medium text-slate-200">${row.location}</td>
            <td class="px-3 py-2">
                <span class="px-2 py-0.5 rounded text-[10px] font-semibold ${row.weather.includes('Rain') ? 'bg-cyan-500/20 text-cyan-300' : (row.weather.includes('Fog') ? 'bg-amber-500/20 text-amber-300' : 'bg-slate-800 text-slate-300')}">${row.weather}</span>
            </td>
            <td class="px-3 py-2 font-mono text-slate-300">${row.rain_mm}</td>
            <td class="px-3 py-2 font-mono text-slate-300">${row.visibility_m}m</td>
            <td class="px-3 py-2 text-slate-400">${row.surface}</td>
            <td class="px-3 py-2 text-slate-300">${row.vehicle}</td>
            <td class="px-3 py-2 text-slate-400">${row.mechanism}</td>
            <td class="px-3 py-2 font-bold ${row.severity === 'Fatal' ? 'text-rose-400' : (row.severity === 'Grievous Injury' ? 'text-amber-400' : 'text-emerald-400')}">${row.severity}</td>
        `;
        tbody.appendChild(tr);
    });

    document.getElementById("tablePaginationInfo").textContent = `Showing ${filtered.length > 0 ? start + 1 : 0} to ${end} of ${filtered.length} records`;
    document.getElementById("currentPageNum").textContent = currentPage;
    document.getElementById("prevPageBtn").disabled = (currentPage === 1);
    document.getElementById("nextPageBtn").disabled = (end >= filtered.length);
}

function initPredictionControls() {
    // Initial run
    runPredictionSimulation();
}
