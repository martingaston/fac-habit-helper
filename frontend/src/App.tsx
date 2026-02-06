import { useCallback, useState } from "react";
import {
  LiveKitRoom,
  RoomAudioRenderer,
} from "@livekit/components-react";
import { FlowSelector } from "./components/FlowSelector";
import { VoiceSession } from "./components/VoiceSession";

type FlowType = "goal_identification" | "check_in";

interface SessionConfig {
  token: string;
  url: string;
  roomName: string;
}

function App() {
  const [sessionConfig, setSessionConfig] = useState<SessionConfig | null>(
    null
  );

  const handleFlowSelected = useCallback(
    async (flowType: FlowType) => {
      const response = await fetch("/api/token", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          participant_name: "user",
          flow_type: flowType,
        }),
      });

      if (!response.ok) {
        console.error("Failed to fetch token:", response.statusText);
        return;
      }

      const data = await response.json();
      setSessionConfig({
        token: data.token,
        url: data.url,
        roomName: data.room_name,
      });
    },
    []
  );

  const handleDisconnected = useCallback(() => {
    setSessionConfig(null);
  }, []);

  if (!sessionConfig) {
    return <FlowSelector onFlowSelected={handleFlowSelected} />;
  }

  return (
    <LiveKitRoom
      serverUrl={sessionConfig.url}
      token={sessionConfig.token}
      connect={true}
      audio={true}
      onDisconnected={handleDisconnected}
      onError={(error) => console.error("Room error:", error)}
      data-lk-theme="default"
      style={{ height: "100vh" }}
    >
      <VoiceSession onLeave={handleDisconnected} />
      <RoomAudioRenderer />
    </LiveKitRoom>
  );
}

export default App;
