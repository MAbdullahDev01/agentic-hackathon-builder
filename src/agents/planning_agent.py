from src.agents.base_agent import Agent
from src.config import settings

planning_agent = Agent("Planning Agent", settings.planner_system_prompt)

if __name__ == "__main__":
    # Get task from user and send to planning agent
    task_file_path: str = input("Provide file path for task for planner: ")
    with open(task_file_path, "r", encoding="utf-8") as file:
        task = file.read()

    # File path to store research
    file_path: str = input("Provide file path to save planning report: ")

    # Run researcher
    plan = planning_agent.run(task, file_path)