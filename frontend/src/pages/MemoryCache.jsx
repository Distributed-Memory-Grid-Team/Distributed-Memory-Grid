
import React, { useMemo, useState } from "react";
import {
  Database,
  HardDrive,
  Zap,
  Activity,
  Search,
  RefreshCw,
  Trash2,
  Eye,
  X,
  CheckCircle2,
  AlertCircle,
  Clock3,
  Layers3,
  Server,
  MoreHorizontal,
  ArrowUpRight,
  ArrowDownRight,
  MemoryStick,
} from "lucide-react";

import "./MemoryCache.css";

const initialCacheEntries = [
  {
    id: "CACHE-001",
    key: "llama3:model:weights",
    model: "Llama 3 8B",
    node: "Memory Node 01",
    size: "2.4 GB",
    type: "Model Weights",
    status: "Active",
    hits: 18420,
    lastAccessed: "2 seconds ago",
    ttl: "24 hours",
  },
  {
    id: "CACHE-002",
    key: "embedding:document:1024",
    model: "Embedding Model",
    node: "Memory Node 02",
    size: "512 MB",
    type: "Embedding",
    status: "Active",
    hits: 12350,
    lastAccessed: "15 seconds ago",
    ttl: "12 hours",
  },
  {
    id: "CACHE-003",
    key: "mistral:kv-cache:session-01",
    model: "Mistral 7B",
    node: "Memory Node 03",
    size: "1.2 GB",
    type: "KV Cache",
    status: "Active",
    hits: 9870,
    lastAccessed: "30 seconds ago",
    ttl: "6 hours",
  },
  {
    id: "CACHE-004",
    key: "llama3:response:session-45",
    model: "Llama 3 8B",
    node: "Memory Node 04",
    size: "128 MB",
    type: "Response Cache",
    status: "Expiring",
    hits: 4250,
    lastAccessed: "3 minutes ago",
    ttl: "5 minutes",
  },
  {
    id: "CACHE-005",
    key: "phi3:token-cache:batch-12",
    model: "Phi-3 Mini",
    node: "Memory Node 01",
    size: "256 MB",
    type: "Token Cache",
    status: "Active",
    hits: 7640,
    lastAccessed: "1 minute ago",
    ttl: "8 hours",
  },
  {
    id: "CACHE-006",
    key: "mistral:embedding:document-56",
    model: "Mistral 7B",
    node: "Memory Node 05",
    size: "384 MB",
    type: "Embedding",
    status: "Expired",
    hits: 2140,
    lastAccessed: "25 minutes ago",
    ttl: "Expired",
  },
];

const nodeMemory = [
  { name: "Node 01", used: 78, capacity: "32 GB" },
  { name: "Node 02", used: 64, capacity: "32 GB" },
  { name: "Node 03", used: 86, capacity: "64 GB" },
  { name: "Node 04", used: 91, capacity: "32 GB" },
  { name: "Node 05", used: 52, capacity: "32 GB" },
];

function StatCard({ icon: Icon, title, value, description, change, positive }) {
  return (
    <div className="cache-stat-card">
      <div className="cache-stat-top">
        <div className="cache-stat-icon">
          <Icon size={20} />
        </div>

        <span className={`cache-stat-change ${positive ? "positive" : "negative"}`}>
          {positive ? (
            <ArrowUpRight size={14} />
          ) : (
            <ArrowDownRight size={14} />
          )}
          {change}
        </span>
      </div>

      <h2>{value}</h2>
      <h3>{title}</h3>
      <p>{description}</p>
    </div>
  );
}

