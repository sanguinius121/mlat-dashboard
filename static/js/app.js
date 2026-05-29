const state = {
  config: null,
  stations: [],
  aircraft: [],
  selectedIcao: null,
  refreshInterval: 3000,
  selectedAircraftDetail: null,
  map: null,
  currentMarkers: [],
  currentLayer: null
};

const elements = {
  statusUpdate: document.getElementById("statusUpdate"),
  statusInterval: document.getElementById("statusInterval"),
  dataStatus: document.getElementById("dataStatus"),
  stationTableBody: document.querySelector("#stationTable tbody"),
  stationCount: document.getElementById("stationCount"),
  aircraftSearch: document.getElementById("aircraftSearch"),
  aircraftTableBody: document.querySelector("#aircraftTable tbody"),
  aircraftCount: document.getElementById("aircraftCount"),
  aircraftDetailEmpty: document.getElementById("aircraftDetailEmpty"),
  aircraftDetailContent: document.getElementById("aircraftDetailContent"),
  detailIcao: document.getElementById("detailIcao"),
  detailTime: document.getElementById("detailTime"),
  detailCallsign: document.getElementById("detailCallsign"),
  detailSquawk: document.getElementById("detailSquawk"),
  detailAltitude: document.getElementById("detailAltitude"),
  detailPositionError: document.getElementById("detailPositionError"),
  detailLatitude: document.getElementById("detailLatitude"),
  detailLongitude: document.getElementById("detailLongitude"),
  detailPointCount: document.getElementById("detailPointCount"),
  detailStations: document.getElementById("detailStations"),
  openTrackButton: document.getElementById("openTrackButton"),
  mapModal: document.getElementById("mapModal"),
  modalBackdrop: document.getElementById("modalBackdrop"),
  modalClose: document.getElementById("modalClose"),
  modalTitle: document.getElementById("modalTitle"),
  mapCanvas: document.getElementById("mapCanvas"),
  pointResolution: document.getElementById("pointResolution"),
  refreshMapButton: document.getElementById("refreshMapButton"),
  mapError: document.getElementById("mapError")
};

async function callJson(url, options = {}) {
  const response = await fetch(url, options);
  return response.json();
}

function renderStations(stations) {
  state.stations = stations;
  elements.stationTableBody.innerHTML = "";
  if (!stations.length) {
    const row = document.createElement("tr");
    row.innerHTML = `<td colspan="5">Không có dữ liệu trạm</td>`;
    elements.stationTableBody.appendChild(row);
    elements.stationCount.textContent = "0 trạm";
    return;
  }

  stations.forEach(station => {
    const row = document.createElement("tr");
    row.innerHTML = `
      <td><strong>${station.station_name}</strong><br/><small>${station.station_id}</small></td>
      <td><span class="status-badge"><span class="status-dot ${station.online ? 'status-online' : station.online === false ? 'status-offline' : 'status-unknown'}"></span>${station.online ? 'Đang online' : station.online === false ? 'Đang offline' : 'Không rõ'}</span></td>
      <td>${station.last_seen || 'N/A'}</td>
      <td>${station.sync_interest_count} / ${station.sync_interest_text}</td>
      <td>${station.mlat_interest_count} / ${station.mlat_interest_text}</td>
    `;
    elements.stationTableBody.appendChild(row);
  });
  elements.stationCount.textContent = `${stations.length} trạm`;
}

function normalizeSearchText(value) {
  return value.trim().toLowerCase();
}

function formatMeters(value) {
  if (value == null || value === "N/A") {
    return "N/A";
  }

  const number = Number(value);
  if (Number.isNaN(number)) {
    return "N/A";
  }

  return `${number.toFixed(1).replace(/\.0$/, "")} m`;
}

