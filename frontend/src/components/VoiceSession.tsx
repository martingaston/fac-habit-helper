import {
  useVoiceAssistant,
  BarVisualizer,
  VoiceAssistantControlBar,
  DisconnectButton,
} from "@livekit/components-react";
import { ConnectionStatus } from "./ConnectionStatus";

interface VoiceSessionProps {
  onLeave: () => void;
}

export function VoiceSession({ onLeave }: VoiceSessionProps) {
  const { state, audioTrack } = useVoiceAssistant();

  return (
    <div className="voice-session">
      <ConnectionStatus state={state} />
      <div className="visualizer-container">
        <BarVisualizer
          state={state}
          trackRef={audioTrack}
          barCount={7}
          options={{ minHeight: 10, maxHeight: 100 }}
        />
      </div>
      <div className="controls">
        <VoiceAssistantControlBar />
        <DisconnectButton onClick={onLeave}>End Session</DisconnectButton>
      </div>
    </div>
  );
}
