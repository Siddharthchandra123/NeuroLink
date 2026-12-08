from neuroroute.assessment import assess_request
from neuroroute.contracts import Attachment, Component, Modality, RouteRequest
from neuroroute.planner import build_plan

def test_text_request_uses_reasoner():
    p = build_plan(RouteRequest(prompt="What is 2 + 2?"))
    assert p.assessment.primary_modality == Modality.TEXT
    assert [n.component for n in p.nodes] == [Component.REASONER]

def test_pdf_selects_document_parser():
    p = build_plan(RouteRequest(prompt="Summarize this report", attachments=[Attachment(filename="a.pdf",media_type="application/pdf")]))
    cs = [n.component for n in p.nodes]
    assert Component.INPUT_NORMALIZER in cs and Component.DOCUMENT_PARSER in cs and Component.REASONER in cs

def test_sensitive_request_requires_verification():
    a = assess_request(RouteRequest(prompt="Review this financial security architecture and recommend changes"))
    assert a.risk.value == "medium" and a.requires_verification

def test_explicit_retrieval_and_tools_override():
    p = build_plan(RouteRequest(prompt="hello",require_retrieval=True,require_tools=True))
    cs = [n.component for n in p.nodes]
    assert Component.RETRIEVAL in cs and Component.TOOL_AGENT in cs

def test_mixed_modalities():
    p = build_plan(RouteRequest(prompt="Describe this",attachments=[
        Attachment(filename="x.png",media_type="image/png"),
        Attachment(filename="x.wav",media_type="audio/wav")]))
    assert p.assessment.primary_modality == Modality.MIXED
