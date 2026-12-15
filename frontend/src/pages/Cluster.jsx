
import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  Server,
  Activity,
  Cpu,
  Database,
  Network,
  Search,
  RefreshCw,
  MoreHorizontal,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Clock3,
  Filter,
  Layers,
} from "lucide-react";

import "./Cluster.css";

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

const REFRESH_INTERVAL = 10000;

const ENDPOINTS = {
  health: "/api/v1/health",
  nodes: "/api/monitoring/nodes",
  resources: "/api/monitoring/resources",
  performance: "/api/monitoring/performance",
  metrics: "/api/monitoring/metrics",
};

async function apiRequest(path, signal) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "GET",
    headers: {
      Accept: "application/json",
    },
    signal,
  });

  if (!response.ok) {
    throw new Error(`${path} returned HTTP ${response.status}`);
  }

  return response.json();
}

function unwrap(payload) {
  return payload?.data ?? payload?.result ?? payload;
}

function firstValue(object, keys, fallback = null) {
  if (!object || typeof object !== "object") return fallback;

  for (const key of keys) {
    const value = object[key];

    if (value !== undefined && value !== null) {
      return value;
    }
  }

  return fallback;
}

function numeric(value, fallback = 0) {
  const result = Number(value);
  return Number.isFinite(result) ? result : fallback;
}

function formatUptime(seconds) {
  const total = Math.max(0, Math.floor(numeric(seconds)));

  const days = Math.floor(total / 86400);
  const hours = Math.floor((total % 86400) / 3600);

  if (days > 0) return `${days}d ${hours}h`;

  const minutes = Math.floor((total % 3600) / 60);
  return `${hours}h ${minutes}m`;
}

function normalizeStatus(status, cpu, memory) {
  const value = String(status || "").toLowerCase();

  if (
    ["offline", "disconnected", "stopped", "inactive", "dead"].includes(value)
  ) {
    return "Offline";
  }

  if (
    ["warning", "degraded", "unhealthy", "critical", "error"].includes(value)
  ) {
    return "Warning";
  }

  if (cpu >= 90 || memory >= 90) return "Warning";

  if (
    ["healthy", "online", "active", "running", "ready"].includes(value)
  ) {
    return "Healthy";
  }

  return "Unknown";
}

function normalizeNode(node, index) {
  const cpu = numeric(
    firstValue(node, ["cpu_percent", "cpu_usage", "cpu", "cpu_utilization"])
  );

  const memory = numeric(
    firstValue(node, [
      "memory_percent",
      "memory_usage",
      "memory",
      "memory_utilization",
    ])
  );

  const storage = numeric(
    firstValue(node, [
      "storage_percent",
      "disk_percent",
      "storage_usage",
      "disk_usage",
      "storage",
    ])
  );

  const latency = numeric(
    firstValue(node, [
      "latency_ms",
      "average_latency",
      "latency",
      "inference_latency",
    ])
  );

  const requests = numeric(
    firstValue(node, [
      "requests_processed",
      "total_requests",
      "request_count",
      "requests",
    ])
  );

  const id = String(
    firstValue(node, ["worker_id", "node_id", "id", "worker_name"], `NODE-${index + 1}`)
  );

  const uptimeSeconds = firstValue(node, [
    "uptime_seconds",
    "uptime",
  ]);

  const uptime = typeof uptimeSeconds === "number"
    ? formatUptime(uptimeSeconds)
    : String(uptimeSeconds ?? "--");

  return {
    id,
    name: String(
      firstValue(node, ["name", "worker_name", "node_name"], `Worker ${index + 1}`)
    ),
    host: String(
      firstValue(node, ["host", "ip_address", "ip", "address"], "--")
    ),
    region: String(
      firstValue(node, ["region", "location", "zone"], "--")
    ),
    status: normalizeStatus(
      firstValue(node, ["status", "state", "health"]),
      cpu,
      memory
    ),
    cpu,
    memory,
    storage,
    latency,
    requests,
    uptime,
    role: String(
      firstValue(node, ["role", "worker_type", "type"], "Distributed Worker")
    ),
  };
}

function extractNodes(payload) {
  const data = unwrap(payload);

  if (Array.isArray(data)) return data;

  const candidates = [
    data?.nodes,
    data?.workers,
    data?.cluster?.nodes,
    data?.cluster?.workers,
    data?.worker_nodes,
  ];

  return candidates.find(Array.isArray) || [];
}

function extractNumber(payload, keys, fallback = null) {
  const data = unwrap(payload);
  return numeric(firstValue(data, keys, fallback), fallback ?? 0);
}

