type FlowType = "goal_identification" | "check_in";

interface FlowSelectorProps {
  onFlowSelected: (flowType: FlowType) => void;
}

export function FlowSelector({ onFlowSelected }: FlowSelectorProps) {
  return (
    <div className="flow-selector">
      <h1>Habit Helper</h1>
      <p>What would you like to do?</p>
      <div className="flow-buttons">
        <button
          className="flow-button goal-button"
          onClick={() => onFlowSelected("goal_identification")}
        >
          <span className="flow-button-title">Set New Goals</span>
          <span className="flow-button-description">
            Define goals, break them into habits, and schedule them
          </span>
        </button>
        <button
          className="flow-button checkin-button"
          onClick={() => onFlowSelected("check_in")}
        >
          <span className="flow-button-title">Check In</span>
          <span className="flow-button-description">
            Review your habits and track your progress
          </span>
        </button>
      </div>
    </div>
  );
}
