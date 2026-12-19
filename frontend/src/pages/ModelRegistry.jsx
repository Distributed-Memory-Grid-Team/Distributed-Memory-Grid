
import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  BrainCircuit,
  Search,
  Plus,
  Filter,
  RefreshCw,
  MoreHorizontal,
  CheckCircle2,
  AlertCircle,
  XCircle,
  Database,
  Zap,
  Layers,
  Clock3,
  X,
  Box,
  Download,
} from "lucide-react";

import "./ModelRegistry.css";

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

const MODELS_API = `${API_BASE_URL}/api/v1/models`;

const EMPTY_MODEL = {
  name: "",
  model_path: "",
};

function normalizeStatus(model) {
  const status = String(
    model.status ||
    model.state ||
    model.runtime_status ||
    ""
  ).toLowerCase();

  if (
    model.is_loaded === true ||
    model.loaded === true ||
    ["deployed", "loaded", "running", "active"].includes(status)
  ) {
    return "Deployed";
  }

  if (["failed", "error"].includes(status)) {
    return "Failed";
  }

  if (["loading", "pending"].includes(status)) {
    return "Loading";
  }

  return "Available";
}

function normalizeModel(model, index) {
  const source =
    typeof model === "string"
      ? { name: model }
      : model || {};

  return {
    ...source,
    id: String(
      source.id ||
      source.model_id ||
      source.name ||
      source.model_name ||
      `MODEL-${index + 1}`
    ),

    name:
      source.name ||
      source.model_name ||
      source.id ||
      `Model ${index + 1}`,

    provider: source.provider || source.organization || "—",
    version: source.version || "—",
    category: source.category || source.task || source.type || "—",
    parameters:
      source.parameters ||
      source.parameter_size ||
      source.params ||
      "—",
    size: source.size || source.model_size || "—",
    quantization:
      source.quantization ||
      source.quantization_type ||
      "—",

    status: normalizeStatus(source),

    runtime: source.runtime || source.engine || "—",
    context:
      source.context ||
      source.context_length ||
      source.max_context_length ||
      "—",

    requests: Number(
      source.requests ??
      source.request_count ??
      0
    ),

    latency:
      source.latency ??
      source.average_latency ??
      null,

    description:
      source.description ||
      "No description provided by the backend.",

    updated:
      source.updated ||
      source.updated_at ||
      source.created_at ||
      "—",

    model_path:
      source.model_path ||
      source.path ||
      "",
  };
}

function ModelStatus({ status }) {
  const statusConfig = {
    Deployed: {
      icon: CheckCircle2,
      label: "Loaded",
    },
    Available: {
      icon: Clock3,
      label: "Available",
    },
    Loading: {
      icon: RefreshCw,
      label: "Loading",
    },
    Failed: {
      icon: XCircle,
      label: "Failed",
    },
  };

  const config = statusConfig[status] || {
    icon: AlertCircle,
    label: status || "Unknown",
  };

  const Icon = config.icon;

  return (
    <span className={`model-status ${status.toLowerCase()}`}>
      <Icon size={13} />
      {config.label}
    </span>
  );
}

function formatNumber(value) {
  return Number(value || 0).toLocaleString("en-IN");
}

