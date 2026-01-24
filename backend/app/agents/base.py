"""Base agent class for all security testing agents."""

from abc import ABC, abstractmethod
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from uuid import UUID, uuid4
from datetime import datetime


class AgentType(str, Enum):
    """Agent type identifiers."""

    RECON = "recon"
    ATTACK = "attack"
    EXPLOIT = "exploit"
    REPORT = "report"


class AgentStatus(str, Enum):
    """Agent execution status."""

    IDLE = "idle"
    INITIALIZING = "initializing"
    RUNNING = "running"
    WAITING_USER = "waiting_user"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class AgentConfig:
    """Configuration for agent behavior."""

    autonomy_level: int = 2  # 0-3
    max_retries: int = 3
    timeout_seconds: int = 300
    rate_limit_per_minute: int = 60


@dataclass
class Task:
    """A unit of work for an agent."""

    id: UUID = field(default_factory=uuid4)
    type: str = ""
    description: str = ""
    input_data: Dict[str, Any] = field(default_factory=dict)
    priority: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class TaskResult:
    """Result of a task execution."""

    task_id: UUID
    success: bool
    output_data: Dict[str, Any]
    error: Optional[str] = None
    execution_time_ms: int = 0


@dataclass
class Handoff:
    """Handoff context between agents."""

    from_agent: AgentType
    to_agent: AgentType
    scan_id: UUID
    id: UUID = field(default_factory=uuid4)
    priority: str = "medium"  # high, medium, low
    context: Dict[str, Any] = field(default_factory=dict)
    findings: List[Any] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    confidence: float = 0.5
    reasoning: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class AgentResult:
    """Result of agent execution."""

    agent_id: UUID
    agent_type: AgentType
    scan_id: UUID
    status: AgentStatus
    findings: List[Any]
    handoff: Optional[Handoff]
    metrics: Dict[str, Any]
    execution_time_seconds: float


class BaseAgent(ABC):
    """Abstract base class for all agents."""

    def __init__(
        self,
        agent_type: AgentType,
        scan_id: UUID,
        config: AgentConfig,
        llm_client: "LLMClient",
        memory_manager: "MemoryManager",
        tool_router: "ToolRouter",
        event_emitter: "EventEmitter"
    ):
        """Initialize agent.

        Args:
            agent_type: Type of this agent
            scan_id: Scan identifier
            config: Agent configuration
            llm_client: LLM client for AI operations
            memory_manager: Memory/context manager
            tool_router: Tool router for MCP tools
            event_emitter: Event emitter for progress
        """
        self.agent_id = uuid4()
        self.agent_type = agent_type
        self.scan_id = scan_id
        self.config = config
        self.llm = llm_client
        self.memory = memory_manager
        self.tools = tool_router
        self.events = event_emitter

        self.status = AgentStatus.IDLE
        self.current_task: Optional[Task] = None
        self.completed_tasks: List[UUID] = []
        self.start_time: Optional[datetime] = None

    async def initialize(self, initial_context: Dict[str, Any]) -> None:
        """Initialize agent with scan context.

        Args:
            initial_context: Initial context data for agent
        """
        self.status = AgentStatus.INITIALIZING
        await self.events.emit("agent_initialized", {
            "agent_id": str(self.agent_id),
            "agent_type": self.agent_type.value,
            "scan_id": str(self.scan_id)
        })
        await self._on_initialize(initial_context)
        self.status = AgentStatus.IDLE

    @abstractmethod
    async def _on_initialize(self, context: Dict[str, Any]) -> None:
        """Agent-specific initialization logic.

        Args:
            context: Initialization context
        """
        pass

    async def execute(self) -> AgentResult:
        """Main execution loop.

        Returns:
            Agent execution result

        Raises:
            Exception: If agent execution fails
        """
        self.status = AgentStatus.RUNNING
        self.start_time = datetime.utcnow()

        try:
            result = await self._execute()
            self.status = AgentStatus.COMPLETED
            return result
        except Exception as e:
            self.status = AgentStatus.FAILED
            await self.events.emit("agent_failed", {
                "agent_id": str(self.agent_id),
                "error": str(e)
            })
            raise

    @abstractmethod
    async def _execute(self) -> AgentResult:
        """Agent-specific execution logic.

        Returns:
            Agent execution result
        """
        pass

    async def handle_handoff(self, handoff: Handoff) -> None:
        """Process incoming handoff from another agent.

        Args:
            handoff: Handoff from previous agent
        """
        await self.memory.store_handoff(handoff)
        await self._on_handoff(handoff)

    @abstractmethod
    async def _on_handoff(self, handoff: Handoff) -> None:
        """Agent-specific handoff handling.

        Args:
            handoff: Handoff to process
        """
        pass

    async def create_handoff(self, to_agent: AgentType, context: Dict) -> Handoff:
        """Create handoff to another agent.

        Args:
            to_agent: Target agent type
            context: Context data for next agent

        Returns:
            Created handoff
        """
        handoff = Handoff(
            from_agent=self.agent_type,
            to_agent=to_agent,
            scan_id=self.scan_id,
            context=context,
            findings=await self.memory.get_findings(),
            confidence=await self._calculate_confidence(),
            reasoning=await self._generate_reasoning()
        )
        await self.events.emit("handoff_created", {
            "from": handoff.from_agent.value,
            "to": handoff.to_agent.value,
            "scan_id": str(handoff.scan_id)
        })
        return handoff

    @abstractmethod
    async def _calculate_confidence(self) -> float:
        """Calculate confidence in current findings.

        Returns:
            Confidence score between 0.0 and 1.0
        """
        pass

    @abstractmethod
    async def _generate_reasoning(self) -> str:
        """Generate reasoning for handoff.

        Returns:
            Human-readable reasoning text
        """
        pass

    async def pause(self) -> None:
        """Pause agent execution."""
        self.status = AgentStatus.PAUSED
        await self.memory.checkpoint()

    async def resume(self) -> None:
        """Resume agent execution."""
        self.status = AgentStatus.RUNNING

    async def request_user_decision(self, decision_type: str, data: Dict) -> Dict:
        """Request user decision (blocks until response).

        Args:
            decision_type: Type of decision needed
            data: Decision context data

        Returns:
            User response data
        """
        self.status = AgentStatus.WAITING_USER
        await self.events.emit("user_decision_required", {
            "agent_id": str(self.agent_id),
            "decision_type": decision_type,
            "data": data
        })
        # This will be unblocked by external user response
        response = await self.events.wait_for("user_decision_response")
        self.status = AgentStatus.RUNNING
        return response

    def _get_execution_time(self) -> float:
        """Get execution time in seconds.

        Returns:
            Execution time in seconds
        """
        if self.start_time:
            return (datetime.utcnow() - self.start_time).total_seconds()
        return 0.0
