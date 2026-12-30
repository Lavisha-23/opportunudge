from app.services.ai_pipeline import OpportunityPipeline
def test_hackathon_is_detected_and_classified():
    result=OpportunityPipeline().process("Hackathon registration open. Apply at https://example.org",["AI"])
    assert result and result["category"]=="Hackathon" and result["application_link"].startswith("https://")
def test_normal_chat_not_detected():
    assert OpportunityPipeline().process("Are we meeting at the library?",[]) is None
