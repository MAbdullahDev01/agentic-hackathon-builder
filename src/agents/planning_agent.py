from src.agents.base_agent import Agent
from src.config import settings

planning_agent = Agent("Planning Agent", settings.planner_system_prompt)

if __name__ == "__main__":
    ...