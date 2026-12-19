
import React, { useCallback, useEffect, useMemo, useState } from "react";

import {
  Activity,
  Cpu,
  Database,
  Server,
  Clock3,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  TrendingUp,
  TrendingDown,
  Gauge,
  MoreHorizontal,
  Wifi,
  WifiOff,
} from "lucide-react";

import {
  AreaChart,
  Area,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

import "./MonitoringMetrics.css";

// ======================================================
// API CONFIGURATION
// ======================================================

// Monitoring routes are registered directly in FastAPI,
// not under the /api/v1 router prefix.

const API_BASE =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const MONITORING_ENDPOINTS = {
  resources: "/api/monitoring/resources",
  metrics: "/api/monitoring/metrics",
  performance: "/api/monitoring/performance",
  nodes: "/api/monitoring/nodes",
};

const REFRESH_INTERVAL = 5000;

// ======================================================
// HELPERS
// ======================================================

const unwrap = (response) => {
  if (response?.data !== undefined) return response.data;
  return response;
};

const toNumber = (value, fallback = 0) => {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }

  if (typeof value === "string") {
    const parsed = Number(value.replace(/[%,$\s]/g, ""));
    return Number.isFinite(parsed) ? parsed : fallback;
  }

  return fallback;
};

const formatNumber = (value) =>
  Number(value || 0).toLocaleString("en-US", {
    maximumFractionDigits: 2,
  });

const findValue = (object, keys, depth = 0) => {
  if (!object || typeof object !== "object" || depth > 5) {
    return undefined;
  }

  const normalizedKeys = keys.map((key) => key.toLowerCase());

  for (const [key, value] of Object.entries(object)) {
    if (
      normalizedKeys.includes(key.toLowerCase()) &&
      value !== null &&
      value !== undefined &&
      typeof value !== "object"
    ) {
      return value;
    }
  }

  for (const value of Object.values(object)) {
    if (value && typeof value === "object") {
      const result = findValue(value, keys, depth + 1);

      if (result !== undefined) return result;
    }
  }

  return undefined;
};

const findArray = (object, keys, depth = 0) => {
  if (!object || typeof object !== "object" || depth > 5) {
    return [];
  }

  for (const [key, value] of Object.entries(object)) {
    if (
      keys.some((item) => item.toLowerCase() === key.toLowerCase()) &&
      Array.isArray(value)
    ) {
      return value;
    }
  }

  for (const value of Object.values(object)) {
    if (value && typeof value === "object") {
      const result = findArray(value, keys, depth + 1);

      if (result.length) return result;
    }
  }

  return [];
};

const findTimeSeries = (object) => {
  if (Array.isArray(object)) return object;

  const keys = [
    "history",
    "timeseries",
    "time_series",
    "performance_history",
    "resource_history",
    "data_points",
    "samples",
    "records",
    "history_data",
  ];

  const result = findArray(object, keys);

  if (result.length) return result;

  // Some monitoring implementations return the time series
  // directly as the response data.
  return [];
};

const normalizeTimeSeries = (data, type) => {
  const source = findTimeSeries(data);

  return source.map((item, index) => {
    const time =
      findValue(item, ["time", "timestamp", "datetime", "created_at"]) ||
      `${index + 1}`;

    const cpu = toNumber(
      findValue(item, ["cpu", "cpu_usage", "cpu_percent", "cpu_utilization"])
    );

    const memory = toNumber(
      findValue(item, [
        "memory",
        "memory_usage",
        "memory_percent",
        "memory_utilization",
      ])
    );

    const requests = toNumber(
      findValue(item, [
        "requests",
        "request_count",
        "total_requests",
        "requests_processed",
      ])
    );

    const latency = toNumber(
      findValue(item, [
        "latency",
        "average_latency",
        "avg_latency",
        "latency_ms",
      ])
    );

    return {
      time: String(time).length > 16
        ? new Date(time).toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
          })
        : String(time),
      cpu,
      memory,
      requests,
      latency,
      index,
      type,
    };
  });
};

// ======================================================
// NODE NORMALIZATION
// ======================================================

