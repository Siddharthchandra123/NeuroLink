import re
from uuid import uuid4
from .contracts import Assessment, Complexity, Modality, RiskLevel, RouteRequest

IMAGE = {"image/png", "image/jpeg", "image/webp", "image/gif"}
AUDIO = {"audio/wav", "audio/mpeg", "audio/mp3", "audio/webm", "audio/ogg"}
DOCS = {"application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "text/csv", "text/plain", "text/markdown"}
VIDEO = {"video/mp4", "video/webm", "video/quicktime"}

def assess_request(request: RouteRequest) -> Assessment:
    modalities = {Modality.TEXT}
    for item in request.attachments:
        media, kind = item.media_type.lower(), (item.kind or "").lower()
        if kind == "image" or media in IMAGE: modalities.add(Modality.IMAGE)
        elif kind == "audio" or media in AUDIO: modalities.add(Modality.AUDIO)
        elif kind == "video" or media in VIDEO: modalities.add(Modality.VIDEO)
        elif kind == "document" or media in DOCS or media.endswith("+xml"): modalities.add(Modality.DOCUMENT)
        else: modalities.add(Modality.DOCUMENT)

    primary = next(iter(modalities)) if len(modalities) == 1 else Modality.MIXED
    text = request.prompt.lower()
    words = re.findall(r"\w+", text)
    score, rationale = 10, []
    if len(words) > 40:
        score += 10
        rationale.append("Long prompt increases context and synthesis effort.")
    if len(words) > 120:
        score += 10
        rationale.append("Very long prompt adds processing demand.")
    if any(x in text for x in ("step by step", "workflow", "plan", "implement", "build", "design", "compare", "analyze", "debug")):
        score += 18
        rationale.append("Multi-step or analytical intent detected.")
    technical = ("architecture", "code", "algorithm", "database", "distributed", "optimize", "benchmark", "prove")
    if sum(x in text for x in technical) >= 2:
        score += 15
        rationale.append("Multiple technical concepts suggest higher reasoning demand.")
    if len(request.attachments) > 1:
        score += 12
        rationale.append("Multiple attachments require cross-input synthesis.")
    if len(modalities) > 1:
        score += 10
        rationale.append("Mixed modalities require coordinated processing.")
    high = ("delete", "transfer money", "send email", "purchase", "deploy to production", "change permissions")
    medium = ("medical", "legal", "financial", "security", "credential", "secret")
    if any(x in text for x in high):
        risk = RiskLevel.HIGH
        rationale.append("Potentially consequential action detected; approval policy is required.")
    elif any(x in text for x in medium):
        risk = RiskLevel.MEDIUM
        rationale.append("Sensitive or high-impact domain language detected.")
    else: risk = RiskLevel.LOW

    score = min(score, 100)
    complexity = Complexity.LOW if score < 30 else Complexity.MEDIUM if score < 55 else Complexity.HIGH if score < 78 else Complexity.VERY_HIGH
    retrieval = request.require_retrieval if request.require_retrieval is not None else any(x in text for x in ("latest", "current", "research", "sources", "cite", "from my documents", "knowledge base"))
    tools = request.require_tools if request.require_tools is not None else any(x in text for x in ("search the web", "calculate", "run a tool", "look up", "fetch"))
    verify = request.require_verification if request.require_verification is not None else (complexity in {Complexity.HIGH, Complexity.VERY_HIGH} or risk != RiskLevel.LOW)
    if not rationale: rationale.append("No strong complexity signals; use the lightweight baseline path.")
    return Assessment(modalities=sorted(modalities, key=lambda m:m.value), primary_modality=primary,
        complexity_score=score, complexity=complexity, risk=risk, requires_retrieval=retrieval,
        requires_tools=tools, requires_verification=verify, rationale=rationale)

def ensure_request_id(request: RouteRequest) -> str:
    return request.request_id or str(uuid4())
