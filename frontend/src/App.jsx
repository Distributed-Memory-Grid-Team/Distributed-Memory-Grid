
import React, { useState } from "react";

import {
  LayoutDashboard,
  Network,
  Database,
  Menu,
  X,
  Cpu,
  ChevronRight,
  BrainCircuit,
  HardDrive,
  Activity,
} from "lucide-react";

import Dashboard from "./pages/Dashboard";
import Cluster from "./pages/Cluster";
import ModelRegistry from "./pages/ModelRegistry";
import InferencePlayground from "./pages/InferencePlayground";
import MemoryCache from "./pages/MemoryCache";
import MonitoringMetrics from "./pages/MonitoringMetrics";

import "./App.css";

function App() {
  const [activePage, setActivePage] = useState("dashboard");
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const navigation = [
    {
      id: "dashboard",
      label: "Dashboard",
      icon: LayoutDashboard,
    },
    {
      id: "cluster",
      label: "Cluster Nodes",
      icon: Network,
    },
    {
      id: "models",
      label: "Model Registry",
      icon: Database,
    },
    {
      id: "inference",
      label: "Inference Playground",
      icon: BrainCircuit,
    },
    {
      id: "memory",
      label: "Memory Cache",
      icon: HardDrive,
    },
    {
      id: "monitoring",
      label: "Monitoring & Metrics",
      icon: Activity,
    },
  ];

  const pageTitles = {
    dashboard: "Dashboard",
    cluster: "Cluster Nodes",
    models: "Model Registry",
    inference: "Inference Playground",
    memory: "Memory Cache",
    monitoring: "Monitoring & Metrics",
  };

  const handleNavigation = (pageId) => {
    if (pageTitles[pageId]) {
      setActivePage(pageId);
    }
  };

  const renderPage = () => {
    switch (activePage) {
      case "dashboard":
        return <Dashboard onNavigate={handleNavigation} />;

      case "cluster":
        return <Cluster />;

      case "models":
        return <ModelRegistry />;

      case "inference":
        return <InferencePlayground />;

      case "memory":
        return <MemoryCache />;

      case "monitoring":
        return <MonitoringMetrics />;

      default:
        return <Dashboard onNavigate={handleNavigation} />;
    }
  };

  return (
    <div className="app-layout">

      {/* Sidebar */}
      <aside
        className={`sidebar ${
          sidebarOpen ? "" : "sidebar-collapsed"
        }`}
      >
        {/* Brand */}
        <div className="sidebar-brand">
          <div className="brand-icon">
            <Cpu size={23} />
          </div>

          {sidebarOpen && (
            <div className="brand-text">
              <h2>MemoryGrid</h2>
              <span>LLM Infrastructure</span>
            </div>
          )}
        </div>

        {/* Navigation */}
        <div className="sidebar-section">
          {sidebarOpen && (
            <p className="sidebar-heading">WORKSPACE</p>
          )}

          <nav className="sidebar-navigation">
            {navigation.map((item) => {
              const Icon = item.icon;
              const isActive = activePage === item.id;

              return (
                <button
                  key={item.id}
                  type="button"
                  className={`nav-item ${
                    isActive ? "active" : ""
                  }`}
                  onClick={() => handleNavigation(item.id)}
                  title={!sidebarOpen ? item.label : undefined}
                  aria-current={isActive ? "page" : undefined}
                >
                  <Icon size={20} />

                  {sidebarOpen && (
                    <>
                      <span>{item.label}</span>

                      {isActive && (
                        <ChevronRight
                          size={16}
                          className="nav-chevron"
                        />
                      )}
                    </>
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Sidebar Bottom */}
        <div className="sidebar-bottom">
          <div className="sidebar-status">
            <span className="status-indicator"></span>

            {sidebarOpen && (
              <span>System Interface</span>
            )}
          </div>

          {sidebarOpen && (
            <p className="sidebar-version">
              Distributed Memory Grid
              <br />
              Version 1.0.0
            </p>
          )}
        </div>
      </aside>

      {/* Main Content */}
      <main className="main-area">

        {/* Topbar */}
        <header className="topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="menu-button"
              onClick={() => setSidebarOpen((previous) => !previous)}
              aria-label="Toggle sidebar"
              aria-expanded={sidebarOpen}
            >
              {sidebarOpen ? (
                <X size={20} />
              ) : (
                <Menu size={20} />
              )}
            </button>

            <div className="breadcrumb">
              <span>MemoryGrid</span>
              <ChevronRight size={15} />
              <strong>
                {pageTitles[activePage] || "Dashboard"}
              </strong>
            </div>
          </div>

          <div className="topbar-right">
            <div className="system-status">
              <span className="status-indicator"></span>
              <span>System Online</span>
            </div>
          </div>
        </header>

        {/* Dynamic Page Content */}
        <section className="page-content" key={activePage}>
          {renderPage()}
        </section>

      </main>
    </div>
  );
}

export default App;