function MemoryCache() {
  const [entries, setEntries] = useState(initialCacheEntries);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("All");
  const [selectedEntry, setSelectedEntry] = useState(null);
  const [showClearModal, setShowClearModal] = useState(false);
  const [lastUpdated, setLastUpdated] = useState("Just now");
  const [notice, setNotice] = useState("");

  const filteredEntries = useMemo(() => {
    return entries.filter((entry) => {
      const matchesSearch =
        entry.id.toLowerCase().includes(search.toLowerCase()) ||
        entry.key.toLowerCase().includes(search.toLowerCase()) ||
        entry.model.toLowerCase().includes(search.toLowerCase()) ||
        entry.node.toLowerCase().includes(search.toLowerCase());

      const matchesFilter =
        filter === "All" || entry.status === filter;

      return matchesSearch && matchesFilter;
    });
  }, [entries, search, filter]);

  const activeCount = entries.filter(
    (entry) => entry.status === "Active"
  ).length;

  const handleRefresh = () => {
    setLastUpdated("Just now");
    setNotice("Cache overview refreshed (demo data).");
    setTimeout(() => setNotice(""), 2500);
  };

  const handleEvict = (id) => {
    setEntries((current) =>
      current.filter((entry) => entry.id !== id)
    );
    setSelectedEntry(null);
    setNotice("Cache entry evicted from the preview.");
    setTimeout(() => setNotice(""), 2500);
  };

  const handleClearCache = () => {
    setEntries([]);
    setShowClearModal(false);
    setSelectedEntry(null);
    setNotice("All demo cache entries cleared.");
    setTimeout(() => setNotice(""), 2500);
  };

  const handleRestoreDemo = () => {
    setEntries(initialCacheEntries);
    setSearch("");
    setFilter("All");
    setNotice("Demo cache entries restored.");
    setTimeout(() => setNotice(""), 2500);
  };

  return (
    <div className="memory-cache-page">

      {/* HEADER */}
      <div className="cache-page-header">
        <div>
          <div className="cache-breadcrumb">
            Infrastructure <span>/</span> Memory Cache
          </div>

          <h1>Memory Cache</h1>

          <p>
            Monitor distributed memory allocation, cache performance,
            and stored inference data.
          </p>
        </div>

        <div className="cache-header-actions">
          <div className="cache-live-status">
            <span className="cache-live-dot"></span>
            Cache Preview
          </div>

          <button
            className="cache-refresh-button"
            onClick={handleRefresh}
            type="button"
          >
            <RefreshCw size={15} />
            Refresh
          </button>
        </div>
      </div>

      {/* NOTICE */}
      {notice && (
        <div className="cache-notice">
          <CheckCircle2 size={16} />
          {notice}
        </div>
      )}

      {/* SYSTEM BANNER */}
      <div className="cache-banner">
        <div className="cache-banner-icon">
          <Database size={22} />
        </div>

        <div className="cache-banner-content">
          <h3>Distributed Memory Cache</h3>
          <p>
            Monitor cache entries and memory resources across
            your distributed inference nodes.
          </p>
        </div>

        <div className="cache-banner-badge">
          <span></span>
          DEMO DATA
        </div>
      </div>

      {/* STATISTICS */}
      <div className="cache-stats-grid">
        <StatCard
          icon={Database}
          title="Total Cache Entries"
          value={entries.length.toLocaleString()}
          change="+12.4%"
          positive={true}
          description="Stored cache records"
        />

        <StatCard
          icon={HardDrive}
          title="Memory Utilization"
          value="68.4%"
          change="4.2%"
          positive={true}
          description="Distributed memory capacity"
        />

        <StatCard
          icon={Zap}
          title="Cache Hit Rate"
          value="94.8%"
          change="+3.6%"
          positive={true}
          description="Successful cache lookups"
        />

        <StatCard
          icon={Activity}
          title="Active Cache Entries"
          value={activeCount.toLocaleString()}
          change="Live preview"
          positive={true}
          description="Currently active records"
        />
      </div>

      {/* PERFORMANCE GRID */}
      <div className="cache-overview-grid">

        {/* CACHE PERFORMANCE */}
        <div className="cache-panel cache-performance-panel">
          <div className="cache-panel-header">
            <div>
              <h3>Cache Performance</h3>
              <p>Cache lookup performance overview</p>
            </div>

            <Activity size={19} className="cache-panel-icon" />
          </div>

          <div className="cache-hit-overview">
            <div className="cache-hit-circle">
              <div>
                <strong>94.8%</strong>
                <span>Hit Rate</span>
              </div>
            </div>

            <div className="cache-hit-details">
              <div className="hit-detail">
                <span className="hit-dot"></span>
                <div>
                  <span>Cache Hits</span>
                  <strong>128,450</strong>
                </div>
              </div>

              <div className="hit-detail">
                <span className="miss-dot"></span>
                <div>
                  <span>Cache Misses</span>
                  <strong>7,050</strong>
                </div>
              </div>

              <div className="hit-detail">
                <span className="eviction-dot"></span>
                <div>
                  <span>Evictions</span>
                  <strong>1,245</strong>
                </div>
              </div>
            </div>
          </div>

          <div className="cache-performance-footer">
            <div>
              <span>Average Lookup Latency</span>
              <strong>2.4 ms</strong>
            </div>

            <div>
              <span>Cache Throughput</span>
              <strong>8.2K ops/s</strong>
            </div>
          </div>
        </div>

        {/* MEMORY DISTRIBUTION */}
        <div className="cache-panel node-memory-panel">
          <div className="cache-panel-header">
            <div>
              <h3>Memory Distribution</h3>
              <p>Memory usage across cluster nodes</p>
            </div>

            <Server size={19} className="cache-panel-icon" />
          </div>

          <div className="node-memory-list">
            {nodeMemory.map((node) => (
              <div className="node-memory-item" key={node.name}>
                <div className="node-memory-top">
                  <div>
                    <strong>{node.name}</strong>
                    <span>{node.capacity}</span>
                  </div>

                  <strong>{node.used}%</strong>
                </div>

                <div className="node-memory-track">
                  <div
                    className={`node-memory-fill ${
                      node.used >= 85 ? "high" : ""
                    }`}
                    style={{ width: `${node.used}%` }}
                  ></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* CACHE ENTRIES */}
      <div className="cache-panel cache-entries-panel">

        <div className="cache-panel-header cache-entries-header">
          <div>
            <h3>Cache Entries</h3>
            <p>Browse and manage stored memory records.</p>
          </div>

          <div className="cache-entry-actions">
            <button
              className="cache-restore-button"
              onClick={handleRestoreDemo}
              type="button"
            >
              <RefreshCw size={14} />
              Restore Demo
            </button>

            <button
              className="cache-clear-button"
              onClick={() => setShowClearModal(true)}
              disabled={entries.length === 0}
              type="button"
            >
              <Trash2 size={14} />
              Clear Cache
            </button>
          </div>
        </div>

        {/* FILTERS */}
        <div className="cache-table-toolbar">
          <div className="cache-search">
            <Search size={16} />

            <input
              type="text"
              placeholder="Search cache key, model or node..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <div className="cache-filter">
            <label htmlFor="cache-filter-select">Status</label>

            <select
              id="cache-filter-select"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            >
              <option value="All">All Entries</option>
              <option value="Active">Active</option>
              <option value="Expiring">Expiring</option>
              <option value="Expired">Expired</option>
            </select>
          </div>
        </div>

        {/* TABLE */}
        <div className="cache-table-wrapper">
          <table className="cache-table">
            <thead>
              <tr>
                <th>CACHE KEY</th>
                <th>TYPE</th>
                <th>NODE</th>
                <th>SIZE</th>
                <th>STATUS</th>
                <th>HITS</th>
                <th>ACTIONS</th>
              </tr>
            </thead>

            <tbody>
              {filteredEntries.map((entry) => (
                <tr key={entry.id}>
                  <td>
                    <div className="cache-key-name">
                      <Database size={15} />
                      {entry.key}
                    </div>
                    <div className="cache-key-id">{entry.id}</div>
                  </td>

                  <td>{entry.type}</td>

                  <td>{entry.node}</td>

                  <td className="cache-size">{entry.size}</td>

                  <td>
                    <span
                      className={`cache-entry-status ${entry.status.toLowerCase()}`}
                    >
                      {entry.status === "Active" ? (
                        <CheckCircle2 size={12} />
                      ) : entry.status === "Expiring" ? (
                        <Clock3 size={12} />
                      ) : (
                        <AlertCircle size={12} />
                      )}

                      {entry.status}
                    </span>
                  </td>

                  <td>{entry.hits.toLocaleString()}</td>

                  <td>
                    <div className="cache-row-actions">
                      <button
                        type="button"
                        title="View details"
                        onClick={() => setSelectedEntry(entry)}
                      >
                        <Eye size={15} />
                      </button>

                      <button
                        type="button"
                        title="Evict cache"
                        onClick={() => handleEvict(entry.id)}
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}

              {filteredEntries.length === 0 && (
                <tr>
                  <td colSpan="7" className="cache-empty-row">
                    <Database size={25} />
                    <strong>No cache entries found</strong>
                    <span>Try changing your search or filter.</span>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="cache-table-footer">
          <span>
            Showing {filteredEntries.length} of {entries.length} entries
          </span>

          <span>Last updated: {lastUpdated}</span>
        </div>
      </div>

      {/* CACHE DETAILS MODAL */}
      {selectedEntry && (
        <div
          className="cache-modal-overlay"
          onClick={() => setSelectedEntry(null)}
        >
          <div
            className="cache-modal"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="cache-modal-header">
              <div>
                <h3>Cache Entry Details</h3>
                <p>{selectedEntry.id}</p>
              </div>

              <button
                onClick={() => setSelectedEntry(null)}
                type="button"
              >
                <X size={19} />
              </button>
            </div>

            <div className="cache-modal-body">
              <div className="cache-modal-key">
                <Database size={19} />
                <span>{selectedEntry.key}</span>
              </div>

              {[
                ["Model", selectedEntry.model],
                ["Cache Type", selectedEntry.type],
                ["Memory Node", selectedEntry.node],
                ["Storage Size", selectedEntry.size],
                ["Cache Status", selectedEntry.status],
                ["Total Hits", selectedEntry.hits.toLocaleString()],
                ["Last Accessed", selectedEntry.lastAccessed],
                ["Time To Live", selectedEntry.ttl],
              ].map(([label, value]) => (
                <div className="cache-detail-row" key={label}>
                  <span>{label}</span>
                  <strong>{value}</strong>
                </div>
              ))}
            </div>

            <div className="cache-modal-footer">
              <button
                className="cache-modal-cancel"
                onClick={() => setSelectedEntry(null)}
                type="button"
              >
                Close
              </button>

              <button
                className="cache-modal-evict"
                onClick={() => handleEvict(selectedEntry.id)}
                type="button"
              >
                <Trash2 size={14} />
                Evict Entry
              </button>
            </div>
          </div>
        </div>
      )}

      {/* CLEAR CACHE CONFIRMATION */}
      {showClearModal && (
        <div
          className="cache-modal-overlay"
          onClick={() => setShowClearModal(false)}
        >
          <div
            className="cache-modal cache-confirm-modal"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="cache-modal-header">
              <div>
                <h3>Clear Cache Entries?</h3>
                <p>Confirm this demo action.</p>
              </div>

              <button
                onClick={() => setShowClearModal(false)}
                type="button"
              >
                <X size={19} />
              </button>
            </div>

            <p className="cache-confirm-message">
              This will remove all {entries.length} cache entries from
              the current frontend preview. You can restore the demo
              entries afterward.
            </p>

            <div className="cache-modal-footer">
              <button
                className="cache-modal-cancel"
                onClick={() => setShowClearModal(false)}
                type="button"
              >
                Cancel
              </button>

              <button
                className="cache-modal-evict"
                onClick={handleClearCache}
                type="button"
              >
                <Trash2 size={14} />
                Clear Cache
              </button>
            </div>
          </div>
        </div>
      )}

      {/* FOOTER */}
      <div className="cache-page-footer">
        <span>
          <Layers3 size={14} />
          Distributed Memory Grid
        </span>

        <span>Memory Cache · Static Preview Data</span>
      </div>

    </div>
  );
}

export default MemoryCache;
