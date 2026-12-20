import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  Database,
  HardDrive,
  Zap,
  Activity,
  Search,
  RefreshCw,
  Eye,
  X,
  CheckCircle2,
  AlertCircle,
  Clock3,
  Layers3,
  Server,
  ArrowUpRight,
  ArrowDownRight,
} from "lucide-react";
import "./MemoryCache.css";

// FastAPI is expected to be running at http://127.0.0.1:8000.
// Override with VITE_API_BASE_URL in frontend/.env if required.
// The API router is mounted at /api/v1 in app/main.py.
const API_BASE = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1"
).replace(/\/+$/, "");

const MONITORING_ENDPOINTS = [
  "/api/monitoring/resources",
  "/api/monitoring/metrics",
  "/api/monitoring/performance",
  "/api/monitoring/nodes",
];

const numberOrNull = (...values) => {
  for (const value of values) {
    if (value === null || value === undefined || value === "") continue;
    const parsed = Number(String(value).replace(/[% ,]/g, ""));
    if (Number.isFinite(parsed)) return parsed;
  }
  return null;
};

const firstDefined = (...values) =>
  values.find((value) => value !== undefined && value !== null);

const unwrap = (payload) => {
  if (!payload || typeof payload !== "object") return {};
  return payload.data ?? payload.result ?? payload;
};

const findArray = (payload, keys) => {
  const root = unwrap(payload);
  for (const key of keys) {
    if (Array.isArray(root?.[key])) return root[key];
    if (Array.isArray(root?.data?.[key])) return root.data[key];
  }
  if (Array.isArray(root)) return root;
  return [];
};

const formatBytes = (value) => {
  const bytes = numberOrNull(value);
  if (bytes === null) return "—";
  if (bytes < 1024) return `${bytes.toFixed(0)} B`;
  const units = ["KB", "MB", "GB", "TB"];
  let size = bytes;
  let unit = -1;
  do {
    size /= 1024;
    unit += 1;
  } while (size >= 1024 && unit < units.length - 1);
  return `${size.toFixed(1)} ${units[unit]}`;
};

const formatPercent = (value) => {
  const parsed = numberOrNull(value);
  return parsed === null ? "—" : `${parsed.toFixed(1)}%`;
};

const normalizeStatus = (value) => {
  const status = String(value ?? "Unknown").toLowerCase();
  if (["active", "healthy", "running", "ready", "online"].includes(status)) return "Active";
  if (["expiring", "warning", "degraded"].includes(status)) return "Expiring";
  if (["expired", "failed", "offline", "stopped", "error"].includes(status)) return "Expired";
  return "Unknown";
};

const normalizeEntry = (entry, index) => {
  const key = firstDefined(entry.key, entry.cache_key, entry.name, entry.id, `cache-${index + 1}`);
  const bytes = numberOrNull(entry.size_bytes, entry.memory_bytes, entry.bytes, entry.size);
  return {
    id: String(firstDefined(entry.id, entry.cache_id, `CACHE-${String(index + 1).padStart(3, "0")}`)),
    key: String(key),
    model: String(firstDefined(entry.model, entry.model_name, entry.model_id, "—")),
    node: String(firstDefined(entry.node, entry.node_name, entry.worker_id, entry.node_id, "—")),
    size: typeof entry.size === "string" ? entry.size : formatBytes(bytes),
    type: String(firstDefined(entry.type, entry.cache_type, entry.kind, "Cache")),
    status: normalizeStatus(firstDefined(entry.status, entry.state)),
    hits: numberOrNull(entry.hits, entry.hit_count, entry.access_count) ?? 0,
    lastAccessed: String(firstDefined(entry.last_accessed, entry.lastAccessed, entry.updated_at, "—")),
    ttl: String(firstDefined(entry.ttl, entry.ttl_remaining, entry.expires_in, "—")),
  };
};

const getCacheEntries = (payloads) => {
  const keys = ["cache_entries", "entries", "cache", "memory_cache"];
  for (const payload of payloads) {
    const root = unwrap(payload);
    for (const key of keys) {
      const candidate = root?.[key];
      if (Array.isArray(candidate)) return candidate.map(normalizeEntry);
      if (candidate && Array.isArray(candidate.entries)) {
        return candidate.entries.map(normalizeEntry);
      }
    }
  }
  return [];
};

