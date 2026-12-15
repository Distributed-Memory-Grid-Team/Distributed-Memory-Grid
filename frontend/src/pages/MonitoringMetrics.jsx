
import React, { useState } from "react";
import {
  Activity,
  Cpu,
  Database,
  HardDrive,
  Network,
  Server,
  Zap,
  Clock3,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  TrendingUp,
  TrendingDown,
  Gauge,
  MoreHorizontal,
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

const performanceData = [
  { time: "09:00", requests: 420, latency: 42 },
  { time: "10:00", requests: 580, latency: 38 },
  { time: "11:00", requests: 510, latency: 45 },
  { time: "12:00", requests: 720, latency: 35 },
  { time: "13:00", requests: 650, latency: 40 },
  { time: "14:00", requests: 890, latency: 32 },
  { time: "15:00", requests: 760, latency: 36 },
  { time: "16:00", requests: 950, latency: 29 },
  { time: "17:00", requests: 840, latency: 34 },
];

const resourceData = [
  { time: "09:00", cpu: 42, memory: 58 },
  { time: "10:00", cpu: 50, memory: 61 },
  { time: "11:00", cpu: 46, memory: 65 },
  { time: "12:00", cpu: 62, memory: 68 },
  { time: "13:00", cpu: 57, memory: 64 },
  { time: "14:00", cpu: 71, memory: 72 },
  { time: "15:00", cpu: 65, memory: 76 },
  { time: "16:00", cpu: 78, memory: 81 },
  { time: "17:00", cpu: 69, memory: 74 },
];

const latencyData = [
  { range: "0-20ms", count: 320 },
  { range: "20-40ms", count: 580 },
  { range: "40-60ms", count: 420 },
  { range: "60-80ms", count: 190 },
  { range: "80-100ms", count: 85 },
  { range: "100ms+", count: 35 },
];

const initialNodes = [
  {
    id: "NODE-01",
    name: "Inference Worker 01",
    location: "Region A",
    cpu: 68,
    memory: 74,
    latency: 32,
    requests: "2.4K",
    status: "Healthy",
  },
  {
    id: "NODE-02",
    name: "Inference Worker 02",
    location: "Region A",
    cpu: 82,
    memory: 86,
    latency: 48,
    requests: "1.9K",
    status: "Warning",
  },
  {
    id: "NODE-03",
    name: "Memory Worker 01",
    location: "Region B",
    cpu: 45,
    memory: 62,
    latency: 28,
    requests: "1.6K",
    status: "Healthy",
  },
  {
    id: "NODE-04",
    name: "Inference Worker 03",
    location: "Region B",
    cpu: 54,
    memory: 59,
    latency: 35,
    requests: "2.1K",
    status: "Healthy",
  },
  {
    id: "NODE-05",
    name: "Memory Worker 02",
    location: "Region C",
    cpu: 91,
    memory: 93,
    latency: 76,
    requests: "980",
    status: "Critical",
  },
];

const initialAlerts = [
  {
    id: 1,
    title: "High memory utilization",
    description: "NODE-05 memory usage has exceeded 90%.",
    time: "2 minutes ago",
    severity: "Critical",
  },
  {
    id: 2,
    title: "CPU utilization warning",
    description: "NODE-02 CPU utilization is above 80%.",
    time: "8 minutes ago",
    severity: "Warning",
  },
  {
    id: 3,
    title: "Inference latency increased",
    description: "Latency temporarily increased in Region C.",
    time: "15 minutes ago",
    severity: "Warning",
  },
];

const formatNumber = (value) => value.toLocaleString("en-US");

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
        <span className={`metric-change ${trend}`}>
          {trend === "up" ? (
            <TrendingUp size={14} />
          ) : (
            <TrendingDown size={14} />
          )}
          {change}
        </span>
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

function MonitoringMetrics() {
  const [timeRange, setTimeRange] = useState("Last 24 hours");
  const [refreshing, setRefreshing] = useState(false);
  const [nodes, setNodes] = useState(initialNodes);
  const [alerts, setAlerts] = useState(initialAlerts);
  const [showAllAlerts, setShowAllAlerts] = useState(false);

  const handleRefresh = () => {
    setRefreshing(true);

    setTimeout(() => {
      setRefreshing(false);
    }, 900);
  };

  const dismissAlert = (id) => {
    setAlerts((current) => current.filter((alert) => alert.id !== id));
  };

  const getStatusClass = (status) => {
    if (status === "Healthy") return "healthy";
    if (status === "Warning") return "warning";
    return "critical";
  };

  const visibleAlerts = showAllAlerts ? alerts : alerts.slice(0, 3);

  return (
    <div className="monitoring-page">
      <div className="monitoring-header">
        <div>
          <div className="monitoring-breadcrumb">
            <span>Platform</span>
            <span>/</span>
            <strong>Monitoring & Metrics</strong>
          </div>

          <h1>Monitoring & Metrics</h1>

          <p>
            Monitor infrastructure health, inference performance, and
            distributed memory resources.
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
            onClick={handleRefresh}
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

      <div className="monitoring-live-banner">
        <div className="live-indicator">
          <span className="live-dot"></span>
          System monitoring active
        </div>

        <span className="live-banner-text">
          Last updated just now
        </span>
      </div>

      <div className="metrics-grid">
        <MetricCard
          title="Total Requests"
          value="24,856"
          unit=""
          change="+12.8%"
          trend="up"
          icon={Activity}
          description="Compared to previous period"
        />

        <MetricCard
          title="Average Latency"
          value="38.4"
          unit=" ms"
          change="-8.2%"
          trend="down"
          icon={Clock3}
          description="Average inference response"
        />

        <MetricCard
          title="CPU Utilization"
          value="67.8"
          unit="%"
          change="+3.4%"
          trend="up"
          icon={Cpu}
          description="Across all worker nodes"
        />

        <MetricCard
          title="Memory Utilization"
          value="72.4"
          unit="%"
          change="-2.1%"
          trend="down"
          icon={Database}
          description="Distributed memory capacity"
        />
      </div>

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
              <span>
                <i className="legend-cyan"></i>
                Latency
              </span>
            </div>
          </div>

          <div className="performance-summary">
            <div>
              <h2>7,320</h2>
              <span>Requests / hour</span>
            </div>
            <div>
              <h2>38.4 ms</h2>
              <span>Average latency</span>
            </div>
          </div>

          <div className="monitoring-chart">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={performanceData}>
                <defs>
                  <linearGradient id="requestGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#4387ff" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#4387ff" stopOpacity={0} />
                  </linearGradient>
                </defs>

                <CartesianGrid stroke="#26364b" strokeDasharray="3 3" />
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
                <Tooltip
                  contentStyle={{
                    background: "#111d2d",
                    border: "1px solid #293b52",
                    borderRadius: "8px",
                    color: "#ffffff",
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="requests"
                  stroke="#4387ff"
                  strokeWidth={2.5}
                  fill="url(#requestGradient)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="monitoring-panel resource-panel">
          <div className="panel-header">
            <div>
              <h3>Resource Utilization</h3>
              <p>CPU and memory consumption</p>
            </div>
            <MoreHorizontal size={20} className="panel-more-icon" />
          </div>

          <div className="resource-chart">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={resourceData}>
                <CartesianGrid stroke="#26364b" strokeDasharray="3 3" />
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
                <Tooltip
                  contentStyle={{
                    background: "#111d2d",
                    border: "1px solid #293b52",
                    borderRadius: "8px",
                    color: "#ffffff",
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="cpu"
                  stroke="#4387ff"
                  strokeWidth={2.5}
                  dot={false}
                />
                <Line
                  type="monotone"
                  dataKey="memory"
                  stroke="#23c6d8"
                  strokeWidth={2.5}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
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
              <strong>67.8%</strong>
            </div>
            <div>
              <span>Average Memory</span>
              <strong>72.4%</strong>
            </div>
          </div>
        </div>
      </div>

      <div className="monitoring-lower-grid">
        <div className="monitoring-panel latency-panel">
          <div className="panel-header">
            <div>
              <h3>Latency Distribution</h3>
              <p>Inference response time breakdown</p>
            </div>
            <Gauge size={20} className="panel-more-icon" />
          </div>

          <div className="latency-chart">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={latencyData}>
                <CartesianGrid stroke="#26364b" strokeDasharray="3 3" />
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
                <Tooltip
                  contentStyle={{
                    background: "#111d2d",
                    border: "1px solid #293b52",
                    borderRadius: "8px",
                    color: "#ffffff",
                  }}
                />
                <Bar
                  dataKey="count"
                  fill="#4387ff"
                  radius={[5, 5, 0, 0]}
                  barSize={28}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="latency-footer">
            <div>
              <span>p50 Latency</span>
              <strong>28 ms</strong>
            </div>
            <div>
              <span>p95 Latency</span>
              <strong>82 ms</strong>
            </div>
            <div>
              <span>p99 Latency</span>
              <strong>116 ms</strong>
            </div>
          </div>
        </div>

        <div className="monitoring-panel alerts-panel">
          <div className="panel-header">
            <div>
              <h3>System Alerts</h3>
              <p>Recent infrastructure notifications</p>
            </div>
            <span className="alert-count">{alerts.length} Active</span>
          </div>

          <div className="alerts-list">
            {visibleAlerts.length > 0 ? (
              visibleAlerts.map((alert) => (
                <div className="alert-item" key={alert.id}>
                  <div className={`alert-icon ${getStatusClass(alert.severity)}`}>
                    <AlertTriangle size={17} />
                  </div>

                  <div className="alert-content">
                    <div className="alert-title-row">
                      <h4>{alert.title}</h4>
                      <span className={`alert-severity ${getStatusClass(alert.severity)}`}>
                        {alert.severity}
                      </span>
                    </div>
                    <p>{alert.description}</p>
                    <span className="alert-time">{alert.time}</span>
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

          {alerts.length > 3 && (
            <button
              className="view-alerts-btn"
              onClick={() => setShowAllAlerts(!showAllAlerts)}
            >
              {showAllAlerts ? "Show less" : "View all alerts"}
            </button>
          )}
        </div>
      </div>

      <div className="monitoring-panel node-health-panel">
        <div className="panel-header node-health-header">
          <div>
            <h3>Distributed Node Health</h3>
            <p>Live resource status across the inference cluster</p>
          </div>

          <div className="node-health-summary">
            <span>
              <i className="status-dot healthy-dot"></i>
              {nodes.filter((node) => node.status === "Healthy").length} Healthy
            </span>
            <span>
              <i className="status-dot warning-dot"></i>
              {nodes.filter((node) => node.status === "Warning").length} Warning
            </span>
            <span>
              <i className="status-dot critical-dot"></i>
              {nodes.filter((node) => node.status === "Critical").length} Critical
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
              {nodes.map((node) => (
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
                          className={`usage-fill ${node.cpu > 85 ? "usage-danger" : ""}`}
                          style={{ width: `${node.cpu}%` }}
                        ></div>
                      </div>
                      <span>{node.cpu}%</span>
                    </div>
                  </td>

                  <td>
                    <div className="usage-cell">
                      <div className="usage-track">
                        <div
                          className={`usage-fill ${node.memory > 85 ? "usage-danger" : ""}`}
                          style={{ width: `${node.memory}%` }}
                        ></div>
                      </div>
                      <span>{node.memory}%</span>
                    </div>
                  </td>

                  <td>{node.latency} ms</td>
                  <td>{node.requests}</td>

                  <td>
                    <span className={`node-status ${getStatusClass(node.status)}`}>
                      <i></i>
                      {node.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="monitoring-footer">
        <div>
          <span className="footer-status-dot"></span>
          All monitoring panels operational
        </div>
        <span>Distributed Memory Grid · Monitoring Center</span>
      </div>
    </div>
  );
}

export default MonitoringMetrics;
