
import React, { useState } from "react";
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
} from "lucide-react";

import "./InferencePlayground.css";

const models = [
  {
    id: "llama-3",
    name: "Llama 3",
    version: "8B Instruct",
    status: "Available",
  },
  {
    id: "mistral",
    name: "Mistral",
    version: "7B Instruct",
    status: "Available",
  },
  {
    id: "phi-3",
    name: "Phi-3",
    version: "Mini",
    status: "Available",
  },
  {
    id: "custom",
    name: "Custom Model",
    version: "Registered model",
    status: "Available",
  },
];

function InferencePlayground() {
  const [selectedModel, setSelectedModel] = useState("llama-3");
  const [prompt, setPrompt] = useState("");
  const [temperature, setTemperature] = useState(0.7);
  const [maxTokens, setMaxTokens] = useState(512);
  const [topP, setTopP] = useState(0.9);

  const [response, setResponse] = useState("");
  const [loading, setLoading] = useState(false);
  const [hasGenerated, setHasGenerated] = useState(false);
  const [copied, setCopied] = useState(false);

  const [metrics, setMetrics] = useState({
    latency: "--",
    tokens: "--",
    speed: "--",
  });

  const handleGenerate = () => {
    if (!prompt.trim() || loading) return;

    setLoading(true);
    setResponse("");
    setHasGenerated(false);

    // Demo response for frontend preview.
    // Replace this section with your backend API call.
    const demoResponse =
      "This is a demonstration response from the Distributed Memory Grid Inference Playground.\n\n" +
      "Your prompt has been received successfully by the frontend interface. In a live deployment, the selected language model would process this request through the distributed inference engine.\n\n" +
      "The system can distribute model computation across available worker nodes, manage memory resources, and return the generated response to the client.\n\n" +
      "To enable real inference, connect this page to your backend inference API.";

    setTimeout(() => {
      setResponse(demoResponse);
      setHasGenerated(true);
      setLoading(false);

      setMetrics({
        latency: "124 ms",
        tokens: "86",
        speed: "42 tok/s",
      });
    }, 1200);
  };

  const handleClear = () => {
    setPrompt("");
    setResponse("");
    setHasGenerated(false);
    setLoading(false);

    setMetrics({
      latency: "--",
      tokens: "--",
      speed: "--",
    });
  };

  const handleCopy = async () => {
    if (!response) return;

    try {
      await navigator.clipboard.writeText(response);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      setCopied(false);
    }
  };

  const handleResetSettings = () => {
    setTemperature(0.7);
    setMaxTokens(512);
    setTopP(0.9);
  };

  return (
    <div className="playground-page">

      {/* Header */}
      <div className="playground-header">
        <div>
          <div className="playground-breadcrumb">
            Workspace <span>/</span> Inference Playground
          </div>

          <h1>Inference Playground</h1>

          <p>
            Test language models, configure generation parameters,
            and explore distributed inference.
          </p>
        </div>

        <div className="playground-header-status">
          <span className="playground-live-dot"></span>
          Preview Environment
        </div>
      </div>

      {/* Status Banner */}
      <div className="playground-banner">
        <div className="playground-banner-icon">
          <Sparkles size={21} />
        </div>

        <div className="playground-banner-text">
          <h3>Interactive Inference Workspace</h3>
          <p>
            Configure your model and submit a prompt to test the interface.
            Demo mode is currently enabled.
          </p>
        </div>

        <span className="playground-demo-badge">DEMO MODE</span>
      </div>

      {/* Main Layout */}
      <div className="playground-layout">

        {/* Left Workspace */}
        <div className="playground-main">

          {/* Model Selection */}
          <div className="playground-panel model-selection-panel">
            <div className="playground-section-heading">
              <div className="playground-heading-icon">
                <BrainCircuit size={19} />
              </div>

              <div>
                <h3>Model Configuration</h3>
                <p>Select the language model for inference.</p>
              </div>
            </div>

            <div className="model-select-wrapper">
              <label htmlFor="playground-model">SELECT MODEL</label>

              <select
                id="playground-model"
                value={selectedModel}
                onChange={(e) => setSelectedModel(e.target.value)}
              >
                {models.map((model) => (
                  <option key={model.id} value={model.id}>
                    {model.name} - {model.version}
                  </option>
                ))}
              </select>
            </div>

            <div className="selected-model-info">
              <div className="selected-model-icon">
                <Database size={18} />
              </div>

              <div>
                <strong>
                  {models.find((m) => m.id === selectedModel)?.name}
                </strong>
                <span>
                  {models.find((m) => m.id === selectedModel)?.version}
                </span>
              </div>

              <span className="model-available">
                <span></span>
                Available
              </span>
            </div>
          </div>

          {/* Prompt Input */}
          <div className="playground-panel prompt-panel">
            <div className="playground-panel-header">
              <div className="playground-section-heading">
                <div className="playground-heading-icon">
                  <Terminal size={19} />
                </div>

                <div>
                  <h3>Input Prompt</h3>
                  <p>Enter the text you want the model to process.</p>
                </div>
              </div>

              <span className="prompt-counter">
                {prompt.length} characters
              </span>
            </div>

            <textarea
              className="prompt-textarea"
              placeholder="Example: Explain how distributed memory management improves LLM inference performance..."
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
            />

            <div className="prompt-footer">
              <span>
                <Sparkles size={14} />
                Write a clear prompt for better results.
              </span>

              <button
                className="clear-prompt-button"
                onClick={handleClear}
                type="button"
              >
                <Trash2 size={14} />
                Clear
              </button>
            </div>
          </div>

          {/* Generation Parameters */}
          <div className="playground-panel parameters-panel">
            <div className="playground-panel-header">
              <div className="playground-section-heading">
                <div className="playground-heading-icon">
                  <Settings2 size={19} />
                </div>

                <div>
                  <h3>Generation Parameters</h3>
                  <p>Control how the model generates responses.</p>
                </div>
              </div>

              <button
                className="reset-settings-button"
                onClick={handleResetSettings}
                type="button"
              >
                <RotateCcw size={13} />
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
                  onChange={(e) =>
                    setTemperature(Number(e.target.value))
                  }
                />

                <div className="parameter-hint">
                  Controls response creativity.
                </div>
              </div>

              <div className="parameter-control">
                <div className="parameter-label">
                  <label htmlFor="maxTokens">Max Tokens</label>
                  <strong>{maxTokens}</strong>
                </div>

                <input
                  id="maxTokens"
                  type="range"
                  min="64"
                  max="2048"
                  step="64"
                  value={maxTokens}
                  onChange={(e) =>
                    setMaxTokens(Number(e.target.value))
                  }
                />

                <div className="parameter-hint">
                  Maximum response length.
                </div>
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
                  onChange={(e) =>
                    setTopP(Number(e.target.value))
                  }
                />

                <div className="parameter-hint">
                  Controls token selection range.
                </div>
              </div>

            </div>
          </div>

          {/* Generate Button */}
          <div className="generate-actions">
            <div className="generate-info">
              <span className="playground-live-dot"></span>
              Ready to generate
            </div>

            <button
              className="generate-button"
              onClick={handleGenerate}
              disabled={!prompt.trim() || loading}
              type="button"
            >
              {loading ? (
                <>
                  <span className="generate-spinner"></span>
                  Generating...
                </>
              ) : (
                <>
                  <Send size={16} />
                  Generate Response
                </>
              )}
            </button>
          </div>

          {/* Response */}
          <div className="playground-panel response-panel">
            <div className="playground-panel-header">
              <div className="playground-section-heading">
                <div className="playground-heading-icon response-icon">
                  <Zap size={19} />
                </div>

                <div>
                  <h3>Model Response</h3>
                  <p>Generated output will appear here.</p>
                </div>
              </div>

              {response && (
                <button
                  className="copy-response-button"
                  onClick={handleCopy}
                  type="button"
                >
                  {copied ? <Check size={14} /> : <Copy size={14} />}
                  {copied ? "Copied" : "Copy"}
                </button>
              )}
            </div>

            <div className="response-content">

              {!loading && !hasGenerated && (
                <div className="response-empty">
                  <div className="response-empty-icon">
                    <BrainCircuit size={30} />
                  </div>

                  <h3>No response generated yet</h3>

                  <p>
                    Enter a prompt above and click Generate Response
                    to see the model output here.
                  </p>
                </div>
              )}

              {loading && (
                <div className="response-loading">
                  <div className="loading-animation">
                    <span></span>
                    <span></span>
                    <span></span>
                  </div>

                  <h3>Generating response...</h3>

                  <p>
                    Processing your prompt in the demo environment.
                  </p>
                </div>
              )}

              {hasGenerated && !loading && (
                <div className="generated-response">
                  <div className="response-success-label">
                    <Check size={14} />
                    Generation completed
                  </div>

                  <p>{response}</p>
                </div>
              )}

            </div>
          </div>

        </div>

        {/* Right Sidebar */}
        <aside className="playground-sidebar">

          {/* Execution Status */}
          <div className="playground-panel execution-panel">
            <div className="playground-panel-header">
              <div>
                <h3>Execution Status</h3>
                <p>Inference environment</p>
              </div>
            </div>

            <div className="execution-status">
              <span className="playground-live-dot"></span>
              <strong>Ready</strong>
            </div>

            <div className="execution-detail">
              <span>Environment</span>
              <strong>Demo</strong>
            </div>

            <div className="execution-detail">
              <span>Selected Model</span>
              <strong>
                {models.find((m) => m.id === selectedModel)?.name}
              </strong>
            </div>

            <div className="execution-detail">
              <span>Inference Mode</span>
              <strong>Preview</strong>
            </div>
          </div>

          {/* Performance Metrics */}
          <div className="playground-panel metrics-panel">
            <div className="playground-panel-header">
              <div>
                <h3>Performance Metrics</h3>
                <p>Latest generation statistics</p>
              </div>
            </div>

            <div className="metric-card">
              <div className="metric-icon latency-metric">
                <Clock3 size={17} />
              </div>

              <div>
                <span>Inference Latency</span>
                <strong>{metrics.latency}</strong>
              </div>
            </div>

            <div className="metric-card">
              <div className="metric-icon token-metric">
                <Database size={17} />
              </div>

              <div>
                <span>Output Tokens</span>
                <strong>{metrics.tokens}</strong>
              </div>
            </div>

            <div className="metric-card">
              <div className="metric-icon speed-metric">
                <Zap size={17} />
              </div>

              <div>
                <span>Generation Speed</span>
                <strong>{metrics.speed}</strong>
              </div>
            </div>
          </div>

          {/* Current Settings */}
          <div className="playground-panel settings-summary-panel">
            <div className="playground-panel-header">
              <div>
                <h3>Active Parameters</h3>
                <p>Current configuration</p>
              </div>
            </div>

            <div className="setting-summary-row">
              <span>Temperature</span>
              <strong>{temperature.toFixed(1)}</strong>
            </div>

            <div className="setting-summary-row">
              <span>Max Tokens</span>
              <strong>{maxTokens}</strong>
            </div>

            <div className="setting-summary-row">
              <span>Top P</span>
              <strong>{topP.toFixed(2)}</strong>
            </div>
          </div>

          {/* Infrastructure */}
          <div className="playground-panel infrastructure-panel">
            <div className="infrastructure-heading">
              <Cpu size={18} />
              <h3>Inference Infrastructure</h3>
            </div>

            <p>
              Distributed inference capabilities will be available
              when the backend engine is connected.
            </p>

            <div className="infrastructure-status">
              <span></span>
              Frontend Preview
            </div>
          </div>

        </aside>
      </div>

      <div className="playground-footer">
        <span>
          <BrainCircuit size={14} />
          Distributed Memory Grid
        </span>

        <span>Inference Playground · Demo Environment</span>
      </div>

    </div>
  );
}

export default InferencePlayground;
