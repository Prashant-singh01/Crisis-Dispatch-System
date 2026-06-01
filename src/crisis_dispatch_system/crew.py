from __future__ import annotations

from crewai import Agent, Crew, Process, Task
from crewai.agents.agent_builder.base_agent import BaseAgent
from crewai.project import CrewBase, agent, crew, task
from crewai_tools import ScrapeWebsiteTool

from crisis_dispatch_system.models import DispatchPlan, ScoutBrief, VerificationBundle
from crisis_dispatch_system.settings import build_ollama_llm
from crisis_dispatch_system.tools.emergency_dispatch_tool import EmergencyDispatchTool
from crisis_dispatch_system.tools.geospatial_tool import OpenStreetMapGeoTool
from crisis_dispatch_system.tools.live_feed_tool import LiveIncidentFeedTool
from crisis_dispatch_system.news_search import GoogleNewsSearchTool
from crisis_dispatch_system.tools.resource_tool import ResourceAllocationTool
from crisis_dispatch_system.tools.weather_tool import WeatherTool


@CrewBase
class CrisisDispatchSystem:
    """Crisis dispatch and resource allocation crew."""

    agents: list[BaseAgent]
    tasks: list[Task]

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    @agent
    def scout_agent(self) -> Agent:
        llm = build_ollama_llm()
        return Agent(
            config=self.agents_config["scout_agent"],  # type: ignore[index]
            llm=llm,
            function_calling_llm=llm,
            tools=[LiveIncidentFeedTool(), GoogleNewsSearchTool(), WeatherTool()],
            verbose=True,
            inject_date=True,
        )

    @agent
    def verification_agent(self) -> Agent:
        llm = build_ollama_llm()
        return Agent(
            config=self.agents_config["verification_agent"],  # type: ignore[index]
            llm=llm,
            function_calling_llm=llm,
            tools=[OpenStreetMapGeoTool(), WeatherTool(), ScrapeWebsiteTool()],
            verbose=True,
            inject_date=True,
        )

    @agent
    def orchestrator_agent(self) -> Agent:
        llm = build_ollama_llm()
        return Agent(
            config=self.agents_config["orchestrator_agent"],  # type: ignore[index]
            llm=llm,
            function_calling_llm=llm,
            tools=[ResourceAllocationTool(), EmergencyDispatchTool()],
            verbose=True,
            inject_date=True,
        )

    @task
    def scout_task(self) -> Task:
        return Task(
            config=self.tasks_config["scout_task"],  # type: ignore[index]
            output_pydantic=ScoutBrief,
        )

    @task
    def verification_task(self) -> Task:
        return Task(
            config=self.tasks_config["verification_task"],  # type: ignore[index]
            context=[self.scout_task()],
            output_pydantic=VerificationBundle,
        )

    @task
    def orchestrator_task(self) -> Task:
        return Task(
            config=self.tasks_config["orchestrator_task"],  # type: ignore[index]
            context=[self.verification_task()],
            output_pydantic=DispatchPlan,
            output_file="output/dispatch_plan.json",
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )
