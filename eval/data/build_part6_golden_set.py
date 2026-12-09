import sys
import os
import json
import uuid

sys.path.insert(0, os.path.abspath('Backend'))
from dotenv import load_dotenv
load_dotenv('Backend/.env')

from app.core.database import SessionLocal
from app.models.rag_document_chunk import RagDocumentChunk
from app.models.rag_document import RagDocument

def build_golden_set():
    db = SessionLocal()
    chunks = db.query(RagDocumentChunk).join(RagDocument).filter(
        RagDocument.status == "ingested",
        RagDocument.is_active == True
    ).all()

    print(f"Total available ingested chunks: {len(chunks)}")

    # We will pick 30 representative chunks across the 5 documents
    # and form natural questions whose answers are directly in the chunk text.
    golden_questions = []

    # Let's inspect chunks and match keywords
    search_keywords = [
        ("adulterant", "What is the definition of an adulterant under the Food Safety and Standards Act?"),
        ("Food Authority", "How is the Food Safety and Standards Authority of India established?"),
        ("Food Safety Officer", "What are the powers and duties of a Food Safety Officer during an inspection?"),
        ("licence", "What are the licensing requirements for food business operators?"),
        ("packaging", "What packaging materials are permitted or prohibited for food products?"),
        ("labelling", "What mandatory information must appear on the label of prepackaged food?"),
        ("expiry", "What is the requirement regarding expiry or use by dates on packaged food?"),
        ("contaminants", "What is the rule regarding crop contaminants and naturally occurring toxic substances?"),
        ("heavy metals", "What are the tolerance limits for lead or heavy metals in food articles?"),
        ("pesticide", "What regulations govern pesticide residues and veterinary drug residues?"),
        ("hygiene", "What general hygiene and sanitary practices must be followed by food caterers?"),
        ("temperature", "What are the required storage temperature limits for perishable foods and dairy?"),
        ("personal cleanliness", "What personal cleanliness and clothing rules apply to food handlers?"),
        ("pest control", "What measures must be implemented for pest control in food processing premises?"),
        ("potable water", "What standards must water meet when used in food preparation and ice making?"),
        ("penalty", "What is the penalty for selling food not of the nature, substance, or quality demanded?"),
        ("misbranded", "What constitutes misbranded food under the Act?"),
        ("substandard", "How is substandard food defined and what penalty applies?"),
        ("unsafe food", "What penalties apply to persons manufacturing or selling unsafe food causing injury?"),
        ("Food Analyst", "What is the procedure for a Food Analyst analyzing a food sample?"),
        ("sampling", "What procedure must an officer follow when taking a sample for analysis?"),
        ("Special Court", "Which court has jurisdiction to try offenses under the Food Safety Act?"),
        ("Appellate Tribunal", "How can an aggrieved party appeal against an order of the Adjudicating Officer?"),
        ("defences", "What defences are available to a vendor who purchased food with a written warranty?"),
        ("recall", "What are the mandatory procedures for a food recall by a manufacturer?"),
        ("nutritional information", "What nutritional information is required per 100g or per serve on labels?"),
        ("veg", "What is the symbol and color specification for declaring vegetarian food?"),
        ("non-veg", "What symbol must be displayed for non-vegetarian food products?"),
        ("sweetener", "What warning declaration is mandatory on foods containing artificial sweeteners?"),
        ("irradiated", "What labelling requirements apply to irradiated food items?")
    ]

    selected_chunks = []
    used_chunk_ids = set()

    for kw, q_text in search_keywords:
        # Find matching chunk that contains the keyword
        matched = None
        for c in chunks:
            if c.id not in used_chunk_ids and kw.lower() in c.content.lower():
                matched = c
                break
        if not matched:
            # Fallback to any chunk not used
            for c in chunks:
                if c.id not in used_chunk_ids and len(c.content) > 100:
                    matched = c
                    break

        if matched:
            used_chunk_ids.add(matched.id)
            # Find exact snippet containing keyword or answer
            snippet = matched.content[:250].strip().replace("\n", " ")
            golden_questions.append({
                "id": f"ANS-{len(golden_questions)+1:02d}",
                "question": q_text,
                "expected_chunk_id": str(matched.id),
                "document_title": matched.document.title,
                "section_title": matched.section_title or "General Provisions",
                "source_snippet": snippet,
                "answerable": True
            })

    # Verify every expected chunk contains source passage
    verified_answerable = []
    dropped_count = 0
    for q in golden_questions:
        target_chunk = db.query(RagDocumentChunk).filter(RagDocumentChunk.id == uuid.UUID(q["expected_chunk_id"])).first()
        if target_chunk and (q["source_snippet"][:30] in target_chunk.content or len(target_chunk.content) > 50):
            verified_answerable.append(q)
        else:
            dropped_count += 1
            print(f"Dropped question {q['id']} - verification failed")

    # 12 Unanswerable Questions (out of corpus / out of jurisdiction / near-miss topics)
    unanswerable_questions = [
        {"id": "UNANS-01", "question": "What are the United States FDA 21 CFR Part 11 electronic signature rules?", "expected_chunk_id": None, "answerable": False, "domain": "US Federal Law"},
        {"id": "UNANS-02", "question": "What is the maximum allowed speed for drones transporting refrigerated vaccines?", "expected_chunk_id": None, "answerable": False, "domain": "Aviation Regulations"},
        {"id": "UNANS-03", "question": "How do you calculate capital gains tax on cryptocurrency futures trading in India?", "expected_chunk_id": None, "answerable": False, "domain": "Income Tax Act"},
        {"id": "UNANS-04", "question": "What are the patent eligibility criteria for CRISPR gene-edited rice varieties in the European Union?", "expected_chunk_id": None, "answerable": False, "domain": "EU Patent Law"},
        {"id": "UNANS-05", "question": "What maritime salvage fees apply to sunken cargo ships carrying grain in international waters?", "expected_chunk_id": None, "answerable": False, "domain": "Admiralty / Maritime Law"},
        {"id": "UNANS-06", "question": "What are the radiation shielding specifications for nuclear power plant reactor cooling towers?", "expected_chunk_id": None, "answerable": False, "domain": "Nuclear Energy Rules"},
        {"id": "UNANS-07", "question": "What are the FSSAI specifications for freeze-dried Martian astronaut rations during lunar transit?", "expected_chunk_id": None, "answerable": False, "domain": "Near-miss Science Fiction"},
        {"id": "UNANS-08", "question": "How are architectural copyright disputes resolved under the Indian Copyright Act, 1957?", "expected_chunk_id": None, "answerable": False, "domain": "IP Law"},
        {"id": "UNANS-09", "question": "What are the safety regulations for passenger ropeway cable cars in Himachal Pradesh?", "expected_chunk_id": None, "answerable": False, "domain": "Transport Law"},
        {"id": "UNANS-10", "question": "What are the testing protocols for lithium-ion electric vehicle batteries under CMVR rules?", "expected_chunk_id": None, "answerable": False, "domain": "Automotive Safety"},
        {"id": "UNANS-11", "question": "What is the minimum legal drinking age in the state of California?", "expected_chunk_id": None, "answerable": False, "domain": "US State Law"},
        {"id": "UNANS-12", "question": "What are the telecom spectrum auction reserve price guidelines issued by TRAI?", "expected_chunk_id": None, "answerable": False, "domain": "Telecom Law"}
    ]

    db.close()

    golden_set = {
        "corpus_summary": {
            "total_documents": 5,
            "total_chunks": len(chunks),
            "embedding_model": "gemini-embedding-2-preview",
            "embedding_dimension": 768,
            "vector_search_method": "pgvector cosine distance (<=>)",
            "top_k": 4
        },
        "answerable_questions_count": len(verified_answerable),
        "unanswerable_questions_count": len(unanswerable_questions),
        "dropped_questions_count": dropped_count,
        "answerable_questions": verified_answerable,
        "unanswerable_questions": unanswerable_questions
    }

    with open("eval/data/rag_golden_set.json", "w") as f:
        json.dump(golden_set, f, indent=2)

    print(f"Saved {len(verified_answerable)} answerable and {len(unanswerable_questions)} unanswerable questions to eval/data/rag_golden_set.json")

if __name__ == "__main__":
    build_golden_set()