function StatusBadge({ status }) {
  const icons = {
    Healthy: CheckCircle2,
    Warning: AlertTriangle,
    Offline: XCircle,
    Unknown: AlertTriangle,
  };

  const Icon = icons[status] || AlertTriangle;

  return (
    <span className={`cluster-status ${status.toLowerCase()}`}>
      <Icon size={13} />
      {status}
    </span>
  );
}

function UsageBar({ value, type }) {
  const safeValue = Math.min(100, Math.max(0, numeric(value)));

  let level = "normal";

  if (safeValue >= 85) level = "high";
  else if (safeValue >= 70) level = "medium";

  return (
    <div className="usage-container">
      <div className="usage-label">
        <span>{type}</span>
        <strong>{safeValue.toFixed(1)}%</strong>
      </div>

      <div className="usage-track">
        <div
          className={`usage-fill ${level}`}
          style={{ width: `${safeValue}%` }}
        />
      </div>
    </div>
  );
}

function Cluster() {
  const [nodes, setNodes] = useState([]);
  const [resources, setResources] = useState(null);
  const [performance, setPerformance] = useState(null);

  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("All");
  const [selectedNode, setSelectedNode] = useState(null);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [connected, setConnected] = useState(false);
  const [lastChecked, setLastChecked] = useState(null);

  const [reloadKey, setReloadKey] = useState(0);

  const loadClusterData = useCallback(async (signal) => {
    setRefreshing(true);

    try {
      // Nodes are required. Other monitoring endpoints are optional.
      const nodesPayload = await apiRequest(ENDPOINTS.nodes, signal);

      const rawNodes = extractNodes(nodesPayload);
      const normalizedNodes = rawNodes.map(normalizeNode);

      const [resourceResult, performanceResult] = await Promise.allSettled([
        apiRequest(ENDPOINTS.resources, signal),
        apiRequest(ENDPOINTS.performance, signal),
      ]);

      if (signal.aborted) return;

      setNodes(normalizedNodes);

      setResources(
        resourceResult.status === "fulfilled"
          ? unwrap(resourceResult.value)
          : null
      );

      setPerformance(
        performanceResult.status === "fulfilled"
          ? unwrap(performanceResult.value)
          : null
      );

      setConnected(true);
      setError("");
      setLastChecked(new Date());
    } catch (err) {
      if (err.name === "AbortError") return;

      console.error("Cluster API error:", err);

      setConnected(false);
      setError(err.message || "Unable to connect to the Python backend.");
    } finally {
      if (!signal.aborted) {
        setLoading(false);
        setRefreshing(false);
      }
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    loadClusterData(controller.signal);

    const interval = setInterval(() => {
      loadClusterData(controller.signal);
    }, REFRESH_INTERVAL);

    return () => {
      controller.abort();
      clearInterval(interval);
    };
  }, [loadClusterData, reloadKey]);

  const handleRefresh = () => {
    setReloadKey((previous) => previous + 1);
  };

  const healthyCount = nodes.filter(
    (node) => node.status === "Healthy"
  ).length;

  const warningCount = nodes.filter(
    (node) => node.status === "Warning"
  ).length;

  const offlineCount = nodes.filter(
    (node) => node.status === "Offline"
  ).length;

  const average = (key) => {
    const activeNodes = nodes.filter(
      (node) => node.status !== "Offline"
    );

    if (!activeNodes.length) return 0;

    return (
      activeNodes.reduce((sum, node) => sum + node[key], 0) /
      activeNodes.length
    );
  };

  const resourceCpu = extractNumber(
    resources,
    ["cpu_percent", "cpu_usage", "cpu_utilization"],
    null
  );

  const resourceMemory = extractNumber(
    resources,
    ["memory_percent", "memory_usage", "memory_utilization"],
    null
  );

  const cpuUsage = resourceCpu ?? average("cpu");
  const memoryUsage = resourceMemory ?? average("memory");

  const totalRequests =
    extractNumber(
      performance,
      ["total_requests", "requests_processed", "inference_requests"],
      null
    ) ??
    nodes.reduce((sum, node) => sum + node.requests, 0);

  const averageLatency =
    extractNumber(
      performance,
      ["average_latency_ms", "avg_latency_ms", "average_latency"],
      null
    ) ??
    average("latency");

  const filteredNodes = useMemo(() => {
    const query = search.toLowerCase();

    return nodes.filter((node) => {
      const matchesSearch =
        node.name.toLowerCase().includes(query) ||
        node.id.toLowerCase().includes(query) ||
        node.host.toLowerCase().includes(query);

      const matchesFilter =
        filter === "All" || node.status === filter;

      return matchesSearch && matchesFilter;
    });
  }, [nodes, search, filter]);

  return (
    <div className="cluster-page">

      <div className="cluster-header">
        <div>
          <div className="cluster-breadcrumb">
            Infrastructure <span>/</span> Cluster Nodes
          </div>

          <h1>Cluster Nodes</h1>

          <p>
            Monitor, inspect and manage distributed memory
            infrastructure nodes.
          </p>
        </div>

        <div className="cluster-header-actions">
          <span className="cluster-preview-label">
            {connected ? "Live Backend" : "Disconnected"}
          </span>

          <button
            className="cluster-refresh-button"
            onClick={handleRefresh}
            type="button"
            disabled={refreshing}
          >
            <RefreshCw
              size={16}
              className={refreshing ? "cluster-spinning" : ""}
            />
            {refreshing ? "Refreshing..." : "Refresh"}
          </button>
        </div>
      </div>

      <div className="cluster-notice">
        <Activity size={17} />

        <div>
          <strong>
            {connected ? "Python backend connected" : "Backend connection"}
          </strong>

          <p>
            {error
              ? error
              : connected
                ? "Displaying live cluster information from your Distributed Memory Grid API."
                : loading
                  ? "Connecting to the Python backend..."
                  : "Waiting for backend connection."}
          </p>
        </div>
      </div>

      {loading && (
        <div className="cluster-notice">
          <RefreshCw size={17} className="cluster-spinning" />
          <div>
            <strong>Loading cluster information</strong>
            <p>Fetching real worker and resource information.</p>
          </div>
        </div>
      )}

      <div className="cluster-overview-grid">

        <div className="cluster-overview-card">
          <div className="cluster-card-icon blue">
            <Server size={21} />
          </div>
          <div className="cluster-card-info">
            <span>Total Nodes</span>
            <h2>{nodes.length}</h2>
            <small>Registered backend nodes</small>
          </div>
        </div>

        <div className="cluster-overview-card">
          <div className="cluster-card-icon green">
            <CheckCircle2 size={21} />
          </div>
          <div className="cluster-card-info">
            <span>Healthy Nodes</span>
            <h2>{healthyCount}</h2>
            <small>Currently healthy</small>
          </div>
        </div>

        <div className="cluster-overview-card">
          <div className="cluster-card-icon orange">
            <AlertTriangle size={21} />
          </div>
          <div className="cluster-card-info">
            <span>Warning Nodes</span>
            <h2>{warningCount}</h2>
            <small>Require attention</small>
          </div>
        </div>

        <div className="cluster-overview-card">
          <div className="cluster-card-icon red">
            <XCircle size={21} />
          </div>
          <div className="cluster-card-info">
            <span>Offline Nodes</span>
            <h2>{offlineCount}</h2>
            <small>Currently unavailable</small>
          </div>
        </div>
      </div>

      <div className="cluster-resource-grid">

        <div className="cluster-resource-card">
          <div className="cluster-resource-heading">
            <div className="cluster-resource-icon">
              <Cpu size={19} />
            </div>
            <span>Average CPU Usage</span>
          </div>

          <h2>{cpuUsage.toFixed(1)}%</h2>

          <div className="cluster-resource-track">
            <div
              className="cluster-resource-fill cpu"
              style={{ width: `${Math.min(100, cpuUsage)}%` }}
            />
          </div>
        </div>

        <div className="cluster-resource-card">
          <div className="cluster-resource-heading">
            <div className="cluster-resource-icon cyan">
              <Database size={19} />
            </div>
            <span>Average Memory Usage</span>
          </div>

          <h2>{memoryUsage.toFixed(1)}%</h2>

          <div className="cluster-resource-track">
            <div
              className="cluster-resource-fill memory"
              style={{ width: `${Math.min(100, memoryUsage)}%` }}
            />
          </div>
        </div>

        <div className="cluster-resource-card">
          <div className="cluster-resource-heading">
            <div className="cluster-resource-icon purple">
              <Network size={19} />
            </div>
            <span>Total Requests</span>
          </div>

          <h2>{totalRequests.toLocaleString("en-IN")}</h2>
          <small>Backend processed requests</small>
        </div>
      </div>

      <div className="cluster-main-panel">

        <div className="cluster-panel-header">
          <div>
            <h3>Registered Nodes</h3>
            <p>Detailed overview of distributed cluster workers.</p>
          </div>

          <div className="cluster-last-checked">
            <Clock3 size={14} />
            Last checked:{" "}
            {lastChecked
              ? lastChecked.toLocaleTimeString()
              : "Not available"}
          </div>
        </div>

        <div className="cluster-toolbar">

          <div className="cluster-search">
            <Search size={17} />

            <input
              type="text"
              placeholder="Search node name, ID or IP address..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </div>

          <div className="cluster-filter">
            <Filter size={15} />

            <select
              value={filter}
              onChange={(event) => setFilter(event.target.value)}
            >
              <option value="All">All Nodes</option>
              <option value="Healthy">Healthy</option>
              <option value="Warning">Warning</option>
              <option value="Offline">Offline</option>
              <option value="Unknown">Unknown</option>
            </select>
          </div>
        </div>

        <div className="cluster-table-wrapper">
          <table className="cluster-table">
            <thead>
              <tr>
                <th>NODE DETAILS</th>
                <th>STATUS</th>
                <th>CPU USAGE</th>
                <th>MEMORY</th>
                <th>LATENCY</th>
                <th>REQUESTS</th>
                <th>ACTION</th>
              </tr>
            </thead>

            <tbody>
              {filteredNodes.map((node) => (
                <tr key={node.id}>
                  <td>
                    <div className="cluster-node-details">
                      <div className="cluster-node-avatar">
                        <Server size={17} />
                      </div>

                      <div>
                        <strong>{node.name}</strong>
                        <span>{node.id}</span>
                      </div>
                    </div>
                  </td>

                  <td>
                    <StatusBadge status={node.status} />
                  </td>

                  <td>
                    <UsageBar value={node.cpu} />
                  </td>

                  <td>
                    <UsageBar value={node.memory} />
                  </td>

                  <td>
                    <span className="cluster-latency">
                      {node.latency ? `${node.latency} ms` : "--"}
                    </span>
                  </td>

                  <td>
                    {node.requests.toLocaleString("en-IN")}
                  </td>

                  <td>
                    <button
                      className="cluster-action-button"
                      type="button"
                      title="View node details"
                      onClick={() => setSelectedNode(node)}
                    >
                      <MoreHorizontal size={19} />
                    </button>
                  </td>
                </tr>
              ))}

              {!loading && filteredNodes.length === 0 && (
                <tr>
                  <td colSpan="7" className="cluster-empty">
                    {error
                      ? "Unable to retrieve cluster nodes. Check your backend."
                      : "No nodes found matching your search."}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="cluster-table-footer">
          <span>
            Showing {filteredNodes.length} of {nodes.length} nodes
          </span>

          <span>
            <Layers size={14} />
            Distributed Memory Grid
          </span>
        </div>
      </div>

      <div className="cluster-resource-card" style={{ marginTop: 20 }}>
        <div className="cluster-resource-heading">
          <Activity size={19} />
          <span>Inference Performance</span>
        </div>

        <h2>{averageLatency.toFixed(2)} ms</h2>
        <small>Average inference latency from available metrics</small>
      </div>

      {selectedNode && (
        <div
          className="cluster-modal-overlay"
          onClick={() => setSelectedNode(null)}
        >
          <div
            className="cluster-modal"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="cluster-modal-header">
              <div>
                <span>NODE INFORMATION</span>
                <h2>{selectedNode.name}</h2>
              </div>

              <button
                type="button"
                onClick={() => setSelectedNode(null)}
                aria-label="Close node details"
              >
                ×
              </button>
            </div>

            <div className="cluster-modal-body">
              <div className="cluster-modal-status">
                <StatusBadge status={selectedNode.status} />
                <span>{selectedNode.id}</span>
              </div>

              <div className="cluster-detail-grid">
                <div>
                  <span>IP Address</span>
                  <strong>{selectedNode.host}</strong>
                </div>

                <div>
                  <span>Region</span>
                  <strong>{selectedNode.region}</strong>
                </div>

                <div>
                  <span>Node Role</span>
                  <strong>{selectedNode.role}</strong>
                </div>

                <div>
                  <span>Uptime</span>
                  <strong>{selectedNode.uptime}</strong>
                </div>

                <div>
                  <span>CPU Usage</span>
                  <strong>{selectedNode.cpu}%</strong>
                </div>

                <div>
                  <span>Memory Usage</span>
                  <strong>{selectedNode.memory}%</strong>
                </div>

                <div>
                  <span>Storage Usage</span>
                  <strong>{selectedNode.storage}%</strong>
                </div>

                <div>
                  <span>Inference Latency</span>
                  <strong>
                    {selectedNode.latency
                      ? `${selectedNode.latency} ms`
                      : "--"}
                  </strong>
                </div>

                <div>
                  <span>Processed Requests</span>
                  <strong>
                    {selectedNode.requests.toLocaleString("en-IN")}
                  </strong>
                </div>
              </div>
            </div>

            <div className="cluster-modal-footer">
              <button
                type="button"
                onClick={() => setSelectedNode(null)}
              >
                Close Details
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default Cluster;
