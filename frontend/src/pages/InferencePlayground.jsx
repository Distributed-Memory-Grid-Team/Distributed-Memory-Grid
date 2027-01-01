
import React, {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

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
  Activity,
  Server,
  Gauge,
  ChevronDown,
  FileText,
  CheckCircle2,
  Info,
} from "lucide-react";

import "./InferencePlayground.css";

// ======================================================
// API CONFIGURATION
// ======================================================

const API_BASE = (
  import.meta.env.VITE_API_BASE_URL ||
  "http://127.0.0.1:8000/api/v1"
).replace(/\/+$/, "");

const API_ENDPOINTS = {
  models: `${API_BASE}/models`,
  chat: `${API_BASE}/chat`,
};

// ======================================================
// DEFAULT SETTINGS
// ======================================================

const DEFAULT_SETTINGS = {
  temperature: 0.7,
  maxTokens: 512,
  topP: 0.9,
};

const MAX_PROMPT_LENGTH = 10000;

// ======================================================
// API HELPER
// ======================================================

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
    const detail =
      typeof data.detail === "string"
        ? data.detail
        : Array.isArray(data.detail)
          ? data.detail.map((item) => item.msg || "Validation error").join(", ")
          : null;

    throw new Error(
      detail ||
      data.message ||
      data.error ||
      `API request failed (${response.status})`
    );
  }

  return data;
}

// ======================================================
// MODEL NORMALIZATION
// ======================================================

function normalizeModels(data) {
  const rawModels = Array.isArray(data)
    ? data
    : Array.isArray(data?.models)
      ? data.models
      : Array.isArray(data?.data?.models)
        ? data.data.models
        : [];

  return rawModels
    .map((item, index) => {
      if (typeof item === "string") {
        return {
          id: item,
          name: item,
          description: "Registered inference model",
        };
      }

      const name =
        item?.model_name ||
        item?.name ||
        item?.model ||
        item?.id ||
        `Model ${index + 1}`;

      return {
        id: String(
          item?.id ||
          item?.model_name ||
          item?.name ||
          item?.model ||
          name
        ),
        name: String(name),
        description:
          item?.description ||
          item?.architecture ||
          item?.type ||
          "Registered inference model",
      };
    })
    .filter((model) => model.id);
}

// ======================================================
// ERROR HELPER
// ======================================================

function getErrorMessage(error) {
  if (error instanceof TypeError) {
    return "Unable to reach the inference API. Check that your FastAPI server is running and the API URL is correct.";
  }

  return error?.message || "An unexpected error occurred.";
}

// ======================================================
// FORMAT HELPERS
// ======================================================

function formatNumber(value) {
  return Number(value).toLocaleString();
}

function formatLatency(value) {
  if (value === null || value === undefined) return "--";
  return `${value.toLocaleString()} ms`;
}

// ======================================================
// MAIN COMPONENT
// ======================================================