const normalizeNodes = (data) => {
  const source = findArray(data, [
    "nodes",
    "workers",
    "instances",
    "cluster_nodes",
    "worker_nodes",
  ]);

  return source.map((node, index) => {
    const cpu = toNumber(
      findValue(node, [
        "cpu",
        "cpu_usage",
        "cpu_percent",
        "cpu_utilization",
      ])
    );

    const memory = toNumber(
      findValue(node, [
        "memory",
        "memory_usage",
        "memory_percent",
        "memory_utilization",
      ])
    );

    const latency = toNumber(
      findValue(node, [
        "latency",
        "average_latency",
        "avg_latency",
        "latency_ms",
      ])
    );

    const rawStatus = String(
      findValue(node, ["status", "health", "state"]) || ""
    ).toLowerCase();

    let status = "Healthy";

    if (
      ["critical", "failed", "unhealthy", "offline", "error"].includes(
        rawStatus
      ) ||
      cpu >= 90 ||
      memory >= 90
    ) {
      status = "Critical";
    } else if (
      ["warning", "degraded", "busy"].includes(rawStatus) ||
      cpu >= 80 ||
      memory >= 80
    ) {
      status = "Warning";
    }

    return {
      id:
        findValue(node, ["node_id", "id", "worker_id", "uuid"]) ||
        `NODE-${String(index + 1).padStart(2, "0")}`,

      name:
        findValue(node, ["name", "node_name", "worker_name", "hostname"]) ||
        `Worker ${index + 1}`,

      location:
        findValue(node, ["region", "location", "zone"]) || "Distributed Cluster",

      cpu,
      memory,
      latency,

      requests: formatNumber(
        findValue(node, ["requests", "request_count", "total_requests"]) || 0
      ),

      status,
    };
  });
};

// ======================================================
// METRIC EXTRACTION
// ======================================================

const getMetric = (sources, keys, fallback = 0) => {
  for (const source of sources) {
    const value = findValue(source, keys);

    if (value !== undefined) return toNumber(value, fallback);
  }

  return fallback;
};

const calculateAverage = (nodes, key) => {
  if (!nodes.length) return 0;

  return (
    nodes.reduce((total, node) => total + node[key], 0) / nodes.length
  );
};

// ======================================================
// COMPONENTS
// ======================================================

function MetricCard({
  title,
  value,
  unit,
  change,
  icon: Icon,
  trend,
  description,
}) {
  return (
    <div className="metric-card">
      <div className="metric-card-top">
        <div className="metric-icon">
          <Icon size={19} />
        </div>

        {change !== null && change !== undefined && (
          <span className={`metric-change ${trend || "neutral"}`}>
            {trend === "up" ? (
              <TrendingUp size={14} />
            ) : (
              <TrendingDown size={14} />
            )}
            {change}
          </span>
        )}
      </div>

      <p className="metric-title">{title}</p>

      <h2 className="metric-value">
        {value}
        <span>{unit}</span>
      </h2>

      <p className="metric-description">{description}</p>
    </div>
  );
}

// ======================================================
// MAIN COMPONENT
// ======================================================

