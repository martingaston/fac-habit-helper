type AgentState =
  | "disconnected"
  | "connecting"
  | "initializing"
  | "listening"
  | "thinking"
  | "speaking";

interface ConnectionStatusProps {
  state: AgentState | string;
}

const STATE_LABELS: Record<string, string> = {
  disconnected: "Disconnected",
  connecting: "Connecting...",
  initializing: "Starting up...",
  listening: "Listening",
  thinking: "Thinking...",
  speaking: "Speaking",
};

export function ConnectionStatus({ state }: ConnectionStatusProps) {
  const label = STATE_LABELS[state] ?? state;

  return (
    <div className="connection-status">
      <span className={`status-indicator status-${state}`} />
      <span className="status-label">{label}</span>
    </div>
  );
}