export default function InferencePlayground() {
  // Models
  const [models, setModels] = useState([]);
  const [selectedModel, setSelectedModel] = useState("");

  // Prompt
  const [prompt, setPrompt] = useState("");

  // Generation settings
  const [temperature, setTemperature] = useState(
    DEFAULT_SETTINGS.temperature
  );

  const [maxTokens, setMaxTokens] = useState(
    DEFAULT_SETTINGS.maxTokens
  );

  const [topP, setTopP] = useState(DEFAULT_SETTINGS.topP);

  // Response
  const [response, setResponse] = useState("");
  const [requestId, setRequestId] = useState("");

  // Status
  const [loading, setLoading] = useState(false);
  const [modelsLoading, setModelsLoading] = useState(true);
  const [connectionStatus, setConnectionStatus] = useState("checking");

  // Notifications
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  // Metrics
  const [metrics, setMetrics] = useState({
    latency: null,
    characters: null,
  });

  const [hasGenerated, setHasGenerated] = useState(false);

  const requestInProgress = useRef(false);
  const copyTimeout = useRef(null);

  // ====================================================
  // SELECTED MODEL
  // ====================================================

  const selectedModelInfo = useMemo(
    () => models.find((model) => model.id === selectedModel),
    [models, selectedModel]
  );

  // ====================================================
  // LOAD MODELS
  // ====================================================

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

      setSelectedModel((current) => {
        if (
          current &&
          registeredModels.some((model) => model.id === current)
        ) {
          return current;
        }

        return registeredModels[0]?.id || "";
      });
    } catch (err) {
      console.error("Model loading error:", err);

      setModels([]);
      setSelectedModel("");
      setConnectionStatus("disconnected");
      setError(getErrorMessage(err));
    } finally {
      setModelsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadModels();

    return () => {
      if (copyTimeout.current) {
        clearTimeout(copyTimeout.current);
      }
    };
  }, [loadModels]);

  // ====================================================
  // GENERATE INFERENCE
  // ====================================================

  const handleGenerate = async () => {
    if (requestInProgress.current) return;

    if (!prompt.trim()) {
      setError("Please enter a prompt before generating a response.");
      return;
    }

    if (prompt.length > MAX_PROMPT_LENGTH) {
      setError("Prompt cannot exceed 10,000 characters.");
      return;
    }

    if (!selectedModel) {
      setError("No model is selected. Register or load a model first.");
      return;
    }

    requestInProgress.current = true;

    setLoading(true);
    setError("");
    setResponse("");
    setRequestId("");
    setHasGenerated(false);

    setMetrics({
      latency: null,
      characters: null,
    });

    const startTime = performance.now();

    try {
      const data = await apiRequest(API_ENDPOINTS.chat, {
        method: "POST",
        body: JSON.stringify({
          prompt: prompt.trim(),
          model: selectedModel,
          max_tokens: Number(maxTokens),
          temperature: Number(temperature),
          top_p: Number(topP),
        }),
      });

      const elapsed = Math.round(performance.now() - startTime);

      if (data.success === false) {
        throw new Error(
          data.message || "Inference generation failed."
        );
      }

      const generatedText =
        typeof data.response === "string"
          ? data.response
          : typeof data.generated_text === "string"
            ? data.generated_text
            : typeof data.output === "string"
              ? data.output
              : null;

      if (generatedText === null) {
        throw new Error(
          "The backend did not return a valid response string."
        );
      }

      setResponse(generatedText);

      setRequestId(
        data.request_id ||
        data.requestId ||
        ""
      );

      setMetrics({
        latency: elapsed,
        characters: generatedText.length,
      });

      setHasGenerated(true);
      setConnectionStatus("connected");
    } catch (err) {
      console.error("Inference generation error:", err);

      setError(getErrorMessage(err));
      setConnectionStatus(
        err instanceof TypeError ? "disconnected" : "connected"
      );
    } finally {
      requestInProgress.current = false;
      setLoading(false);
    }
  };

  // ====================================================
  // CLEAR PROMPT AND RESPONSE
  // ====================================================

  const handleClear = () => {
    if (loading) return;

    setPrompt("");
    setResponse("");
    setRequestId("");
    setError("");
    setHasGenerated(false);
    setCopied(false);

    setMetrics({
      latency: null,
      characters: null,
    });
  };

  // ====================================================
  // RESET SETTINGS
  // ====================================================

  const resetSettings = () => {
    if (loading) return;

    setTemperature(DEFAULT_SETTINGS.temperature);
    setMaxTokens(DEFAULT_SETTINGS.maxTokens);
    setTopP(DEFAULT_SETTINGS.topP);
  };

  // ====================================================
  // COPY RESPONSE
  // ====================================================

  const handleCopy = async () => {
    if (!response) return;

    try {
      await navigator.clipboard.writeText(response);

      setCopied(true);

      if (copyTimeout.current) {
        clearTimeout(copyTimeout.current);
      }

      copyTimeout.current = setTimeout(() => {
        setCopied(false);
      }, 1800);
    } catch (err) {
      console.error("Copy error:", err);
      setError("Unable to copy the response.");
    }
  };

  // ====================================================
  // KEYBOARD SHORTCUT
  // ====================================================

  const handlePromptKeyDown = (event) => {
    if (
      event.key === "Enter" &&
      (event.ctrlKey || event.metaKey) &&
      !loading
    ) {
      event.preventDefault();
      handleGenerate();
    }
  };

  // ====================================================
  // RENDER
  // ====================================================

  return (
    <div className="playground-page">

      {/* HEADER */}

      <header className="playground-header">

        <div className="playground-header-content">

          <div className="playground-breadcrumb">
            <span>Dashboard</span>
            <span>/</span>
            <strong>Inference Playground</strong>
          </div>

          <h1>Inference Playground</h1>

          <p>
            Explore and test model inference through your
            Distributed Memory Grid.
          </p>

        </div>

        <div className="playground-header-actions">

          <div
            className={`playground-header-status status-${connectionStatus}`}
          >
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
          </div>

          <button
            type="button"
            className="playground-icon-button"
            onClick={loadModels}
            disabled={modelsLoading || loading}
            title="Refresh registered models"
          >
            <RefreshCw
              size={17}
              className={modelsLoading ? "animate-spin" : ""}
            />
          </button>

        </div>

      </header>

      {/* INFORMATION BANNER */}

      <section className="playground-banner">

        <div className="playground-banner-icon">
          <BrainCircuit size={25} />
        </div>

        <div className="playground-banner-text">
          <strong>Live inference environment</strong>

          <p>
            Prompts are sent to your FastAPI inference engine.
            Responses come from the configured backend model.
          </p>
        </div>

        <div className="playground-banner-badge">
          <span />
          {connectionStatus === "connected" ? "LIVE API" : "API STATUS"}
        </div>

      </section>

      {/* ERROR */}

      {error && (
        <div className="playground-error" role="alert">

          <AlertCircle size={19} />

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

      {/* MAIN CONTENT */}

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
                <p>Select a registered backend model.</p>
              </div>

            </div>

            <div className="model-select-wrapper">

              <select
                value={selectedModel}
                onChange={(event) => setSelectedModel(event.target.value)}
                disabled={modelsLoading || models.length === 0 || loading}
              >

                {models.length === 0 && (
                  <option value="">
                    {modelsLoading
                      ? "Loading models..."
                      : "No registered models available"}
                  </option>
                )}

                {models.map((model) => (
                  <option key={model.id} value={model.id}>
                    {model.name}
                  </option>
                ))}

              </select>

              <ChevronDown size={17} />

            </div>

            <div className="selected-model-info">

              <div className="selected-model-icon">
                <Cpu size={24} />
              </div>

              <div className="selected-model-details">

                <strong>
                  {modelsLoading
                    ? "Loading models..."
                    : selectedModelInfo?.name || "No model selected"}
                </strong>

                <p>
                  {selectedModelInfo?.description ||
                    "Connect your backend and register a model."}
                </p>

              </div>

              <span
                className={`model-available ${
                  models.length > 0 ? "available" : "unavailable"
                }`}
              >
                {modelsLoading
                  ? "Loading"
                  : models.length > 0
                    ? "Registered"
                    : "Unavailable"}
              </span>

            </div>

            {!modelsLoading && models.length === 0 && (
              <div className="model-empty-notice">
                <Info size={16} />

                <span>
                  No models were returned by the model registry.
                  Check your backend /models endpoint.
                </span>
              </div>
            )}

          </section>

          {/* INPUT PROMPT */}

          <section className="playground-panel prompt-panel">

            <div className="playground-panel-header">

              <div>
                <h3>
                  <Terminal size={19} />
                  Input Prompt
                </h3>

                <p>Enter the prompt you want the model to process.</p>
              </div>

              <span className="prompt-counter">
                {formatNumber(prompt.length)}/{MAX_PROMPT_LENGTH}
              </span>

            </div>

            <textarea
              className="prompt-textarea"
              value={prompt}
              onChange={(event) => {
                setPrompt(event.target.value);
                if (error) setError("");
              }}
              onKeyDown={handlePromptKeyDown}
              placeholder="Enter your prompt here...

Example: Explain how distributed memory improves large language model inference."
              maxLength={MAX_PROMPT_LENGTH}
              rows={8}
              disabled={loading}
            />

            <div className="prompt-footer">

              <span>
                <kbd>Ctrl</kbd> + <kbd>Enter</kbd> to generate
              </span>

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

          {/* GENERATION PARAMETERS */}

          <section className="playground-panel parameters-panel">

            <div className="playground-panel-header">

              <div>
                <h3>
                  <Settings2 size={19} />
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

              {/* TEMPERATURE */}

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

                <div className="parameter-range-labels">
                  <span>Focused</span>
                  <span>Creative</span>
                </div>

                <span className="parameter-hint">
                  Controls response randomness.
                </span>

              </div>

              {/* MAX TOKENS */}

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

                <div className="parameter-range-labels">
                  <span>1</span>
                  <span>2048</span>
                </div>

                <span className="parameter-hint">
                  Maximum generated token limit.
                </span>

              </div>

              {/* TOP P */}

              <div className="parameter-control">

                <div className="parameter-label">
                  <label htmlFor="topP">Top P</label>
                  <strong>{topP.toFixed(2)}</strong>
                </div>

                <input
                  id="topP"
                  type="range"
                  min="0.05"
                  max="1"
                  step="0.05"
                  value={topP}
                  onChange={(event) =>
                    setTopP(Number(event.target.value))
                  }
                  disabled={loading}
                />

                <div className="parameter-range-labels">
                  <span>0.05</span>
                  <span>1.00</span>
                </div>

                <span className="parameter-hint">
                  Nucleus sampling probability.
                </span>

              </div>

            </div>

          </section>

          {/* GENERATE ACTION */}

          <div className="generate-actions">

            <div className="generate-info">
              <Zap size={17} />
              <span>Real backend inference</span>
            </div>

            <button
              type="button"
              className="generate-button"
              onClick={handleGenerate}
              disabled={
                loading ||
                !prompt.trim() ||
                !selectedModel ||
                modelsLoading
              }
            >

              {loading ? (
                <>
                  <RefreshCw size={17} className="animate-spin" />
                  Generating response...
                </>
              ) : (
                <>
                  <Send size={17} />
                  Generate Response
                  <span className="generate-arrow">→</span>
                </>
              )}

            </button>

          </div>

          {/* MODEL RESPONSE */}

          <section className="playground-panel response-panel">

            <div className="playground-panel-header">

              <div>
                <h3>
                  <Sparkles size={19} />
                  Model Response
                </h3>

                <p>Output returned by your inference backend.</p>
              </div>

              {response !== "" && (
                <button
                  type="button"
                  className="copy-response-button"
                  onClick={handleCopy}
                >
                  {copied ? (
                    <Check size={16} />
                  ) : (
                    <Copy size={16} />
                  )}

                  {copied ? "Copied" : "Copy response"}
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

                  <h4>Generating response</h4>

                  <p>
                    Your inference engine is processing the request.
                  </p>

                </div>

              ) : response !== "" ? (

                <div className="generated-response">

                  <div className="response-success-label">
                    <CheckCircle2 size={16} />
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
                    Enter a prompt and click Generate Response
                    to execute inference through your backend.
                  </p>

                </div>

              )}

            </div>

          </section>

        </main>

        {/* RIGHT SIDEBAR */}

        <aside className="playground-sidebar">

          {/* EXECUTION STATUS */}

          <section className="playground-panel execution-panel">

            <div className="playground-section-heading">

              <div className="playground-heading-icon">
                <Activity size={19} />
              </div>

              <div>
                <h3>Execution Status</h3>
                <p>Inference service status</p>
              </div>

            </div>

            <div className={`execution-status status-${connectionStatus}`}>

              {connectionStatus === "connected" ? (
                <span className="playground-live-dot" />
              ) : connectionStatus === "checking" ? (
                <RefreshCw size={15} className="animate-spin" />
              ) : (
                <WifiOff size={15} />
              )}

              <strong>
                {connectionStatus === "connected"
                  ? "Connected"
                  : connectionStatus === "checking"
                    ? "Checking connection"
                    : "Disconnected"}
              </strong>

            </div>

            <div className="execution-detail">
              <span>API server</span>
              <strong title={API_BASE}>FastAPI</strong>
            </div>

            <div className="execution-detail">
              <span>Selected model</span>
              <strong title={selectedModel || "None"}>
                {selectedModel || "None"}
              </strong>
            </div>

            <div className="execution-detail">
              <span>Generation status</span>

              <strong className={loading ? "running-text" : ""}>
                {loading
                  ? "Running"
                  : hasGenerated
                    ? "Completed"
                    : "Idle"}
              </strong>
            </div>

            <div className="execution-detail">
              <span>Request ID</span>
              <strong title={requestId}>
                {requestId || "Not available"}
              </strong>
            </div>

          </section>

          {/* EXECUTION METRICS */}

          <section className="playground-panel metrics-panel">

            <div className="playground-section-heading">

              <div className="playground-heading-icon">
                <Gauge size={19} />
              </div>

              <div>
                <h3>Execution Metrics</h3>
                <p>Latest inference request</p>
              </div>

            </div>

            <div className="metric-card latency-metric">

              <div className="metric-icon">
                <Clock3 size={19} />
              </div>

              <div>
                <span>Client latency</span>

                <strong>
                  {formatLatency(metrics.latency)}
                </strong>
              </div>

            </div>

            <div className="metric-card token-metric">

              <div className="metric-icon">
                <FileText size={19} />
              </div>

              <div>
                <span>Response characters</span>

                <strong>
                  {metrics.characters !== null
                    ? formatNumber(metrics.characters)
                    : "--"}
                </strong>
              </div>

            </div>

            <div className="metrics-note">
              Latency is measured in the browser. Character count
              represents the returned response length, not token usage.
            </div>

          </section>

          {/* SETTINGS SUMMARY */}

          <section className="playground-panel settings-summary-panel">

            <div className="playground-section-heading">

              <div className="playground-heading-icon">
                <Settings2 size={19} />
              </div>

              <div>
                <h3>Settings Summary</h3>
                <p>Current configuration</p>
              </div>

            </div>

            <div className="setting-summary-row">
              <span>Temperature</span>
              <strong>{temperature.toFixed(1)}</strong>
            </div>

            <div className="setting-summary-row">
              <span>Maximum tokens</span>
              <strong>{maxTokens}</strong>
            </div>

            <div className="setting-summary-row">
              <span>Top P</span>
              <strong>{topP.toFixed(2)}</strong>
            </div>

            <div className="setting-summary-row">
              <span>Model</span>
              <strong title={selectedModel}>
                {selectedModel || "Not selected"}
              </strong>
            </div>

          </section>

          {/* INFRASTRUCTURE */}

          <section className="playground-panel infrastructure-panel">

            <div className="infrastructure-heading">
              <Server size={19} />
              <h3>Infrastructure</h3>
            </div>

            <div className="infrastructure-status">

              <span
                className={
                  connectionStatus === "connected"
                    ? "playground-live-dot"
                    : "infrastructure-offline-dot"
                }
              />

              <strong>
                {connectionStatus === "connected"
                  ? "API reachable"
                  : connectionStatus === "checking"
                    ? "Checking API"
                    : "API unavailable"}
              </strong>

            </div>

            <p>
              Distributed Memory Grid inference service
            </p>

            <div className="infrastructure-api">
              <span>Endpoint</span>
              <strong>/api/v1/chat</strong>
            </div>

          </section>

        </aside>

      </div>

      {/* FOOTER */}

      <footer className="playground-footer">

        <span>
          <BrainCircuit size={15} />
          Distributed Memory Grid
        </span>

        <span>FastAPI Inference Integration</span>

      </footer>

    </div>
  );
}