function renderAircraft(aircraftList) {
  state.aircraft = aircraftList;
  const filter = normalizeSearchText(elements.aircraftSearch.value || "");
  elements.aircraftTableBody.innerHTML = "";
  const filtered = aircraftList.filter(item => {
    if (!filter) return true;
    return item.icao.toLowerCase().includes(filter) || String(item.callsign || "").toLowerCase().includes(filter);
  });

  if (!filtered.length) {
    const row = document.createElement("tr");
    row.innerHTML = `<td colspan="10">Không có máy bay phù hợp</td>`;
    elements.aircraftTableBody.appendChild(row);
    elements.aircraftCount.textContent = `0 máy bay`;
    return;
  }

  filtered.forEach(item => {
    const stationsText = item.stations && item.stations.length ? item.stations.join(", ") : "N/A";
    const row = document.createElement("tr");
    row.classList.add("aircraft-row");
    row.dataset.icao = item.icao;
    row.innerHTML = `
      <td>${item.icao}</td>
      <td>${item.latest_timestamp || 'N/A'}</td>
      <td>${item.callsign || 'N/A'}</td>
      <td>${item.squawk || 'N/A'}</td>
      <td>${item.last_latitude != null ? item.last_latitude : 'N/A'}</td>
      <td>${item.last_longitude != null ? item.last_longitude : 'N/A'}</td>
      <td>${formatMeters(item.last_altitude)}</td>
      <td>${formatMeters(item.last_position_error)}</td>
      <td>${item.point_count}</td>
      <td>${stationsText}</td>
    `;
    row.addEventListener("click", () => selectAircraft(item.icao));
    elements.aircraftTableBody.appendChild(row);
  });
  elements.aircraftCount.textContent = `${filtered.length} máy bay`;
}

function renderAircraftDetail(detail) {
  if (!detail) {
    elements.aircraftDetailEmpty.classList.remove("hidden");
    elements.aircraftDetailContent.classList.add("hidden");
    return;
  }
  elements.aircraftDetailEmpty.classList.add("hidden");
  elements.aircraftDetailContent.classList.remove("hidden");
  elements.detailIcao.textContent = detail.icao || "N/A";
  elements.detailTime.textContent = detail.latest_timestamp || "N/A";
  elements.detailCallsign.textContent = detail.callsign || "N/A";
  elements.detailSquawk.textContent = detail.squawk || "N/A";
  elements.detailAltitude.textContent = formatMeters(detail.last_altitude);
  elements.detailPositionError.textContent = formatMeters(detail.last_position_error);
  elements.detailLatitude.textContent = detail.last_latitude != null ? detail.last_latitude : "N/A";
  elements.detailLongitude.textContent = detail.last_longitude != null ? detail.last_longitude : "N/A";
  elements.detailPointCount.textContent = detail.point_count != null ? detail.point_count : "0";
  elements.detailStations.textContent = detail.stations && detail.stations.length ? detail.stations.join(", ") : "N/A";
}

function setDataStatus(text) {
  elements.dataStatus.textContent = text;
}

async function fetchStatus() {
  try {
    const result = await callJson("/api/status");
    if (result.ok) {
      setDataStatus("đọc file thành công");
    } else {
      setDataStatus(result.error || "Lỗi khi đọc trạng thái");
    }
  } catch (error) {
    setDataStatus("Không thể kết nối tới máy chủ");
  }
}

async function fetchStations() {
  try {
    const result = await callJson("/api/stations");
    if (result.ok) {
      renderStations(result.data.stations || []);
    } else {
      setDataStatus(result.error || "Lỗi khi đọc trạm");
    }
  } catch (error) {
    setDataStatus("Không thể kết nối tới API trạm");
  }
}

async function fetchAircraft() {
  try {
    const result = await callJson("/api/aircraft");
    if (result.ok) {
      renderAircraft(result.data.aircraft || []);
    } else {
      setDataStatus(result.error || "Lỗi khi đọc máy bay");
    }
  } catch (error) {
    setDataStatus("Không thể kết nối tới API máy bay");
  }
}

async function fetchAircraftDetail(icao) {
  if (!icao) {
    renderAircraftDetail(null);
    return;
  }
  try {
    const result = await callJson(`/api/aircraft/${icao}`);
    if (result.ok && result.data.detail) {
      state.selectedAircraftDetail = result.data.detail;
      renderAircraftDetail(state.selectedAircraftDetail);
    } else {
      renderAircraftDetail(null);
      setDataStatus(result.error || "Không tìm thấy chi tiết máy bay");
    }
  } catch (error) {
    setDataStatus("Không thể kết nối tới API chi tiết máy bay");
  }
}

function selectAircraft(icao) {
  state.selectedIcao = icao;
  fetchAircraftDetail(icao);
}

