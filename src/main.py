from src.agents.research_agent import research_agent
from src.agents.planning_agent import planning_agent

def main():

    # Get task from user and send to research agent
    task_file_path: str = input("Provide file path for task for researcher: ")
    with open(task_file_path, "r", encoding="utf-8") as file:
        task = file.read()

    # File path to store research
    file_path: str = input("Provide file path to save research report: ")

    # Run researcher
    research = research_agent.run(task, file_path)

    # Add research to planner's prompt
    task_file_path: str = input("Provide file path for task for planner: ")
    with open(task_file_path, "r", encoding="utf-8") as file:
        lines = file.readlines()
        lines.insert(21, research)
    with open(task_file_path, "w", encoding="utf-8") as file:
        file.writelines(lines)

    # Get planner's task
    with open(task_file_path, "r", encoding="utf-8") as file:
        task = file.read()
    file_path: str = input("Provide file path to save planner report: ")
    planning_agent.run(task_file_path, file_path)

if __name__ == "__main__":
    main()