
import React from "react";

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
  MoreHorizontal,
  ChevronRight,
  Gauge,
  Layers,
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
    description: "Manage distributed worker nodes and resource status.",
    icon: Network,
    color: "blue",
    detail: "12 / 14 Active",
  },
  {
    id: "models",
    title: "Model Registry",
    description: "Browse, register, and manage inference models.",
    icon: Database,
    color: "cyan",
    detail: "8 Registered Models",
  },
  {
    id: "inference",
    title: "Inference Playground",
    description: "Test models and run inference requests.",
    icon: BrainCircuit,
    color: "purple",
    detail: "Try Model Inference",
  },
  {
    id: "memory",
    title: "Memory Cache",
    description: "Inspect cache entries and distributed memory usage.",
    icon: HardDrive,
    color: "green",
    detail: "94.8% Cache Hit Rate",
  },
  {
    id: "monitoring",
    title: "Monitoring & Metrics",
    description: "Review performance, latency, alerts, and node health.",
    icon: Activity,
    color: "orange",
    detail: "View System Metrics",
  },
];

function StatCard({
  title,
  value,
  change,
  icon: Icon,
  positive,
  description,
}) {
  return (
    <div className="dashboard-stat-card">
      <div className="stat-card-top">
        <div className="stat-icon">
          <Icon size={20} />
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
  const handleNavigate = (pageId) => {
    onNavigate(pageId);
  };

  return (
    <div className="dashboard-page">

      {/* Page Header */}
      <div className="dashboard-header">
        <div>
          <div className="dashboard-breadcrumb">
            Overview <span>/</span> Dashboard
          </div>

          <h1>Dashboard</h1>

          <p>
            Monitor your distributed memory infrastructure and
            real-time LLM inference performance.
          </p>
        </div>

        <div className="dashboard-header-actions">
          <div className="live-indicator">
            <span className="live-dot"></span>
            System Overview
          </div>

          <button
            className="refresh-button"
            type="button"
            onClick={() => window.location.reload()}
          >
            <Activity size={16} />
            Refresh
          </button>
        </div>
      </div>

      {/* System Status */}
      <div className="system-status-banner">
        <div className="system-status-left">
          <div className="system-status-icon">
            <CheckCircle2 size={21} />
          </div>

          <div>
            <h3>Infrastructure Overview</h3>
            <p>
              Dashboard preview data · Not connected to live metrics yet
            </p>
          </div>
        </div>

        <div className="system-status-right">
          <span className="status-pill">
            <span></span>
            Demo data
          </span>
        </div>
      </div>

      {/* Statistics */}
      <div className="dashboard-stats-grid">
        <StatCard
          title="Total Inference Requests"
          value="24,892"
          change="12.8%"
          icon={Activity}
          positive={true}
          description="Compared to previous period"
        />

        <StatCard
          title="Active Memory Nodes"
          value="12 / 14"
          change="2 nodes offline"
          icon={Server}
          positive={true}
          description="Distributed cluster nodes"
        />

        <StatCard
          title="Memory Utilization"
          value="68.4%"
          change="4.2%"
          icon={Database}
          positive={true}
          description="Distributed memory capacity"
        />

        <StatCard
          title="Average Inference Latency"
          value="42 ms"
          change="8.5%"
          icon={Zap}
          positive={true}
          description="Average response latency"
        />
      </div>

      {/* Main Charts */}
      <div className="dashboard-charts-grid">

        {/* Inference Chart */}
        <div className="dashboard-panel inference-panel">
          <div className="panel-header">
            <div>
              <h3>Inference Performance</h3>
              <p>Inference request activity over time</p>
            </div>

            <button className="icon-button" type="button">
              <MoreHorizontal size={20} />
            </button>
          </div>

          <div className="chart-legend">
            <span>
              <i className="legend-blue"></i>
              Requests
            </span>
            <span>
              <i className="legend-cyan"></i>
              Latency trend
            </span>
          </div>

          <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={inferenceData}>
                <defs>
                  <linearGradient
                    id="dashboardRequestGradient"
                    x1="0"
                    y1="0"
                    x2="0"
                    y2="1"
                  >
                    <stop offset="0%" stopColor="#438BFA" stopOpacity={0.3} />
                    <stop offset="100%" stopColor="#438BFA" stopOpacity={0} />
                  </linearGradient>
                </defs>

                <CartesianGrid
                  stroke="#26364A"
                  strokeDasharray="4 4"
                  vertical={false}
                />

                <XAxis
                  dataKey="time"
                  stroke="#8190A5"
                  tickLine={false}
                  axisLine={false}
                  fontSize={11}
                />

                <YAxis
                  stroke="#8190A5"
                  tickLine={false}
                  axisLine={false}
                  fontSize={11}
                />

                <Tooltip
                  contentStyle={{
                    background: "#172438",
                    border: "1px solid #30435C",
                    borderRadius: "8px",
                    color: "#FFFFFF",
                  }}
                />

                <Area
                  type="monotone"
                  dataKey="requests"
                  stroke="#438BFA"
                  strokeWidth={2.5}
                  fill="url(#dashboardRequestGradient)"
                  name="Requests"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Memory Chart */}
        <div className="dashboard-panel memory-panel">
          <div className="panel-header">
            <div>
              <h3>Memory Distribution</h3>
              <p>Memory utilization by node</p>
            </div>

            <Database size={19} className="panel-header-icon" />
          </div>

          <div className="memory-chart">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={memoryData} layout="vertical">
                <CartesianGrid
                  stroke="#26364A"
                  strokeDasharray="4 4"
                  horizontal={false}
                />

                <XAxis
                  type="number"
                  domain={[0, 100]}
                  stroke="#8190A5"
                  fontSize={10}
                />

                <YAxis
                  type="category"
                  dataKey="name"
                  stroke="#8190A5"
                  fontSize={10}
                  width={70}
                  tickLine={false}
                />

                <Tooltip
                  contentStyle={{
                    background: "#172438",
                    border: "1px solid #30435C",
                    borderRadius: "8px",
                    color: "#FFFFFF",
                  }}
                />

                <Bar
                  dataKey="memory"
                  fill="#438BFA"
                  radius={[0, 5, 5, 0]}
                  barSize={12}
                  name="Memory Usage"
                />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="memory-summary">
            <div>
              <span className="summary-dot blue"></span>
              <span>Average usage</span>
            </div>
            <strong>65.2%</strong>
          </div>
        </div>
      </div>

      {/* Quick Navigation */}
      <div className="dashboard-section-heading">
        <div>
          <h2>Workspace Overview</h2>
          <p>Open and manage different parts of your infrastructure.</p>
        </div>
        <Layers size={20} />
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

      {/* Infrastructure + Quick Metrics */}
      <div className="dashboard-bottom-grid">

        {/* Node Table */}
        <div className="dashboard-panel nodes-panel">
          <div className="panel-header">
            <div>
              <h3>Cluster Nodes</h3>
              <p>Current distributed infrastructure status</p>
            </div>

            <button
              className="view-all-button"
              type="button"
              onClick={() => handleNavigate("cluster")}
            >
              View all <ChevronRight size={14} />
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
                          <CheckCircle2 size={12} />
                        ) : (
                          <AlertCircle size={12} />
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
        </div>

        {/* Quick Information */}
        <div className="dashboard-panel quick-panel">
          <div className="panel-header">
            <div>
              <h3>System Resources</h3>
              <p>Infrastructure overview</p>
            </div>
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
                <div className="resource-fill cpu-fill" style={{ width: "56%" }}></div>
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
                <div className="resource-fill memory-fill" style={{ width: "68%" }}></div>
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
                <div className="resource-fill network-fill" style={{ width: "42%" }}></div>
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
                <strong className="engine-active">Active</strong>
              </div>

              <div className="resource-subtitle">
                <span className="live-dot"></span>
                Engine operational (demo)
              </div>
            </div>
          </div>

          <button
            type="button"
            className="resource-monitoring-link"
            onClick={() => handleNavigate("monitoring")}
          >
            Open Monitoring & Metrics
            <ChevronRight size={15} />
          </button>
        </div>
      </div>

      {/* Footer */}
      <div className="dashboard-footer">
        <span>
          <Clock3 size={13} />
          Distributed Memory Grid
        </span>

        <span>Dashboard preview · Static sample data</span>
      </div>
    </div>
  );
}

export default Dashboard;
