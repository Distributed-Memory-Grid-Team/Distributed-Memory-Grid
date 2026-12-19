
import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  BrainCircuit,
  Send,
  Trash2,
  Settings2,
  Zap,
  Clock3,
  Database,
  Cpu,
  Copy,
  Check,
  Terminal,
  Sparkles,
  RotateCcw,
  RefreshCw,
  AlertCircle,
  Wifi,
  WifiOff,
} from "lucide-react";
import "./InferencePlayground.css";

// --------------------------------------------------
// API CONFIGURATION
// --------------------------------------------------

const API_BASE = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1"
).replace(/\/+$/, "");

const API_ENDPOINTS = {
  models: `${API_BASE}/models`,
  chat: `${API_BASE}/chat`,
};

// --------------------------------------------------
// API HELPERS
// --------------------------------------------------

async function apiRequest(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      ...options.headers,
    },
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(
      data.detail ||
        data.message ||
        `Request failed with status ${response.status}`
    );
  }

  return data;
}

function normalizeModels(data) {
  const rawModels = Array.isArray(data?.models) ? data.models : [];

  return rawModels.map((item, index) => {
    if (typeof item === "string") {
      return {
        id: item,
        name: item,
        description: "Registered backend model",
      };
    }

    const name =
      item?.model_name ||
      item?.name ||
      item?.model ||
      item?.id ||
      `Model ${index + 1}`;

    return {
      id: String(item?.id || item?.model_name || item?.name || item?.model || name),
      name: String(name),
      description:
        item?.description ||
        item?.architecture ||
        item?.type ||
        "Registered backend model",
    };
  });
}

function getErrorMessage(error) {
  return error instanceof Error
    ? error.message
    : "An unexpected error occurred.";
}

// --------------------------------------------------
// COMPONENT
// --------------------------------------------------

