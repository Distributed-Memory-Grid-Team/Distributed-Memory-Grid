
import React, { useMemo, useState } from "react";

import {
  Activity,
  Cpu,
  Database,
  Network,
  Server,
  Zap,
  ArrowUpRight,
  ArrowDownRight,
  BrainCircuit,
  HardDrive,
  Clock3,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  ChevronRight,
  Gauge,
  Layers,
  Wifi,
  Boxes,
  ShieldCheck,
  CircleDot,
} from "lucide-react";

import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
} from "recharts";

import "./Dashboard.css";

const inferenceData = [
  { time: "09:00", requests: 120, latency: 42 },
  { time: "10:00", requests: 180, latency: 38 },
  { time: "11:00", requests: 150, latency: 45 },
  { time: "12:00", requests: 260, latency: 35 },
  { time: "13:00", requests: 220, latency: 40 },
  { time: "14:00", requests: 310, latency: 32 },
  { time: "15:00", requests: 280, latency: 36 },
  { time: "16:00", requests: 390, latency: 29 },
];

const memoryData = [
  { name: "Node 01", memory: 72 },
  { name: "Node 02", memory: 58 },
  { name: "Node 03", memory: 85 },
  { name: "Node 04", memory: 46 },
  { name: "Node 05", memory: 65 },
];

const nodes = [
  {
    name: "Memory Node 01",
    id: "DMG-NODE-001",
    status: "Healthy",
    cpu: "34%",
    memory: "72%",
    latency: "12 ms",
  },
  {
    name: "Memory Node 02",
    id: "DMG-NODE-002",
    status: "Healthy",
    cpu: "48%",
    memory: "58%",
    latency: "15 ms",
  },
  {
    name: "Memory Node 03",
    id: "DMG-NODE-003",
    status: "Healthy",
    cpu: "62%",
    memory: "85%",
    latency: "18 ms",
  },
  {
    name: "Memory Node 04",
    id: "DMG-NODE-004",
    status: "Warning",
    cpu: "78%",
    memory: "91%",
    latency: "31 ms",
  },
];

const quickLinks = [
  {
    id: "cluster",
    title: "Cluster Nodes",
    description: "Manage distributed worker nodes and resource allocation.",
    icon: Network,
    color: "blue",
    detail: "Worker infrastructure",
  },
  {
    id: "models",
    title: "Model Registry",
    description: "Browse and manage registered inference models.",
    icon: Database,
    color: "cyan",
    detail: "Model management",
  },
  {
    id: "inference",
    title: "Inference Playground",
    description: "Execute inference requests and test language models.",
    icon: BrainCircuit,
    color: "purple",
    detail: "Run model inference",
  },
  {
    id: "memory",
    title: "Memory Cache",
    description: "Inspect distributed memory and cache allocation.",
    icon: HardDrive,
    color: "green",
    detail: "Memory management",
  },
  {
    id: "monitoring",
    title: "Monitoring & Metrics",
    description: "Analyze cluster performance and system health.",
    icon: Activity,
    color: "orange",
    detail: "Performance analytics",
  },
];

function StatCard({
  title,
  value,
  change,
  icon: Icon,
  positive,
  description,
  accent,
}) {
  return (
    <div className={`dashboard-stat-card ${accent}`}>
      <div className="stat-card-top">
        <div className="stat-icon">
          <Icon size={20} strokeWidth={1.8} />
        </div>

        <span className={`stat-change ${positive ? "positive" : "negative"}`}>
          {positive ? (
            <ArrowUpRight size={14} />
          ) : (
            <ArrowDownRight size={14} />
          )}
          {change}
        </span>
      </div>

      <div className="stat-value">{value}</div>
      <div className="stat-title">{title}</div>
      <div className="stat-description">{description}</div>
    </div>
  );
}