function ModelRegistry() {
  const [models, setModels] = useState([]);
  const [search, setSearch] = useState("");
  const [activeFilter, setActiveFilter] = useState("All");

  const [selectedModel, setSelectedModel] = useState(null);
  const [showRegister, setShowRegister] = useState(false);

  const [newModel, setNewModel] = useState(EMPTY_MODEL);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [loadingModel, setLoadingModel] = useState(null);

  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [lastRefresh, setLastRefresh] = useState("Not checked yet");

  // --------------------------------------------------
  // FETCH MODELS FROM BACKEND
  // GET /api/v1/models
  // --------------------------------------------------

  const fetchModels = useCallback(async (showRefresh = false) => {
    if (showRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setError("");
    setNotice("");

    try {
      const response = await fetch(MODELS_API, {
        method: "GET",
        headers: {
          Accept: "application/json",
        },
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(
          data.detail ||
          data.message ||
          `Unable to fetch models (${response.status})`
        );
      }

      if (data.success === false) {
        throw new Error(data.message || "Model registry request failed.");
      }

      const backendModels = Array.isArray(data.models)
        ? data.models
        : Array.isArray(data.data)
          ? data.data
          : [];

      const normalizedModels = backendModels.map(normalizeModel);

      setModels(normalizedModels);

      if (backendModels.length === 0) {
        setNotice(
          data.message ||
          "The backend model registry is currently empty."
        );
      }
    } catch (err) {
      console.error("Model registry fetch error:", err);

      setError(
        err.message ||
        "Unable to connect to the model registry. Check whether the backend is running."
      );

      setModels([]);
    } finally {
      setLoading(false);
      setRefreshing(false);
      setLastRefresh(new Date().toLocaleTimeString("en-IN"));
    }
  }, []);

  useEffect(() => {
    fetchModels();
  }, [fetchModels]);

  // --------------------------------------------------
  // LOAD MODEL
  // POST /api/v1/models/load
  // --------------------------------------------------

  const handleLoadModel = async (event) => {
    event.preventDefault();

    const modelName = newModel.name.trim();

    if (!modelName) {
      setError("Please enter a model name.");
      return;
    }

    setLoadingModel(modelName);
    setError("");
    setNotice("");

    try {
      const payload = {
        model_name: modelName,
      };

      if (newModel.model_path.trim()) {
        payload.model_path = newModel.model_path.trim();
      }

      const response = await fetch(`${MODELS_API}/load`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify(payload),
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(
          data.detail ||
          data.message ||
          `Model loading failed (${response.status})`
        );
      }

      if (data.success === false) {
        throw new Error(data.message || "Model loading request failed.");
      }

      setShowRegister(false);
      setNewModel(EMPTY_MODEL);

      setNotice(
        data.message ||
        `Model loading request submitted for ${modelName}.`
      );

      await fetchModels(true);
    } catch (err) {
      console.error("Model loading error:", err);

      setError(
        err.message ||
        "Unable to submit the model loading request."
      );
    } finally {
      setLoadingModel(null);
    }
  };

  // --------------------------------------------------
  // LOAD MODEL FROM DETAILS MODAL
  // --------------------------------------------------

  const handleLoadSelectedModel = async (model) => {
    if (!model?.name) return;

    setLoadingModel(model.name);
    setError("");
    setNotice("");

    try {
      const payload = {
        model_name: model.name,
      };

      if (model.model_path) {
        payload.model_path = model.model_path;
      }

      const response = await fetch(`${MODELS_API}/load`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify(payload),
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(
          data.detail ||
          data.message ||
          `Model loading failed (${response.status})`
        );
      }

      if (data.success === false) {
        throw new Error(data.message || "Model loading request failed.");
      }

      setSelectedModel(null);

      setNotice(
        data.message ||
        `Model loading request submitted for ${model.name}.`
      );

      await fetchModels(true);
    } catch (err) {
      console.error("Model loading error:", err);

      setError(
        err.message ||
        "Unable to load the selected model."
      );
    } finally {
      setLoadingModel(null);
    }
  };

  // --------------------------------------------------
  // STATISTICS
  // --------------------------------------------------

  const deployedCount = models.filter(
    (model) => model.status === "Deployed"
  ).length;

  const availableCount = models.filter(
    (model) => model.status === "Available"
  ).length;

  const failedCount = models.filter(
    (model) => model.status === "Failed"
  ).length;

  const totalRequests = models.reduce(
    (sum, model) => sum + Number(model.requests || 0),
    0
  );

  const categoryCount = (category) =>
    models.filter(
      (model) => model.category.toLowerCase() === category.toLowerCase()
    ).length;

  // --------------------------------------------------
  // SEARCH AND FILTER
  // --------------------------------------------------

  const filteredModels = useMemo(() => {
    return models.filter((model) => {
      const searchValue = search.toLowerCase();

      const matchesSearch = [
        model.name,
        model.provider,
        model.id,
        model.category,
        model.runtime,
      ].some((value) =>
        String(value || "").toLowerCase().includes(searchValue)
      );

      const matchesFilter =
        activeFilter === "All" ||
        model.status === activeFilter;

      return matchesSearch && matchesFilter;
    });
  }, [models, search, activeFilter]);

  // --------------------------------------------------
  // RENDER
  // --------------------------------------------------

  return (
    <div className="model-registry-page">

      {/* HEADER */}
      <div className="registry-header">
        <div>
          <div className="registry-breadcrumb">
            Infrastructure <span>/</span> Model Registry
          </div>

          <h1>Model Registry</h1>

          <p>
            Discover and manage language models across your
            distributed inference infrastructure.
          </p>
        </div>

        <div className="registry-header-actions">
          <span className="registry-preview-label">
            Live Backend
          </span>

          <button
            type="button"
            className="registry-refresh-button"
            onClick={() => fetchModels(true)}
            disabled={refreshing}
          >
            <RefreshCw
              size={15}
              className={refreshing ? "registry-spinning" : ""}
            />
            {refreshing ? "Refreshing..." : "Refresh"}
          </button>

          <button
            type="button"
            className="registry-add-button"
            onClick={() => {
              setError("");
              setNotice("");
              setNewModel(EMPTY_MODEL);
              setShowRegister(true);
            }}
          >
            <Plus size={17} />
            Load Model
          </button>
        </div>
      </div>

      {/* ERROR */}
      {error && (
        <div className="registry-notice registry-error-notice">
          <AlertCircle size={19} />
          <div>
            <strong>Backend request failed</strong>
            <p>{error}</p>
          </div>
          <button
            type="button"
            onClick={() => setError("")}
            aria-label="Dismiss error"
          >
            <X size={16} />
          </button>
        </div>
      )}

      {/* SUCCESS / INFO */}
      {notice && (
        <div className="registry-notice registry-success-notice">
          <CheckCircle2 size={19} />
          <div>
            <strong>Model Registry</strong>
            <p>{notice}</p>
          </div>
          <button
            type="button"
            onClick={() => setNotice("")}
            aria-label="Dismiss message"
          >
            <X size={16} />
          </button>
        </div>
      )}

      {/* BACKEND NOTICE */}
      <div className="registry-notice">
        <BrainCircuit size={19} />

        <div>
          <strong>Connected to the model registry</strong>
          <p>
            Model information is retrieved from your FastAPI backend.
            Loading requests are submitted to the model loader.
          </p>
        </div>
      </div>

      {/* STATS */}
      <div className="registry-stats-grid">

        <div className="registry-stat-card">
          <div className="registry-stat-icon blue">
            <Layers size={21} />
          </div>
          <div>
            <span>Total Models</span>
            <h2>{loading ? "..." : models.length}</h2>
            <small>Backend registry records</small>
          </div>
        </div>

        <div className="registry-stat-card">
          <div className="registry-stat-icon green">
            <CheckCircle2 size={21} />
          </div>
          <div>
            <span>Loaded Models</span>
            <h2>{loading ? "..." : deployedCount}</h2>
            <small>Reported loaded or running</small>
          </div>
        </div>

        <div className="registry-stat-card">
          <div className="registry-stat-icon cyan">
            <Database size={21} />
          </div>
          <div>
            <span>Available Models</span>
            <h2>{loading ? "..." : availableCount}</h2>
            <small>Available in registry</small>
          </div>
        </div>

        <div className="registry-stat-card">
          <div className="registry-stat-icon purple">
            <Zap size={21} />
          </div>
          <div>
            <span>Total Requests</span>
            <h2>
              {loading ? "..." : formatNumber(totalRequests)}
            </h2>
            <small>Reported by backend</small>
          </div>
        </div>
      </div>

      {/* CATEGORY SUMMARY */}
      <div className="registry-category-grid">

        <div className="registry-category-card">
          <div className="registry-category-icon">
            <BrainCircuit size={19} />
          </div>
          <div>
            <span>Text Generation</span>
            <strong>
              {categoryCount("Text Generation")}
            </strong>
          </div>
        </div>

        <div className="registry-category-card">
          <div className="registry-category-icon cyan">
            <Database size={19} />
          </div>
          <div>
            <span>Embedding Models</span>
            <strong>{categoryCount("Embedding")}</strong>
          </div>
        </div>

        <div className="registry-category-card">
          <div className="registry-category-icon purple">
            <Layers size={19} />
          </div>
          <div>
            <span>Multimodal Models</span>
            <strong>{categoryCount("Multimodal")}</strong>
          </div>
        </div>

        <div className="registry-category-card">
          <div className="registry-category-icon orange">
            <AlertCircle size={19} />
          </div>
          <div>
            <span>Failed Models</span>
            <strong>{failedCount}</strong>
          </div>
        </div>
      </div>

      {/* MODEL LIST */}
      <div className="registry-main-panel">

        <div className="registry-panel-header">
          <div>
            <h3>Registered Models</h3>
            <p>
              Browse model configurations and backend deployment information.
            </p>
          </div>

          <div className="registry-last-refresh">
            <Clock3 size={14} />
            Last backend refresh: {lastRefresh}
          </div>
        </div>

        {/* TOOLBAR */}
        <div className="registry-toolbar">

          <div className="registry-search">
            <Search size={17} />
            <input
              type="text"
              placeholder="Search models, providers or model IDs..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </div>

          <div className="registry-filters">
            <Filter size={15} />

            {["All", "Deployed", "Available", "Loading", "Failed"].map(
              (filter) => (
                <button
                  type="button"
                  key={filter}
                  className={activeFilter === filter ? "active" : ""}
                  onClick={() => setActiveFilter(filter)}
                >
                  {filter === "Deployed" ? "Loaded" : filter}
                </button>
              )
            )}
          </div>
        </div>

        {/* TABLE */}
        <div className="registry-table-wrapper">
          <table className="registry-table">
            <thead>
              <tr>
                <th>MODEL</th>
                <th>PROVIDER</th>
                <th>PARAMETERS</th>
                <th>MODEL SIZE</th>
                <th>RUNTIME</th>
                <th>STATUS</th>
                <th>LATENCY</th>
                <th>ACTION</th>
              </tr>
            </thead>

            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="8" className="registry-empty">
                    <RefreshCw size={20} className="registry-spinning" />
                    <p>Loading models from backend...</p>
                  </td>
                </tr>
              ) : filteredModels.length === 0 ? (
                <tr>
                  <td colSpan="8" className="registry-empty">
                    <Database size={28} />
                    <p>
                      {models.length === 0
                        ? "No models are currently registered in the backend."
                        : "No models match your search or filter."}
                    </p>
                  </td>
                </tr>
              ) : (
                filteredModels.map((model) => (
                  <tr key={model.id}>
                    <td>
                      <div className="registry-model-details">
                        <div className="registry-model-avatar">
                          <BrainCircuit size={18} />
                        </div>
                        <div>
                          <strong>{model.name}</strong>
                          <span>{model.id}</span>
                        </div>
                      </div>
                    </td>

                    <td>{model.provider}</td>
                    <td>{model.parameters}</td>
                    <td>{model.size}</td>

                    <td>
                      <span className="registry-runtime">
                        {model.runtime}
                      </span>
                    </td>

                    <td>
                      <ModelStatus status={model.status} />
                    </td>

                    <td>
                      {model.latency != null && model.latency !== ""
                        ? `${model.latency} ms`
                        : "--"}
                    </td>

                    <td>
                      <button
                        type="button"
                        className="registry-action-button"
                        title="View model details"
                        onClick={() => setSelectedModel(model)}
                      >
                        <MoreHorizontal size={19} />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div className="registry-table-footer">
          <span>
            Showing {filteredModels.length} of {models.length} models
          </span>
          <span>
            <Database size={14} />
            Live Backend Registry
          </span>
        </div>
      </div>

      {/* MODEL DETAILS MODAL */}
      {selectedModel && (
        <div
          className="registry-modal-overlay"
          onClick={() => setSelectedModel(null)}
        >
          <div
            className="registry-modal"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="registry-modal-header">
              <div>
                <span>MODEL INFORMATION</span>
                <h2>{selectedModel.name}</h2>
              </div>

              <button
                type="button"
                onClick={() => setSelectedModel(null)}
                aria-label="Close model details"
              >
                <X size={19} />
              </button>
            </div>

            <div className="registry-modal-body">

              <div className="registry-modal-status">
                <ModelStatus status={selectedModel.status} />
                <span>{selectedModel.id}</span>
              </div>

              <p className="registry-model-description">
                {selectedModel.description}
              </p>

              <div className="registry-detail-grid">
                <div>
                  <span>Provider</span>
                  <strong>{selectedModel.provider}</strong>
                </div>

                <div>
                  <span>Version</span>
                  <strong>{selectedModel.version}</strong>
                </div>

                <div>
                  <span>Parameters</span>
                  <strong>{selectedModel.parameters}</strong>
                </div>

                <div>
                  <span>Model Size</span>
                  <strong>{selectedModel.size}</strong>
                </div>

                <div>
                  <span>Category</span>
                  <strong>{selectedModel.category}</strong>
                </div>

                <div>
                  <span>Runtime</span>
                  <strong>{selectedModel.runtime}</strong>
                </div>

                <div>
                  <span>Quantization</span>
                  <strong>{selectedModel.quantization}</strong>
                </div>

                <div>
                  <span>Context Window</span>
                  <strong>{selectedModel.context}</strong>
                </div>

                <div>
                  <span>Inference Requests</span>
                  <strong>
                    {formatNumber(selectedModel.requests)}
                  </strong>
                </div>

                <div>
                  <span>Average Latency</span>
                  <strong>
                    {selectedModel.latency != null
                      ? `${selectedModel.latency} ms`
                      : "--"}
                  </strong>
                </div>

                <div>
                  <span>Last Updated</span>
                  <strong>{selectedModel.updated}</strong>
                </div>

                <div>
                  <span>Model Path</span>
                  <strong className="registry-path-value">
                    {selectedModel.model_path || "Not provided"}
                  </strong>
                </div>
              </div>
            </div>

            <div className="registry-modal-footer">
              {selectedModel.status !== "Deployed" && (
                <button
                  type="button"
                  className="registry-deploy-button"
                  disabled={loadingModel === selectedModel.name}
                  onClick={() => handleLoadSelectedModel(selectedModel)}
                >
                  <Download size={15} />
                  {loadingModel === selectedModel.name
                    ? "Loading..."
                    : "Load Model"}
                </button>
              )}

              <button
                type="button"
                className="registry-close-button"
                onClick={() => setSelectedModel(null)}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* LOAD MODEL MODAL */}
      {showRegister && (
        <div
          className="registry-modal-overlay"
          onClick={() => setShowRegister(false)}
        >
          <div
            className="registry-modal register-modal"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="registry-modal-header">
              <div>
                <span>MODEL MANAGEMENT</span>
                <h2>Load Model</h2>
              </div>

              <button
                type="button"
                onClick={() => setShowRegister(false)}
                aria-label="Close load model modal"
              >
                <X size={19} />
              </button>
            </div>

            <form onSubmit={handleLoadModel}>
              <div className="registry-form-body">

                <label>
                  Model Name *
                  <input
                    type="text"
                    placeholder="e.g. meta-llama/Llama-3.1-8B"
                    value={newModel.name}
                    onChange={(event) =>
                      setNewModel((previous) => ({
                        ...previous,
                        name: event.target.value,
                      }))
                    }
                    required
                  />
                </label>

                <label>
                  Model Path (Optional)
                  <input
                    type="text"
                    placeholder="Local model path or model identifier"
                    value={newModel.model_path}
                    onChange={(event) =>
                      setNewModel((previous) => ({
                        ...previous,
                        model_path: event.target.value,
                      }))
                    }
                  />
                </label>

                <div className="registry-form-note">
                  <AlertCircle size={15} />
                  This submits a real request to your backend model loader.
                  The backend determines whether the model can be loaded.
                </div>
              </div>

              <div className="registry-modal-footer">
                <button
                  type="button"
                  className="registry-close-button"
                  onClick={() => setShowRegister(false)}
                  disabled={Boolean(loadingModel)}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="registry-deploy-button"
                  disabled={Boolean(loadingModel)}
                >
                  <Download size={15} />
                  {loadingModel ? "Submitting..." : "Load Model"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* FOOTER */}
      <div className="registry-footer">
        <span>
          <Box size={14} />
          Distributed Memory Grid
        </span>

        <span>Model Registry · Connected to FastAPI</span>
      </div>
    </div>
  );
}

export default ModelRegistry;