const getNodeMemory = (payloads) => {
  const nodes = [];
  const seen = new Set();
  for (const payload of payloads) {
    const candidates = findArray(payload, [
      "nodes", "workers", "node_resources", "cluster_nodes",
    ]);
    for (const node of candidates) {
      const name = String(firstDefined(node.name, node.node_name, node.worker_id, node.id, `Node ${nodes.length + 1}`));
      if (seen.has(name)) continue;
      seen.add(name);
      const used = numberOrNull(
        node.memory_percent,
        node.memory_usage_percent,
        node.memory_utilization,
        node.used_percent,
        node.memory_used_percent
      );
      const usedBytes = numberOrNull(node.memory_used, node.used_memory_bytes);
      const totalBytes = numberOrNull(node.memory_total, node.total_memory_bytes);
      const percent = used ?? (usedBytes !== null && totalBytes > 0 ? (usedBytes / totalBytes) * 100 : null);
      nodes.push({
        name,
        used: percent === null ? null : Math.max(0, Math.min(100, percent)),
        capacity: totalBytes ? formatBytes(totalBytes) : String(firstDefined(node.memory_capacity, node.capacity, "Capacity unavailable")),
      });
    }
  }
  return nodes;
};

const findMetric = (payloads, keys) => {
  for (const payload of payloads) {
    const root = unwrap(payload);
    const containers = [root, root.metrics, root.performance, root.cache, root.memory_cache, root.data].filter(Boolean);
    for (const container of containers) {
      for (const key of keys) {
        if (container[key] !== undefined && container[key] !== null) return container[key];
      }
    }
  }
  return null;
};

function StatCard({ icon: Icon, title, value, description, change, positive }) {
  return (
    <div className="cache-stat-card">
      <div className="cache-stat-top">
        <div className="cache-stat-icon"><Icon size={20} /></div>
        {change ? (
          <span className={`cache-stat-change ${positive ? "positive" : "negative"}`}>
            {positive ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}
            {change}
          </span>
        ) : null}
      </div>
      <h2>{value}</h2>
      <h3>{title}</h3>
      <p>{description}</p>
    </div>
  );
}

