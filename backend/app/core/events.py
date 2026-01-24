"""Event emitter for agent communication and progress tracking."""

import asyncio
from typing import Dict, Any, Callable, List, Optional
from uuid import uuid4


class EventEmitter:
    """Async event emitter for agent-to-UI communication."""

    def __init__(self):
        """Initialize event emitter."""
        self.listeners: Dict[str, List[Callable]] = {}
        self.event_queue: asyncio.Queue = asyncio.Queue()
        self._pending_waits: Dict[str, asyncio.Future] = {}

    def on(self, event_name: str, callback: Callable) -> None:
        """Register event listener.

        Args:
            event_name: Name of event to listen for
            callback: Async function to call when event fires
        """
        if event_name not in self.listeners:
            self.listeners[event_name] = []
        self.listeners[event_name].append(callback)

    async def emit(self, event_name: str, data: Dict[str, Any]) -> None:
        """Emit event to all listeners.

        Args:
            event_name: Name of event to emit
            data: Event payload
        """
        # Add to event queue for streaming
        await self.event_queue.put({
            "event": event_name,
            "data": data
        })

        # Call registered listeners
        if event_name in self.listeners:
            for callback in self.listeners[event_name]:
                if asyncio.iscoroutinefunction(callback):
                    await callback(data)
                else:
                    callback(data)

        # Resolve any pending waits for this event
        if event_name in self._pending_waits:
            future = self._pending_waits.pop(event_name)
            if not future.done():
                future.set_result(data)

    async def wait_for(
        self,
        event_name: str,
        timeout: Optional[float] = None
    ) -> Dict[str, Any]:
        """Wait for a specific event to fire.

        Args:
            event_name: Name of event to wait for
            timeout: Optional timeout in seconds

        Returns:
            Event data when event fires

        Raises:
            asyncio.TimeoutError: If timeout expires
        """
        future = asyncio.Future()
        self._pending_waits[event_name] = future

        try:
            if timeout:
                return await asyncio.wait_for(future, timeout=timeout)
            else:
                return await future
        except asyncio.TimeoutError:
            # Clean up pending wait
            self._pending_waits.pop(event_name, None)
            raise

    async def get_events_stream(self) -> asyncio.Queue:
        """Get event queue for streaming to WebSocket.

        Returns:
            Async queue of events
        """
        return self.event_queue

    def remove_listener(self, event_name: str, callback: Callable) -> None:
        """Remove event listener.

        Args:
            event_name: Name of event
            callback: Callback to remove
        """
        if event_name in self.listeners:
            self.listeners[event_name].remove(callback)

    def remove_all_listeners(self, event_name: Optional[str] = None) -> None:
        """Remove all listeners for an event (or all events).

        Args:
            event_name: Specific event name, or None for all events
        """
        if event_name:
            self.listeners.pop(event_name, None)
        else:
            self.listeners.clear()