function Dashboard({ onNavigate = () => {} }) {
  const [refreshing, setRefreshing] = useState(false);
  const [lastUpdated, setLastUpdated] = useState("Just now");

  const totalNodes = nodes.length;

  const activeNodes = useMemo(
    () => nodes.filter((node) => node.status === "Healthy").length,
    []
  );

  const handleNavigate = (pageId) => {
    onNavigate(pageId);
  };

  const handleRefresh = () => {
    setRefreshing(true);

    setTimeout(() => {
      setLastUpdated(
        new Date().toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        })
      );
      setRefreshing(false);
    }, 500);
  };

  const chartTooltipStyle = {
    background: "#111c2e",
    border: "1px solid #293d59",
    borderRadius: "10px",
    color: "#f1f5f9",
    fontSize: "12px",
  };

  return (
    <div className="dashboard-page">

      {/* Header */}
      <header className="dashboard-header">
        <div className="dashboard-heading-content">
          <div className="dashboard-breadcrumb">
            Workspace <span>/</span> Overview
          </div>

          <h1>Infrastructure Dashboard</h1>

          <p>
            Monitor distributed memory infrastructure and real-time
            LLM inference performance.
          </p>
        </div>

        <div className="dashboard-header-actions">
          <div className="live-indicator">
            <span className="live-dot" />
            System Overview
          </div>

          <button
            className="refresh-button"
            type="button"
            onClick={handleRefresh}
            disabled={refreshing}
          >
            <RefreshCw
              size={15}
              className={refreshing ? "refresh-spin" : ""}
            />
            {refreshing ? "Refreshing..." : "Refresh"}
          </button>
        </div>
      </header>

      {/* Status Banner */}
      <section className="system-status-banner">
        <div className="system-status-left">
          <div className="system-status-icon">
            <ShieldCheck size={22} />
          </div>

          <div className="system-status-content">
            <h3>Infrastructure Overview</h3>
            <p>
              Dashboard preview data. Live backend integration is pending.
            </p>
          </div>
        </div>

        <div className="system-status-right">
          <span className="status-pill">
            <span className="status-pill-dot" />
            Sample Metrics
          </span>
          <span className="last-updated">Updated {lastUpdated}</span>
        </div>
      </section>

      {/* Statistics */}
      <section className="dashboard-stats-grid">
        <StatCard
          title="Inference Requests"
          value="24,892"
          change="12.8%"
          icon={Activity}
          positive={true}
          accent="stat-blue"
          description="Sample period comparison"
        />

        <StatCard
          title="Active Memory Nodes"
          value={`${activeNodes} / ${totalNodes}`}
          change="1 warning"
          icon={Server}
          positive={false}
          accent="stat-cyan"
          description="Registered sample nodes"
        />

        <StatCard
          title="Memory Utilization"
          value="68.4%"
          change="4.2%"
          icon={Database}
          positive={false}
          accent="stat-purple"
          description="Sample memory allocation"
        />

        <StatCard
          title="Inference Latency"
          value="42 ms"
          change="8.5%"
          icon={Zap}
          positive={true}
          accent="stat-green"
          description="Sample average response time"
        />
      </section>

      {/* Charts */}
      <section className="dashboard-charts-grid">

        {/* Inference Performance */}
        <div className="dashboard-panel inference-panel">
          <div className="panel-header">
            <div>
              <div className="panel-eyebrow">PERFORMANCE ANALYTICS</div>
              <h3>Inference Performance</h3>
              <p>Request activity throughout the day</p>
            </div>

            <div className="panel-icon-box">
              <Activity size={19} />
            </div>
          </div>

          <div className="chart-legend">
            <span>
              <i className="legend-blue" />
              Inference Requests
            </span>
            <span>
              <i className="legend-cyan" />
              Latency trend (reference)
            </span>
          </div>

          <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                data={inferenceData}
                margin={{ top: 10, right: 8, left: -18, bottom: 0 }}
              >
                <defs>
                  <linearGradient
                    id="dashboardRequestGradient"
                    x1="0"
                    y1="0"
                    x2="0"
                    y2="1"
                  >
                    <stop offset="0%" stopColor="#438BFA" stopOpacity={0.32} />
                    <stop offset="95%" stopColor="#438BFA" stopOpacity={0} />
                  </linearGradient>
                </defs>

                <CartesianGrid
                  stroke="#26364A"
                  strokeDasharray="4 5"
                  vertical={false}
                />

                <XAxis
                  dataKey="time"
                  stroke="#71839d"
                  tickLine={false}
                  axisLine={false}
                  fontSize={11}
                  minTickGap={20}
                />

                <YAxis
                  stroke="#71839d"
                  tickLine={false}
                  axisLine={false}
                  fontSize={11}
                />

                <Tooltip contentStyle={chartTooltipStyle} />

                <Area
                  type="monotone"
                  dataKey="requests"
                  stroke="#438BFA"
                  strokeWidth={2.5}
                  fill="url(#dashboardRequestGradient)"
                  name="Requests"
                  activeDot={{ r: 5, fill: "#438BFA" }}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          <div className="chart-footer">
            <span><CircleDot size={13} /> Sample inference activity</span>
            <span>08 hourly data points</span>
          </div>
        </div>

        {/* Memory Distribution */}
        <div className="dashboard-panel memory-panel">
          <div className="panel-header">
            <div>
              <div className="panel-eyebrow">RESOURCE ALLOCATION</div>
              <h3>Memory Distribution</h3>
              <p>Memory usage across sample nodes</p>
            </div>

            <div className="panel-icon-box">
              <Database size={19} />
            </div>
          </div>

          <div className="memory-chart">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={memoryData}
                layout="vertical"
                margin={{ top: 5, right: 12, left: 0, bottom: 0 }}
              >
                <CartesianGrid
                  stroke="#26364A"
                  strokeDasharray="4 5"
                  horizontal={false}
                />

                <XAxis
                  type="number"
                  domain={[0, 100]}
                  stroke="#71839d"
                  fontSize={10}
                  tickLine={false}
                  axisLine={false}
                />

                <YAxis
                  type="category"
                  dataKey="name"
                  stroke="#71839d"
                  fontSize={10}
                  width={62}
                  tickLine={false}
                  axisLine={false}
                />

                <Tooltip
                  contentStyle={chartTooltipStyle}
                  formatter={(value) => [`${value}%`, "Memory usage"]}
                />

                <Bar
                  dataKey="memory"
                  fill="#438BFA"
                  radius={[0, 5, 5, 0]}
                  barSize={13}
                  name="Memory Usage"
                />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="memory-summary">
            <div>
              <span className="summary-dot blue" />
              <span>Average usage</span>
            </div>
            <strong>65.2%</strong>
          </div>
        </div>
      </section>

      {/* Workspace */}
      <section className="dashboard-section">
        <div className="dashboard-section-heading">
          <div>
            <div className="panel-eyebrow">PLATFORM MODULES</div>
            <h2>Workspace Overview</h2>
            <p>Access your distributed inference infrastructure.</p>
          </div>

          <Layers size={21} />
        </div>

        <div className="dashboard-quick-links">
          {quickLinks.map((item) => {
            const Icon = item.icon;

            return (
              <button
                type="button"
                className="quick-link-card"
                key={item.id}
                onClick={() => handleNavigate(item.id)}
              >
                <div className={`quick-link-icon ${item.color}`}>
                  <Icon size={21} />
                </div>

                <div className="quick-link-content">
                  <h3>{item.title}</h3>
                  <p>{item.description}</p>
                  <span>{item.detail}</span>
                </div>

                <ChevronRight className="quick-link-arrow" size={18} />
              </button>
            );
          })}
        </div>
      </section>

      {/* Infrastructure */}
      <section className="dashboard-bottom-grid">

        {/* Cluster Nodes */}
        <div className="dashboard-panel nodes-panel">
          <div className="panel-header">
            <div>
              <div className="panel-eyebrow">CLUSTER MANAGEMENT</div>
              <h3>Cluster Nodes</h3>
              <p>Distributed worker resource status</p>
            </div>

            <button
              className="view-all-button"
              type="button"
              onClick={() => handleNavigate("cluster")}
            >
              View all <ChevronRight size={15} />
            </button>
          </div>

          <div className="nodes-table-wrapper">
            <table className="nodes-table">
              <thead>
                <tr>
                  <th>NODE</th>
                  <th>STATUS</th>
                  <th>CPU</th>
                  <th>MEMORY</th>
                  <th>LATENCY</th>
                </tr>
              </thead>

              <tbody>
                {nodes.map((node) => (
                  <tr key={node.id}>
                    <td>
                      <div className="node-name">{node.name}</div>
                      <div className="node-id">{node.id}</div>
                    </td>

                    <td>
                      <span
                        className={`node-status ${
                          node.status === "Healthy" ? "healthy" : "warning"
                        }`}
                      >
                        {node.status === "Healthy" ? (
                          <CheckCircle2 size={13} />
                        ) : (
                          <AlertCircle size={13} />
                        )}
                        {node.status}
                      </span>
                    </td>

                    <td>{node.cpu}</td>
                    <td>{node.memory}</td>
                    <td>{node.latency}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="nodes-footer">
            <span><Server size={14} /> Sample worker registry</span>
            <span>{activeNodes} healthy / {totalNodes} shown</span>
          </div>
        </div>

        {/* Resources */}
        <div className="dashboard-panel quick-panel">
          <div className="panel-header">
            <div>
              <div className="panel-eyebrow">SYSTEM HEALTH</div>
              <h3>System Resources</h3>
              <p>Infrastructure resource overview</p>
            </div>
            <Gauge size={20} className="panel-header-icon" />
          </div>

          <div className="resource-item">
            <div className="resource-icon cpu-icon">
              <Cpu size={18} />
            </div>

            <div className="resource-content">
              <div className="resource-label">
                <span>CPU Utilization</span>
                <strong>56%</strong>
              </div>
              <div className="resource-track">
                <div className="resource-fill cpu-fill" style={{ width: "56%" }} />
              </div>
            </div>
          </div>

          <div className="resource-item">
            <div className="resource-icon memory-icon">
              <HardDrive size={18} />
            </div>

            <div className="resource-content">
              <div className="resource-label">
                <span>Memory Usage</span>
                <strong>68%</strong>
              </div>
              <div className="resource-track">
                <div className="resource-fill memory-fill" style={{ width: "68%" }} />
              </div>
            </div>
          </div>

          <div className="resource-item">
            <div className="resource-icon network-icon">
              <Network size={18} />
            </div>

            <div className="resource-content">
              <div className="resource-label">
                <span>Network Utilization</span>
                <strong>42%</strong>
              </div>
              <div className="resource-track">
                <div className="resource-fill network-fill" style={{ width: "42%" }} />
              </div>
            </div>
          </div>

          <div className="resource-item">
            <div className="resource-icon inference-icon">
              <BrainCircuit size={18} />
            </div>

            <div className="resource-content">
              <div className="resource-label">
                <span>Inference Engine</span>
                <strong className="engine-active">Preview</strong>
              </div>

              <div className="resource-subtitle">
                <span className="live-dot" />
                Backend integration pending
              </div>
            </div>
          </div>

          <button
            type="button"
            className="resource-monitoring-link"
            onClick={() => handleNavigate("monitoring")}
          >
            Open Monitoring & Metrics
            <ChevronRight size={16} />
          </button>
        </div>
      </section>

      {/* Footer */}
      <footer className="dashboard-footer">
        <span>
          <Boxes size={14} />
          Distributed Memory Grid
        </span>

        <span>
          <Wifi size={14} />
          UI Preview · Static sample metrics
        </span>
      </footer>
    </div>
  );
}

export default Dashboard;