function MemoryCache() {
  const [entries, setEntries] = useState([]);
  const [nodeMemory, setNodeMemory] = useState([]);
  const [metrics, setMetrics] = useState({});
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("All");
  const [selectedEntry, setSelectedEntry] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadMonitoringData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const responses = await Promise.all(
        MONITORING_ENDPOINTS.map(async (endpoint) => {
          const response = await fetch(`${API_BASE}${endpoint}`, {
            method: "GET",
            headers: { Accept: "application/json" },
          });
          if (!response.ok) {
            const body = await response.text().catch(() => "");
            throw new Error(`${endpoint} returned ${response.status}${body ? `: ${body}` : ""}`);
          }
          return response.json();
        })
      );

      const cacheEntries = getCacheEntries(responses);
      const nodes = getNodeMemory(responses);
      const hits = numberOrNull(findMetric(responses, ["cache_hits", "hits", "total_hits"]));
      const misses = numberOrNull(findMetric(responses, ["cache_misses", "misses", "total_misses"]));
      const hitRate = numberOrNull(findMetric(responses, ["hit_rate", "cache_hit_rate"]));
      const evictions = numberOrNull(findMetric(responses, ["evictions", "eviction_count"]));
      const latency = numberOrNull(findMetric(responses, ["average_latency_ms", "avg_latency_ms", "latency_ms"]));
      const throughput = numberOrNull(findMetric(responses, ["throughput_ops_per_sec", "throughput", "ops_per_sec"]));
      const memoryPercent = numberOrNull(findMetric(responses, [
        "memory_percent", "memory_usage_percent", "memory_utilization", "used_percent",
      ]));
      const totalEntries = numberOrNull(findMetric(responses, ["total_entries", "cache_entries_count"])) ?? cacheEntries.length;

      setEntries(cacheEntries);
      setNodeMemory(nodes);
      setMetrics({
        hits, misses, hitRate, evictions, latency, throughput, memoryPercent, totalEntries,
      });
      setLastUpdated(new Date());
      setNotice("Monitoring data synchronized with the Python backend.");
    } catch (err) {
      setError(err.message || "Unable to load monitoring data.");
      setNotice("");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadMonitoringData();
  }, [loadMonitoringData]);

  const filteredEntries = useMemo(() => entries.filter((entry) => {
    const query = search.toLowerCase();
    const matchesSearch = [entry.id, entry.key, entry.model, entry.node]
      .some((value) => String(value).toLowerCase().includes(query));
    const matchesFilter = filter === "All" || entry.status === filter;
    return matchesSearch && matchesFilter;
  }), [entries, search, filter]);

  const activeCount = entries.filter((entry) => entry.status === "Active").length;
  const memoryAverage = metrics.memoryPercent ??
    (nodeMemory.length ? nodeMemory.reduce((sum, node) => sum + (node.used ?? 0), 0) /
      (nodeMemory.filter((node) => node.used !== null).length || 1) : null);

  const hitRate = metrics.hitRate !== null && metrics.hitRate !== undefined
    ? (metrics.hitRate <= 1 ? metrics.hitRate * 100 : metrics.hitRate)
    : (metrics.hits !== null && metrics.misses !== null && metrics.hits + metrics.misses > 0
      ? (metrics.hits / (metrics.hits + metrics.misses)) * 100
      : null);

  const handleRefresh = async () => {
    await loadMonitoringData();
  };

  return (
    <div className="memory-cache-page">
      <div className="cache-page-header">
        <div>
          <div className="cache-breadcrumb">Infrastructure <span>/</span> Memory Cache</div>
          <h1>Memory Cache</h1>
          <p>Monitor cache metrics and memory resources reported by the distributed inference backend.</p>
        </div>
        <div className="cache-header-actions">
          <div className="cache-live-status">
            <span className={`cache-live-dot ${error ? "offline" : ""}`} />
            {loading ? "Connecting..." : error ? "Backend unavailable" : "Backend connected"}
          </div>
          <button className="cache-refresh-button" onClick={handleRefresh} type="button" disabled={loading}>
            <RefreshCw size={15} className={loading ? "cache-spinning" : ""} />
            {loading ? "Refreshing" : "Refresh"}
          </button>
        </div>
      </div>

      {notice && <div className="cache-notice"><CheckCircle2 size={16} />{notice}</div>}
      {error && (
        <div className="cache-error">
          <AlertCircle size={17} />
          <div>
            <strong>Could not load backend monitoring data</strong>
            <span>{error}</span>
            <small>Check that FastAPI is running and that the monitoring routes are available under {API_BASE}.</small>
          </div>
        </div>
      )}

      <div className="cache-banner">
        <div className="cache-banner-icon"><Database size={22} /></div>
        <div className="cache-banner-content">
          <h3>Distributed Memory Cache</h3>
          <p>Live monitoring information from resources, metrics, performance, and node endpoints.</p>
        </div>
        <div className="cache-banner-badge"><span />{error ? "DISCONNECTED" : loading ? "CONNECTING" : "LIVE API DATA"}</div>
      </div>

      <div className="cache-stats-grid">
        <StatCard icon={Database} title="Total Cache Entries"
          value={metrics.totalEntries?.toLocaleString() ?? "—"}
          description="Reported cache records" />
        <StatCard icon={HardDrive} title="Memory Utilization"
          value={formatPercent(memoryAverage)}
          description="Average reported node utilization" />
        <StatCard icon={Zap} title="Cache Hit Rate"
          value={formatPercent(hitRate)}
          description="Calculated from backend hit metrics" />
        <StatCard icon={Activity} title="Active Cache Entries"
          value={activeCount.toLocaleString()}
          description="Entries reported with active status" />
      </div>

      <div className="cache-overview-grid">
        <div className="cache-panel cache-performance-panel">
          <div className="cache-panel-header">
            <div><h3>Cache Performance</h3><p>Metrics returned by the monitoring API</p></div>
            <Activity size={19} className="cache-panel-icon" />
          </div>
          <div className="cache-hit-overview">
            <div className="cache-hit-circle">
              <div><strong>{formatPercent(hitRate)}</strong><span>Hit Rate</span></div>
            </div>
            <div className="cache-hit-details">
              <div className="hit-detail"><span className="hit-dot" /><div><span>Cache Hits</span><strong>{metrics.hits?.toLocaleString() ?? "—"}</strong></div></div>
              <div className="hit-detail"><span className="miss-dot" /><div><span>Cache Misses</span><strong>{metrics.misses?.toLocaleString() ?? "—"}</strong></div></div>
              <div className="hit-detail"><span className="eviction-dot" /><div><span>Evictions</span><strong>{metrics.evictions?.toLocaleString() ?? "—"}</strong></div></div>
            </div>
          </div>
          <div className="cache-performance-footer">
            <div><span>Average Lookup Latency</span><strong>{metrics.latency !== null && metrics.latency !== undefined ? `${metrics.latency.toFixed(2)} ms` : "—"}</strong></div>
            <div><span>Cache Throughput</span><strong>{metrics.throughput !== null && metrics.throughput !== undefined ? `${metrics.throughput.toLocaleString()} ops/s` : "—"}</strong></div>
          </div>
        </div>

        <div className="cache-panel node-memory-panel">
          <div className="cache-panel-header">
            <div><h3>Memory Distribution</h3><p>Memory usage reported by worker nodes</p></div>
            <Server size={19} className="cache-panel-icon" />
          </div>
          <div className="node-memory-list">
            {nodeMemory.map((node) => (
              <div className="node-memory-item" key={node.name}>
                <div className="node-memory-top">
                  <div><strong>{node.name}</strong><span>{node.capacity}</span></div>
                  <strong>{formatPercent(node.used)}</strong>
                </div>
                <div className="node-memory-track">
                  <div className={`node-memory-fill ${node.used >= 85 ? "high" : ""}`}
                    style={{ width: `${node.used ?? 0}%` }} />
                </div>
              </div>
            ))}
            {!nodeMemory.length && <div className="cache-empty-state">No node memory data was returned by the backend.</div>}
          </div>
        </div>
      </div>

      <div className="cache-panel cache-entries-panel">
        <div className="cache-panel-header cache-entries-header">
          <div><h3>Cache Entries</h3><p>Entries are shown only when the backend includes cache entry details in its monitoring response.</p></div>
          <div className="cache-entry-actions">
            <span className="cache-readonly-label"><Layers3 size={14} /> Read-only monitoring</span>
          </div>
        </div>

        <div className="cache-table-toolbar">
          <div className="cache-search"><Search size={16} />
            <input type="text" placeholder="Search cache key, model or node..." value={search}
              onChange={(event) => setSearch(event.target.value)} />
          </div>
          <div className="cache-filter">
            <label htmlFor="cache-filter-select">Status</label>
            <select id="cache-filter-select" value={filter} onChange={(event) => setFilter(event.target.value)}>
              <option value="All">All Entries</option>
              <option value="Active">Active</option>
              <option value="Expiring">Expiring</option>
              <option value="Expired">Expired</option>
              <option value="Unknown">Unknown</option>
            </select>
          </div>
        </div>

        <div className="cache-table-wrapper">
          <table className="cache-table">
            <thead><tr><th>CACHE KEY</th><th>TYPE</th><th>NODE</th><th>SIZE</th><th>STATUS</th><th>HITS</th><th>ACTIONS</th></tr></thead>
            <tbody>
              {filteredEntries.map((entry) => (
                <tr key={entry.id}>
                  <td><div className="cache-key-name"><Database size={15} />{entry.key}</div><div className="cache-key-id">{entry.id}</div></td>
                  <td>{entry.type}</td><td>{entry.node}</td><td className="cache-size">{entry.size}</td>
                  <td><span className={`cache-entry-status ${entry.status.toLowerCase()}`}>
                    {entry.status === "Active" ? <CheckCircle2 size={12} /> : entry.status === "Expiring" ? <Clock3 size={12} /> : <AlertCircle size={12} />}
                    {entry.status}
                  </span></td>
                  <td>{entry.hits.toLocaleString()}</td>
                  <td><div className="cache-row-actions">
                    <button type="button" title="View details" onClick={() => setSelectedEntry(entry)}><Eye size={15} /></button>
                  </div></td>
                </tr>
              ))}
              {!filteredEntries.length && (
                <tr><td colSpan="7" className="cache-empty-row"><Database size={25} />
                  <strong>{entries.length ? "No matching cache entries" : "No cache entry details available"}</strong>
                  <span>{entries.length ? "Try changing your search or filter." : "The current monitoring API does not expose a cache-entry list. Metrics and node data above can still be displayed."}</span>
                </td></tr>
              )}
            </tbody>
          </table>
        </div>
        <div className="cache-table-footer">
          <span>Showing {filteredEntries.length} of {entries.length} backend entries</span>
          <span>Last updated: {lastUpdated ? lastUpdated.toLocaleTimeString() : "—"}</span>
        </div>
      </div>

      {selectedEntry && (
        <div className="cache-modal-overlay" onClick={() => setSelectedEntry(null)}>
          <div className="cache-modal" onClick={(event) => event.stopPropagation()}>
            <div className="cache-modal-header">
              <div><h3>Cache Entry Details</h3><p>{selectedEntry.id}</p></div>
              <button onClick={() => setSelectedEntry(null)} type="button"><X size={19} /></button>
            </div>
            <div className="cache-modal-body">
              <div className="cache-modal-key"><Database size={19} /><span>{selectedEntry.key}</span></div>
              {[
                ["Model", selectedEntry.model], ["Cache Type", selectedEntry.type],
                ["Memory Node", selectedEntry.node], ["Storage Size", selectedEntry.size],
                ["Cache Status", selectedEntry.status], ["Total Hits", selectedEntry.hits.toLocaleString()],
                ["Last Accessed", selectedEntry.lastAccessed], ["Time To Live", selectedEntry.ttl],
              ].map(([label, value]) => (
                <div className="cache-detail-row" key={label}><span>{label}</span><strong>{value}</strong></div>
              ))}
            </div>
            <div className="cache-modal-footer">
              <button className="cache-modal-cancel" onClick={() => setSelectedEntry(null)} type="button">Close</button>
            </div>
          </div>
        </div>
      )}

      <div className="cache-page-footer">
        <span><Layers3 size={14} />Distributed Memory Grid</span>
        <span>Memory Cache · FastAPI monitoring</span>
      </div>
    </div>
  );
}

export default MemoryCache;