export default function InferencePlayground() {
  const [models, setModels] = useState([]);
  const [selectedModel, setSelectedModel] = useState("tinyllama");

  const [prompt, setPrompt] = useState("");
  const [temperature, setTemperature] = useState(0.7);
  const [maxTokens, setMaxTokens] = useState(512);
  const [topP, setTopP] = useState(0.9);

  const [response, setResponse] = useState("");
  const [requestId, setRequestId] = useState("");

  const [loading, setLoading] = useState(false);
  const [modelsLoading, setModelsLoading] = useState(true);
  const [copied, setCopied] = useState(false);
  const [hasGenerated, setHasGenerated] = useState(false);

  const [connectionStatus, setConnectionStatus] = useState("checking");
  const [error, setError] = useState("");

  const [metrics, setMetrics] = useState({
    latency: null,
    characters: null,
    speed: null,
  });

  const selectedModelInfo = useMemo(
    () => models.find((model) => model.id === selectedModel),
    [models, selectedModel]
  );

  // --------------------------------------------------
  // LOAD REAL MODELS
  // --------------------------------------------------

  const loadModels = useCallback(async () => {
    setModelsLoading(true);
    setError("");

    try {
      const data = await apiRequest(API_ENDPOINTS.models);

      if (data.success === false) {
        throw new Error(data.message || "Unable to load models.");
      }

      const registeredModels = normalizeModels(data);

      setModels(registeredModels);
      setConnectionStatus("connected");

      if (registeredModels.length > 0) {
        setSelectedModel((current) => {
          const stillExists = registeredModels.some(
            (model) => model.id === current
          );

          return stillExists ? current : registeredModels[0].id;
        });
      }
    } catch (err) {
      setConnectionStatus("disconnected");
      setModels([]);
      setError(getErrorMessage(err));
    } finally {
      setModelsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadModels();
  }, [loadModels]);

  // --------------------------------------------------
  // GENERATE REAL INFERENCE
  // --------------------------------------------------

  const handleGenerate = async () => {
    if (!prompt.trim()) {
      setError("Please enter a prompt before generating a response.");
      return;
    }

    if (prompt.length > 10000) {
      setError("Prompt cannot exceed 10,000 characters.");
      return;
    }

    setLoading(true);
    setError("");
    setResponse("");
    setRequestId("");
    setHasGenerated(false);

    const startTime = performance.now();

    try {
      const data = await apiRequest(API_ENDPOINTS.chat, {
        method: "POST",
        body: JSON.stringify({
          prompt: prompt.trim(),
          model: selectedModel,
          max_tokens: Number(maxTokens),
          temperature: Number(temperature),
        }),
      });

      const endTime = performance.now();
      const elapsed = Math.round(endTime - startTime);

      if (data.success === false) {
        throw new Error(data.message || "Inference generation failed.");
      }

      const generatedText = data.response;

      if (
        generatedText === undefined ||
        generatedText === null ||
        typeof generatedText !== "string"
      ) {
        throw new Error(
          "The backend did not return a valid response string."
        );
      }

      setResponse(generatedText);
      setRequestId(data.request_id || "");
      setHasGenerated(true);
      setConnectionStatus("connected");

      // These are client-measured values, not backend token statistics.
      setMetrics({
        latency: elapsed,
        characters: generatedText.length,
        speed: null,
      });
    } catch (err) {
      setError(getErrorMessage(err));
      setConnectionStatus("disconnected");
    } finally {
      setLoading(false);
    }
  };

  // --------------------------------------------------
  // CLEAR PROMPT AND RESPONSE
  // --------------------------------------------------

  const handleClear = () => {
    setPrompt("");
    setResponse("");
    setRequestId("");
    setError("");
    setHasGenerated(false);

    setMetrics({
      latency: null,
      characters: null,
      speed: null,
    });
  };

  // --------------------------------------------------
  // RESET SETTINGS
  // --------------------------------------------------

  const resetSettings = () => {
    setTemperature(0.7);
    setMaxTokens(512);
    setTopP(0.9);
  };

  // --------------------------------------------------
  // COPY RESPONSE
  // --------------------------------------------------

  const handleCopy = async () => {
    if (!response) return;

    try {
      await navigator.clipboard.writeText(response);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      setError("Unable to copy the response.");
    }
  };

  // --------------------------------------------------
  // KEYBOARD SHORTCUT
  // --------------------------------------------------

  const handlePromptKeyDown = (event) => {
    if (
      event.key === "Enter" &&
      (event.ctrlKey || event.metaKey) &&
      !loading
    ) {
      handleGenerate();
    }
  };

  // --------------------------------------------------
  // RENDER
  // --------------------------------------------------

  return (
    <div className="playground-page">
      {/* HEADER */}

      <div className="playground-header">
        <div>
          <div className="playground-breadcrumb">
            Dashboard / Inference Playground
          </div>

          <h1>Inference Playground</h1>

          <p>
            Test real-time model inference through your distributed memory
            grid.
          </p>
        </div>

        <div className="playground-header-status">
          {connectionStatus === "connected" ? (
            <>
              <span className="playground-live-dot" />
              Backend Connected
            </>
          ) : connectionStatus === "checking" ? (
            <>
              <RefreshCw size={15} className="animate-spin" />
              Connecting...
            </>
          ) : (
            <>
              <WifiOff size={15} />
              Backend Disconnected
            </>
          )}

          <button
            type="button"
            className="reset-settings-button"
            onClick={loadModels}
            disabled={modelsLoading}
            title="Refresh registered models"
          >
            <RefreshCw size={15} />
          </button>
        </div>
      </div>

      {/* BANNER */}

      <div className="playground-banner">
        <div className="playground-banner-icon">
          <BrainCircuit size={24} />
        </div>

        <div className="playground-banner-text">
          <strong>Live inference environment</strong>
          <p>
            Requests are processed by your FastAPI inference engine.
            Responses are not simulated.
          </p>
        </div>

        <span className="playground-demo-badge">
          {connectionStatus === "connected" ? "LIVE API" : "API STATUS"}
        </span>
      </div>

      {/* ERROR */}

      {error && (
        <div className="playground-error">
          <AlertCircle size={18} />
          <span>{error}</span>
          <button
            type="button"
            onClick={() => setError("")}
            aria-label="Dismiss error"
          >
            ×
          </button>
        </div>
      )}

      {/* MAIN LAYOUT */}

      <div className="playground-layout">
        <main className="playground-main">
          {/* MODEL SELECTION */}

          <section className="playground-panel model-selection-panel">
            <div className="playground-section-heading">
              <div className="playground-heading-icon">
                <BrainCircuit size={19} />
              </div>

              <div>
                <h3>Model Selection</h3>
                <p>Select a model registered in your backend.</p>
              </div>
            </div>

            <div className="model-select-wrapper">
              <select
                value={selectedModel}
                onChange={(event) => setSelectedModel(event.target.value)}
                disabled={modelsLoading || models.length === 0}
              >
                {models.length === 0 && (
                  <option value="tinyllama">
                    Backend default: tinyllama
                  </option>
                )}

                {models.map((model) => (
                  <option key={model.id} value={model.id}>
                    {model.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="selected-model-info">
              <div className="selected-model-icon">
                <Cpu size={23} />
              </div>

              <div>
                <strong>
                  {modelsLoading
                    ? "Loading registered models..."
                    : selectedModelInfo?.name || "tinyllama"}
                </strong>

                <p>
                  {selectedModelInfo?.description ||
                    (models.length === 0
                      ? "Using the chat endpoint's default model value."
                      : "Selected backend model")}
                </p>
              </div>

              <span className="model-available">
                {modelsLoading
                  ? "Loading"
                  : models.length > 0
                    ? "Registered"
                    : "Default"}
              </span>
            </div>

            {models.length === 0 && !modelsLoading && (
              <p className="parameter-hint">
                The model registry returned no models. The chat endpoint
                defaults to tinyllama. Register a model in the backend to
                populate this list.
              </p>
            )}
          </section>

          {/* PROMPT */}

          <section className="playground-panel prompt-panel">
            <div className="playground-panel-header">
              <div>
                <h3>
                  <Terminal size={18} />
                  Input Prompt
                </h3>
                <p>Enter the prompt you want the model to process.</p>
              </div>

              <span className="prompt-counter">
                {prompt.length}/10000
              </span>
            </div>

            <textarea
              className="prompt-textarea"
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
              onKeyDown={handlePromptKeyDown}
              placeholder="Enter your prompt here..."
              maxLength={10000}
              rows={8}
              disabled={loading}
            />

            <div className="prompt-footer">
              <span>Ctrl + Enter to generate</span>

              <button
                type="button"
                className="clear-prompt-button"
                onClick={handleClear}
                disabled={loading}
              >
                <Trash2 size={15} />
                Clear
              </button>
            </div>
          </section>

          {/* PARAMETERS */}

          <section className="playground-panel parameters-panel">
            <div className="playground-panel-header">
              <div>
                <h3>
                  <Settings2 size={18} />
                  Generation Parameters
                </h3>
                <p>Configure the inference request.</p>
              </div>

              <button
                type="button"
                className="reset-settings-button"
                onClick={resetSettings}
                disabled={loading}
              >
                <RotateCcw size={14} />
                Reset
              </button>
            </div>

            <div className="parameter-grid">
              <div className="parameter-control">
                <div className="parameter-label">
                  <label htmlFor="temperature">Temperature</label>
                  <strong>{temperature.toFixed(1)}</strong>
                </div>

                <input
                  id="temperature"
                  type="range"
                  min="0"
                  max="2"
                  step="0.1"
                  value={temperature}
                  onChange={(event) =>
                    setTemperature(Number(event.target.value))
                  }
                  disabled={loading}
                />

                <span className="parameter-hint">
                  Controls response randomness.
                </span>
              </div>

              <div className="parameter-control">
                <div className="parameter-label">
                  <label htmlFor="maxTokens">Maximum Tokens</label>
                  <strong>{maxTokens}</strong>
                </div>

                <input
                  id="maxTokens"
                  type="range"
                  min="1"
                  max="2048"
                  step="1"
                  value={maxTokens}
                  onChange={(event) =>
                    setMaxTokens(Number(event.target.value))
                  }
                  disabled={loading}
                />

                <span className="parameter-hint">
                  Maximum response length.
                </span>
              </div>

              <div className="parameter-control">
                <div className="parameter-label">
                  <label htmlFor="topP">Top P</label>
                  <strong>{topP.toFixed(2)}</strong>
                </div>

                <input
                  id="topP"
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={topP}
                  onChange={(event) =>
                    setTopP(Number(event.target.value))
                  }
                  disabled={loading}
                />

                <span className="parameter-hint">
                  Display setting only. The current chat API does not
                  accept top_p.
                </span>
              </div>
            </div>
          </section>

          {/* GENERATE */}

          <div className="generate-actions">
            <div className="generate-info">
              <Zap size={16} />
              Real backend inference
            </div>

            <button
              type="button"
              className="generate-button"
              onClick={handleGenerate}
              disabled={loading || !prompt.trim()}
            >
              {loading ? (
                <>
                  <RefreshCw size={17} className="animate-spin" />
                  Generating...
                </>
              ) : (
                <>
                  <Send size={17} />
                  Generate Response
                </>
              )}
            </button>
          </div>

          {/* RESPONSE */}

          <section className="playground-panel response-panel">
            <div className="playground-panel-header">
              <div>
                <h3>
                  <Sparkles size={18} />
                  Model Response
                </h3>
                <p>Output returned by the inference backend.</p>
              </div>

              {response && (
                <button
                  type="button"
                  className="copy-response-button"
                  onClick={handleCopy}
                >
                  {copied ? <Check size={15} /> : <Copy size={15} />}
                  {copied ? "Copied" : "Copy"}
                </button>
              )}
            </div>

            <div className="response-content">
              {loading ? (
                <div className="response-loading">
                  <div className="loading-animation">
                    <span />
                    <span />
                    <span />
                  </div>

                  <p>Waiting for the inference engine...</p>
                </div>
              ) : response ? (
                <div className="generated-response">
                  <div className="response-success-label">
                    <Check size={15} />
                    Inference completed successfully
                  </div>

                  <pre>{response}</pre>

                  {requestId && (
                    <div className="response-request-id">
                      Request ID: {requestId}
                    </div>
                  )}
                </div>
              ) : (
                <div className="response-empty">
                  <div className="response-empty-icon">
                    <Sparkles size={30} />
                  </div>

                  <h4>No response generated yet</h4>

                  <p>
                    Enter a prompt and click Generate Response to run
                    inference through your backend.
                  </p>
                </div>
              )}
            </div>
          </section>
        </main>

        {/* SIDEBAR */}

        <aside className="playground-sidebar">
          {/* EXECUTION STATUS */}

          <section className="playground-panel execution-panel">
            <div className="playground-section-heading">
              <div className="playground-heading-icon">
                <ActivityIcon />
              </div>

              <div>
                <h3>Execution Status</h3>
                <p>Backend connection</p>
              </div>
            </div>

            <div className="execution-status">
              <span
                className={
                  connectionStatus === "connected"
                    ? "playground-live-dot"
                    : ""
                }
              />

              {connectionStatus === "connected"
                ? "Connected"
                : connectionStatus === "checking"
                  ? "Checking connection"
                  : "Disconnected"}
            </div>

            <div className="execution-detail">
              <span>API server</span>
              <strong>{API_BASE}</strong>
            </div>

            <div className="execution-detail">
              <span>Selected model</span>
              <strong>{selectedModel}</strong>
            </div>

            <div className="execution-detail">
              <span>Generation status</span>
              <strong>
                {loading
                  ? "Running"
                  : hasGenerated
                    ? "Completed"
                    : "Idle"}
              </strong>
            </div>

            <div className="execution-detail">
              <span>Request ID</span>
              <strong>{requestId || "Not available"}</strong>
            </div>
          </section>

          {/* METRICS */}

          <section className="playground-panel metrics-panel">
            <div className="playground-section-heading">
              <div className="playground-heading-icon">
                <Zap size={18} />
              </div>

              <div>
                <h3>Execution Metrics</h3>
                <p>Measured for the latest request</p>
              </div>
            </div>

            <div className="metric-card latency-metric">
              <div className="metric-icon">
                <Clock3 size={18} />
              </div>

              <div>
                <span>Client latency</span>
                <strong>
                  {metrics.latency !== null
                    ? `${metrics.latency} ms`
                    : "--"}
                </strong>
              </div>
            </div>

            <div className="metric-card token-metric">
              <div className="metric-icon">
                <Database size={18} />
              </div>

              <div>
                <span>Response characters</span>
                <strong>
                  {metrics.characters !== null
                    ? metrics.characters.toLocaleString()
                    : "--"}
                </strong>
              </div>
            </div>

            <p className="parameter-hint">
              Latency is measured by the browser from request start to
              response completion. Character count is the returned text
              length. The current API does not return token usage or
              backend throughput.
            </p>
          </section>

          {/* SETTINGS SUMMARY */}

          <section className="playground-panel settings-summary-panel">
            <div className="playground-section-heading">
              <div className="playground-heading-icon">
                <Settings2 size={18} />
              </div>

              <div>
                <h3>Settings Summary</h3>
                <p>Current request configuration</p>
              </div>
            </div>

            <div className="setting-summary-row">
              <span>Temperature</span>
              <strong>{temperature.toFixed(1)}</strong>
            </div>

            <div className="setting-summary-row">
              <span>Max tokens</span>
              <strong>{maxTokens}</strong>
            </div>

            <div className="setting-summary-row">
              <span>Top P</span>
              <strong>{topP.toFixed(2)}</strong>
            </div>

            <div className="setting-summary-row">
              <span>Model</span>
              <strong>{selectedModel}</strong>
            </div>
          </section>

          {/* INFRASTRUCTURE */}

          <section className="playground-panel infrastructure-panel">
            <div className="infrastructure-heading">
              <Database size={18} />
              <h3>Infrastructure</h3>
            </div>

            <div className="infrastructure-status">
              <span
                className={
                  connectionStatus === "connected"
                    ? "playground-live-dot"
                    : ""
                }
              />

              <span>
                {connectionStatus === "connected"
                  ? "API reachable"
                  : "API unavailable"}
              </span>
            </div>

            <p>
              Distributed Memory Grid inference service
            </p>
          </section>
        </aside>
      </div>

      {/* FOOTER */}

      <div className="playground-footer">
        <span>Distributed Memory Grid</span>
        <span>FastAPI Inference Integration</span>
      </div>
    </div>
  );
}

function ActivityIcon() {
  return <Wifi size={18} />;
}