function MonitoringMetrics() {
  const [timeRange, setTimeRange] = useState("Last 24 hours");

  const [refreshing, setRefreshing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [connected, setConnected] = useState(false);

  const [resources, setResources] = useState({});
  const [metrics, setMetrics] = useState({});
  const [performance, setPerformance] = useState({});
  const [nodes, setNodes] = useState([]);

  const [alerts, setAlerts] = useState([]);
  const [dismissedAlerts, setDismissedAlerts] = useState([]);
  const [showAllAlerts, setShowAllAlerts] = useState(false);

  const [error, setError] = useState("");

  // ----------------------------------------------------
  // FETCH BACKEND DATA
  // ----------------------------------------------------

  const fetchMonitoringData = useCallback(async (manual = false) => {
    if (manual) setRefreshing(true);

    try {
      const requests = Object.entries(MONITORING_ENDPOINTS).map(
        async ([key, endpoint]) => {
          const response = await fetch(`${API_BASE}${endpoint}`, {
            method: "GET",
            headers: {
              Accept: "application/json",
            },
            cache: "no-store",
          });

          if (!response.ok) {
            throw new Error(
              `${key} API returned HTTP ${response.status}`
            );
          }

          const result = await response.json();

          if (result.success === false) {
            throw new Error(
              result.message || `${key} monitoring request failed`
            );
          }

          return [key, unwrap(result)];
        }
      );

      const results = await Promise.allSettled(requests);

      const successfulData = {};
      const failedRequests = [];

      results.forEach((result, index) => {
        const key = Object.keys(MONITORING_ENDPOINTS)[index];

        if (result.status === "fulfilled") {
          successfulData[result.value[0]] = result.value[1];
        } else {
          failedRequests.push({
            key,
            message: result.reason?.message || "Request failed",
          });
        }
      });

      // Update each successful endpoint independently.
      if (successfulData.resources !== undefined) {
        setResources(successfulData.resources);
      }

      if (successfulData.metrics !== undefined) {
        setMetrics(successfulData.metrics);
      }

      if (successfulData.performance !== undefined) {
        setPerformance(successfulData.performance);
      }

      if (successfulData.nodes !== undefined) {
        setNodes(normalizeNodes(successfulData.nodes));
      }

      const successfulCount = Object.keys(successfulData).length;

      setConnected(successfulCount > 0);

      if (successfulCount === 0) {
        throw new Error(
          failedRequests.map((item) => item.message).join("; ") ||
            "Unable to connect to monitoring APIs."
        );
      }

      if (failedRequests.length) {
        setError(
          `Some monitoring APIs failed: ${failedRequests
            .map((item) => item.key)
            .join(", ")}`
        );
      } else {
        setError("");
      }
    } catch (err) {
      setConnected(false);
      setError(err.message || "Unable to fetch monitoring data.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  // ----------------------------------------------------
  // INITIAL LOAD + AUTOMATIC REFRESH
  // ----------------------------------------------------

  useEffect(() => {
    fetchMonitoringData();

    const interval = setInterval(() => {
      fetchMonitoringData();
    }, REFRESH_INTERVAL);

    return () => clearInterval(interval);
  }, [fetchMonitoringData]);

  // ----------------------------------------------------
  // EXTRACT METRICS
  // ----------------------------------------------------

  const metricSources = useMemo(
    () => [metrics, resources, performance],
    [metrics, resources, performance]
  );

  const averageCpu = getMetric(metricSources, [
    "average_cpu",
    "avg_cpu",
    "cpu_usage",
    "cpu_utilization",
    "cpu_percent",
  ], calculateAverage(nodes, "cpu"));

  const averageMemory = getMetric(metricSources, [
    "average_memory",
    "avg_memory",
    "memory_usage",
    "memory_utilization",
    "memory_percent",
  ], calculateAverage(nodes, "memory"));

  const totalRequests = getMetric(metricSources, [
    "total_requests",
    "requests_total",
    "request_count",
    "total_inferences",
    "inference_count",
  ]);

  const averageLatency = getMetric(metricSources, [
    "average_latency",
    "avg_latency",
    "latency",
    "mean_latency",
    "latency_ms",
  ], calculateAverage(nodes, "latency"));

  const healthyNodes = nodes.filter(
    (node) => node.status === "Healthy"
  ).length;

  const warningNodes = nodes.filter(
    (node) => node.status === "Warning"
  ).length;

  const criticalNodes = nodes.filter(
    (node) => node.status === "Critical"
  ).length;

  // ----------------------------------------------------
  // PERFORMANCE CHART DATA
  // ----------------------------------------------------

  const performanceData = useMemo(() => {
    const source = findTimeSeries(performance);

    if (!source.length) return [];

    return normalizeTimeSeries(performance, "performance");
  }, [performance]);

  const resourceData = useMemo(() => {
    const source = findTimeSeries(resources);

    if (!source.length) return [];

    return normalizeTimeSeries(resources, "resources");
  }, [resources]);

  const combinedResourceData = useMemo(() => {
    if (!performanceData.length) return resourceData;

    if (!resourceData.length) return performanceData;

    return resourceData;
  }, [performanceData, resourceData]);

  // ----------------------------------------------------
  // LATENCY DISTRIBUTION
  // ----------------------------------------------------

  const latencyDistribution = useMemo(() => {
    const source = findArray(performance, [
      "latency_distribution",
      "latency_histogram",
      "latency_buckets",
      "distribution",
    ]);

    return source.map((item, index) => ({
      range:
        findValue(item, ["range", "label", "bucket", "interval"]) ||
        `${index + 1}`,
      count: toNumber(
        findValue(item, ["count", "requests", "value", "frequency"])
      ),
    }));
  }, [performance]);

  // ----------------------------------------------------
  // DYNAMIC ALERTS
  // ----------------------------------------------------

  const generatedAlerts = useMemo(() => {
    const result = [];

    nodes.forEach((node) => {
      if (node.status === "Critical") {
        result.push({
          id: `critical-${node.id}`,
          title: "Critical node utilization",
          description: `${node.id} requires attention. CPU: ${node.cpu}%, Memory: ${node.memory}%.`,
          severity: "Critical",
          time: "Current monitoring cycle",
        });
      } else if (node.status === "Warning") {
        result.push({
          id: `warning-${node.id}`,
          title: "Node utilization warning",
          description: `${node.id} is experiencing elevated resource utilization.`,
          severity: "Warning",
          time: "Current monitoring cycle",
        });
      }

      if (node.latency > 100) {
        result.push({
          id: `latency-${node.id}`,
          title: "High inference latency",
          description: `${node.id} latency has reached ${node.latency} ms.`,
          severity: "Warning",
          time: "Current monitoring cycle",
        });
      }
    });

    return result;
  }, [nodes]);

  useEffect(() => {
    setAlerts(generatedAlerts);
  }, [generatedAlerts]);

  const visibleAlerts = useMemo(
    () => {
      const active = alerts.filter(
        (alert) => !dismissedAlerts.includes(alert.id)
      );

      return showAllAlerts ? active : active.slice(0, 3);
    },
    [alerts, dismissedAlerts, showAllAlerts]
  );

  const activeAlertCount = alerts.filter(
    (alert) => !dismissedAlerts.includes(alert.id)
  ).length;

  // ----------------------------------------------------
  // HELPERS
  // ----------------------------------------------------

  const dismissAlert = (id) => {
    setDismissedAlerts((current) =>
      current.includes(id) ? current : [...current, id]
    );
  };

  const getStatusClass = (status) => {
    if (status === "Healthy") return "healthy";
    if (status === "Warning") return "warning";
    return "critical";
  };

  const refresh = () => {
    fetchMonitoringData(true);
  };

  // ----------------------------------------------------
  // LOADING STATE
  // ----------------------------------------------------

  if (loading && !connected) {
    return (
      <div className="monitoring-page">
        <div className="monitoring-loading">
          <RefreshCw size={30} className="refresh-spinning" />
          <h2>Connecting to Monitoring Services</h2>
          <p>Fetching distributed inference cluster metrics...</p>
        </div>
      </div>
    );
  }

  // ----------------------------------------------------
  // MAIN UI
  // ----------------------------------------------------

  return (
    <div className="monitoring-page">

      {/* HEADER */}

      <div className="monitoring-header">
        <div>
          <div className="monitoring-breadcrumb">
            <span>Platform</span>
            <span>/</span>
            <strong>Monitoring & Metrics</strong>
          </div>

          <h1>Monitoring & Metrics</h1>

          <p>
            Monitor infrastructure health, inference performance,
            and distributed memory resources.
          </p>
        </div>

        <div className="monitoring-header-actions">
          <select
            className="monitoring-select"
            value={timeRange}
            onChange={(e) => setTimeRange(e.target.value)}
          >
            <option>Last 1 hour</option>
            <option>Last 6 hours</option>
            <option>Last 24 hours</option>
            <option>Last 7 days</option>
          </select>

          <button
            className="monitoring-refresh-btn"
            onClick={refresh}
            disabled={refreshing}
          >
            <RefreshCw
              size={16}
              className={refreshing ? "refresh-spinning" : ""}
            />
            {refreshing ? "Refreshing" : "Refresh"}
          </button>
        </div>
      </div>

      {/* CONNECTION STATUS */}

      <div className="monitoring-live-banner">
        <div className="live-indicator">
          <span
            className="live-dot"
            style={{
              background: connected ? "#22c55e" : "#ef4444",
            }}
          />

          {connected ? (
            <>
              <Wifi size={15} />
              Backend monitoring connected
            </>
          ) : (
            <>
              <WifiOff size={15} />
              Backend monitoring disconnected
            </>
          )}
        </div>

        <span className="live-banner-text">
          Auto refresh: 5 seconds
        </span>
      </div>

      {/* API ERROR */}

      {error && (
        <div className="monitoring-error">
          <AlertTriangle size={17} />
          <span>{error}</span>

          <button onClick={refresh}>
            Retry
          </button>
        </div>
      )}

      {/* METRIC CARDS */}

      <div className="metrics-grid">

        <MetricCard
          title="Total Requests"
          value={formatNumber(totalRequests)}
          unit=""
          change={null}
          trend="up"
          icon={Activity}
          description="Total requests reported by backend"
        />

        <MetricCard
          title="Average Latency"
          value={formatNumber(averageLatency)}
          unit=" ms"
          change={null}
          icon={Clock3}
          description="Average inference response time"
        />

        <MetricCard
          title="CPU Utilization"
          value={formatNumber(averageCpu)}
          unit="%"
          change={null}
          icon={Cpu}
          description="Across available worker nodes"
        />

        <MetricCard
          title="Memory Utilization"
          value={formatNumber(averageMemory)}
          unit="%"
          change={null}
          icon={Database}
          description="Distributed memory utilization"
        />

      </div>

      {/* PERFORMANCE AND RESOURCE CHARTS */}

      <div className="monitoring-chart-grid">

        <div className="monitoring-panel performance-panel">

          <div className="panel-header">
            <div>
              <h3>Inference Performance</h3>
              <p>Requests processed over time</p>
            </div>

            <div className="chart-legend">
              <span>
                <i className="legend-blue"></i>
                Requests
              </span>
            </div>
          </div>

          <div className="performance-summary">
            <div>
              <h2>{formatNumber(totalRequests)}</h2>
              <span>Total requests</span>
            </div>

            <div>
              <h2>{formatNumber(averageLatency)} ms</h2>
              <span>Average latency</span>
            </div>
          </div>

          <div className="monitoring-chart">
            {performanceData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={performanceData}>
                  <defs>
                    <linearGradient
                      id="requestGradient"
                      x1="0"
                      y1="0"
                      x2="0"
                      y2="1"
                    >
                      <stop
                        offset="5%"
                        stopColor="#4387ff"
                        stopOpacity={0.3}
                      />
                      <stop
                        offset="95%"
                        stopColor="#4387ff"
                        stopOpacity={0}
                      />
                    </linearGradient>
                  </defs>

                  <CartesianGrid
                    stroke="#26364b"
                    strokeDasharray="3 3"
                  />

                  <XAxis
                    dataKey="time"
                    stroke="#8292a8"
                    tickLine={false}
                    axisLine={false}
                  />

                  <YAxis
                    stroke="#8292a8"
                    tickLine={false}
                    axisLine={false}
                  />

                  <Tooltip />

                  <Area
                    type="monotone"
                    dataKey="requests"
                    name="Requests"
                    stroke="#4387ff"
                    strokeWidth={2.5}
                    fill="url(#requestGradient)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="monitoring-empty">
                No performance history available from backend.
              </div>
            )}
          </div>
        </div>

        {/* RESOURCE CHART */}

        <div className="monitoring-panel resource-panel">

          <div className="panel-header">
            <div>
              <h3>Resource Utilization</h3>
              <p>CPU and memory consumption</p>
            </div>

            <MoreHorizontal
              size={20}
              className="panel-more-icon"
            />
          </div>

          <div className="resource-chart">
            {combinedResourceData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={combinedResourceData}>
                  <CartesianGrid
                    stroke="#26364b"
                    strokeDasharray="3 3"
                  />

                  <XAxis
                    dataKey="time"
                    stroke="#8292a8"
                    tickLine={false}
                    axisLine={false}
                  />

                  <YAxis
                    domain={[0, 100]}
                    stroke="#8292a8"
                    tickLine={false}
                    axisLine={false}
                  />

                  <Tooltip />

                  <Line
                    type="monotone"
                    dataKey="cpu"
                    name="CPU"
                    stroke="#4387ff"
                    strokeWidth={2.5}
                    dot={false}
                  />

                  <Line
                    type="monotone"
                    dataKey="memory"
                    name="Memory"
                    stroke="#23c6d8"
                    strokeWidth={2.5}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <div className="monitoring-empty">
                No resource history available from backend.
              </div>
            )}
          </div>

          <div className="resource-legend">
            <span>
              <i className="legend-blue"></i> CPU
            </span>

            <span>
              <i className="legend-cyan"></i> Memory
            </span>
          </div>

          <div className="resource-bottom">
            <div>
              <span>Average CPU</span>
              <strong>{formatNumber(averageCpu)}%</strong>
            </div>

            <div>
              <span>Average Memory</span>
              <strong>{formatNumber(averageMemory)}%</strong>
            </div>
          </div>
        </div>
      </div>

      {/* LATENCY AND ALERTS */}

      <div className="monitoring-lower-grid">

        <div className="monitoring-panel latency-panel">

          <div className="panel-header">
            <div>
              <h3>Latency Distribution</h3>
              <p>Inference response time breakdown</p>
            </div>

            <Gauge
              size={20}
              className="panel-more-icon"
            />
          </div>

          <div className="latency-chart">
            {latencyDistribution.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={latencyDistribution}>
                  <CartesianGrid
                    stroke="#26364b"
                    strokeDasharray="3 3"
                  />

                  <XAxis
                    dataKey="range"
                    stroke="#8292a8"
                    tickLine={false}
                    axisLine={false}
                    tick={{ fontSize: 10 }}
                  />

                  <YAxis
                    stroke="#8292a8"
                    tickLine={false}
                    axisLine={false}
                  />

                  <Tooltip />

                  <Bar
                    dataKey="count"
                    name="Requests"
                    fill="#4387ff"
                    radius={[5, 5, 0, 0]}
                    barSize={28}
                  />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="monitoring-empty">
                Latency distribution is not available.
              </div>
            )}
          </div>

          <div className="latency-footer">
            <div>
              <span>p50 Latency</span>
              <strong>
                {formatNumber(
                  getMetric(metricSources, ["p50", "p50_latency"])
                )} ms
              </strong>
            </div>

            <div>
              <span>p95 Latency</span>
              <strong>
                {formatNumber(
                  getMetric(metricSources, ["p95", "p95_latency"])
                )} ms
              </strong>
            </div>

            <div>
              <span>p99 Latency</span>
              <strong>
                {formatNumber(
                  getMetric(metricSources, ["p99", "p99_latency"])
                )} ms
              </strong>
            </div>
          </div>
        </div>

        {/* ALERTS */}

        <div className="monitoring-panel alerts-panel">

          <div className="panel-header">
            <div>
              <h3>System Alerts</h3>
              <p>Notifications generated from node health</p>
            </div>

            <span className="alert-count">
              {activeAlertCount} Active
            </span>
          </div>

          <div className="alerts-list">

            {visibleAlerts.length > 0 ? (
              visibleAlerts.map((alert) => (
                <div
                  className="alert-item"
                  key={alert.id}
                >
                  <div
                    className={`alert-icon ${getStatusClass(alert.severity)}`}
                  >
                    <AlertTriangle size={17} />
                  </div>

                  <div className="alert-content">

                    <div className="alert-title-row">
                      <h4>{alert.title}</h4>

                      <span
                        className={`alert-severity ${getStatusClass(alert.severity)}`}
                      >
                        {alert.severity}
                      </span>
                    </div>

                    <p>{alert.description}</p>

                    <span className="alert-time">
                      {alert.time}
                    </span>
                  </div>

                  <button
                    className="dismiss-alert"
                    onClick={() => dismissAlert(alert.id)}
                    title="Dismiss alert"
                  >
                    ×
                  </button>
                </div>
              ))
            ) : (
              <div className="no-alerts">
                <CheckCircle2 size={25} />
                <p>No active alerts</p>
              </div>
            )}

          </div>

          {activeAlertCount > 3 && (
            <button
              className="view-alerts-btn"
              onClick={() =>
                setShowAllAlerts((current) => !current)
              }
            >
              {showAllAlerts ? "Show less" : "View all alerts"}
            </button>
          )}

        </div>
      </div>

      {/* DISTRIBUTED NODE HEALTH */}

      <div className="monitoring-panel node-health-panel">

        <div className="panel-header node-health-header">

          <div>
            <h3>Distributed Node Health</h3>
            <p>
              Worker status across the inference cluster
            </p>
          </div>

          <div className="node-health-summary">

            <span>
              <i className="status-dot healthy-dot"></i>
              {healthyNodes} Healthy
            </span>

            <span>
              <i className="status-dot warning-dot"></i>
              {warningNodes} Warning
            </span>

            <span>
              <i className="status-dot critical-dot"></i>
              {criticalNodes} Critical
            </span>

          </div>
        </div>

        <div className="node-table-wrapper">

          <table className="node-health-table">

            <thead>
              <tr>
                <th>Node</th>
                <th>Location</th>
                <th>CPU Usage</th>
                <th>Memory Usage</th>
                <th>Latency</th>
                <th>Requests</th>
                <th>Status</th>
              </tr>
            </thead>

            <tbody>

              {nodes.length > 0 ? (
                nodes.map((node) => (
                  <tr key={node.id}>

                    <td>
                      <div className="node-name-cell">

                        <div className="node-table-icon">
                          <Server size={16} />
                        </div>

                        <div>
                          <strong>{node.name}</strong>
                          <span>{node.id}</span>
                        </div>

                      </div>
                    </td>

                    <td>{node.location}</td>

                    <td>
                      <div className="usage-cell">

                        <div className="usage-track">
                          <div
                            className={`usage-fill ${
                              node.cpu >= 85 ? "usage-danger" : ""
                            }`}
                            style={{
                              width: `${Math.min(node.cpu, 100)}%`,
                            }}
                          />
                        </div>

                        <span>{formatNumber(node.cpu)}%</span>
                      </div>
                    </td>

                    <td>
                      <div className="usage-cell">

                        <div className="usage-track">
                          <div
                            className={`usage-fill ${
                              node.memory >= 85 ? "usage-danger" : ""
                            }`}
                            style={{
                              width: `${Math.min(node.memory, 100)}%`,
                            }}
                          />
                        </div>

                        <span>{formatNumber(node.memory)}%</span>
                      </div>
                    </td>

                    <td>{formatNumber(node.latency)} ms</td>

                    <td>{node.requests}</td>

                    <td>
                      <span
                        className={`node-status ${getStatusClass(node.status)}`}
                      >
                        <i></i>
                        {node.status}
                      </span>
                    </td>

                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="7">
                    <div className="monitoring-empty">
                      No distributed nodes returned by the backend.
                    </div>
                  </td>
                </tr>
              )}

            </tbody>
          </table>
        </div>
      </div>

      {/* FOOTER */}

      <div className="monitoring-footer">

        <div>
          <span
            className="footer-status-dot"
            style={{
              background: connected ? "#22c55e" : "#ef4444",
            }}
          />

          {connected
            ? "Monitoring APIs operational"
            : "Monitoring connection unavailable"}
        </div>

        <span>
          Distributed Memory Grid · Monitoring Center
        </span>

      </div>

    </div>
  );
}

export default MonitoringMetrics;