function makeMapPointMarkers(trajectory, resolution) {
  const points = [];
  if (!trajectory || !trajectory.length) {
    return points;
  }

  const validPoints = trajectory.filter(item => item.latitude != null && item.longitude != null);
  validPoints.forEach((item, index) => {
    const marker = {
      lat: item.latitude,
      lon: item.longitude,
      label: `Thời gian: ${item.timestamp}\nĐộ cao: ${formatMeters(item.altitude)}\nSai số vị trí: ${formatMeters(item.position_error)}\nVĩ độ: ${item.latitude}\nKinh độ: ${item.longitude}`,
      highlight: index === validPoints.length - 1,
      showTooltip: resolution <= 1 || index % resolution === 0 || index === validPoints.length - 1
    };
    points.push(marker);
  });
  return points;
}

function renderMap(trajectory) {
  const totalPoints = trajectory.length;
  if (!totalPoints) {
    elements.mapError.textContent = "Không có dữ liệu quỹ đạo hợp lệ.";
    elements.mapError.classList.remove("hidden");
    return;
  }

  elements.mapError.classList.add("hidden");
  const resolution = Math.max(1, Number(elements.pointResolution.value) || 1);
  const markers = makeMapPointMarkers(trajectory, resolution);

  if (state.currentLayer) {
    state.currentLayer.remove();
    state.currentLayer = null;
  }
  if (state.currentMarkers.length) {
    state.currentMarkers.forEach(item => item.remove());
    state.currentMarkers = [];
  }

  const coords = markers.map(item => [item.lat, item.lon]);
  if (!coords.length) {
    elements.mapError.textContent = "Không có điểm hợp lệ để hiển thị.";
    elements.mapError.classList.remove("hidden");
    return;
  }

  state.currentLayer = L.polyline(coords, { color: "#2563eb", weight: 4 });
  state.currentLayer.addTo(state.map);

  markers.forEach(point => {
    const marker = L.circleMarker([point.lat, point.lon], {
      radius: point.highlight ? 7 : 5,
      color: point.highlight ? "#ef4444" : "#2563eb",
      fillColor: point.highlight ? "#ef4444" : "#bfdbfe",
      fillOpacity: 0.8,
      weight: 2
    });
    if (point.showTooltip) {
      marker.bindPopup(point.label);
    }
    marker.addTo(state.map);
    state.currentMarkers.push(marker);
  });

  const bounds = L.latLngBounds(coords);
  state.map.fitBounds(bounds, { padding: [40, 40] });
}

function openMapModal() {
  if (!state.selectedAircraftDetail) {
    return;
  }
  elements.modalTitle.textContent = `Quỹ đạo máy bay ${state.selectedAircraftDetail.icao}`;
  elements.mapModal.classList.remove("hidden");
  setTimeout(() => {
    if (state.map) {
      state.map.remove();
    }
    state.map = L.map(elements.mapCanvas, { zoomControl: true });
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: '&copy; <a href="https://www.openstreetmap.org/">OpenStreetMap</a>'
    }).addTo(state.map);
    state.map.invalidateSize();
    renderMap(state.selectedAircraftDetail.trajectory || []);
    setTimeout(() => {
      if (state.map) {
        state.map.invalidateSize();
      }
    }, 250);
  }, 120);
}

function closeMapModal() {
  elements.mapModal.classList.add("hidden");
  if (state.map) {
    state.map.remove();
    state.map = null;
  }
}

async function refreshAll() {
  await Promise.all([fetchStatus(), fetchStations(), fetchAircraft()]);
  if (state.selectedIcao) {
    await fetchAircraftDetail(state.selectedIcao);
  }
  elements.statusUpdate.textContent = new Date().toLocaleString("vi-VN");
}

function scheduleRefresh() {
  setInterval(async () => {
    await refreshAll();
  }, state.refreshInterval);
}

function initEventHandlers() {
  elements.aircraftSearch.addEventListener("input", () => renderAircraft(state.aircraft));
  elements.openTrackButton.addEventListener("click", openMapModal);
  elements.modalBackdrop.addEventListener("click", closeMapModal);
  elements.modalClose.addEventListener("click", closeMapModal);
  elements.refreshMapButton.addEventListener("click", () => {
    if (state.selectedAircraftDetail) {
      renderMap(state.selectedAircraftDetail.trajectory || []);
    }
  });
}

window.addEventListener("DOMContentLoaded", async () => {
  initEventHandlers();
  await refreshAll();
  scheduleRefresh();
});
