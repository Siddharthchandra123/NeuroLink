import time
from collections import defaultdict, deque
from typing import Any, Awaitable, Callable
from .contracts import ExecutionResult, NodeResult, PlanNode, RoutePlan, RouteRequest

Handler = Callable[[RouteRequest, dict[str, Any]], Awaitable[Any]]

class DAGValidationError(ValueError): pass

def topological_order(nodes: list[PlanNode]) -> list[PlanNode]:
    by_id = {n.id:n for n in nodes}
    if len(by_id) != len(nodes): raise DAGValidationError("Duplicate node IDs")
    indegree = {n.id:0 for n in nodes}
    children = defaultdict(list)
    for node in nodes:
        for dep in node.depends_on:
            if dep not in by_id: raise DAGValidationError(f"Unknown dependency: {dep}")
            indegree[node.id] += 1
            children[dep].append(node.id)
    queue = deque(n.id for n in nodes if indegree[n.id] == 0)
    ordered = []
    while queue:
        current = queue.popleft()
        ordered.append(by_id[current])
        for child in children[current]:
            indegree[child] -= 1
            if indegree[child] == 0: queue.append(child)
    if len(ordered) != len(nodes): raise DAGValidationError("Cycle detected in execution graph")
    return ordered

class DAGExecutor:
    def __init__(self, handlers=None): self.handlers = handlers or {}
    def register(self, component: str, handler: Handler): self.handlers[component] = handler

    async def execute(self, request: RouteRequest, plan: RoutePlan) -> ExecutionResult:
        started, outputs, results = time.perf_counter(), {}, []
        for node in topological_order(plan.nodes):
            handler = self.handlers.get(node.component.value)
            if handler is None:
                results.append(NodeResult(node_id=node.id, component=node.component, status="skipped", error="No handler registered; planning-only mode."))
                continue
            node_started = time.perf_counter()
            try:
                output = await handler(request, {"node":node.model_dump(), "dependencies":{d:outputs.get(d) for d in node.depends_on}})
                outputs[node.id] = output
                results.append(NodeResult(node_id=node.id, component=node.component, status="completed", output=output, duration_ms=(time.perf_counter()-node_started)*1000))
            except Exception as exc:
                results.append(NodeResult(node_id=node.id, component=node.component, status="failed", error=f"{type(exc).__name__}: {exc}", duration_ms=(time.perf_counter()-node_started)*1000))
                return ExecutionResult(request_id=plan.request_id, status="failed", results=results, total_duration_ms=(time.perf_counter()-started)*1000)
        status = "completed" if all(r.status == "completed" for r in results) else "planning_only"
        return ExecutionResult(request_id=plan.request_id, status=status, results=results, total_duration_ms=(time.perf_counter()-started)*1000)
